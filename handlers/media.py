"""Aqilli Hisobchi Bot - Media handler (ovozli xabar, rasm, PDF)"""

import logging

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from config import VOICE_MODEL
from database import get_user_language
from keyboards import main_menu_keyboard
from utils import escape_md

logger = logging.getLogger(__name__)

# img2pdf import
try:
    import img2pdf
    from PIL import Image
    IMG2PDF_AVAILABLE = True
except ImportError:
    IMG2PDF_AVAILABLE = False


VOICE_TEXTS = {
    "processing": {"uz": "🎤 Ovozli xabar tinglanmoqda...", "ru": "🎤 Слушаю голосовое...", "en": "🎤 Listening..."},
    "you_said": {"uz": "🎤 *Siz aytdingiz:*", "ru": "🎤 *Вы сказали:*", "en": "🎤 *You said:*"},
    "not_understood": {
        "uz": "⚠️ Ovozli xabarni tushunib bo'lmadi. Aniqroq gapirib qayta yuboring.",
        "ru": "⚠️ Не удалось распознать голос. Попробуйте ещё раз, чётче.",
        "en": "⚠️ Couldn't understand the voice message. Please try again.",
    },
    "too_long": {
        "uz": "⚠️ Ovozli xabar juda uzun (maksimum 2 daqiqa).",
        "ru": "⚠️ Голосовое слишком длинное (максимум 2 минуты).",
        "en": "⚠️ Voice message is too long (max 2 minutes).",
    },
    "unavailable": {
        "uz": "⚠️ Ovozni tanish hozircha ishlamayapti.",
        "ru": "⚠️ Распознавание голоса сейчас недоступно.",
        "en": "⚠️ Voice recognition is unavailable right now.",
    },
}


def vt(key: str, lang: str) -> str:
    return VOICE_TEXTS[key].get(lang, VOICE_TEXTS[key]["uz"])


