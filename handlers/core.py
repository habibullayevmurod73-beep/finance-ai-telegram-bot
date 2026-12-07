"""Aqilli Hisobchi Bot - Yadro: xavfsiz bot, obuna nazorati, xatolarni ushlash"""

import html
import logging
import re
import time
import traceback

from telegram import (
    Update, BotCommand, BotCommandScopeChat, InlineKeyboardButton, InlineKeyboardMarkup
)
from telegram.error import BadRequest, Forbidden, NetworkError, TimedOut
from telegram.ext import ApplicationHandlerStop, ConversationHandler, ContextTypes, ExtBot

from config import ADMIN_ID, SUBSCRIPTION_PRICE, TRIAL_DAYS
from database import (
    get_or_create_user, get_subscription, is_subscription_active,
    create_trial_subscription, get_user_language
)
from keyboards import MENU_TEXTS
from utils import format_money

logger = logging.getLogger(__name__)


# ===================== XAVFSIZ BOT =====================

def _is_parse_error(error: Exception) -> bool:
    text = str(error).lower()
    return "can't parse entities" in text or "can't find end of the entity" in text


def _plain(text):
    """Markdown belgilari buzilgan matnni oddiy matnga aylantirish"""
    if not isinstance(text, str):
        return text
    return text.replace("\\_", "_").replace("\\*", "*").replace("*", "").replace("`", "")


class SafeBot(ExtBot):
    """Markdown xatosi bo'lsa xabarni oddiy matn sifatida qayta yuboradi.

    Foydalanuvchi ismi, izoh yoki AI javobida "_" yoki "*" bo'lsa Telegram
    xabarni rad etardi va foydalanuvchi hech narsa olmasdi.
    """

    async def _with_fallback(self, method, text_key: str, *args, **kwargs):
        try:
            return await method(*args, **kwargs)
        except BadRequest as e:
            if "message is not modified" in str(e).lower():
                return True
            if not _is_parse_error(e) or kwargs.get("parse_mode") is None:
                raise
            logger.info("Markdown xatosi, oddiy matnda qayta yuborilmoqda: %s", e)
            kwargs["parse_mode"] = None
            if text_key in kwargs:
                kwargs[text_key] = _plain(kwargs[text_key])
            return await method(*args, **kwargs)

    async def send_message(self, *args, **kwargs):
        return await self._with_fallback(super().send_message, "text", *args, **kwargs)

    async def edit_message_text(self, *args, **kwargs):
        return await self._with_fallback(super().edit_message_text, "text", *args, **kwargs)

    async def edit_message_caption(self, *args, **kwargs):
        return await self._with_fallback(super().edit_message_caption, "caption", *args, **kwargs)

    async def send_photo(self, *args, **kwargs):
        return await self._with_fallback(super().send_photo, "caption", *args, **kwargs)

    async def send_document(self, *args, **kwargs):
        return await self._with_fallback(super().send_document, "caption", *args, **kwargs)


# ===================== OBUNA NAZORATI =====================

# Obunasi tugaganlar ham foydalana oladigan amallar
FREE_COMMANDS = ("/start", "/help", "/admin", "/cancel")
FREE_CALLBACK_PREFIXES = ("pay:", "help:", "lang:", "admin:", "settings:language", "cancel")

GATE_TEXTS = {
    "expired": {
        "uz": "⏳ *Obuna muddati tugagan*\n\nDavom ettirish uchun obunani yangilang: *{price}/oy*",
        "ru": "⏳ *Подписка закончилась*\n\nЧтобы продолжить, продлите подписку: *{price}/мес*",
        "en": "⏳ *Your subscription has ended*\n\nRenew to continue: *{price}/month*",
    },
    "pay": {"uz": "💳 To'lov qilish", "ru": "💳 Оплатить", "en": "💳 Pay"},
    "status": {"uz": "📊 Obuna holati", "ru": "📊 Статус подписки", "en": "📊 Subscription status"},
    "alert": {
        "uz": "⏳ Obuna muddati tugagan. To'lov qiling.",
        "ru": "⏳ Подписка закончилась. Оплатите, чтобы продолжить.",
        "en": "⏳ Subscription ended. Please renew.",
    },
}


