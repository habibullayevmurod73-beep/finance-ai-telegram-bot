"""Aqilli Hisobchi Bot - Qo'llanma (Help) handler"""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from database import get_user_language


HELP_TEXTS = {
    "main": {
        "uz": """📚 *AQILLI HISOBCHI - QO'LLANMA*

Bot barcha moliyaviy operatsiyalaringizni boshqarishga yordam beradi.

👇 *Bo'limlarni tanlang:*""",
        "ru": """📚 *УМНЫЙ СЧЕТОВОД - РУКОВОДСТВО*

Бот помогает управлять всеми финансовыми операциями.

👇 *Выберите раздел:*""",
        "en": """📚 *SMART ACCOUNTANT - GUIDE*

Bot helps manage all your financial operations.

👇 *Select a section:*"""
    },
    
    "income": {
        "uz": """💵 *KIRIMLAR*

*Kirim qo'shish:*
1. 💵 Kirim tugmasini bosing
2. Summani kiriting (masalan: 500000 yoki 500k)
3. Valyutani tanlang (so'm/dollar)
4. Kategoriyani tanlang
5. Izoh qo'shing (ixtiyoriy)

*Kategoriyalar:*
• 💼 Ish haqi
• 💰 Biznes
• 🎁 Sovg'a
• 💸 Qaytim
• 📦 Boshqa""",
        "ru": """💵 *ДОХОДЫ*

*Добавить доход:*
1. Нажмите 💵 Доход
2. Введите сумму (например: 500000 или 500k)
3. Выберите валюту (сум/доллар)
4. Выберите категорию
5. Добавьте описание (необязательно)""",
        "en": """💵 *INCOME*

*Add income:*
1. Press 💵 Income
2. Enter amount (e.g.: 500000 or 500k)
3. Select currency (sum/dollar)
4. Select category
5. Add description (optional)"""
    },
    
    "expense": {
        "uz": """💸 *CHIQIMLAR*

*Chiqim qo'shish:*
1. 💸 Chiqim tugmasini bosing
2. Summani kiriting
3. Valyutani tanlang
4. Kategoriyani tanlang
5. Izoh qo'shing

*Kategoriyalar:*
• 🍔 Oziq-ovqat
• 🚗 Transport
• 🏠 Uy-joy
• 👕 Kiyim
• 💊 Sog'liq
• 📱 Aloqa
• 🎬 Ko'ngilochar
• 📚 Ta'lim
• 📦 Boshqa""",
        "ru": """💸 *РАСХОДЫ*

*Добавить расход:*
1. Нажмите 💸 Расход
2. Введите сумму
3. Выберите валюту
4. Выберите категорию
5. Добавьте описание""",
        "en": """💸 *EXPENSES*

*Add expense:*
1. Press 💸 Expense
2. Enter amount
3. Select currency
4. Select category
5. Add description"""
    },
    
    "debts": {
        "uz": """📝 *QARZLAR*

*Qarz qo'shish:*
1. 📝 Qarzlar tugmasini bosing
2. "📤 Qarz berdim" yoki "📥 Qarz oldim" tanlang
3. Ismni kiriting
4. Telefon raqam (ixtiyoriy, - bosing o'tkazish uchun)
5. Summani kiriting
6. Qaytarish muddatini kiriting

*Qarzni boshqarish:*
• ✅ Qisman to'lash
• ✅ To'liq to'landi
• ✏️ Tahrirlash
• 🗑 O'chirish

*Eslatma:* Muddat yaqinlashganda bot eslatma yuboradi!""",
        "ru": """📝 *ДОЛГИ*

*Добавить долг:*
1. Нажмите 📝 Долги
2. Выберите "📤 Дал в долг" или "📥 Взял в долг"
3. Введите имя
4. Телефон (необязательно)
5. Введите сумму
6. Укажите срок возврата""",
        "en": """📝 *DEBTS*

*Add debt:*
1. Press 📝 Debts
2. Select "📤 Gave" or "📥 Took"
3. Enter name
4. Phone (optional)
5. Enter amount
6. Set due date"""
    },
    
    "reports": {
        "uz": """📊 *HISOBOTLAR*

*Mavjud hisobotlar:*
• 📅 Bugungi - kunlik hisobot
• 📆 Haftalik - 7 kunlik hisobot
• 📆 Oylik - 30 kunlik hisobot
• 📊 Grafiklar - vizual statistika

*Grafiklar:*
• 📊 Kirim/Chiqim - bar chart
• 🥧 Kategoriya - pie chart
• 📈 Oylik trend - dinamika
• 💵 Qarzlar - taqqoslash
• 🎯 Maqsadlar - progress""",
        "ru": """📊 *ОТЧЕТЫ*

*Доступные отчеты:*
• 📅 Сегодня - дневной отчет
• 📆 Неделя - 7 дней
• 📆 Месяц - 30 дней
• 📊 Графики - визуальная статистика""",
        "en": """📊 *REPORTS*

*Available reports:*
• 📅 Today - daily report
• 📆 Weekly - 7 days
• 📆 Monthly - 30 days
• 📊 Charts - visual statistics"""
    },
    
    "planner": {
        "uz": """📋 *REJALASHTIRISH*

*Vazifa qo'shish:*
1. 📋 Rejalar tugmasini bosing
2. ➕ Yangi vazifa tanlang
3. Vazifa nomini kiriting
4. Turini tanlang (bir martalik/har kungi)
5. Sanani tanlang
6. Vaqtni tanlang (yoki ✏️ Boshqa - ixtiyoriy vaqt)

*Vazifalarni boshqarish:*
• ✅ Bajarildi - bajarilgan deb belgilash
• ❌ Bajarilmadi - bajarilmagan deb belgilash
• ✏️ Tahrirlash - nom/vaqtni o'zgartirish
• 🗑 O'chirish

*Statistika:*
• 📊 Statistika - haftalik/oylik foiz
• 📅 Tabel - jadval ko'rinishda
• 📊 Excel - Excel faylda eksport (+/- bilan)

*Eslatma:* Bot belgilangan vaqtda eslatma yuboradi!""",
        "ru": """📋 *ПЛАНИРОВАНИЕ*

*Добавить задачу:*
1. Нажмите 📋 Планы
2. Выберите ➕ Новая задача
3. Введите название
4. Выберите тип
5. Выберите дату
6. Выберите время""",
        "en": """📋 *PLANNING*

*Add task:*
1. Press 📋 Plans
2. Select ➕ New task
3. Enter name
4. Select type
5. Select date
6. Select time"""
    },
    
    "goals": {
        "uz": """🎯 *MAQSADLAR*

*Maqsad yaratish:*
1. 🎯 Maqsadlar tugmasini bosing
2. ➕ Yangi maqsad tanlang
3. Maqsad nomini kiriting
4. Target summani kiriting

*Maqsadga pul qo'shish:*
1. Maqsadni tanlang
2. ➕ Pul qo'shish bosing
3. Summani kiriting

*Progress:* Maqsadga yetish foizi ko'rsatiladi""",
        "ru": """🎯 *ЦЕЛИ*

*Создать цель:*
1. Нажмите 🎯 Цели
2. Выберите ➕ Новая цель
3. Введите название
4. Введите целевую сумму""",
        "en": """🎯 *GOALS*

*Create goal:*
1. Press 🎯 Goals
2. Select ➕ New goal
3. Enter name
4. Enter target amount"""
    },
    
    "budget": {
        "uz": """💰 *BUDJET*

*Budjet belgilash:*
1. 💰 Budjet tugmasini bosing
2. Kategoriyani tanlang
3. Oylik limitni kiriting

*Ogohlantirish:*
Bot xarajat 80% dan oshganda ogohlantiradi!""",
        "ru": """💰 *БЮДЖЕТ*

*Установить бюджет:*
1. Нажмите 💰 Бюджет
2. Выберите категорию
3. Введите лимит""",
        "en": """💰 *BUDGET*

*Set budget:*
1. Press 💰 Budget
2. Select category
3. Enter limit"""
    },
    
    "settings": {
        "uz": """⚙️ *SOZLAMALAR*

*Mavjud sozlamalar:*
• 🌐 Tilni o'zgartirish - UZ/RU/EN
• 📝 Ma'lumotlarni tahrirlash
• 📊 Excel eksport
• 🗑 Axlat qutisi - o'chirilgan ma'lumotlar
• 🗑 Ma'lumotlarni tozalash
• ℹ️ Bot haqida""",
        "ru": """⚙️ *НАСТРОЙКИ*

*Доступные настройки:*
• 🌐 Язык - UZ/RU/EN
• 📝 Редактировать данные
• 📊 Excel экспорт
• 🗑 Корзина
• 🗑 Очистить данные""",
        "en": """⚙️ *SETTINGS*

*Available settings:*
• 🌐 Language - UZ/RU/EN
• 📝 Edit data
• 📊 Excel export
• 🗑 Trash
• 🗑 Clear data"""
    },
    
    "ai": {
        "uz": """🤖 *AI MASLAHATCHI*

*Foydalanish:*
1. 🤖 AI Maslahat tugmasini bosing
2. Savolingizni yozing
3. AI javob beradi

*Maslahatlar:*
• Byudjetni qanday tejash mumkin?
• Qarzlarni qanday boshqarish kerak?
• Investitsiya qilish kerakmi?

*Eslatma:* AI sizning moliyaviy ma'lumotlaringiz asosida maslahat beradi""",
        "ru": """🤖 *AI ПОМОЩНИК*

*Использование:*
1. Нажмите 🤖 AI Помощник
2. Задайте вопрос
3. AI ответит""",
        "en": """🤖 *AI ASSISTANT*

*Usage:*
1. Press 🤖 AI Assistant
2. Ask your question
3. AI will respond"""
    }
}


