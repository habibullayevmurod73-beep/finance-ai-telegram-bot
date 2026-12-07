"""Aqilli Hisobchi Bot - Yordamchi funksiyalar"""

from datetime import datetime, timedelta
from config import EXPENSE_CATEGORIES, INCOME_CATEGORIES, CURRENCIES


def format_number(amount: float) -> str:
    """Raqamni o'qishga qulay ko'rinishda: 1 250 000 yoki 12.5"""
    if amount is None:
        amount = 0
    if float(amount).is_integer():
        return f"{amount:,.0f}".replace(",", " ")
    return f"{amount:,.2f}".replace(",", " ")


def format_money(amount: float, currency: str = "sum") -> str:
    """Pulni formatlash: 1 250 000 so'm | $1 250.50"""
    if amount is None:
        amount = 0
    if currency == "sum":
        return f"{amount:,.0f}".replace(",", " ") + " so'm"
    elif currency == "usd":
        sign = "-" if amount < 0 else ""
        return f"{sign}${abs(amount):,.2f}".replace(",", " ")
    return format_number(amount)


def format_date(dt: datetime) -> str:
    """Sanani formatlash"""
    return dt.strftime("%d.%m.%Y")


def format_datetime(dt: datetime) -> str:
    """Sana va vaqtni formatlash"""
    return dt.strftime("%d.%m.%Y %H:%M")


def get_category_name(category: str, trans_type: str = "expense") -> str:
    """Kategoriya nomini olish"""
    if trans_type == "expense":
        return EXPENSE_CATEGORIES.get(category, category)
    else:
        return INCOME_CATEGORIES.get(category, category)


def get_start_of_day(dt: datetime = None) -> datetime:
    """Kunning boshlanishi"""
    if dt is None:
        dt = datetime.now()
    return dt.replace(hour=0, minute=0, second=0, microsecond=0)


def get_end_of_day(dt: datetime = None) -> datetime:
    """Kunning oxiri"""
    if dt is None:
        dt = datetime.now()
    return dt.replace(hour=23, minute=59, second=59, microsecond=999999)


def get_start_of_week() -> datetime:
    """Haftaning boshlanishi (Dushanba)"""
    today = datetime.now()
    start = today - timedelta(days=today.weekday())
    return get_start_of_day(start)


def get_start_of_month() -> datetime:
    """Oyning boshlanishi"""
    today = datetime.now()
    return today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


# Summa qisqartmalari: 50k, 1.5m, 2 mln, 300 ming, 10 тыс ...
AMOUNT_SUFFIXES = {
    "k": 1_000, "к": 1_000, "ming": 1_000, "минг": 1_000, "тыс": 1_000, "тысяч": 1_000,
    "m": 1_000_000, "м": 1_000_000, "mln": 1_000_000, "млн": 1_000_000, "million": 1_000_000,
    "mlrd": 1_000_000_000, "млрд": 1_000_000_000,
}


def parse_amount(text: str) -> float:
    """Summani o'qish: '50000', '50 000', '50k', '1.5m', '1,5 mln', '300 ming', '$20'"""
    if text is None:
        raise ValueError("Noto'g'ri summa formati")

    cleaned = text.strip().lower()
    for token in ("so'm", "сум", "sum", "som", "uzs", "$", "usd"):
        cleaned = cleaned.replace(token, "")
    cleaned = cleaned.replace("'", "").replace(" ", " ").strip()

    multiplier = 1
    for suffix in sorted(AMOUNT_SUFFIXES, key=len, reverse=True):
        if cleaned.endswith(suffix):
            multiplier = AMOUNT_SUFFIXES[suffix]
            cleaned = cleaned[: -len(suffix)].strip()
            break

    cleaned = cleaned.replace(" ", "")
    # "1,5" (kasr) va "1,500,000" (minglik ajratgich) ni farqlash
    if cleaned.count(",") == 1 and len(cleaned.split(",")[1]) in (1, 2):
        cleaned = cleaned.replace(",", ".")
    else:
        cleaned = cleaned.replace(",", "")

    try:
        value = float(cleaned) * multiplier
    except ValueError:
        raise ValueError("Noto'g'ri summa formati")
    if value != value or value > 1e15:
        raise ValueError("Noto'g'ri summa formati")
    return value


def escape_md(text: str) -> str:
    """Oddiy Markdown (parse_mode="Markdown") uchun foydalanuvchi matnini xavfsiz qilish"""
    if not text:
        return text
    for char in ("_", "*", "`", "["):
        text = text.replace(char, "\\" + char)
    return text


def format_totals(totals: dict) -> str:
    """Umumiy summalarni formatlash"""
    if not totals:
        return "0 so'm"
    
    parts = []
    for currency, amount in totals.items():
        parts.append(format_money(amount, currency))
    
    return " | ".join(parts)


def days_until(target_date) -> int:
    """Sanagacha qolgan kunlar"""
    if target_date is None:
        return -1
    
    from datetime import date
    if isinstance(target_date, datetime):
        target_date = target_date.date()
    
    delta = target_date - date.today()
    return delta.days


def get_progress_bar(current: float, total: float, length: int = 10) -> str:
    """Progress bar yaratish"""
    if total == 0:
        return "░" * length
    
    percentage = min(current / total, 1.0)
    filled = int(percentage * length)
    empty = length - filled
    
    return "█" * filled + "░" * empty


def escape_markdown(text: str) -> str:
    """Markdown belgilarini escape qilish"""
    special_chars = ['_', '*', '[', ']', '(', ')', '~', '`', '>', '#', '+', '-', '=', '|', '{', '}', '.', '!']
    for char in special_chars:
        text = text.replace(char, f'\\{char}')
    return text
