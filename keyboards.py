"""Aqilli Hisobchi Bot - Klaviatura menyular (ko'p tilli)"""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton

from config import EXPENSE_CATEGORIES, INCOME_CATEGORIES


# Menyu tarjimalari
MENU_TEXTS = {
    "income": {"uz": "💵 Kirim", "ru": "💵 Доход", "en": "💵 Income"},
    "expense": {"uz": "💸 Chiqim", "ru": "💸 Расход", "en": "💸 Expense"},
    "debts": {"uz": "📝 Qarzlar", "ru": "📝 Долги", "en": "📝 Debts"},
    "reports": {"uz": "📊 Hisobotlar", "ru": "📊 Отчеты", "en": "📊 Reports"},
    "budget": {"uz": "💰 Budjet", "ru": "💰 Бюджет", "en": "💰 Budget"},
    "goals": {"uz": "🎯 Maqsadlar", "ru": "🎯 Цели", "en": "🎯 Goals"},
    "planner": {"uz": "📋 Rejalar", "ru": "📋 Планы", "en": "📋 Plans"},
    "currency": {"uz": "💱 Valyuta", "ru": "💱 Курс валют", "en": "💱 Currency"},
    "ai": {"uz": "🤖 AI Maslahat", "ru": "🤖 AI Помощник", "en": "🤖 AI Assistant"},
    "settings": {"uz": "⚙️ Sozlamalar", "ru": "⚙️ Настройки", "en": "⚙️ Settings"},
}


def main_menu_keyboard(lang: str = "uz") -> ReplyKeyboardMarkup:
    """Asosiy menyu - tilga qarab"""
    keyboard = [
        [
            KeyboardButton(MENU_TEXTS["income"].get(lang, MENU_TEXTS["income"]["uz"])),
            KeyboardButton(MENU_TEXTS["expense"].get(lang, MENU_TEXTS["expense"]["uz"]))
        ],
        [
            KeyboardButton(MENU_TEXTS["debts"].get(lang, MENU_TEXTS["debts"]["uz"])),
            KeyboardButton(MENU_TEXTS["reports"].get(lang, MENU_TEXTS["reports"]["uz"]))
        ],
        [
            KeyboardButton(MENU_TEXTS["budget"].get(lang, MENU_TEXTS["budget"]["uz"])),
            KeyboardButton(MENU_TEXTS["goals"].get(lang, MENU_TEXTS["goals"]["uz"]))
        ],
        [
            KeyboardButton(MENU_TEXTS["planner"].get(lang, MENU_TEXTS["planner"]["uz"])),
            KeyboardButton(MENU_TEXTS["currency"].get(lang, MENU_TEXTS["currency"]["uz"]))
        ],
        [
            KeyboardButton(MENU_TEXTS["ai"].get(lang, MENU_TEXTS["ai"]["uz"])),
            KeyboardButton(MENU_TEXTS["settings"].get(lang, MENU_TEXTS["settings"]["uz"]))
        ]
    ]
    placeholder = {"uz": "Summa yozing, masalan: taksi 20k", "ru": "Например: такси 20k", "en": "e.g. taxi 20k"}
    return ReplyKeyboardMarkup(
        keyboard,
        resize_keyboard=True,
        input_field_placeholder=placeholder.get(lang, placeholder["uz"])
    )


# Kategoriyalarning rus va ingliz tilidagi nomlari (o'zbekchasi config.py da)
CATEGORY_TRANSLATIONS = {
    "expense": {
        "food": {"ru": "🍔 Продукты", "en": "🍔 Food"},
        "transport": {"ru": "🚗 Транспорт", "en": "🚗 Transport"},
        "utilities": {"ru": "🏠 Коммуналка", "en": "🏠 Utilities"},
        "health": {"ru": "💊 Здоровье", "en": "💊 Health"},
        "clothes": {"ru": "👕 Одежда", "en": "👕 Clothes"},
        "entertainment": {"ru": "🎮 Развлечения", "en": "🎮 Entertainment"},
        "education": {"ru": "📚 Образование", "en": "📚 Education"},
        "other": {"ru": "🛒 Другое", "en": "🛒 Other"},
    },
    "income": {
        "salary": {"ru": "💼 Зарплата", "en": "💼 Salary"},
        "bonus": {"ru": "🎁 Премия/Бонус", "en": "🎁 Bonus"},
        "business": {"ru": "🏪 Бизнес", "en": "🏪 Business"},
        "investment": {"ru": "📈 Инвестиции", "en": "📈 Investment"},
        "gift": {"ru": "🎀 Подарок", "en": "🎀 Gift"},
        "other": {"ru": "💰 Другое", "en": "💰 Other"},
    },
}