async def show_help_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Qo'llanma menyusi"""
    user_id = update.effective_user.id
    lang = get_user_language(user_id)
    
    keyboard = [
        [
            InlineKeyboardButton("💵 Kirimlar", callback_data="help:income"),
            InlineKeyboardButton("💸 Chiqimlar", callback_data="help:expense")
        ],
        [
            InlineKeyboardButton("📝 Qarzlar", callback_data="help:debts"),
            InlineKeyboardButton("📊 Hisobotlar", callback_data="help:reports")
        ],
        [
            InlineKeyboardButton("📋 Rejalar", callback_data="help:planner"),
            InlineKeyboardButton("🎯 Maqsadlar", callback_data="help:goals")
        ],
        [
            InlineKeyboardButton("💰 Budjet", callback_data="help:budget"),
            InlineKeyboardButton("⚙️ Sozlamalar", callback_data="help:settings")
        ],
        [InlineKeyboardButton("🤖 AI Maslahat", callback_data="help:ai")]
    ]
    
    await update.message.reply_text(
        HELP_TEXTS["main"].get(lang, HELP_TEXTS["main"]["uz"]),
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def handle_help_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Qo'llanma callback"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    lang = get_user_language(user_id)
    
    section = query.data.split(":")[1]
    
    text = HELP_TEXTS.get(section, {}).get(lang, HELP_TEXTS.get(section, {}).get("uz", ""))
    
    keyboard = [[InlineKeyboardButton("⬅️ Orqaga", callback_data="help:back")]]
    
    if section == "back":
        # Asosiy menyuga qaytish
        keyboard = [
            [
                InlineKeyboardButton("💵 Kirimlar", callback_data="help:income"),
                InlineKeyboardButton("💸 Chiqimlar", callback_data="help:expense")
            ],
            [
                InlineKeyboardButton("📝 Qarzlar", callback_data="help:debts"),
                InlineKeyboardButton("📊 Hisobotlar", callback_data="help:reports")
            ],
            [
                InlineKeyboardButton("📋 Rejalar", callback_data="help:planner"),
                InlineKeyboardButton("🎯 Maqsadlar", callback_data="help:goals")
            ],
            [
                InlineKeyboardButton("💰 Budjet", callback_data="help:budget"),
                InlineKeyboardButton("⚙️ Sozlamalar", callback_data="help:settings")
            ],
            [InlineKeyboardButton("🤖 AI Maslahat", callback_data="help:ai")]
        ]
        text = HELP_TEXTS["main"].get(lang, HELP_TEXTS["main"]["uz"])
    
    await query.edit_message_text(
        text,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