async def handle_voice_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Ovozli xabar: matnga aylantirish → tez yozuv yoki AI javob"""
    from handlers.ai_chat import get_ai_client, answer_with_ai
    from handlers.smart import offer_quick_entry

    lang = get_user_language(update.effective_user.id)
    voice = update.message.voice

    client = get_ai_client()
    if not client:
        await update.message.reply_text(vt("unavailable", lang), reply_markup=main_menu_keyboard(lang))
        return
    if voice.duration and voice.duration > 120:
        await update.message.reply_text(vt("too_long", lang))
        return

    processing_msg = await update.message.reply_text(vt("processing", lang))
    try:
        file = await context.bot.get_file(voice.file_id)
        audio = bytes(await file.download_as_bytearray())
        transcription = await client.audio.transcriptions.create(
            file=("voice.ogg", audio),
            model=VOICE_MODEL,
            timeout=60,
        )
        text = (transcription.text or "").strip()
    except Exception as e:
        logger.warning("Ovozni tanishda xato: %s", e)
        text = ""

    try:
        await processing_msg.delete()
    except Exception:
        pass

    if not text:
        await update.message.reply_text(vt("not_understood", lang), reply_markup=main_menu_keyboard(lang))
        return

    await update.message.reply_text(f"{vt('you_said', lang)}\n_{escape_md(text)}_", parse_mode="Markdown")

    # "Taksiga 20 ming berdim" kabi gaplar — tez yozuv sifatida taklif qilinadi
    if not await offer_quick_entry(update, context, text):
        await answer_with_ai(update, context, text)


async def handle_photo_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Rasm: izohsiz — PDF ga aylantirish taklifi, izoh bilan — AI javob"""
    caption = update.message.caption or ""

    if caption:
        from handlers.ai_chat import answer_with_ai
        await answer_with_ai(update, context, caption)
        return

    photo = update.message.photo[-1]
    context.user_data.setdefault('multi_pdf_photos', [])
    context.user_data['last_photo_id'] = photo.file_id
    count = len(context.user_data['multi_pdf_photos'])

    keyboard = [
        [InlineKeyboardButton("📄 PDF ga aylantirish", callback_data="photo:pdf")],
        [InlineKeyboardButton(f"📚 Ko'p rasmli PDF ({count} ta)", callback_data="photo:multi")],
    ]

    await update.message.reply_text(
        "🖼 *Rasm qabul qilindi!*\n\n"
        "📄 *1 rasm → PDF* - bitta rasmni PDF qilish\n"
        "📚 *Ko'p rasmli PDF* - bir nechta rasmni 1 PDF ga birlashtirish\n\n"
        "_Izoh qo'shib yuborsangiz AI javob beradi_",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def handle_photo_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Rasm callbacklari"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    lang = get_user_language(user_id)
    data = query.data
    
    if data == "photo:pdf":
        # Bitta rasm PDF
        if not IMG2PDF_AVAILABLE:
            await query.edit_message_text("⚠️ PDF konvertori mavjud emas.")
            return
        
        photo_id = context.user_data.get('last_photo_id')
        if not photo_id:
            await query.edit_message_text("❌ Rasm topilmadi. Qaytadan yuboring.")
            return
        
        await query.edit_message_text("⏳ PDF yaratilmoqda...")
        
        try:
            file = await context.bot.get_file(photo_id)
            
            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as img_file:
                img_path = img_file.name
                await file.download_to_drive(img_path)
            
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as pdf_file:
                pdf_path = pdf_file.name
            
            with Image.open(img_path) as img:
                if img.mode in ('RGBA', 'P'):
                    img = img.convert('RGB')
                    img.save(img_path)
            
            with open(pdf_path, "wb") as pdf:
                pdf.write(img2pdf.convert(img_path))
            
            with open(pdf_path, 'rb') as pdf:
                await context.bot.send_document(
                    chat_id=update.effective_chat.id,
                    document=pdf,
                    filename="rasm.pdf",
                    caption="📄 PDF tayyor!"
                )
            
            os.unlink(img_path)
            os.unlink(pdf_path)
            await query.delete_message()
            
        except Exception as e:
            await query.edit_message_text(f"❌ Xato: {str(e)[:100]}")
    
    elif data == "photo:multi":
        # Ko'p rasmli PDF rejimi
        photo_id = context.user_data.get('last_photo_id')
        if photo_id:
            if 'multi_pdf_photos' not in context.user_data:
                context.user_data['multi_pdf_photos'] = []
            context.user_data['multi_pdf_photos'].append(photo_id)
        
        count = len(context.user_data.get('multi_pdf_photos', []))
        
        keyboard = [
            [InlineKeyboardButton(f"✅ PDF yaratish ({count} ta rasm)", callback_data="photo:create_multi")],
            [InlineKeyboardButton("🗑 Tozalash", callback_data="photo:clear_multi")]
        ]
        
        await query.edit_message_text(
            f"📚 *Ko'p rasmli PDF*\n\n"
            f"✅ Saqlangan rasmlar: *{count} ta*\n\n"
            f"Yana rasm yuboring yoki PDF yarating.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    elif data == "photo:create_multi":
        # Ko'p rasmlardan PDF yaratish
        photos = context.user_data.get('multi_pdf_photos', [])
        
        if not photos:
            await query.edit_message_text("❌ Rasmlar topilmadi!")
            return
        
        if not IMG2PDF_AVAILABLE:
            await query.edit_message_text("⚠️ PDF konvertori mavjud emas.")
            return
        
        await query.edit_message_text(f"⏳ {len(photos)} ta rasmdan PDF yaratilmoqda...")
        
        try:
            img_paths = []
            
            for photo_id in photos:
                file = await context.bot.get_file(photo_id)
                with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as img_file:
                    img_path = img_file.name
                    await file.download_to_drive(img_path)
                
                with Image.open(img_path) as img:
                    if img.mode in ('RGBA', 'P'):
                        img = img.convert('RGB')
                        img.save(img_path)
                
                img_paths.append(img_path)
            
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as pdf_file:
                pdf_path = pdf_file.name
            
            with open(pdf_path, "wb") as pdf:
                pdf.write(img2pdf.convert(img_paths))
            
            with open(pdf_path, 'rb') as pdf:
                await context.bot.send_document(
                    chat_id=update.effective_chat.id,
                    document=pdf,
                    filename=f"rasmlar_{len(photos)}.pdf",
                    caption=f"📚 {len(photos)} ta rasmdan PDF tayyor!"
                )
            
            # Tozalash
            for path in img_paths:
                os.unlink(path)
            os.unlink(pdf_path)
            context.user_data['multi_pdf_photos'] = []
            
            await query.delete_message()
            
        except Exception as e:
            await query.edit_message_text(f"❌ Xato: {str(e)[:100]}")
    
    elif data == "photo:clear_multi":
        context.user_data['multi_pdf_photos'] = []
        await query.edit_message_text("✅ Rasmlar tozalandi!")