def _gt(key: str, lang: str) -> str:
    return GATE_TEXTS[key].get(lang, GATE_TEXTS[key]["uz"])


def _is_free_update(update: Update) -> bool:
    if update.callback_query:
        data = update.callback_query.data or ""
        return data.startswith(FREE_CALLBACK_PREFIXES)
    if update.message and update.message.text:
        text = update.message.text.strip().lower()
        return text.startswith(FREE_COMMANDS) or text in ("qo'llanma", "yordam", "help", "помощь")
    return False


async def subscription_gate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Har bir xabar/tugmadan oldin ishlaydi (group=-1). Obuna yo'q bo'lsa — to'xtatadi."""
    user = update.effective_user
    if user is None or not (update.message or update.callback_query):
        return
    if user.id == ADMIN_ID or _is_free_update(update):
        return
    if is_subscription_active(user.id):
        return

    # /start bosmasdan yozgan yangi foydalanuvchi — sinov muddatini berish
    if get_subscription(user.id) is None:
        get_or_create_user(user.id, user.username, user.first_name)
        if create_trial_subscription(user.id, TRIAL_DAYS):
            return

    lang = get_user_language(user.id)
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(_gt("pay", lang), callback_data="pay:subscribe")],
        [InlineKeyboardButton(_gt("status", lang), callback_data="pay:status")],
    ])
    text = _gt("expired", lang).format(price=format_money(SUBSCRIPTION_PRICE, "sum"))

    if update.callback_query:
        await update.callback_query.answer(_gt("alert", lang), show_alert=True)
        await context.bot.send_message(user.id, text, parse_mode="Markdown", reply_markup=keyboard)
    else:
        await update.message.reply_text(text, parse_mode="Markdown", reply_markup=keyboard)
    raise ApplicationHandlerStop


# ===================== MENYULAR ORASIDA O'TISH =====================

ANY_MENU_REGEX = "^(" + "|".join(
    re.escape(text) for texts in MENU_TEXTS.values() for text in texts.values()
) + ")$"


async def leave_conversation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Biror jarayon o'rtasida menyu tugmasi yoki /start bosilsa: jarayonni yopib,
    xabarni qaytadan navbatga qo'yamiz — u tegishli bo'limni ochadi."""
    await context.application.update_queue.put(update)
    return ConversationHandler.END


CANCEL_TEXTS = {"uz": "❌ Bekor qilindi", "ru": "❌ Отменено", "en": "❌ Cancelled"}


async def handle_cancel_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Hech qaysi jarayonga tegishli bo'lmagan "❌ Bekor qilish" tugmalari"""
    query = update.callback_query
    await query.answer()
    lang = get_user_language(update.effective_user.id)
    await query.edit_message_text(CANCEL_TEXTS.get(lang, CANCEL_TEXTS["uz"]))


