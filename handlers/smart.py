"""Aqilli Hisobchi Bot - Aqlli imkoniyatlar

1. Tez yozuv: "taksi 20k", "+5m oylik", "tushlik 45 000" kabi oddiy xabardan
   summa, tur (kirim/chiqim), valyuta va kategoriyani avtomatik aniqlash.
2. Bosh sahifa (dashboard): oylik holat, bugungi sarf, qarzlar, obuna.
"""

import re
from datetime import datetime

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from config import ADMIN_ID, EXPENSE_CATEGORIES, INCOME_CATEGORIES
from database import (
    add_transaction, delete_transaction, get_user_language, get_total_by_type,
    get_expenses_by_category, get_total_debts, get_subscription
)
from keyboards import category_label, main_menu_keyboard
from utils import (
    AMOUNT_SUFFIXES, parse_amount, format_money, get_start_of_month,
    get_start_of_day, get_progress_bar, escape_md
)


# ===================== TEZ YOZUV =====================

CATEGORY_KEYWORDS = {
    "expense": {
        "food": [
            "non", "ovqat", "tushlik", "nonushta", "kechki", "osh", "kafe", "restoran", "market",
            "bozor", "oziq", "go'sht", "gosht", "sut", "meva", "sabzavot", "choy", "kofe", "pizza",
            "burger", "lavash", "shashlik", "somsa", "produkt", "magazin", "korzinka", "makro",
            "еда", "обед", "ужин", "завтрак", "продукт", "кафе", "ресторан", "магазин", "хлеб", "кофе",
            "food", "lunch", "dinner", "breakfast", "grocer", "coffee", "restaurant",
        ],
        "transport": [
            "taksi", "taxi", "yandex", "benzin", "metan", "propan", "avtobus", "metro", "yo'l",
            "yol kira", "mashina", "moyka", "remont", "parkovka", "poyezd", "samolyot", "avia",
            "такси", "бензин", "метан", "метро", "автобус", "проезд", "транспорт",
            "bus", "fuel", "gas station", "uber", "train", "flight",
        ],
        "utilities": [
            "kommunal", "svet", "elektr", "gaz", "suv", "internet", "telefon", "paynet", "ijara",
            "arenda", "uy haqi", "mobil", "beeline", "ucell", "uzmobile", "mobiuz",
            "коммунал", "свет", "газ", "вода", "интернет", "аренда", "квартплат", "телефон",
            "rent", "electric", "water", "utilit", "phone bill",
        ],
        "health": [
            "dori", "apteka", "dorixona", "shifokor", "doktor", "vrach", "kasalxona", "klinika",
            "tish", "analiz", "лекарств", "аптек", "врач", "клиник", "больниц", "стоматолог",
            "pharmacy", "doctor", "medicine", "clinic", "dentist", "hospital",
        ],
        "clothes": [
            "kiyim", "poyabzal", "oyoq kiyim", "ko'ylak", "koylak", "shim", "kurtka", "krossovka",
            "одежд", "обув", "куртк", "кроссовк", "clothes", "shoes", "jacket", "shirt",
        ],
        "entertainment": [
            "kino", "o'yin", "oyin", "dam olish", "sayohat", "konsert", "netflix", "spotify",
            "youtube", "playstation", "кино", "игр", "развлеч", "путешеств", "концерт",
            "cinema", "movie", "game", "travel", "concert",
        ],
        "education": [
            "kurs", "kitob", "o'qish", "oqish", "kontrakt", "maktab", "universitet", "repetitor",
            "dars", "курс", "книг", "учеб", "школ", "репетитор", "контракт",
            "book", "course", "school", "tuition", "lesson",
        ],
    },
    "income": {
        "salary": ["oylik", "maosh", "avans", "ish haqi", "зарплат", "аванс", "оклад", "salary", "wage", "paycheck"],
        "bonus": ["bonus", "premiya", "mukofot", "премия", "бонус", "reward"],
        "business": ["savdo", "biznes", "foyda", "daromad", "sotdim", "выручк", "бизнес", "прибыль", "продал", "profit", "sale", "business"],
        "investment": ["dividend", "investitsiya", "foiz", "депозит", "дивиденд", "инвест", "interest", "invest"],
        "gift": ["sovg'a", "sovga", "hadya", "подарок", "gift"],
    },
}

INCOME_HINTS = [
    "+", "kirim", "tushdi", "keldi", "oldim pul", "доход", "пришл", "получил", "income", "received", "earned",
]
USD_HINTS = ["$", "usd", "dollar", "dollor", "доллар", "долл"]

