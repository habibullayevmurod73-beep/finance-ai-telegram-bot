"""Aqilli Hisobchi Bot - AI Maslahatchi handler (Groq + real-time ma'lumotlar)

- Asinxron (AsyncGroq): AI javob kutayotganda bot boshqa foydalanuvchilarga javob beraveradi
- Suhbat xotirasi: oxirgi bir necha savol-javob eslab qolinadi
- Foydalanuvchining shu oydagi moliyaviy holati kontekst sifatida beriladi
"""

import logging

from groq import AsyncGroq
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import ContextTypes

from config import GROQ_API_KEY, AI_MODEL, AI_SYSTEM_PROMPT
from database import (
    get_total_by_type, get_expenses_by_category, get_total_debts, get_user_language
)
from keyboards import main_menu_keyboard, category_label

logger = logging.getLogger(__name__)

HISTORY_KEY = "ai_history"
HISTORY_TURNS = 6  # nechta savol-javob juftligi eslab qolinadi

_client = None


def get_ai_client():
    """Groq client (bitta umumiy nusxa)"""
    global _client
    if not GROQ_API_KEY:
        return None
    if _client is None:
        _client = AsyncGroq(api_key=GROQ_API_KEY)
    return _client


AI_TEXTS = {
    "intro": {
        "uz": "🤖 *AI Maslahatchi*\n\n"
              "Men sizning haqiqiy kirim-chiqimlaringizni ko'rib, maslahat bera olaman.\n\n"
              "💬 Masalan, so'rang:\n"
              "• _Shu oy qayerga ko'p pul ketdi?_\n"
              "• _Oyiga 1 mln tejash uchun nima qilay?_\n"
              "• _Dollar kursi bugun qancha?_\n\n"
              "🧹 Suhbatni yangidan boshlash: /new",
        "ru": "🤖 *AI Помощник*\n\n"
              "Я вижу ваши реальные доходы и расходы и могу дать совет.\n\n"
              "💬 Например, спросите:\n"
              "• _На что ушло больше всего денег в этом месяце?_\n"
              "• _Как откладывать 1 млн в месяц?_\n"
              "• _Какой сегодня курс доллара?_\n\n"
              "🧹 Начать разговор заново: /new",
        "en": "🤖 *AI Assistant*\n\n"
              "I can see your real income and expenses and give advice.\n\n"
              "💬 Try asking:\n"
              "• _Where did most of my money go this month?_\n"
              "• _How can I save 1M a month?_\n"
              "• _What is the dollar rate today?_\n\n"
              "🧹 Start a fresh conversation: /new",
    },
    "header": {"uz": "🤖 *AI Maslahatchi:*", "ru": "🤖 *AI Помощник:*", "en": "🤖 *AI Assistant:*"},
    "unavailable": {
        "uz": "⚠️ AI hozircha ishlamayapti. Admin API kalitni sozlashi kerak.",
        "ru": "⚠️ AI сейчас недоступен. Администратору нужно настроить API-ключ.",
        "en": "⚠️ AI is unavailable right now. The admin needs to set the API key.",
    },
    "auth": {
        "uz": "⚠️ AI API kaliti noto'g'ri yoki muddati tugagan. Admin tekshirishi kerak.",
        "ru": "⚠️ Ключ AI API неверный или истёк. Администратору нужно проверить.",
        "en": "⚠️ The AI API key is invalid or expired. The admin needs to check it.",
    },
    "busy": {
        "uz": "⏳ AI hozir band. Bir daqiqadan so'ng qayta urinib ko'ring.",
        "ru": "⏳ AI сейчас перегружен. Попробуйте через минуту.",
        "en": "⏳ AI is busy right now. Please try again in a minute.",
    },
    "error": {
        "uz": "❌ AI javob bera olmadi. Birozdan so'ng qayta urinib ko'ring.",
        "ru": "❌ AI не смог ответить. Попробуйте чуть позже.",
        "en": "❌ AI couldn't answer. Please try again shortly.",
    },
    "reset": {
        "uz": "🧹 Suhbat tozalandi. Yangi savol bering!",
        "ru": "🧹 Разговор очищен. Задайте новый вопрос!",
        "en": "🧹 Conversation cleared. Ask a new question!",
    },
}


def at(key: str, lang: str) -> str:
    return AI_TEXTS[key].get(lang, AI_TEXTS[key]["uz"])


CURRENCY_NAMES = {"sum": "so'm", "usd": "USD"}


def _fmt_totals(totals: dict) -> str:
    if not totals:
        return "0"
    return ", ".join(f"{v:,.0f} {CURRENCY_NAMES.get(c, c)}" for c, v in totals.items())


def get_user_financial_context(user_id: int) -> str:
    """Foydalanuvchining joriy oy moliyaviy holati (AI uchun)"""
    from utils import get_start_of_month
    try:
        month_start = get_start_of_month()
        income = get_total_by_type(user_id, "income", month_start)
        expense = get_total_by_type(user_id, "expense", month_start)
        debts = get_total_debts(user_id)
        by_category = get_expenses_by_category(user_id, month_start)

        categories = sorted(
            by_category.items(), key=lambda kv: kv[1].get("sum", 0), reverse=True
        )[:6]
        category_text = "\n".join(
            f"  - {category_label(cat, 'expense', 'uz')}: {_fmt_totals(vals)}" for cat, vals in categories
        ) or "  - ma'lumot yo'q"

        return (
            "\nFoydalanuvchining joriy oy moliyaviy holati (bot bazasidan, aniq ma'lumot):\n"
            f"- Oylik kirim: {_fmt_totals(income)}\n"
            f"- Oylik chiqim: {_fmt_totals(expense)}\n"
            f"- Xarajatlar kategoriya bo'yicha:\n{category_text}\n"
            f"- BOSHQALAR FOYDALANUVCHIGA QARZDOR (u qarz bergan, pul unga QAYTISHI kerak — bu uning aktivi): "
            f"{_fmt_totals(debts.get('given', {}))}\n"
            f"- FOYDALANUVCHI BOSHQALARGA QARZDOR (u qarz olgan, o'zi QAYTARISHI kerak — bu uning majburiyati): "
            f"{_fmt_totals(debts.get('taken', {}))}\n"
        )
    except Exception:
        logger.exception("Moliyaviy kontekstni olishda xato")
        return "\n(moliyaviy ma'lumotlar mavjud emas)\n"