async def handle_stale_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Eskirgan tugmalar (masalan, bot qayta ishga tushgandan keyin) — "soat" belgisi qotib qolmasin"""
    query = update.callback_query
    lang = get_user_language(update.effective_user.id)
    texts = {
        "uz": "⌛ Bu tugma eskirgan. Menyudan qaytadan tanlang.",
        "ru": "⌛ Эта кнопка устарела. Выберите заново в меню.",
        "en": "⌛ This button has expired. Please use the menu again.",
    }
    await query.answer(texts.get(lang, texts["uz"]), show_alert=False)


# ===================== XATOLARNI USHLASH =====================

ERROR_TEXTS = {
    "uz": "⚠️ Kutilmagan xatolik yuz berdi. Qaytadan urinib ko'ring yoki /start bosing.",
    "ru": "⚠️ Произошла непредвиденная ошибка. Попробуйте ещё раз или нажмите /start.",
    "en": "⚠️ Something went wrong. Please try again or press /start.",
}
_ADMIN_ALERT_INTERVAL = 60  # sekund — adminni xatolar bilan ko'mib tashlamaslik uchun


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    error = context.error

    if isinstance(error, BadRequest) and "message is not modified" in str(error).lower():
        return
    if isinstance(error, BadRequest) and "query is too old" in str(error).lower():
        return
    if isinstance(error, (TimedOut, NetworkError)):
        logger.warning("Tarmoq xatosi: %s", error)
        return
    if isinstance(error, Forbidden):
        logger.info("Foydalanuvchi botni bloklagan: %s", error)
        return

    logger.error("Handler xatosi", exc_info=error)

    if isinstance(update, Update) and update.effective_chat:
        lang = get_user_language(update.effective_user.id) if update.effective_user else "uz"
        try:
            await context.bot.send_message(update.effective_chat.id, ERROR_TEXTS.get(lang, ERROR_TEXTS["uz"]))
        except Exception:
            pass

    # Adminga qisqa xabar
    now = time.time()
    if ADMIN_ID and now - context.bot_data.get("_last_error_alert", 0) > _ADMIN_ALERT_INTERVAL:
        context.bot_data["_last_error_alert"] = now
        tb = "".join(traceback.format_exception(None, error, error.__traceback__))[-2500:]
        where = ""
        if isinstance(update, Update):
            if update.callback_query:
                where = f"callback: {update.callback_query.data}"
            elif update.message and update.message.text:
                where = f"xabar: {update.message.text[:100]}"
        try:
            await context.bot.send_message(
                ADMIN_ID,
                f"🐞 <b>Botda xatolik</b>\n{html.escape(where)}\n\n<pre>{html.escape(tb)}</pre>",
                parse_mode="HTML",
            )
        except Exception:
            pass


# ===================== ISHGA TUSHGANDA =====================

BOT_COMMANDS = {
    "uz": [
        ("start", "🏠 Bosh sahifa va balans"),
        ("help", "📚 Qo'llanma"),
        ("new", "🧹 AI suhbatni yangilash"),
        ("cancel", "❌ Joriy amalni bekor qilish"),
    ],
    "ru": [
        ("start", "🏠 Главная и баланс"),
        ("help", "📚 Инструкция"),
        ("new", "🧹 Новый диалог с AI"),
        ("cancel", "❌ Отменить действие"),
    ],
    "en": [
        ("start", "🏠 Home & balance"),
        ("help", "📚 Guide"),
        ("new", "🧹 New AI conversation"),
        ("cancel", "❌ Cancel current action"),
    ],
}

BOT_DESCRIPTIONS = {
    "uz": "Aqilli Hisobchi — shaxsiy moliya yordamchingiz.\n\n"
          "💸 Xarajat va daromadlarni bir xabar bilan yozing: \"taksi 20k\"\n"
          "📊 Hisobot va grafiklar · 📝 Qarzlar · 🎯 Maqsadlar · 💰 Budjet\n"
          "🤖 Pulingiz haqida AI maslahat · 🎤 Ovozli xabar",
    "ru": "Умный Счетовод — ваш личный финансовый помощник.\n\n"
          "💸 Записывайте траты одним сообщением: \"такси 20k\"\n"
          "📊 Отчёты и графики · 📝 Долги · 🎯 Цели · 💰 Бюджет\n"
          "🤖 AI-советы по вашим финансам · 🎤 Голосовые",
    "en": "Smart Accountant — your personal finance assistant.\n\n"
          "💸 Log spending in one message: \"taxi 20k\"\n"
          "📊 Reports & charts · 📝 Debts · 🎯 Goals · 💰 Budget\n"
          "🤖 AI advice on your money · 🎤 Voice messages",
}


async def post_init(application):
    """Bot buyruqlari menyusi va tavsifini o'rnatish"""
    bot = application.bot
    for lang, commands in BOT_COMMANDS.items():
        language_code = None if lang == "uz" else lang
        try:
            await bot.set_my_commands(
                [BotCommand(c, d) for c, d in commands], language_code=language_code
            )
            await bot.set_my_description(BOT_DESCRIPTIONS[lang], language_code=language_code)
        except Exception as e:
            logger.warning("Buyruqlarni o'rnatib bo'lmadi (%s): %s", lang, e)
    if ADMIN_ID:
        try:
            await bot.set_my_commands(
                [BotCommand(c, d) for c, d in BOT_COMMANDS["uz"]] + [BotCommand("admin", "👑 Admin panel")],
                scope=BotCommandScopeChat(ADMIN_ID),
            )
        except Exception as e:
            logger.warning("Admin buyruqlarini o'rnatib bo'lmadi: %s", e)
