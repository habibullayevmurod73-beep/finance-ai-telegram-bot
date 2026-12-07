"""Aqilli Hisobchi Bot - Ko'p tilli qo'llab-quvvatlash"""

# Mavjud tillar
LANGUAGES = {
    "uz": "🇺🇿 O'zbekcha",
    "ru": "🇷🇺 Русский",
    "en": "🇺🇸 English"
}

# Default til
DEFAULT_LANGUAGE = "uz"

# Tarjimalar
TRANSLATIONS = {
    # ==================== ASOSIY ====================
    "welcome": {
        "uz": "🎉 *Xush kelibsiz, {name}!*\n\nMen *Aqilli Hisobchi* botiman.",
        "ru": "🎉 *Добро пожаловать, {name}!*\n\nЯ бот *Умный Счетовод*.",
        "en": "🎉 *Welcome, {name}!*\n\nI am the *Smart Accountant* bot."
    },
    "admin_welcome": {
        "uz": "👑 Siz *admin* sifatida bepul foydalanasiz!",
        "ru": "👑 Вы используете бот *бесплатно* как администратор!",
        "en": "👑 You are using the bot *for free* as an admin!"
    },
    "help_text": {
        "uz": "📊 Men sizga quyidagilarda yordam beraman:\n\n💵 *Kirimlar* — Daromadlaringizni qayd qiling\n💸 *Chiqimlar* — Xarajatlaringizni kuzating\n📝 *Qarzlar* — Bergan va olgan qarzlarni boshqaring\n📈 *Hisobotlar* — Moliyaviy tahlil oling\n🤖 *AI Maslahat* — Har qanday savolingizga javob",
        "ru": "📊 Я помогу вам с:\n\n💵 *Доходы* — Записывайте доходы\n💸 *Расходы* — Отслеживайте траты\n📝 *Долги* — Управляйте долгами\n📈 *Отчеты* — Финансовая аналитика\n🤖 *AI Помощник* — Ответы на любые вопросы",
        "en": "📊 I can help you with:\n\n💵 *Income* — Track your earnings\n💸 *Expenses* — Monitor spending\n📝 *Debts* — Manage loans\n📈 *Reports* — Financial analytics\n🤖 *AI Assistant* — Answers to any questions"
    },
    
    # ==================== MENYU ====================
    "menu_income": {
        "uz": "💵 Kirim",
        "ru": "💵 Доход",
        "en": "💵 Income"
    },
    "menu_expense": {
        "uz": "💸 Chiqim",
        "ru": "💸 Расход",
        "en": "💸 Expense"
    },
    "menu_debts": {
        "uz": "📝 Qarzlar",
        "ru": "📝 Долги",
        "en": "📝 Debts"
    },
    "menu_reports": {
        "uz": "📊 Hisobotlar",
        "ru": "📊 Отчеты",
        "en": "📊 Reports"
    },
    "menu_ai": {
        "uz": "🤖 AI Maslahat",
        "ru": "🤖 AI Помощник",
        "en": "🤖 AI Assistant"
    },
    "menu_settings": {
        "uz": "⚙️ Sozlamalar",
        "ru": "⚙️ Настройки",
        "en": "⚙️ Settings"
    },
    
    # ==================== KIRIM/CHIQIM ====================
    "enter_amount": {
        "uz": "💰 Summani kiriting:",
        "ru": "💰 Введите сумму:",
        "en": "💰 Enter amount:"
    },
    "select_category": {
        "uz": "📁 Kategoriyani tanlang:",
        "ru": "📁 Выберите категорию:",
        "en": "📁 Select category:"
    },
    "select_currency": {
        "uz": "💱 Valyutani tanlang:",
        "ru": "💱 Выберите валюту:",
        "en": "💱 Select currency:"
    },
    "enter_description": {
        "uz": "📝 Izoh kiriting (yoki /skip):",
        "ru": "📝 Введите описание (или /skip):",
        "en": "📝 Enter description (or /skip):"
    },
    "success_added": {
        "uz": "✅ Muvaffaqiyatli qo'shildi!",
        "ru": "✅ Успешно добавлено!",
        "en": "✅ Successfully added!"
    },
    "cancelled": {
        "uz": "❌ Bekor qilindi",
        "ru": "❌ Отменено",
        "en": "❌ Cancelled"
    },
    
    # ==================== QARZLAR ====================
    "debt_give": {
        "uz": "➕ Qarz berdim",
        "ru": "➕ Я дал в долг",
        "en": "➕ I gave a loan"
    },
    "debt_take": {
        "uz": "➖ Qarz oldim",
        "ru": "➖ Я взял в долг",
        "en": "➖ I took a loan"
    },
    "debt_given_list": {
        "uz": "📋 Bergan qarzlarim",
        "ru": "📋 Мои должники",
        "en": "📋 My debtors"
    },
    "debt_taken_list": {
        "uz": "📋 Olgan qarzlarim",
        "ru": "📋 Мои долги",
        "en": "📋 My debts"
    },
    "enter_person_name": {
        "uz": "👤 Ism kiriting:",
        "ru": "👤 Введите имя:",
        "en": "👤 Enter name:"
    },
    "enter_due_date": {
        "uz": "📅 Qaytarish muddatini kiriting (KK.OO.YYYY):",
        "ru": "📅 Введите срок возврата (ДД.ММ.ГГГГ):",
        "en": "📅 Enter due date (DD.MM.YYYY):"
    },
    
    # ==================== HISOBOTLAR ====================
    "report_today": {
        "uz": "📅 Bugungi",
        "ru": "📅 Сегодня",
        "en": "📅 Today"
    },
    "report_week": {
        "uz": "📅 Haftalik",
        "ru": "📅 За неделю",
        "en": "📅 Weekly"
    },
    "report_month": {
        "uz": "📅 Oylik",
        "ru": "📅 За месяц",
        "en": "📅 Monthly"
    },
    "total_income": {
        "uz": "💵 Jami kirim:",
        "ru": "💵 Всего доходов:",
        "en": "💵 Total income:"
    },
    "total_expense": {
        "uz": "💸 Jami chiqim:",
        "ru": "💸 Всего расходов:",
        "en": "💸 Total expenses:"
    },
    
    # ==================== OBUNA ====================
    "subscription_expired": {
        "uz": "⏳ *Obuna muddati tugagan!*\n\nDavom ettirish uchun to'lov qiling.",
        "ru": "⏳ *Подписка истекла!*\n\nОплатите для продолжения.",
        "en": "⏳ *Subscription expired!*\n\nPay to continue."
    },
    "subscription_active": {
        "uz": "✅ Obuna faol — {days} kun qoldi",
        "ru": "✅ Подписка активна — {days} дней осталось",
        "en": "✅ Subscription active — {days} days left"
    },
    "pay_button": {
        "uz": "💳 To'lov qilish",
        "ru": "💳 Оплатить",
        "en": "💳 Pay"
    },
    
    # ==================== SOZLAMALAR ====================
    "settings_title": {
        "uz": "⚙️ *Sozlamalar*",
        "ru": "⚙️ *Настройки*",
        "en": "⚙️ *Settings*"
    },
    "change_language": {
        "uz": "🌐 Tilni o'zgartirish",
        "ru": "🌐 Изменить язык",
        "en": "🌐 Change language"
    },
    "select_language": {
        "uz": "🌐 Tilni tanlang:",
        "ru": "🌐 Выберите язык:",
        "en": "🌐 Select language:"
    },
    "language_changed": {
        "uz": "✅ Til o'zgartirildi: O'zbekcha",
        "ru": "✅ Язык изменен: Русский",
        "en": "✅ Language changed: English"
    },
    
    # ==================== AI ====================
    "ai_title": {
        "uz": "🤖 *AI Maslahatchi*\n\nMen sizga har qanday savolda yordam bera olaman!",
        "ru": "🤖 *AI Помощник*\n\nЯ могу помочь вам с любым вопросом!",
        "en": "🤖 *AI Assistant*\n\nI can help you with any question!"
    },
    "ai_error": {
        "uz": "❌ AI xatosi. Keyinroq urinib ko'ring.",
        "ru": "❌ Ошибка AI. Попробуйте позже.",
        "en": "❌ AI error. Try again later."
    },
    
    # ==================== MEDIA ====================
    "voice_processing": {
        "uz": "🎤 Ovozli xabar qayta ishlanmoqda...",
        "ru": "🎤 Обработка голосового сообщения...",
        "en": "🎤 Processing voice message..."
    },
    "image_processing": {
        "uz": "🖼 Rasm tahlil qilinmoqda...",
        "ru": "🖼 Анализ изображения...",
        "en": "🖼 Analyzing image..."
    },
    "voice_not_supported": {
        "uz": "⚠️ Ovozli xabarni tushunib bo'lmadi. Matn yozing.",
        "ru": "⚠️ Не удалось распознать голос. Напишите текстом.",
        "en": "⚠️ Could not recognize voice. Please type your message."
    }
}


def get_text(key: str, lang: str = "uz", **kwargs) -> str:
    """Tarjimani olish"""
    if key in TRANSLATIONS:
        text = TRANSLATIONS[key].get(lang, TRANSLATIONS[key].get("uz", key))
        if kwargs:
            try:
                return text.format(**kwargs)
            except:
                return text
        return text
    return key
