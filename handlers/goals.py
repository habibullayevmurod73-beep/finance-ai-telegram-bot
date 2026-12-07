"""Aqilli Hisobchi Bot - Maqsadlar (Goals) handler"""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler

from database import (
    get_user_language, create_goal, get_user_goals, 
    get_goal, add_to_goal, delete_goal
)
from keyboards import main_menu_keyboard
from utils import format_money, parse_amount

# States
GOAL_NAME, GOAL_AMOUNT, GOAL_ADD_AMOUNT = range(3)


async def show_goals_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Maqsadlar menyusi"""
    user_id = update.effective_user.id
    lang = get_user_language(user_id)
    
    goals = get_user_goals(user_id, include_completed=True)
    
    text = "🎯 *Pul Yig'ish Maqsadlari*\n\n"
    
    active_goals = [g for g in goals if not g['is_completed']]
    completed_goals = [g for g in goals if g['is_completed']]
    
    if active_goals:
        text += "📊 *Faol maqsadlar:*\n"
        for g in active_goals:
            percent = (g['current_amount'] / g['target_amount'] * 100) if g['target_amount'] > 0 else 0
            
            # Progress bar
            filled = int(percent / 10)
            bar = "█" * min(filled, 10) + "░" * max(0, 10 - filled)
            
            text += f"\n🎯 *{g['name']}*\n"
            text += f"   {format_money(g['current_amount'], g['currency'])} / {format_money(g['target_amount'], g['currency'])}\n"
            text += f"   [{bar}] {percent:.0f}%\n"
    
    if completed_goals:
        text += f"\n\n✅ *Bajarilgan:* {len(completed_goals)} ta maqsad"
    
    if not goals:
        text += "📭 Maqsad yo'q.\n\nBirinchi maqsadingizni yarating!"
    
    keyboard = [
        [InlineKeyboardButton("➕ Yangi maqsad", callback_data="goal:new")],
        [InlineKeyboardButton("📊 Odat kuzatuvi", callback_data="goal:habits")],
    ]
    
    if active_goals:
        keyboard.append([InlineKeyboardButton("💰 Pul qo'shish", callback_data="goal:add")])
    
    keyboard.append([InlineKeyboardButton("🗑 Maqsadni o'chirish", callback_data="goal:delete")])
    
    if update.callback_query:
        await update.callback_query.edit_message_text(
            text, parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    else:
        await update.message.reply_text(
            text, parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )


async def handle_goal_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Maqsad callbacklari"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    lang = get_user_language(user_id)
    data = query.data
    
    if data == "goal:new":
        await query.edit_message_text(
            "🎯 *Yangi maqsad*\n\n"
            "Maqsad nomini kiriting:\n"
            "Masalan: `Yangi telefon` yoki `Sayohat`",
            parse_mode="Markdown"
        )
        return GOAL_NAME
    
    elif data == "goal:add":
        goals = get_user_goals(user_id)
        if not goals:
            await query.edit_message_text("📭 Faol maqsad yo'q!")
            return
        
        keyboard = []
        for g in goals:
            percent = (g['current_amount'] / g['target_amount'] * 100) if g['target_amount'] > 0 else 0
            keyboard.append([InlineKeyboardButton(
                f"🎯 {g['name']} ({percent:.0f}%)", 
                callback_data=f"goal:addto:{g['id']}"
            )])
        keyboard.append([InlineKeyboardButton("⬅️ Orqaga", callback_data="goal:back")])
        
        await query.edit_message_text(
            "💰 *Qaysi maqsadga pul qo'shish?*",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    elif data.startswith("goal:addto:"):
        goal_id = int(data.split(":")[2])
        context.user_data['goal_id'] = goal_id
        goal = get_goal(goal_id)
        
        remaining = goal['target_amount'] - goal['current_amount']
        
        await query.edit_message_text(
            f"💰 *{goal['name']}*\n\n"
            f"Qancha pul qo'shmoqchisiz?\n"
            f"Qoldi: {format_money(remaining, goal['currency'])}\n\n"
            f"Masalan: `500000`",
            parse_mode="Markdown"
        )
        return GOAL_ADD_AMOUNT
    
    elif data == "goal:delete":
        goals = get_user_goals(user_id, include_completed=True)
        if not goals:
            await query.edit_message_text("📭 O'chirish uchun maqsad yo'q!")
            return
        
        keyboard = []
        for g in goals:
            status = "✅" if g['is_completed'] else "🎯"
            keyboard.append([InlineKeyboardButton(
                f"🗑 {status} {g['name']}", 
                callback_data=f"goal:del:{g['id']}"
            )])
        keyboard.append([InlineKeyboardButton("⬅️ Orqaga", callback_data="goal:back")])
        
        await query.edit_message_text(
            "🗑 *Qaysi maqsadni o'chirish?*",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    elif data.startswith("goal:del:"):
        goal_id = int(data.split(":")[2])
        delete_goal(goal_id)
        await query.edit_message_text("✅ Maqsad o'chirildi!")
        await show_goals_menu(update, context)
    
    elif data == "goal:habits":
        from handlers.habits import show_habits_menu
        await show_habits_menu(update, context)
    
    elif data == "goal:back":
        await show_goals_menu(update, context)


async def goal_name_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Maqsad nomi kiritildi"""
    name = update.message.text.strip()
    
    if len(name) < 2:
        await update.message.reply_text("❌ Nom juda qisqa! Kamida 2 belgi kiriting.")
        return GOAL_NAME
    
    context.user_data['goal_name'] = name
    
    await update.message.reply_text(
        f"🎯 *Maqsad:* {name}\n\n"
        "Maqsad summasini kiriting:\n"
        "Masalan: `10000000` yoki `1000 usd`",
        parse_mode="Markdown"
    )
    return GOAL_AMOUNT