_NUMBER_TOKEN = re.compile(
    r"^[+\-]?\$?\d[\d.,]*(" + "|".join(sorted(map(re.escape, AMOUNT_SUFFIXES), key=len, reverse=True)) + r")?\$?$",
    re.IGNORECASE,
)
_SUFFIX_WORDS = set(AMOUNT_SUFFIXES) | {"so'm", "som", "sum", "сум", "$", "usd", "dollar", "доллар"}

QUICK_TEXTS = {
    "title": {"uz": "🧾 *Tez yozuv*", "ru": "🧾 *Быстрая запись*", "en": "🧾 *Quick entry*"},
    "income": {"uz": "💵 Kirim", "ru": "💵 Доход", "en": "💵 Income"},
    "expense": {"uz": "💸 Chiqim", "ru": "💸 Расход", "en": "💸 Expense"},
    "question": {"uz": "Saqlaymi?", "ru": "Сохранить?", "en": "Save it?"},
    "save": {"uz": "✅ Saqlash", "ru": "✅ Сохранить", "en": "✅ Save"},
    "swap_to_income": {"uz": "🔁 Bu kirim", "ru": "🔁 Это доход", "en": "🔁 It's income"},
    "swap_to_expense": {"uz": "🔁 Bu chiqim", "ru": "🔁 Это расход", "en": "🔁 It's expense"},
    "category": {"uz": "📁 Kategoriya", "ru": "📁 Категория", "en": "📁 Category"},
    "ask_ai": {"uz": "🤖 Bu savol edi", "ru": "🤖 Это был вопрос", "en": "🤖 It was a question"},
    "cancel": {"uz": "❌ Bekor", "ru": "❌ Отмена", "en": "❌ Cancel"},
    "saved": {"uz": "✅ *Saqlandi!*", "ru": "✅ *Сохранено!*", "en": "✅ *Saved!*"},
    "undo": {"uz": "↩️ Qaytarish", "ru": "↩️ Отменить", "en": "↩️ Undo"},
    "undone": {"uz": "↩️ Yozuv bekor qilindi (axlat qutisiga o'tdi).", "ru": "↩️ Запись отменена (в корзине).", "en": "↩️ Entry undone (moved to trash)."},
    "cancelled": {"uz": "❌ Bekor qilindi", "ru": "❌ Отменено", "en": "❌ Cancelled"},
    "expired": {"uz": "⌛ Bu yozuv eskirgan. Qaytadan yozing.", "ru": "⌛ Запись устарела. Напишите снова.", "en": "⌛ This entry expired. Please send it again."},
    "pick_category": {"uz": "📁 Kategoriyani tanlang:", "ru": "📁 Выберите категорию:", "en": "📁 Choose a category:"},
    "month": {"uz": "Shu oy jami", "ru": "Всего за месяц", "en": "This month"},
}


def qt(key: str, lang: str) -> str:
    return QUICK_TEXTS[key].get(lang, QUICK_TEXTS[key]["uz"])


def _match_keywords(text: str, keywords: list) -> bool:
    """So'z boshi bo'yicha moslik ("taksiga" → "taksi"), ko'p so'zli kalitlar — matn ichidan"""
    words = re.findall(r"[\w'’]+", text.lower())
    for kw in keywords:
        if " " in kw:
            if kw in text:
                return True
        elif any(w.startswith(kw) for w in words):
            return True
    return False


def detect_category(text: str, trans_type: str) -> str:
    lowered = text.lower()
    for category, keywords in CATEGORY_KEYWORDS[trans_type].items():
        if _match_keywords(lowered, keywords):
            return category
    return "other"


