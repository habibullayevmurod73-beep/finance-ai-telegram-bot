"""Aqilli Hisobchi Bot - Kirim/Chiqim qo'shish jarayoni (umumiy, ko'p tilli)

income.py va expense.py shu yerdagi TransactionFlow dan foydalanadi.
"""

from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler

from database import add_transaction, get_user_language, get_total_by_type
from keyboards import (
    main_menu_keyboard, currency_keyboard, income_categories_keyboard,
    expense_categories_keyboard, skip_keyboard, category_label
)
from utils import (
    format_money, format_number, parse_amount, format_datetime, get_start_of_month, escape_md
)


TEXTS = {
    "income": {
        "title": {"uz": "💵 *Kirim qo'shish*", "ru": "💵 *Новый доход*", "en": "💵 *New income*"},
        "ask_amount": {
            "uz": "Daromad summasini yozing:\n_Masalan: 5000000, 5m yoki 2.5m_",
            "ru": "Введите сумму дохода:\n_Например: 5000000, 5m или 2.5m_",
            "en": "Enter the income amount:\n_e.g. 5000000, 5m or 2.5m_",
        },
        "saved": {"uz": "✅ *Kirim saqlandi!*", "ru": "✅ *Доход сохранён!*", "en": "✅ *Income saved!*"},
        "month_total": {"uz": "Shu oydagi jami kirim", "ru": "Доход за месяц", "en": "Income this month"},
        "cancelled": {"uz": "❌ Kirim qo'shish bekor qilindi", "ru": "❌ Добавление дохода отменено", "en": "❌ Income cancelled"},
        "emoji": "💰",
    },
    "expense": {
        "title": {"uz": "💸 *Chiqim qo'shish*", "ru": "💸 *Новый расход*", "en": "💸 *New expense*"},
        "ask_amount": {
            "uz": "Xarajat summasini yozing:\n_Masalan: 50000 yoki 50k_",
            "ru": "Введите сумму расхода:\n_Например: 50000 или 50k_",
            "en": "Enter the expense amount:\n_e.g. 50000 or 50k_",
        },
        "saved": {"uz": "✅ *Chiqim saqlandi!*", "ru": "✅ *Расход сохранён!*", "en": "✅ *Expense saved!*"},
        "month_total": {"uz": "Shu oydagi jami chiqim", "ru": "Расход за месяц", "en": "Expenses this month"},
        "cancelled": {"uz": "❌ Chiqim qo'shish bekor qilindi", "ru": "❌ Добавление расхода отменено", "en": "❌ Expense cancelled"},
        "emoji": "💸",
    },
    "common": {
        "amount": {"uz": "Summa", "ru": "Сумма", "en": "Amount"},
        "category": {"uz": "Kategoriya", "ru": "Категория", "en": "Category"},
        "note": {"uz": "Izoh", "ru": "Описание", "en": "Note"},
        "date": {"uz": "Sana", "ru": "Дата", "en": "Date"},
        "bad_amount": {
            "uz": "❌ Summani tushunmadim. Faqat raqam yozing, masalan: *50000*, *50k* yoki *1.5m*",
            "ru": "❌ Не понял сумму. Введите число, например: *50000*, *50k* или *1.5m*",
            "en": "❌ I couldn't read that amount. Try *50000*, *50k* or *1.5m*",
        },
        "positive": {
            "uz": "❌ Summa 0 dan katta bo'lishi kerak",
            "ru": "❌ Сумма должна быть больше 0",
            "en": "❌ Amount must be greater than 0",
        },
        "ask_currency": {"uz": "Valyutani tanlang:", "ru": "Выберите валюту:", "en": "Choose currency:"},
        "ask_category": {"uz": "Kategoriyani tanlang:", "ru": "Выберите категорию:", "en": "Choose a category:"},
        "ask_note": {
            "uz": "📝 Izoh yozing _(masalan: tushlik, taksi)_ yoki pastdagi tugmani bosing:",
            "ru": "📝 Напишите описание _(например: обед, такси)_ или нажмите кнопку ниже:",
            "en": "📝 Add a note _(e.g. lunch, taxi)_ or tap the button below:",
        },
        "expired": {
            "uz": "⌛ Bu amal eskirgan. Qaytadan boshlang.",
            "ru": "⌛ Действие устарело. Начните заново.",
            "en": "⌛ This action has expired. Please start again.",
        },
    },
}


def t(section: str, key: str, lang: str) -> str:
    value = TEXTS[section][key]
    return value.get(lang, value["uz"])