BUTTON_TEXTS = {
    "cancel": {"uz": "❌ Bekor qilish", "ru": "❌ Отмена", "en": "❌ Cancel"},
    "skip": {"uz": "⏭ Izohsiz saqlash", "ru": "⏭ Сохранить без описания", "en": "⏭ Save without note"},
}


def btn_text(key: str, lang: str = "uz") -> str:
    """Tugma matnini tilga qarab olish"""
    return BUTTON_TEXTS[key].get(lang, BUTTON_TEXTS[key]["uz"])


def category_label(category: str, trans_type: str = "expense", lang: str = "uz") -> str:
    """Kategoriya nomini tilga qarab olish"""
    base = EXPENSE_CATEGORIES if trans_type == "expense" else INCOME_CATEGORIES
    if lang != "uz":
        tr = CATEGORY_TRANSLATIONS[trans_type].get(category, {}).get(lang)
        if tr:
            return tr
    return base.get(category, category)


def menu_regex(key: str) -> str:
    """Menyu tugmasining barcha tillardagi matnlari uchun regex"""
    import re
    variants = "|".join(re.escape(v) for v in MENU_TEXTS[key].values())
    return f"^({variants})$"


def _categories_grid(categories: dict, trans_type: str, prefix: str, lang: str) -> InlineKeyboardMarkup:
    keys = list(categories.keys())
    keyboard = []
    for i in range(0, len(keys), 2):
        row = [
            InlineKeyboardButton(category_label(k, trans_type, lang), callback_data=f"{prefix}:{k}")
            for k in keys[i:i + 2]
        ]
        keyboard.append(row)
    keyboard.append([InlineKeyboardButton(btn_text("cancel", lang), callback_data="cancel")])
    return InlineKeyboardMarkup(keyboard)


def income_categories_keyboard(lang: str = "uz") -> InlineKeyboardMarkup:
    """Kirim kategoriyalari (2 ustunli)"""
    return _categories_grid(INCOME_CATEGORIES, "income", "income_cat", lang)


def expense_categories_keyboard(lang: str = "uz") -> InlineKeyboardMarkup:
    """Chiqim kategoriyalari (2 ustunli)"""
    return _categories_grid(EXPENSE_CATEGORIES, "expense", "expense_cat", lang)


def currency_keyboard(prefix: str, lang: str = "uz") -> InlineKeyboardMarkup:
    """Valyuta tanlash"""
    sum_text = {"uz": "🇺🇿 So'm", "ru": "🇺🇿 Сум", "en": "🇺🇿 UZS"}
    keyboard = [
        [
            InlineKeyboardButton(sum_text.get(lang, sum_text["uz"]), callback_data=f"{prefix}:sum"),
            InlineKeyboardButton("🇺🇸 Dollar", callback_data=f"{prefix}:usd")
        ],
        [InlineKeyboardButton(btn_text("cancel", lang), callback_data="cancel")]
    ]
    return InlineKeyboardMarkup(keyboard)


def skip_keyboard(prefix: str, lang: str = "uz") -> InlineKeyboardMarkup:
    """Izohni o'tkazib yuborish"""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(btn_text("skip", lang), callback_data=f"{prefix}:skip")],
        [InlineKeyboardButton(btn_text("cancel", lang), callback_data="cancel")],
    ])