def parse_quick_entry(text: str):
    """Oddiy xabardan tranzaksiya qoralamasini ajratib olish.

    Savolga o'xshagan yoki summasi aniq bo'lmagan xabarlar uchun None qaytaradi.
    """
    if not text or "?" in text or len(text) > 80 or "\n" in text:
        return None

    tokens = text.split()
    if len(tokens) > 8:
        return None

    numeric_idx = [i for i, tok in enumerate(tokens) if _NUMBER_TOKEN.match(tok)]
    if not numeric_idx:
        return None

    start = numeric_idx[0]
    end = start + 1
    # "25 000" yoki "1 250 000" kabi bo'lib yozilgan raqamlar
    while end < len(tokens) and re.fullmatch(r"\d{3}", tokens[end]):
        end += 1
    # "300 ming", "2 mln", "20 $" kabi qo'shimchalar
    if end < len(tokens) and tokens[end].lower() in _SUFFIX_WORDS:
        end += 1

    # Ikkinchi alohida summa bo'lsa — bu tez yozuv emas (masalan, taqqoslash yoki hisob-kitob)
    if any(i >= end for i in numeric_idx):
        return None

    amount_text = " ".join(tokens[start:end])
    try:
        amount = abs(parse_amount(amount_text.replace("+", "")))
    except ValueError:
        return None
    if amount <= 0:
        return None

    rest = " ".join(tokens[:start] + tokens[end:]).strip(" ,.-:")
    lowered = text.lower()

    income_category = detect_category(lowered, "income")
    expense_category = detect_category(lowered, "expense")
    explicit_income = amount_text.startswith("+") or _match_keywords(lowered, INCOME_HINTS[1:])
    # "+5m" yoki "oylik tushdi" — aniq kirim; "internet oylik 100k" — chiqim
    is_income = explicit_income or (income_category != "other" and expense_category == "other")
    trans_type = "income" if is_income else "expense"

    currency = "usd" if any(h in lowered for h in USD_HINTS) else "sum"
    # Dollarda 1 000 000 dan katta summa — ehtimol so'mda yozilgan
    if currency == "usd" and amount > 1_000_000:
        currency = "sum"

    return {
        "type": trans_type,
        "amount": amount,
        "currency": currency,
        "category": income_category if is_income else expense_category,
        "description": rest or None,
    }


def _draft_card(draft: dict, lang: str) -> str:
    return (
        f"{qt('title', lang)}\n\n"
        f"{qt(draft['type'], lang)} · *{format_money(draft['amount'], draft['currency'])}*\n"
        f"📁 {category_label(draft['category'], draft['type'], lang)}\n"
        f"📝 {escape_md(draft['description']) if draft['description'] else '—'}\n\n"
        f"{qt('question', lang)}"
    )


def _draft_keyboard(draft: dict, lang: str) -> InlineKeyboardMarkup:
    swap_key = "swap_to_expense" if draft["type"] == "income" else "swap_to_income"
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(qt("save", lang), callback_data="qa:save")],
        [
            InlineKeyboardButton(qt(swap_key, lang), callback_data="qa:swap"),
            InlineKeyboardButton(qt("category", lang), callback_data="qa:cat"),
        ],
        [
            InlineKeyboardButton(qt("ask_ai", lang), callback_data="qa:ai"),
            InlineKeyboardButton(qt("cancel", lang), callback_data="qa:cancel"),
        ],
    ])


async def offer_quick_entry(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str = None) -> bool:
    """Xabar tez yozuvga o'xshasa — tasdiqlash kartasini yuboradi va True qaytaradi.

    text berilmasa xabar matni olinadi (ovozli xabar uchun tanilgan matn beriladi).
    """
    text = text if text is not None else update.message.text
    draft = parse_quick_entry(text)
    if not draft:
        return False

    lang = get_user_language(update.effective_user.id)
    draft["source_text"] = text
    context.user_data["quick_draft"] = draft
    await update.message.reply_text(
        _draft_card(draft, lang),
        parse_mode="Markdown",
        reply_markup=_draft_keyboard(draft, lang),
    )
    return True


