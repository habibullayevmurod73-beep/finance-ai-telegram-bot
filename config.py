# Aqilli Hisobchi Bot - Sozlamalar
# Maxfiy qiymatlar (token, API kalit, karta) .env faylidan o'qiladi.

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

try:
    from dotenv import load_dotenv
    load_dotenv(BASE_DIR / ".env")
except ImportError:
    pass


def _env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


# Telegram Bot Token (@BotFather dan olinadi)
BOT_TOKEN = _env("BOT_TOKEN")
if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN topilmadi! .env faylini to'ldiring (.env.example ga qarang).")

# Vaqt zonasi (eslatmalar shu bo'yicha yuboriladi)
TIMEZONE = _env("TIMEZONE", "Asia/Tashkent")

# Bot nomi
BOT_NAME = "Aqilli Hisobchi"

# ==================== ADMIN SOZLAMALARI ====================
# Admin Telegram ID (bepul foydalanadi)
ADMIN_ID = int(_env("ADMIN_ID", "0") or 0)

# Admin karta raqami (to'lov uchun)
ADMIN_CARD = _env("ADMIN_CARD")
ADMIN_CARD_NAME = _env("ADMIN_CARD_NAME")

# ==================== OBUNA SOZLAMALARI ====================
# Oylik narx (so'mda)
SUBSCRIPTION_PRICE = 30000

# Obuna muddati (kunlarda)
SUBSCRIPTION_DAYS = 30

# Sinov muddati (yangi foydalanuvchilar uchun, kunlarda)
TRIAL_DAYS = 3

# ==================== VALYUTALAR ====================
# Ma'lumotlar bazasi fayli
DATABASE_FILE = str(BASE_DIR / "finance_data.db")

# Valyutalar
CURRENCIES = {
    "sum": "so'm",
    "usd": "$"
}

# Default valyuta
DEFAULT_CURRENCY = "sum"

# Xarajat kategoriyalari
EXPENSE_CATEGORIES = {
    "food": "🍔 Oziq-ovqat",
    "transport": "🚗 Transport",
    "utilities": "🏠 Kommunal",
    "health": "💊 Tibbiyot",
    "clothes": "👕 Kiyim",
    "entertainment": "🎮 Ko'ngilochar",
    "education": "📚 Ta'lim",
    "other": "🛒 Boshqa"
}

# Daromad kategoriyalari
INCOME_CATEGORIES = {
    "salary": "💼 Oylik maosh",
    "bonus": "🎁 Mukofot/Bonus",
    "business": "🏪 Biznes",
    "investment": "📈 Investitsiya",
    "gift": "🎀 Sovg'a",
    "other": "💰 Boshqa"
}

# ==================== AI SOZLAMALARI ====================
# Groq API Key (https://console.groq.com/keys dan oling - BEPUL)
GROQ_API_KEY = _env("GROQ_API_KEY")

# AI model nomi (Groq). Mavjud modellar: https://console.groq.com/docs/models
AI_MODEL = _env("AI_MODEL", "openai/gpt-oss-120b")

# Ovozni matnga aylantirish modeli (Groq Whisper)
VOICE_MODEL = _env("VOICE_MODEL", "whisper-large-v3-turbo")

# System prompt (AI shaxsiyati)
AI_SYSTEM_PROMPT = """Sen "Aqilli Hisobchi" — shaxsiy moliya bo'yicha aqlli, do'stona yordamchisan.

Vazifalaring:
1. Foydalanuvchining real moliyaviy ma'lumotlariga (pastda beriladi) tayanib, aniq va amaliy maslahat berish
2. Byudjet tuzish, tejash, qarzlardan qutulish, jamg'arish bo'yicha yordam berish
3. Valyuta va oltin haqida savollarga berilgan real-time ma'lumotlar asosida javob berish
4. Boshqa umumiy savollarga ham qisqa va foydali javob berish

Qoidalar:
- Foydalanuvchi qaysi tilda yozsa, o'sha tilda javob ber (o'zbek, rus yoki ingliz)
- Qisqa yoz: odatda 3–8 qator, kerak bo'lsa ro'yxat bilan
- Raqamlarni o'qish oson formatda yoz: 1 250 000 so'm
- Faqat oddiy Telegram formatlashdan foydalan: *qalin* va _kursiv_. Jadval, # sarlavha va ** ishlatma
- Ma'lumot bo'lmasa, o'ylab topma — ochiq ayt
- Investitsiya bo'yicha qat'iy va'da berma, xavflarni eslatib o't
"""