class TransactionFlow:
    """Kirim yoki chiqim qo'shish bosqichlari: summa → valyuta → kategoriya → izoh"""

    def __init__(self, trans_type: str, states: tuple):
        self.type = trans_type
        self.AMOUNT, self.CATEGORY, self.CURRENCY, self.DESCRIPTION = states
        self.key = f"_{trans_type}_draft"

    def _categories_keyboard(self, lang: str):
        if self.type == "income":
            return income_categories_keyboard(lang)
        return expense_categories_keyboard(lang)

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        lang = get_user_language(update.effective_user.id)
        context.user_data[self.key] = {}
        await update.message.reply_text(
            f"{t(self.type, 'title', lang)}\n\n{t(self.type, 'ask_amount', lang)}",
            parse_mode="Markdown",
        )
        return self.AMOUNT

    async def amount_received(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        lang = get_user_language(update.effective_user.id)
        try:
            amount = parse_amount(update.message.text)
        except ValueError:
            await update.message.reply_text(t("common", "bad_amount", lang), parse_mode="Markdown")
            return self.AMOUNT

        if amount <= 0:
            await update.message.reply_text(t("common", "positive", lang))
            return self.AMOUNT

        context.user_data.setdefault(self.key, {})["amount"] = amount
        await update.message.reply_text(
            f"{TEXTS[self.type]['emoji']} {t('common', 'amount', lang)}: *{format_number(amount)}*\n\n"
            f"{t('common', 'ask_currency', lang)}",
            parse_mode="Markdown",
            reply_markup=currency_keyboard(f"{self.type}_cur", lang),
        )
        return self.CURRENCY

    async def currency_selected(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        lang = get_user_language(update.effective_user.id)

        if query.data == "cancel":
            return await self._cancel_query(query, context, lang)

        draft = context.user_data.get(self.key)
        if not draft or "amount" not in draft:
            await query.edit_message_text(t("common", "expired", lang))
            return ConversationHandler.END

        draft["currency"] = query.data.split(":")[1]
        await query.edit_message_text(
            f"{TEXTS[self.type]['emoji']} {t('common', 'amount', lang)}: "
            f"*{format_money(draft['amount'], draft['currency'])}*\n\n"
            f"{t('common', 'ask_category', lang)}",
            parse_mode="Markdown",
            reply_markup=self._categories_keyboard(lang),
        )
        return self.CATEGORY

    async def category_selected(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        lang = get_user_language(update.effective_user.id)

        if query.data == "cancel":
            return await self._cancel_query(query, context, lang)

        draft = context.user_data.get(self.key)
        if not draft or "currency" not in draft:
            await query.edit_message_text(t("common", "expired", lang))
            return ConversationHandler.END

        draft["category"] = query.data.split(":")[1]
        await query.edit_message_text(
            f"{TEXTS[self.type]['emoji']} *{format_money(draft['amount'], draft['currency'])}* · "
            f"{category_label(draft['category'], self.type, lang)}\n\n"
            f"{t('common', 'ask_note', lang)}",
            parse_mode="Markdown",
            reply_markup=skip_keyboard(f"{self.type}_desc", lang),
        )
        return self.DESCRIPTION

    async def description_received(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Izoh matn sifatida yoki "o'tkazib yuborish" tugmasi orqali keladi"""
        query = update.callback_query
        if query:
            await query.answer()
            if query.data == "cancel":
                lang = get_user_language(update.effective_user.id)
                return await self._cancel_query(query, context, lang)
            description = None
            # Tugmalarni olib tashlash (ikki marta bosilmasligi uchun)
            try:
                await query.edit_message_reply_markup(reply_markup=None)
            except Exception:
                pass
        else:
            description = update.message.text.strip()
            if description.lower() in ("/skip", "-", "skip"):
                description = None

        return await self._save(update, context, description)

    async def _save(self, update: Update, context: ContextTypes.DEFAULT_TYPE, description):
        user_id = update.effective_user.id
        lang = get_user_language(user_id)
        draft = context.user_data.pop(self.key, None)
        if not draft or "category" not in draft:
            await update.effective_message.reply_text(t("common", "expired", lang))
            return ConversationHandler.END

        transaction = add_transaction(
            user_id=user_id,
            trans_type=self.type,
            amount=draft["amount"],
            currency=draft["currency"],
            category=draft["category"],
            description=description,
        )

        month_total = get_total_by_type(user_id, self.type, get_start_of_month())
        month_text = " · ".join(format_money(v, c) for c, v in month_total.items()) or "—"

        text = (
            f"{t(self.type, 'saved', lang)}\n"
            f"━━━━━━━━━━━━━━━\n"
            f"{TEXTS[self.type]['emoji']} {t('common', 'amount', lang)}: *{format_money(transaction.amount, transaction.currency)}*\n"
            f"📁 {t('common', 'category', lang)}: {category_label(transaction.category, self.type, lang)}\n"
            f"📝 {t('common', 'note', lang)}: {escape_md(description) if description else '—'}\n"
            f"📅 {t('common', 'date', lang)}: {format_datetime(transaction.date)}\n"
            f"━━━━━━━━━━━━━━━\n"
            f"📊 {t(self.type, 'month_total', lang)}: *{month_text}*"
        )
        await update.effective_message.reply_text(
            text, parse_mode="Markdown", reply_markup=main_menu_keyboard(lang)
        )
        return ConversationHandler.END

    async def _cancel_query(self, query, context, lang):
        context.user_data.pop(self.key, None)
        await query.edit_message_text(t(self.type, "cancelled", lang))
        return ConversationHandler.END

    async def cancel(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        lang = get_user_language(update.effective_user.id)
        context.user_data.pop(self.key, None)
        await update.message.reply_text(
            t(self.type, "cancelled", lang), reply_markup=main_menu_keyboard(lang)
        )
        return ConversationHandler.END