def debts_menu_keyboard(lang: str = "uz") -> InlineKeyboardMarkup:
    """Qarzlar menyusi"""
    texts = {
        "give": {"uz": "➕ Qarz berdim", "ru": "➕ Я дал в долг", "en": "➕ I gave a loan"},
        "take": {"uz": "➖ Qarz oldim", "ru": "➖ Я взял в долг", "en": "➖ I took a loan"},
        "list_given": {"uz": "📋 Bergan qarzlarim", "ru": "📋 Мои должники", "en": "📋 Given loans"},
        "list_taken": {"uz": "📋 Olgan qarzlarim", "ru": "📋 Мои долги", "en": "📋 Taken loans"},
        "overdue": {"uz": "⚠️ Muddati o'tganlar", "ru": "⚠️ Просроченные", "en": "⚠️ Overdue"}
    }
    
    keyboard = [
        [InlineKeyboardButton(texts["give"].get(lang, texts["give"]["uz"]), callback_data="debt:give")],
        [InlineKeyboardButton(texts["take"].get(lang, texts["take"]["uz"]), callback_data="debt:take")],
        [InlineKeyboardButton(texts["list_given"].get(lang, texts["list_given"]["uz"]), callback_data="debt:list_given")],
        [InlineKeyboardButton(texts["list_taken"].get(lang, texts["list_taken"]["uz"]), callback_data="debt:list_taken")],
        [InlineKeyboardButton(texts["overdue"].get(lang, texts["overdue"]["uz"]), callback_data="debt:overdue")]
    ]
    return InlineKeyboardMarkup(keyboard)


def reports_menu_keyboard(lang: str = "uz") -> InlineKeyboardMarkup:
    """Hisobotlar menyusi"""
    texts = {
        "today": {"uz": "📅 Bugungi", "ru": "📅 Сегодня", "en": "📅 Today"},
        "week": {"uz": "📅 Haftalik", "ru": "📅 За неделю", "en": "📅 Weekly"},
        "month": {"uz": "📅 Oylik", "ru": "📅 За месяц", "en": "📅 Monthly"},
        "all": {"uz": "📈 Umumiy statistika", "ru": "📈 Общая статистика", "en": "📈 Overall stats"},
        "category": {"uz": "📊 Kategoriya bo'yicha", "ru": "📊 По категориям", "en": "📊 By category"},
        "charts": {"uz": "📊 Grafiklar", "ru": "📊 Графики", "en": "📊 Charts"}
    }
    
    keyboard = [
        [InlineKeyboardButton(texts["today"].get(lang, texts["today"]["uz"]), callback_data="report:today")],
        [InlineKeyboardButton(texts["week"].get(lang, texts["week"]["uz"]), callback_data="report:week")],
        [InlineKeyboardButton(texts["month"].get(lang, texts["month"]["uz"]), callback_data="report:month")],
        [InlineKeyboardButton(texts["all"].get(lang, texts["all"]["uz"]), callback_data="report:all")],
        [InlineKeyboardButton(texts["category"].get(lang, texts["category"]["uz"]), callback_data="report:category")],
        [InlineKeyboardButton(texts["charts"].get(lang, texts["charts"]["uz"]), callback_data="report:charts")]
    ]
    return InlineKeyboardMarkup(keyboard)


def charts_menu_keyboard(lang: str = "uz") -> InlineKeyboardMarkup:
    """Grafiklar menyusi"""
    texts = {
        "income_expense": {"uz": "📊 Kirim/Chiqim", "ru": "📊 Доходы/Расходы", "en": "📊 Income/Expense"},
        "category_pie": {"uz": "🥧 Kategoriya (Pie)", "ru": "🥧 Категории (Pie)", "en": "🥧 Category (Pie)"},
        "debts": {"uz": "💵 Qarzlar", "ru": "💵 Долги", "en": "💵 Debts"},
        "monthly_trend": {"uz": "📈 Oylik trend", "ru": "📈 Месячный тренд", "en": "📈 Monthly trend"},
        "goals": {"uz": "🎯 Maqsadlar", "ru": "🎯 Цели", "en": "🎯 Goals"},
        "back": {"uz": "⬅️ Orqaga", "ru": "⬅️ Назад", "en": "⬅️ Back"}
    }
    
    keyboard = [
        [InlineKeyboardButton(texts["income_expense"].get(lang, texts["income_expense"]["uz"]), callback_data="chart:income_expense")],
        [InlineKeyboardButton(texts["category_pie"].get(lang, texts["category_pie"]["uz"]), callback_data="chart:category_pie")],
        [InlineKeyboardButton(texts["debts"].get(lang, texts["debts"]["uz"]), callback_data="chart:debts")],
        [InlineKeyboardButton(texts["monthly_trend"].get(lang, texts["monthly_trend"]["uz"]), callback_data="chart:monthly_trend")],
        [InlineKeyboardButton(texts["goals"].get(lang, texts["goals"]["uz"]), callback_data="chart:goals")],
        [InlineKeyboardButton(texts["back"].get(lang, texts["back"]["uz"]), callback_data="chart:back")]
    ]
    return InlineKeyboardMarkup(keyboard)