async def get_realtime_market_context() -> str:
    """Real-time valyuta va oltin narxlarini olish"""
    try:
        from handlers.currency import get_currency_rates, get_gold_prices

        rates = await get_currency_rates()
        gold = await get_gold_prices()

        context = "\nBUGUNGI REAL-TIME MA'LUMOTLAR (O'zbekiston Markaziy banki, cbu.uz):\n"
        if rates:
            context += "Valyuta kurslari:\n"
            for code in ["USD", "EUR", "RUB"]:
                if code in rates:
                    context += f"  - 1 {code} = {rates[code]['rate']:,.2f} so'm\n"
        if gold:
            context += "Oltin narxlari:\n"
            for name, info in gold.items():
                context += f"  - {name}: {info['price']:,.0f} so'm\n"
        context += "Valyuta yoki oltin haqidagi savollarga aynan shu raqamlar bilan javob ber.\n"
        return context
    except Exception:
        return "\n(real-time kurs ma'lumotlari hozir mavjud emas)\n"


MARKET_KEYWORDS = [
    "dollar", "dollor", "usd", "$", "evro", "euro", "eur", "€", "rubl", "ruble", "rub", "₽",
    "valyuta", "kurs", "курс", "доллар", "евро", "рубл", "oltin", "gold", "золот", "quyma",
    "markaziy bank", "cbu", "центральный банк", "gramm", "gram", "грамм",
]


def is_market_question(text: str) -> bool:
    """Savol valyuta/oltin haqidami?"""
    lowered = text.lower()
    return any(kw in lowered for kw in MARKET_KEYWORDS)


LANGUAGE_NAMES = {"uz": "o'zbek", "ru": "rus", "en": "ingliz"}


async def answer_with_ai(update: Update, context: ContextTypes.DEFAULT_TYPE, user_message: str):
    """Savolni AI ga yuborish va javobni chiqarish (matn, ovoz va tez yozuv tugmasi uchun umumiy)"""
    user_id = update.effective_user.id
    lang = get_user_language(user_id)
    message = update.effective_message

    client = get_ai_client()
    if not client:
        await message.reply_text(at("unavailable", lang), reply_markup=main_menu_keyboard(lang))
        return

    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action=ChatAction.TYPING)

    system_prompt = (
        AI_SYSTEM_PROMPT
        + f"\nFoydalanuvchi interfeysi tili: {LANGUAGE_NAMES.get(lang, LANGUAGE_NAMES['uz'])}."
        + get_user_financial_context(user_id)
    )
    if is_market_question(user_message):
        system_prompt += await get_realtime_market_context()

    history = context.user_data.get(HISTORY_KEY, [])
    messages = [{"role": "system", "content": system_prompt}, *history,
                {"role": "user", "content": user_message}]

    try:
        completion = await client.chat.completions.create(
            messages=messages,
            model=AI_MODEL,
            temperature=0.6,
            max_tokens=900,
            timeout=60,
        )
        ai_response = (completion.choices[0].message.content or "").strip()
    except Exception as e:
        logger.warning("AI xatosi: %s", e)
        error_text = str(e).lower()
        if "401" in error_text or "auth" in error_text or "api key" in error_text:
            key = "auth"
        elif "429" in error_text or "rate" in error_text:
            key = "busy"
        else:
            key = "error"
        await message.reply_text(at(key, lang), reply_markup=main_menu_keyboard(lang))
        return

    # "**qalin**" → Telegram'ning oddiy Markdown'idagi "*qalin*"
    ai_response = ai_response.replace("**", "*").replace("### ", "").replace("## ", "").replace("# ", "")
    ai_response = ai_response[:3800]  # Telegram xabar chegarasi 4096 belgi

    history = (history + [
        {"role": "user", "content": user_message},
        {"role": "assistant", "content": ai_response},
    ])[-HISTORY_TURNS * 2:]
    context.user_data[HISTORY_KEY] = history

    await message.reply_text(
        f"{at('header', lang)}\n\n{ai_response}",
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(lang),
    )


async def ai_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Menyuga tegishli bo'lmagan har qanday matn: avval tez yozuv, bo'lmasa AI"""
    user_message = (update.message.text or "").strip()
    if not user_message:
        return

    # Admin obuna berish/to'xtatish uchun foydalanuvchi ID sini kiritayotgan bo'lsa
    if context.user_data.get("admin_action"):
        from handlers.subscription import handle_admin_user_id
        if await handle_admin_user_id(update, context):
            return

    from handlers.smart import offer_quick_entry
    if await offer_quick_entry(update, context):
        return

    await answer_with_ai(update, context, user_message)


async def reset_ai_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/new — AI suhbat xotirasini tozalash"""
    lang = get_user_language(update.effective_user.id)
    context.user_data.pop(HISTORY_KEY, None)
    await update.message.reply_text(at("reset", lang), reply_markup=main_menu_keyboard(lang))


async def start_ai_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """AI suhbatni boshlash"""
    lang = get_user_language(update.effective_user.id)
    await update.message.reply_text(
        at("intro", lang), parse_mode="Markdown", reply_markup=main_menu_keyboard(lang)
    )