async def handle_quick_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """qa:* tugmalari"""
    query = update.callback_query
    user_id = update.effective_user.id
    lang = get_user_language(user_id)
    action = query.data.split(":", 2)[1:]

    if action[0] == "undo":
        await query.answer()
        trans_id = int(action[1])
        if delete_transaction(trans_id, user_id):
            await query.edit_message_text(qt("undone", lang))
        return

    draft = context.user_data.get("quick_draft")
    if not draft:
        await query.answer()
        await query.edit_message_text(qt("expired", lang))
        return

    if action[0] == "cancel":
        await query.answer()
        context.user_data.pop("quick_draft", None)
        await query.edit_message_text(qt("cancelled", lang))
        return

    if action[0] == "ai":
        await query.answer()
        context.user_data.pop("quick_draft", None)
        await query.edit_message_reply_markup(reply_markup=None)
        from handlers.ai_chat import answer_with_ai
        await answer_with_ai(update, context, draft["source_text"])
        return

    if action[0] == "swap":
        await query.answer()
        draft["type"] = "income" if draft["type"] == "expense" else "expense"
        draft["category"] = detect_category(draft.get("source_text", ""), draft["type"])
        await query.edit_message_text(
            _draft_card(draft, lang), parse_mode="Markdown", reply_markup=_draft_keyboard(draft, lang)
        )
        return

    if action[0] == "cat":
        await query.answer()
        categories = INCOME_CATEGORIES if draft["type"] == "income" else EXPENSE_CATEGORIES
        keys = list(categories)
        rows = [
            [InlineKeyboardButton(category_label(k, draft["type"], lang), callback_data=f"qa:setcat:{k}")
             for k in keys[i:i + 2]]
            for i in range(0, len(keys), 2)
        ]
        await query.edit_message_text(
            qt("pick_category", lang), reply_markup=InlineKeyboardMarkup(rows)
        )
        return

    if action[0] == "setcat":
        await query.answer()
        draft["category"] = action[1]
        await query.edit_message_text(
            _draft_card(draft, lang), parse_mode="Markdown", reply_markup=_draft_keyboard(draft, lang)
        )
        return

    if action[0] == "save":
        context.user_data.pop("quick_draft", None)
        transaction = add_transaction(
            user_id=user_id,
            trans_type=draft["type"],
            amount=draft["amount"],
            currency=draft["currency"],
            category=draft["category"],
            description=draft["description"],
        )
        await query.answer("✅")
        month = get_total_by_type(user_id, draft["type"], get_start_of_month())
        month_text = " · ".join(format_money(v, c) for c, v in month.items()) or "—"
        await query.edit_message_text(
            f"{qt('saved', lang)}\n\n"
            f"{qt(draft['type'], lang)} · *{format_money(draft['amount'], draft['currency'])}*\n"
            f"📁 {category_label(draft['category'], draft['type'], lang)}\n"
            f"📝 {escape_md(draft['description']) if draft['description'] else '—'}\n\n"
            f"📊 {qt('month', lang)}: *{month_text}*",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton(qt("undo", lang), callback_data=f"qa:undo:{transaction.id}")
            ]]),
        )
        return

    await query.answer()


# ===================== BOSH SAHIFA (DASHBOARD) =====================

MONTHS = {
    "uz": ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr"],
    "ru": ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"],
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
}
MONTHS_NOMINATIVE = {
    "uz": ["Yanvar", "Fevral", "Mart", "Aprel", "May", "Iyun", "Iyul", "Avgust", "Sentabr", "Oktabr", "Noyabr", "Dekabr"],
    "ru": ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь", "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"],
    "en": MONTHS["en"],
}
WEEKDAYS = {
    "uz": ["dushanba", "seshanba", "chorshanba", "payshanba", "juma", "shanba", "yakshanba"],
    "ru": ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"],
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
}

DASH_TEXTS = {
    "hello": {"uz": "👋 Salom, *{name}*!", "ru": "👋 Привет, *{name}*!", "en": "👋 Hi, *{name}*!"},
    "month_state": {"uz": "{month} holati", "ru": "Итоги: {month}", "en": "{month} overview"},
    "income": {"uz": "💵 Kirim", "ru": "💵 Доход", "en": "💵 Income"},
    "expense": {"uz": "💸 Chiqim", "ru": "💸 Расход", "en": "💸 Expense"},
    "balance": {"uz": "💰 Balans", "ru": "💰 Баланс", "en": "💰 Balance"},
    "spent_pct": {"uz": "daromadning {p}% sarflandi", "ru": "потрачено {p}% дохода", "en": "{p}% of income spent"},
    "today": {"uz": "📆 Bugun sarflandi", "ru": "📆 Потрачено сегодня", "en": "📆 Spent today"},
    "top": {"uz": "🏆 Eng ko'p xarajat", "ru": "🏆 Больше всего", "en": "🏆 Top category"},
    "debts_given": {"uz": "📤 Sizdan qarzdorlar", "ru": "📤 Вам должны", "en": "📤 Owed to you"},
    "debts_taken": {"uz": "📥 Sizning qarzingiz", "ru": "📥 Ваши долги", "en": "📥 You owe"},
    "sub_days": {"uz": "⏳ Obuna: *{d}* kun qoldi", "ru": "⏳ Подписка: осталось *{d}* дн.", "en": "⏳ Subscription: *{d}* days left"},
    "sub_trial": {"uz": " (sinov)", "ru": " (пробная)", "en": " (trial)"},
    "admin": {"uz": "👑 Admin rejimi — /admin", "ru": "👑 Режим админа — /admin", "en": "👑 Admin mode — /admin"},
    "empty": {
        "uz": "✨ Hali yozuvlar yo'q. Birinchi xarajatingizni yozing!",
        "ru": "✨ Пока нет записей. Добавьте первую трату!",
        "en": "✨ No entries yet. Add your first expense!",
    },
    "tip": {
        "uz": "💡 _Tez yozish: shunchaki_ `taksi 20k` _yoki_ `+5m oylik` _deb yuboring_",
        "ru": "💡 _Быстро: просто отправьте_ `такси 20k` _или_ `+5m зарплата`",
        "en": "💡 _Quick add: just send_ `taxi 20k` _or_ `+5m salary`",
    },
}