def settings_keyboard() -> InlineKeyboardMarkup:
    """Sozlamalar"""
    keyboard = [
        [InlineKeyboardButton("💱 Asosiy valyuta", callback_data="settings:currency")],
        [InlineKeyboardButton("🗑 Ma'lumotlarni tozalash", callback_data="settings:clear")],
        [InlineKeyboardButton("ℹ️ Bot haqida", callback_data="settings:about")]
    ]
    return InlineKeyboardMarkup(keyboard)


def confirm_keyboard(action: str) -> InlineKeyboardMarkup:
    """Tasdiqlash"""
    keyboard = [
        [
            InlineKeyboardButton("✅ Ha", callback_data=f"confirm:{action}"),
            InlineKeyboardButton("❌ Yo'q", callback_data="cancel")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)


def back_keyboard() -> InlineKeyboardMarkup:
    """Orqaga"""
    keyboard = [[InlineKeyboardButton("⬅️ Orqaga", callback_data="back")]]
    return InlineKeyboardMarkup(keyboard)


def debt_list_keyboard(debts: list, page: int = 0, page_size: int = 5) -> InlineKeyboardMarkup:
    """Qarzlar ro'yxati (pagination bilan)"""
    keyboard = []
    
    start = page * page_size
    end = start + page_size
    page_debts = debts[start:end]
    
    for debt in page_debts:
        status = "✅" if debt.is_paid else ("⚠️" if debt.is_overdue() else "🔵")
        currency_symbol = "so'm" if debt.currency == "sum" else "$"
        text = f"{status} {debt.person_name}: {debt.remaining:,.0f} {currency_symbol}"
        keyboard.append([InlineKeyboardButton(text, callback_data=f"debt_detail:{debt.id}")])
    
    # Pagination tugmalari
    nav_buttons = []
    if page > 0:
        nav_buttons.append(InlineKeyboardButton("⬅️", callback_data=f"debt_page:{page-1}"))
    if end < len(debts):
        nav_buttons.append(InlineKeyboardButton("➡️", callback_data=f"debt_page:{page+1}"))
    
    if nav_buttons:
        keyboard.append(nav_buttons)
    
    keyboard.append([InlineKeyboardButton("⬅️ Orqaga", callback_data="back_to_debts")])
    
    return InlineKeyboardMarkup(keyboard)


def debt_actions_keyboard(debt_id: int, debt_type: str = "given") -> InlineKeyboardMarkup:
    """Qarz uchun amallar
    
    debt_type: 'given' - bergan qarz (menda qarz bor)
               'taken' - olgan qarz (men qarzdorman)
    """
    # Bergan qarz uchun "Qaytarildi", olgan qarz uchun "Qaytardim"
    if debt_type == "given":
        partial_text = "💰 Qisman qaytarildi"
        full_text = "✅ To'liq qaytarildi"
    else:
        partial_text = "💰 Qisman qaytardim"
        full_text = "✅ To'liq qaytardim"
    
    keyboard = [
        [InlineKeyboardButton(partial_text, callback_data=f"debt_pay:{debt_id}")],
        [InlineKeyboardButton(full_text, callback_data=f"debt_full:{debt_id}")],
        [InlineKeyboardButton("🗑 O'chirish", callback_data=f"debt_delete:{debt_id}")],
        [InlineKeyboardButton("⬅️ Orqaga", callback_data="back_to_debts")]
    ]
    return InlineKeyboardMarkup(keyboard)