async def goal_amount_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Maqsad summasi kiritildi"""
    user_id = update.effective_user.id
    lang = get_user_language(user_id)
    text = update.message.text.strip().lower()
    
    # Parse amount
    currency = 'sum'
    if 'usd' in text or '$' in text:
        currency = 'usd'
        text = text.replace('usd', '').replace('$', '').strip()
    
    try:
        amount = parse_amount(text)
        if amount <= 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text(
            "❌ Noto'g'ri format!\nMasalan: `10000000` yoki `1000 usd`",
            parse_mode="Markdown"
        )
        return GOAL_AMOUNT
    
    name = context.user_data.get('goal_name', 'Maqsad')
    
    goal_id = create_goal(user_id, name, amount, currency)
    
    await update.message.reply_text(
        f"🎉 *Maqsad yaratildi!*\n\n"
        f"🎯 {name}\n"
        f"💰 Maqsad: {format_money(amount, currency)}\n\n"
        f"Endi menyudan pul qo'shishingiz mumkin!",
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(lang)
    )
    
    return ConversationHandler.END


async def goal_add_amount_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Maqsadga pul qo'shildi"""
    user_id = update.effective_user.id
    lang = get_user_language(user_id)
    text = update.message.text.strip()
    
    try:
        amount = parse_amount(text)
        if amount <= 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text(
            "❌ Noto'g'ri format!\nMasalan: `500000`",
            parse_mode="Markdown"
        )
        return GOAL_ADD_AMOUNT
    
    goal_id = context.user_data.get('goal_id')
    result = add_to_goal(goal_id, amount)
    
    if not result:
        await update.message.reply_text("❌ Maqsad topilmadi!")
        return ConversationHandler.END
    
    percent = (result['current_amount'] / result['target_amount'] * 100)
    
    if result['is_completed']:
        await update.message.reply_text(
            f"🎉🎉🎉 *TABRIKLAYMIZ!* 🎉🎉🎉\n\n"
            f"Siz *{result['name']}* maqsadiga erishdingiz!\n\n"
            f"💰 Yig'ildi: {format_money(result['current_amount'], 'sum')}\n\n"
            f"Ajoyib natija! 👏",
            parse_mode="Markdown",
            reply_markup=main_menu_keyboard(lang)
        )
    else:
        remaining = result['target_amount'] - result['current_amount']
        await update.message.reply_text(
            f"✅ *Pul qo'shildi!*\n\n"
            f"🎯 {result['name']}\n"
            f"📊 Progress: {percent:.0f}%\n"
            f"💰 Qoldi: {format_money(remaining, 'sum')}",
            parse_mode="Markdown",
            reply_markup=main_menu_keyboard(lang)
        )
    
    return ConversationHandler.END


async def cancel_goal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Maqsadni bekor qilish"""
    lang = get_user_language(update.effective_user.id)
    await update.message.reply_text(
        "❌ Bekor qilindi",
        reply_markup=main_menu_keyboard(lang)
    )
    return ConversationHandler.END