def dt(key: str, lang: str, **kwargs) -> str:
    value = DASH_TEXTS[key].get(lang, DASH_TEXTS[key]["uz"])
    return value.format(**kwargs) if kwargs else value


def _join_totals(totals: dict) -> str:
    return " · ".join(format_money(v, c) for c, v in totals.items() if v) or format_money(0)


def build_dashboard(user_id: int, first_name: str, lang: str) -> str:
    now = datetime.now()
    month_start = get_start_of_month()
    income = get_total_by_type(user_id, "income", month_start)
    expense = get_total_by_type(user_id, "expense", month_start)
    today_expense = get_total_by_type(user_id, "expense", get_start_of_day())
    debts = get_total_debts(user_id)

    month_name = MONTHS_NOMINATIVE.get(lang, MONTHS_NOMINATIVE["uz"])[now.month - 1]
    day_line = (
        f"{now.day} {MONTHS.get(lang, MONTHS['uz'])[now.month - 1]}, "
        f"{WEEKDAYS.get(lang, WEEKDAYS['uz'])[now.weekday()]}"
    )
    if lang == "en":
        day_line = f"{WEEKDAYS['en'][now.weekday()]}, {MONTHS['en'][now.month - 1]} {now.day}"

    lines = [
        dt("hello", lang, name=escape_md(first_name or "")),
        f"📅 {day_line}",
        "",
        f"━━━ 💼 *{dt('month_state', lang, month=month_name)}* ━━━",
    ]

    if not income and not expense:
        lines.append(dt("empty", lang))
    else:
        lines.append(f"{dt('income', lang)}: *{_join_totals(income)}*")
        lines.append(f"{dt('expense', lang)}: *{_join_totals(expense)}*")
        currencies = sorted(set(income) | set(expense))
        balance = {c: income.get(c, 0) - expense.get(c, 0) for c in currencies}
        balance_text = " · ".join(
            ("🟢 " if v >= 0 else "🔴 ") + format_money(v, c) for c, v in balance.items()
        )
        lines.append(f"{dt('balance', lang)}: *{balance_text}*")

        inc_sum, exp_sum = income.get("sum", 0), expense.get("sum", 0)
        if inc_sum > 0:
            pct = round(exp_sum / inc_sum * 100)
            lines.append(f"`{get_progress_bar(exp_sum, inc_sum, 12)}` {dt('spent_pct', lang, p=pct)}")

    lines.append("")
    lines.append(f"{dt('today', lang)}: *{_join_totals(today_expense)}*")

    by_category = get_expenses_by_category(user_id, month_start)
    if by_category:
        top_cat, top_val = max(by_category.items(), key=lambda kv: kv[1].get("sum", 0) + kv[1].get("usd", 0) * 12000)
        lines.append(
            f"{dt('top', lang)}: {category_label(top_cat, 'expense', lang)} — {_join_totals(top_val)}"
        )

    if debts.get("given"):
        lines.append(f"{dt('debts_given', lang)}: {_join_totals(debts['given'])}")
    if debts.get("taken"):
        lines.append(f"{dt('debts_taken', lang)}: {_join_totals(debts['taken'])}")

    lines.append("")
    if user_id == ADMIN_ID:
        lines.append(dt("admin", lang))
    else:
        sub = get_subscription(user_id)
        if sub and sub["expires_at"] > now:
            days_left = max(0, (sub["expires_at"] - now).days)
            trial = dt("sub_trial", lang) if sub.get("is_trial") else ""
            lines.append(dt("sub_days", lang, d=days_left) + trial)

    lines.append(dt("tip", lang))
    return "\n".join(lines)


async def show_dashboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/menu va /balance — bosh sahifa"""
    user = update.effective_user
    lang = get_user_language(user.id)
    await update.effective_message.reply_text(
        build_dashboard(user.id, user.first_name, lang),
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(lang),
    )
