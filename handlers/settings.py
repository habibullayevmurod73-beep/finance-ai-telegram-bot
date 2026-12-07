"""Aqilli Hisobchi Bot - Sozlamalar handler (ko'p tilli)"""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from database import get_user_language, set_user_language, get_connection
from keyboards import main_menu_keyboard
from languages import LANGUAGES


# Sozlamalar matnlari
SETTINGS_TEXTS = {
    "title": {
        "uz": "⚙️ *Sozlamalar*\n\nQuyidagilardan birini tanlang:",
        "ru": "⚙️ *Настройки*\n\nВыберите опцию:",
        "en": "⚙️ *Settings*\n\nSelect an option:"
    },
    "change_lang": {
        "uz": "🌐 Tilni o'zgartirish",
        "ru": "🌐 Изменить язык",
        "en": "🌐 Change language"
    },
    "edit_data": {
        "uz": "📝 Ma'lumotlarni tahrirlash",
        "ru": "📝 Редактировать данные",
        "en": "📝 Edit data"
    },
    "clear_data": {
        "uz": "🗑 Ma'lumotlarni tozalash",
        "ru": "🗑 Очистить данные",
        "en": "🗑 Clear data"
    },
    "about": {
        "uz": "ℹ️ Bot haqida",
        "ru": "ℹ️ О боте",
        "en": "ℹ️ About bot"
    },
    "back": {
        "uz": "⬅️ Orqaga",
        "ru": "⬅️ Назад",
        "en": "⬅️ Back"
    },
    "select_lang": {
        "uz": "🌐 *Tilni tanlang:*",
        "ru": "🌐 *Выберите язык:*",
        "en": "🌐 *Select language:*"
    },
    "lang_changed": {
        "uz": "✅ Til o'zgartirildi: *O'zbekcha*\n\nMenyu yangilandi!",
        "ru": "✅ Язык изменен: *Русский*\n\nМеню обновлено!",
        "en": "✅ Language changed: *English*\n\nMenu updated!"
    },
    "clear_warning": {
        "uz": "⚠️ *Diqqat!* Bu amalni qaytarib bo'lmaydi!",
        "ru": "⚠️ *Внимание!* Это действие нельзя отменить!",
        "en": "⚠️ *Warning!* This action cannot be undone!"
    },
    "clear_income": {
        "uz": "💵 Kirimlarni tozalash",
        "ru": "💵 Очистить доходы",
        "en": "💵 Clear income"
    },
    "clear_expense": {
        "uz": "💸 Chiqimlarni tozalash",
        "ru": "💸 Очистить расходы",
        "en": "💸 Clear expenses"
    },
    "clear_debts": {
        "uz": "📝 Qarzlarni tozalash",
        "ru": "📝 Очистить долги",
        "en": "📝 Clear debts"
    },
    "clear_all": {
        "uz": "⚠️ HAMMASINI tozalash",
        "ru": "⚠️ Очистить ВСЕ",
        "en": "⚠️ Clear ALL"
    },
    "yes": {
        "uz": "✅ Ha, tozala",
        "ru": "✅ Да, очистить",
        "en": "✅ Yes, clear"
    },
    "no": {
        "uz": "❌ Yo'q",
        "ru": "❌ Нет",
        "en": "❌ No"
    },
    "cleared": {
        "uz": "✅ Tozalandi!",
        "ru": "✅ Очищено!",
        "en": "✅ Cleared!"
    }
}


def get_text(key: str, lang: str) -> str:
    """Tarjimani olish"""
    if key in SETTINGS_TEXTS:
        return SETTINGS_TEXTS[key].get(lang, SETTINGS_TEXTS[key].get("uz", key))
    return key


