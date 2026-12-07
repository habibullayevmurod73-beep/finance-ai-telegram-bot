"""Aqilli Hisobchi Bot - Ma'lumotlarni tahrirlash handler"""

from datetime import datetime, date
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler

from database import (
    get_recent_transactions, get_transaction_by_id, update_transaction,
    get_debt_by_id, update_debt, get_debts,
    get_goal, update_goal, get_user_goals
)
from utils import format_money, parse_amount, get_category_name
from config import EXPENSE_CATEGORIES, INCOME_CATEGORIES

# Conversation states
EDIT_TRANS_AMOUNT, EDIT_TRANS_CATEGORY, EDIT_TRANS_DESC = range(50, 53)
EDIT_DEBT_PERSON, EDIT_DEBT_PHONE, EDIT_DEBT_AMOUNT, EDIT_DEBT_DATE, EDIT_DEBT_DESC = range(53, 58)
EDIT_GOAL_NAME, EDIT_GOAL_AMOUNT = range(58, 60)


async def show_edit_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Tahrirlash menyusini ko'rsatish"""
    query = update.callback_query
    await query.answer()
    
    keyboard = [
        [InlineKeyboardButton("💵 Kirim/Chiqimlar", callback_data="edit:transactions")],
        [InlineKeyboardButton("📝 Qarzlar", callback_data="edit:debts")],
        [InlineKeyboardButton("🎯 Maqsadlar", callback_data="edit:goals")],
        [InlineKeyboardButton("⬅️ Orqaga", callback_data="settings:back")]
    ]
    
    await query.edit_message_text(
        "✏️ *Ma'lumotlarni tahrirlash*\n\n"
        "Qaysi ma'lumotni tahirlamoqchisiz?",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def handle_edit_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Edit callback handler"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    user_id = update.effective_user.id
    
    if data == "edit:transactions":
        await show_recent_transactions(query, user_id)
    
    elif data == "edit:debts":
        await show_debts_for_edit(query, user_id)
    
    elif data == "edit:goals":
        await show_goals_for_edit(query, user_id)
    
    elif data.startswith("edit:trans:"):
        trans_id = int(data.split(":")[2])
        await show_transaction_edit_options(query, user_id, trans_id, context)
    
    elif data.startswith("edit:debt:") and data.count(":") == 2:
        debt_id = int(data.split(":")[2])
        await show_debt_edit_options(query, user_id, debt_id, context)
    
    elif data.startswith("edit:goal:") and data.count(":") == 2:
        goal_id = int(data.split(":")[2])
        await show_goal_edit_options(query, user_id, goal_id, context)
    
    elif data == "edit:back":
        await show_edit_menu(update, context)


# ==================== TRANZAKSIYALAR ====================

async def show_recent_transactions(query, user_id: int):
    """Oxirgi tranzaksiyalarni ko'rsatish"""
    transactions = get_recent_transactions(user_id, limit=10)
    
    if not transactions:
        keyboard = [[InlineKeyboardButton("⬅️ Orqaga", callback_data="edit:back")]]
        await query.edit_message_text(
            "📭 Tranzaksiyalar topilmadi",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return
    
    keyboard = []
    for trans in transactions:
        icon = "💵" if trans.type == "income" else "💸"
        currency_symbol = "so'm" if trans.currency == "sum" else "$"
        text = f"{icon} {trans.amount:,.0f} {currency_symbol} - {trans.date.strftime('%d.%m')}"
        keyboard.append([InlineKeyboardButton(text, callback_data=f"edit:trans:{trans.id}")])
    
    keyboard.append([InlineKeyboardButton("⬅️ Orqaga", callback_data="edit:back")])
    
    await query.edit_message_text(
        "💵 *Oxirgi tranzaksiyalar*\n\n"
        "Tahrirlash uchun birini tanlang:",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def show_transaction_edit_options(query, user_id: int, trans_id: int, context):
    """Tranzaksiya tahrirlash opsiyalari"""
    trans = get_transaction_by_id(trans_id, user_id)
    
    if not trans:
        await query.edit_message_text("❌ Tranzaksiya topilmadi")
        return
    
    context.user_data['edit_trans_id'] = trans_id
    
    icon = "💵 Kirim" if trans.type == "income" else "💸 Chiqim"
    cat_name = get_category_name(trans.category, trans.type)
    currency_symbol = "so'm" if trans.currency == "sum" else "$"
    
    text = f"✏️ *Tranzaksiyani tahrirlash*\n\n"
    text += f"📌 Tur: {icon}\n"
    text += f"💰 Summa: {trans.amount:,.0f} {currency_symbol}\n"
    text += f"📁 Kategoriya: {cat_name}\n"
    text += f"📝 Izoh: {trans.description or '-'}\n"
    text += f"📅 Sana: {trans.date.strftime('%d.%m.%Y %H:%M')}\n"
    
    keyboard = [
        [InlineKeyboardButton("💰 Summani o'zgartirish", callback_data=f"edit:trans_amount:{trans_id}")],
        [InlineKeyboardButton("📁 Kategoriyani o'zgartirish", callback_data=f"edit:trans_cat:{trans_id}")],
        [InlineKeyboardButton("📝 Izohni o'zgartirish", callback_data=f"edit:trans_desc:{trans_id}")],
        [InlineKeyboardButton("⬅️ Orqaga", callback_data="edit:transactions")]
    ]
    
    await query.edit_message_text(
        text,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def handle_edit_trans_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Tranzaksiya tahrirlash callbacklari"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    user_id = update.effective_user.id
    
    if data.startswith("edit:trans_amount:"):
        trans_id = int(data.split(":")[2])
        context.user_data['edit_trans_id'] = trans_id
        
        await query.edit_message_text(
            "💰 *Yangi summani kiriting:*\n\n"
            "_Masalan: 50000 yoki 50k_",
            parse_mode="Markdown"
        )
        return EDIT_TRANS_AMOUNT
    
    elif data.startswith("edit:trans_cat:"):
        trans_id = int(data.split(":")[2])
        trans = get_transaction_by_id(trans_id, user_id)
        context.user_data['edit_trans_id'] = trans_id
        context.user_data['edit_trans_type'] = trans.type
        
        # Kategoriyalar
        categories = INCOME_CATEGORIES if trans.type == "income" else EXPENSE_CATEGORIES
        keyboard = []
        for key, value in categories.items():
            keyboard.append([InlineKeyboardButton(value, callback_data=f"edit:set_cat:{key}")])
        keyboard.append([InlineKeyboardButton("❌ Bekor qilish", callback_data=f"edit:trans:{trans_id}")])
        
        await query.edit_message_text(
            "📁 *Yangi kategoriyani tanlang:*",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return EDIT_TRANS_CATEGORY
    
    elif data.startswith("edit:trans_desc:"):
        trans_id = int(data.split(":")[2])
        context.user_data['edit_trans_id'] = trans_id
        
        await query.edit_message_text(
            "📝 *Yangi izohni kiriting:*\n\n"
            "_Bo'sh qoldirish uchun - yozing_",
            parse_mode="Markdown"
        )
        return EDIT_TRANS_DESC
    
    elif data.startswith("edit:set_cat:"):
        new_cat = data.split(":")[2]
        trans_id = context.user_data.get('edit_trans_id')
        
        if trans_id:
            update_transaction(trans_id, user_id, category=new_cat)
            await query.edit_message_text("✅ Kategoriya yangilandi!")
        
        return ConversationHandler.END
    
    return ConversationHandler.END


async def edit_trans_amount_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Yangi summa kiritilganda"""
    user_id = update.effective_user.id
    trans_id = context.user_data.get('edit_trans_id')
    
    try:
        amount = parse_amount(update.message.text)
        if amount <= 0:
            raise ValueError("Summa musbat bo'lishi kerak")
        
        update_transaction(trans_id, user_id, amount=amount)
        
        await update.message.reply_text(
            f"✅ Summa yangilandi: {amount:,.0f}",
            parse_mode="Markdown"
        )
    except:
        await update.message.reply_text("❌ Noto'g'ri summa. Qaytadan kiriting:")
        return EDIT_TRANS_AMOUNT
    
    return ConversationHandler.END


async def edit_trans_desc_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Yangi izoh kiritilganda"""
    user_id = update.effective_user.id
    trans_id = context.user_data.get('edit_trans_id')
    
    desc = update.message.text.strip()
    if desc == "-":
        desc = None
    
    update_transaction(trans_id, user_id, description=desc)
    
    await update.message.reply_text("✅ Izoh yangilandi!")
    
    return ConversationHandler.END


# ==================== QARZLAR ====================

async def show_debts_for_edit(query, user_id: int):
    """Qarzlarni ko'rsatish"""
    debts = get_debts(user_id, only_active=True)
    
    if not debts:
        keyboard = [[InlineKeyboardButton("⬅️ Orqaga", callback_data="edit:back")]]
        await query.edit_message_text(
            "📭 Faol qarzlar topilmadi",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return
    
    keyboard = []
    for debt in debts[:10]:
        icon = "📤" if debt.type == "given" else "📥"
        currency_symbol = "so'm" if debt.currency == "sum" else "$"
        text = f"{icon} {debt.person_name}: {debt.remaining:,.0f} {currency_symbol}"
        keyboard.append([InlineKeyboardButton(text, callback_data=f"edit:debt:{debt.id}")])
    
    keyboard.append([InlineKeyboardButton("⬅️ Orqaga", callback_data="edit:back")])
    
    await query.edit_message_text(
        "📝 *Qarzlar*\n\n"
        "Tahrirlash uchun birini tanlang:",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def show_debt_edit_options(query, user_id: int, debt_id: int, context):
    """Qarz tahrirlash opsiyalari"""
    debt = get_debt_by_id(debt_id, user_id)
    
    if not debt:
        await query.edit_message_text("❌ Qarz topilmadi")
        return
    
    context.user_data['edit_debt_id'] = debt_id
    
    icon = "📤 Berdim" if debt.type == "given" else "📥 Oldim"
    currency_symbol = "so'm" if debt.currency == "sum" else "$"
    
    text = f"✏️ *Qarzni tahrirlash*\n\n"
    text += f"📌 Tur: {icon}\n"
    text += f"👤 Ism: {debt.person_name}\n"
    text += f"📞 Telefon: {debt.phone or '-'}\n"
    text += f"💰 Summa: {debt.amount:,.0f} {currency_symbol}\n"
    text += f"💳 Qoldiq: {debt.remaining:,.0f} {currency_symbol}\n"
    text += f"📅 Muddat: {debt.due_date.strftime('%d.%m.%Y') if debt.due_date else '-'}\n"
    text += f"📝 Izoh: {debt.description or '-'}\n"
    
    keyboard = [
        [InlineKeyboardButton("👤 Ismni o'zgartirish", callback_data=f"edit:debt_person:{debt_id}")],
        [InlineKeyboardButton("📞 Telefonni o'zgartirish", callback_data=f"edit:debt_phone:{debt_id}")],
        [InlineKeyboardButton("💰 Summani o'zgartirish", callback_data=f"edit:debt_amount:{debt_id}")],
        [InlineKeyboardButton("📅 Muddatni o'zgartirish", callback_data=f"edit:debt_date:{debt_id}")],
        [InlineKeyboardButton("📝 Izohni o'zgartirish", callback_data=f"edit:debt_desc:{debt_id}")],
        [InlineKeyboardButton("⬅️ Orqaga", callback_data="edit:debts")]
    ]
    
    await query.edit_message_text(
        text,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def handle_edit_debt_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Qarz tahrirlash callbacklari"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    
    if data.startswith("edit:debt_person:"):
        debt_id = int(data.split(":")[2])
        context.user_data['edit_debt_id'] = debt_id
        
        await query.edit_message_text(
            "👤 *Yangi ismni kiriting:*",
            parse_mode="Markdown"
        )
        return EDIT_DEBT_PERSON
    
    elif data.startswith("edit:debt_phone:"):
        debt_id = int(data.split(":")[2])
        context.user_data['edit_debt_id'] = debt_id
        
        await query.edit_message_text(
            "📞 *Yangi telefon raqamini kiriting:*\n\n"
            "_Bo'sh qoldirish uchun - yozing_",
            parse_mode="Markdown"
        )
        return EDIT_DEBT_PHONE
    
    elif data.startswith("edit:debt_amount:"):
        debt_id = int(data.split(":")[2])
        context.user_data['edit_debt_id'] = debt_id
        
        await query.edit_message_text(
            "💰 *Yangi summani kiriting:*",
            parse_mode="Markdown"
        )
        return EDIT_DEBT_AMOUNT
    
    elif data.startswith("edit:debt_date:"):
        debt_id = int(data.split(":")[2])
        context.user_data['edit_debt_id'] = debt_id
        
        await query.edit_message_text(
            "📅 *Yangi muddatni kiriting:*\n\n"
            "_Format: KK.OO.YYYY yoki KK.OO\n"
            "Bo'sh qoldirish uchun - yozing_",
            parse_mode="Markdown"
        )
        return EDIT_DEBT_DATE
    
    elif data.startswith("edit:debt_desc:"):
        debt_id = int(data.split(":")[2])
        context.user_data['edit_debt_id'] = debt_id
        
        await query.edit_message_text(
            "📝 *Yangi izohni kiriting:*\n\n"
            "_Bo'sh qoldirish uchun - yozing_",
            parse_mode="Markdown"
        )
        return EDIT_DEBT_DESC
    
    return ConversationHandler.END


async def edit_debt_person_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Yangi ism kiritilganda"""
    user_id = update.effective_user.id
    debt_id = context.user_data.get('edit_debt_id')
    
    name = update.message.text.strip()
    update_debt(debt_id, user_id, person_name=name)
    
    await update.message.reply_text(f"✅ Ism yangilandi: {name}")
    return ConversationHandler.END


async def edit_debt_phone_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Yangi telefon kiritilganda"""
    user_id = update.effective_user.id
    debt_id = context.user_data.get('edit_debt_id')
    
    phone = update.message.text.strip()
    if phone == "-":
        phone = None
    
    update_debt(debt_id, user_id, phone=phone)
    
    await update.message.reply_text("✅ Telefon yangilandi!")
    return ConversationHandler.END


async def edit_debt_amount_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Yangi summa kiritilganda"""
    user_id = update.effective_user.id
    debt_id = context.user_data.get('edit_debt_id')
    
    try:
        amount = parse_amount(update.message.text)
        if amount <= 0:
            raise ValueError()
        
        update_debt(debt_id, user_id, amount=amount)
        await update.message.reply_text(f"✅ Summa yangilandi: {amount:,.0f}")
    except:
        await update.message.reply_text("❌ Noto'g'ri summa. Qaytadan kiriting:")
        return EDIT_DEBT_AMOUNT
    
    return ConversationHandler.END


async def edit_debt_date_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Yangi muddat kiritilganda"""
    user_id = update.effective_user.id
    debt_id = context.user_data.get('edit_debt_id')
    
    text = update.message.text.strip()
    
    if text == "-":
        due_date = None
    else:
        try:
            if len(text.split(".")) == 2:
                due_date = datetime.strptime(text, "%d.%m").replace(year=datetime.now().year).date()
            else:
                due_date = datetime.strptime(text, "%d.%m.%Y").date()
        except:
            await update.message.reply_text("❌ Noto'g'ri format. Masalan: 15.01.2025")
            return EDIT_DEBT_DATE
    
    update_debt(debt_id, user_id, due_date=due_date)
    await update.message.reply_text("✅ Muddat yangilandi!")
    
    return ConversationHandler.END


async def edit_debt_desc_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Yangi izoh kiritilganda"""
    user_id = update.effective_user.id
    debt_id = context.user_data.get('edit_debt_id')
    
    desc = update.message.text.strip()
    if desc == "-":
        desc = None
    
    update_debt(debt_id, user_id, description=desc)
    await update.message.reply_text("✅ Izoh yangilandi!")
    
    return ConversationHandler.END


# ==================== MAQSADLAR ====================

async def show_goals_for_edit(query, user_id: int):
    """Maqsadlarni ko'rsatish"""
    goals = get_user_goals(user_id)
    
    if not goals:
        keyboard = [[InlineKeyboardButton("⬅️ Orqaga", callback_data="edit:back")]]
        await query.edit_message_text(
            "📭 Maqsadlar topilmadi",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return
    
    keyboard = []
    for goal in goals[:10]:
        progress = (goal['current_amount'] / goal['target_amount'] * 100) if goal['target_amount'] > 0 else 0
        text = f"🎯 {goal['name'][:20]} ({progress:.0f}%)"
        keyboard.append([InlineKeyboardButton(text, callback_data=f"edit:goal:{goal['id']}")])
    
    keyboard.append([InlineKeyboardButton("⬅️ Orqaga", callback_data="edit:back")])
    
    await query.edit_message_text(
        "🎯 *Maqsadlar*\n\n"
        "Tahrirlash uchun birini tanlang:",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def show_goal_edit_options(query, user_id: int, goal_id: int, context):
    """Maqsad tahrirlash opsiyalari"""
    goal = get_goal(goal_id)
    
    if not goal:
        await query.edit_message_text("❌ Maqsad topilmadi")
        return
    
    context.user_data['edit_goal_id'] = goal_id
    
    progress = (goal['current_amount'] / goal['target_amount'] * 100) if goal['target_amount'] > 0 else 0
    currency = goal.get('currency', 'sum')
    currency_symbol = "so'm" if currency == "sum" else "$"
    
    text = f"✏️ *Maqsadni tahrirlash*\n\n"
    text += f"🎯 Nomi: {goal['name']}\n"
    text += f"💰 Maqsad: {goal['target_amount']:,.0f} {currency_symbol}\n"
    text += f"💵 Hozirgi: {goal['current_amount']:,.0f} {currency_symbol}\n"
    text += f"📊 Progress: {progress:.1f}%\n"
    
    keyboard = [
        [InlineKeyboardButton("🎯 Nomini o'zgartirish", callback_data=f"edit:goal_name:{goal_id}")],
        [InlineKeyboardButton("💰 Maqsad summasini o'zgartirish", callback_data=f"edit:goal_amount:{goal_id}")],
        [InlineKeyboardButton("⬅️ Orqaga", callback_data="edit:goals")]
    ]
    
    await query.edit_message_text(
        text,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def handle_edit_goal_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Maqsad tahrirlash callbacklari"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    
    if data.startswith("edit:goal_name:"):
        goal_id = int(data.split(":")[2])
        context.user_data['edit_goal_id'] = goal_id
        
        await query.edit_message_text(
            "🎯 *Yangi nomni kiriting:*",
            parse_mode="Markdown"
        )
        return EDIT_GOAL_NAME
    
    elif data.startswith("edit:goal_amount:"):
        goal_id = int(data.split(":")[2])
        context.user_data['edit_goal_id'] = goal_id
        
        await query.edit_message_text(
            "💰 *Yangi maqsad summasini kiriting:*",
            parse_mode="Markdown"
        )
        return EDIT_GOAL_AMOUNT
    
    return ConversationHandler.END


async def edit_goal_name_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Yangi nom kiritilganda"""
    goal_id = context.user_data.get('edit_goal_id')
    
    name = update.message.text.strip()
    update_goal(goal_id, name=name)
    
    await update.message.reply_text(f"✅ Nom yangilandi: {name}")
    return ConversationHandler.END


async def edit_goal_amount_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Yangi maqsad summasi kiritilganda"""
    goal_id = context.user_data.get('edit_goal_id')
    
    try:
        amount = parse_amount(update.message.text)
        if amount <= 0:
            raise ValueError()
        
        update_goal(goal_id, target_amount=amount)
        await update.message.reply_text(f"✅ Maqsad summasi yangilandi: {amount:,.0f}")
    except:
        await update.message.reply_text("❌ Noto'g'ri summa. Qaytadan kiriting:")
        return EDIT_GOAL_AMOUNT
    
    return ConversationHandler.END


def cancel_edit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Tahrirlashni bekor qilish"""
    return ConversationHandler.END
