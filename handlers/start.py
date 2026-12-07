"""Aqilli Hisobchi Bot - Start handler"""

from datetime import datetime, timedelta

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from config import ADMIN_ID, SUBSCRIPTION_PRICE, TRIAL_DAYS
from database import (
    get_or_create_user, get_subscription, is_subscription_active,
    create_trial_subscription, get_user_language
)
from handlers.smart import build_dashboard
from keyboards import main_menu_keyboard
from languages import LANGUAGES
from utils import format_money, format_date, escape_md


def is_admin(user_id: int) -> bool:
    """Admin ekanligini tekshirish"""
    return user_id == ADMIN_ID


START_TEXTS = {
    "welcome": {
        "uz": "🎉 *Xush kelibsiz, {name}!*\n\n"
              "Men — *Aqilli Hisobchi*, shaxsiy moliya yordamchingiz.\n\n"
              "🎁 Sizga *{days} kunlik bepul sinov* berildi (📅 {until} gacha).\n\n"
              "✨ *Nimalar qila olaman:*\n"
              "💸 Xarajatni bir xabarda yozish: `taksi 20k`\n"
              "💵 Daromad: `+5m oylik`\n"
              "🎤 Ovozli xabar: _\"tushlikka 45 ming ketdi\"_\n"
              "📊 Hisobot va grafiklar · 📝 Qarzlar eslatmasi\n"
              "💰 Budjet · 🎯 Maqsadlar · 📋 Rejalar\n"
              "🤖 Pulingiz bo'yicha AI maslahat",
        "ru": "🎉 *Добро пожаловать, {name}!*\n\n"
              "Я — *Умный Счетовод*, ваш финансовый помощник.\n\n"
              "🎁 Вам открыт *бесплатный период {days} дн.* (📅 до {until}).\n\n"
              "✨ *Что я умею:*\n"
              "💸 Записать трату одним сообщением: `такси 20k`\n"
              "💵 Доход: `+5m зарплата`\n"
              "🎤 Голосовые: _\"на обед ушло 45 тысяч\"_\n"
              "📊 Отчёты и графики · 📝 Напоминания о долгах\n"
              "💰 Бюджет · 🎯 Цели · 📋 Планы\n"
              "🤖 AI-советы по вашим финансам",
        "en": "🎉 *Welcome, {name}!*\n\n"
              "I'm *Smart Accountant*, your personal finance assistant.\n\n"
              "🎁 You've got a *{days}-day free trial* (📅 until {until}).\n\n"
              "✨ *What I can do:*\n"
              "💸 Log an expense in one message: `taxi 20k`\n"
              "💵 Income: `+5m salary`\n"
              "🎤 Voice: _\"spent 45k on lunch\"_\n"
              "📊 Reports & charts · 📝 Debt reminders\n"
              "💰 Budget · 🎯 Goals · 📋 Plans\n"
              "🤖 AI advice on your money",
    },
    "after_trial": {
        "uz": "💳 Sinovdan keyin: *{price}/oy*",
        "ru": "💳 После пробного периода: *{price}/мес*",
        "en": "💳 After the trial: *{price}/month*",
    },
    "expired": {
        "uz": "⏳ *Obuna muddati tugagan*\n\nBotdan foydalanishni davom ettirish uchun to'lov qiling.\n\n💰 Narx: *{price}/oy*",
        "ru": "⏳ *Подписка закончилась*\n\nЧтобы продолжить пользоваться ботом, оплатите подписку.\n\n💰 Цена: *{price}/мес*",
        "en": "⏳ *Subscription has ended*\n\nPlease renew to keep using the bot.\n\n💰 Price: *{price}/month*",
    },
    "pay": {"uz": "💳 To'lov qilish", "ru": "💳 Оплатить", "en": "💳 Pay"},
    "status": {"uz": "📊 Obuna holati", "ru": "📊 Статус подписки", "en": "📊 Subscription status"},
}


def st(key: str, lang: str, **kwargs) -> str:
    value = START_TEXTS[key].get(lang, START_TEXTS[key]["uz"])
    return value.format(**kwargs) if kwargs else value


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/start — yangi foydalanuvchiga tanishuv, qolganlarga bosh sahifa"""
    user = update.effective_user
    get_or_create_user(user_id=user.id, username=user.username, first_name=user.first_name)
    lang = get_user_language(user.id)
    name = escape_md(user.first_name or "")

    # Joriy jarayonlar (AI tarixi bundan mustasno) tozalanadi
    for key in [k for k in context.user_data if k.startswith("_") or k == "quick_draft"]:
        context.user_data.pop(key, None)

    if not is_admin(user.id) and get_subscription(user.id) is None:
        if create_trial_subscription(user.id, TRIAL_DAYS):
            until = format_date(datetime.now() + timedelta(days=TRIAL_DAYS))
            lang_buttons = InlineKeyboardMarkup([[
                InlineKeyboardButton(title, callback_data=f"lang:{code}")
                for code, title in LANGUAGES.items()
            ]])
            await update.message.reply_text(
                st("welcome", lang, name=name, days=TRIAL_DAYS, until=until)
                + "\n\n" + st("after_trial", lang, price=format_money(SUBSCRIPTION_PRICE, "sum")),
                parse_mode="Markdown",
                reply_markup=main_menu_keyboard(lang),
            )
            await update.message.reply_text(
                "🌐 Tilni tanlang · Выберите язык · Choose language", reply_markup=lang_buttons
            )
            return

    if is_admin(user.id) or is_subscription_active(user.id):
        await update.message.reply_text(
            build_dashboard(user.id, user.first_name, lang),
            parse_mode="Markdown",
            reply_markup=main_menu_keyboard(lang),
        )
        return

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(st("pay", lang), callback_data="pay:subscribe")],
        [InlineKeyboardButton(st("status", lang), callback_data="pay:status")],
    ])
    await update.message.reply_text(
        st("expired", lang, price=format_money(SUBSCRIPTION_PRICE, "sum")),
        parse_mode="Markdown",
        reply_markup=keyboard,
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/help — qo'llanma menyusi"""
    from handlers.help import show_help_menu
    await show_help_menu(update, context)