async def show_settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Sozlamalar menyusi"""
    user_id = update.effective_user.id
    lang = get_user_language(user_id)
    
    export_text = {"uz": "📊 Excel eksport", "ru": "📊 Экспорт в Excel", "en": "📊 Excel export"}
    trash_text = {"uz": "🗑 Axlat qutisi", "ru": "🗑 Корзина", "en": "🗑 Trash"}
    
    keyboard = [
        [InlineKeyboardButton(get_text("change_lang", lang), callback_data="settings:language")],
        [InlineKeyboardButton(get_text("edit_data", lang), callback_data="settings:edit")],
        [InlineKeyboardButton(export_text.get(lang, export_text["uz"]), callback_data="settings:export")],
        [InlineKeyboardButton(trash_text.get(lang, trash_text["uz"]), callback_data="settings:trash")],
        [InlineKeyboardButton(get_text("clear_data", lang), callback_data="settings:clear")],
        [InlineKeyboardButton(get_text("about", lang), callback_data="settings:about")]
    ]
    
    await update.message.reply_text(
        get_text("title", lang),
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def handle_settings_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Sozlamalar callback"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    lang = get_user_language(user_id)
    data = query.data
    
    if data == "settings:language":
        # Til tanlash
        keyboard = []
        for code, name in LANGUAGES.items():
            keyboard.append([InlineKeyboardButton(name, callback_data=f"lang:{code}")])
        keyboard.append([InlineKeyboardButton(get_text("back", lang), callback_data="settings:back")])
        
        await query.edit_message_text(
            get_text("select_lang", lang),
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    elif data == "settings:trash":
        # Axlat qutisini ko'rsatish
        from handlers.trash import show_trash_menu
        await show_trash_menu(update, context)
    
    elif data == "settings:edit":
        # Tahrirlash menyusiga o'tish
        from handlers.edit import show_edit_menu
        await show_edit_menu(update, context)
    
    elif data == "settings:clear":
        keyboard = [
            [InlineKeyboardButton(get_text("clear_income", lang), callback_data="clear:income")],
            [InlineKeyboardButton(get_text("clear_expense", lang), callback_data="clear:expense")],
            [InlineKeyboardButton(get_text("clear_debts", lang), callback_data="clear:debts")],
            [InlineKeyboardButton(get_text("clear_all", lang), callback_data="clear:all")],
            [InlineKeyboardButton(get_text("back", lang), callback_data="settings:back")]
        ]
        
        await query.edit_message_text(
            get_text("clear_warning", lang),
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    elif data == "settings:about":
        about_text = {
            "uz": "ℹ️ *Aqilli Hisobchi Bot*\n\n📱 Versiya: 2.0\n\n*Funksiyalar:*\n• 💵 Kirim/Chiqim hisobi\n• 📝 Qarzlar boshqaruvi\n• 🤖 AI Maslahatchi\n• 🎤 Ovozli xabar\n• 🌐 Ko'p til (UZ/RU/EN)",
            "ru": "ℹ️ *Умный Счетовод Бот*\n\n📱 Версия: 2.0\n\n*Функции:*\n• 💵 Учет доходов/расходов\n• 📝 Управление долгами\n• 🤖 AI Помощник\n• 🎤 Голосовые сообщения\n• 🌐 Мультиязычность (UZ/RU/EN)",
            "en": "ℹ️ *Smart Accountant Bot*\n\n📱 Version: 2.0\n\n*Features:*\n• 💵 Income/Expense tracking\n• 📝 Debt management\n• 🤖 AI Assistant\n• 🎤 Voice messages\n• 🌐 Multi-language (UZ/RU/EN)"
        }
        
        keyboard = [[InlineKeyboardButton(get_text("back", lang), callback_data="settings:back")]]
        
        await query.edit_message_text(
            about_text.get(lang, about_text["uz"]),
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    elif data == "settings:back":
        keyboard = [
            [InlineKeyboardButton(get_text("change_lang", lang), callback_data="settings:language")],
            [InlineKeyboardButton(get_text("edit_data", lang), callback_data="settings:edit")],
            [InlineKeyboardButton(get_text("clear_data", lang), callback_data="settings:clear")],
            [InlineKeyboardButton(get_text("about", lang), callback_data="settings:about")]
        ]
        await query.edit_message_text(
            get_text("title", lang),
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )


async def handle_language_change(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Til o'zgartirish"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    data = query.data
    
    new_lang = data.split(":")[1]
    if new_lang not in LANGUAGES:
        return

    # Tilni saqlash
    set_user_language(user_id, new_lang)
    
    # Yangi menyu bilan xabar yuborish
    await query.edit_message_text(
        get_text("lang_changed", new_lang),
        parse_mode="Markdown"
    )
    
    # Yangi tildagi bosh sahifa va menyu
    from handlers.smart import build_dashboard
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=build_dashboard(user_id, update.effective_user.first_name, new_lang),
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(new_lang)
    )


async def handle_clear_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Ma'lumotlarni tozalash"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    lang = get_user_language(user_id)
    data = query.data
    action = data.split(":")[1]
    
    keyboard = [
        [
            InlineKeyboardButton(get_text("yes", lang), callback_data=f"confirm_clear:{action}"),
            InlineKeyboardButton(get_text("no", lang), callback_data="settings:clear")
        ]
    ]
    
    messages = {
        "income": {"uz": "💵 Barcha kirimlarni tozalash?", "ru": "💵 Очистить все доходы?", "en": "💵 Clear all income?"},
        "expense": {"uz": "💸 Barcha chiqimlarni tozalash?", "ru": "💸 Очистить все расходы?", "en": "💸 Clear all expenses?"},
        "debts": {"uz": "📝 Barcha qarzlarni tozalash?", "ru": "📝 Очистить все долги?", "en": "📝 Clear all debts?"},
        "all": {"uz": "⚠️ BARCHA ma'lumotlarni tozalash?", "ru": "⚠️ Очистить ВСЕ данные?", "en": "⚠️ Clear ALL data?"}
    }
    
    msg = messages.get(action, messages["all"])
    
    await query.edit_message_text(
        msg.get(lang, msg["uz"]),
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def handle_confirm_clear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Tozalashni tasdiqlash"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    lang = get_user_language(user_id)
    data = query.data
    action = data.split(":")[1]
    
    with get_connection() as conn:
        cursor = conn.cursor()
        
        if action == "income":
            cursor.execute("DELETE FROM transactions WHERE user_id = ? AND type = 'income'", (user_id,))
        elif action == "expense":
            cursor.execute("DELETE FROM transactions WHERE user_id = ? AND type = 'expense'", (user_id,))
        elif action == "debts":
            cursor.execute("DELETE FROM debt_payments WHERE debt_id IN (SELECT id FROM debts WHERE user_id = ?)", (user_id,))
            cursor.execute("DELETE FROM debts WHERE user_id = ?", (user_id,))
        elif action == "all":
            cursor.execute("DELETE FROM transactions WHERE user_id = ?", (user_id,))
            cursor.execute("DELETE FROM debt_payments WHERE debt_id IN (SELECT id FROM debts WHERE user_id = ?)", (user_id,))
            cursor.execute("DELETE FROM debts WHERE user_id = ?", (user_id,))
        
        conn.commit()
    
    keyboard = [[InlineKeyboardButton(get_text("back", lang), callback_data="settings:back")]]
    
    await query.edit_message_text(
        get_text("cleared", lang),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
