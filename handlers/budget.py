"""Aqilli Hisobchi Bot - Budjet handler"""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler

from database import (
    get_user_language, create_budget, get_user_budgets, 
    get_budget, delete_budget, get_monthly_spending
)
from keyboards import main_menu_keyboard
from utils import format_money, parse_amount
from config import EXPENSE_CATEGORIES

# States
BUDGET_AMOUNT = 1


async def show_budget_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Budjet menyusi"""
    user_id = update.effective_user.id
    lang = get_user_language(user_id)
    
    budgets = get_user_budgets(user_id)
    
    text = "💰 *Budjet Rejalashtirish*\n\n"
    
    if budgets:
        text += "📊 *Joriy budjetlar:*\n"
        for b in budgets:
            cat_name = EXPENSE_CATEGORIES.get(b['category'], "Umumiy") if b['category'] else "Umumiy"
            spent = get_monthly_spending(user_id, b['category'])
            spent_amount = spent.get(b['currency'], 0)
            percent = (spent_amount / b['amount'] * 100) if b['amount'] > 0 else 0
            
            # Progress bar
            filled = int(percent / 10)
            bar = "█" * min(filled, 10) + "░" * max(0, 10 - filled)
            
            status = "✅" if percent < 80 else ("⚠️" if percent < 100 else "🔴")
            
            text += f"\n{status} *{cat_name}*\n"
            text += f"   {format_money(spent_amount, b['currency'])} / {format_money(b['amount'], b['currency'])}\n"
            text += f"   [{bar}] {percent:.0f}%\n"
    else:
        text += "📭 Budjet o'rnatilmagan.\n"
    
    text += "\n\n👇 Budjet qo'shish yoki o'zgartirish:"
    
    keyboard = [
        [InlineKeyboardButton("➕ Umumiy budjet", callback_data="budget:set:general")],
        [InlineKeyboardButton("📂 Kategoriya budjet", callback_data="budget:category")],
        [InlineKeyboardButton("🗑 Budjetni o'chirish", callback_data="budget:delete")]
    ]
    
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


async def handle_budget_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Budjet callbacklari"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    lang = get_user_language(user_id)
    data = query.data
    
    if data == "budget:set:general":
        context.user_data['budget_category'] = None
        await query.edit_message_text(
            "💰 *Oylik umumiy budjet*\n\n"
            "Oylik xarajat limitini kiriting:\n"
            "Masalan: `5000000` yoki `500 usd`",
            parse_mode="Markdown"
        )
        return BUDGET_AMOUNT
    
    elif data == "budget:category":
        keyboard = []
        for key, name in EXPENSE_CATEGORIES.items():
            keyboard.append([InlineKeyboardButton(name, callback_data=f"budget:set:{key}")])
        keyboard.append([InlineKeyboardButton("⬅️ Orqaga", callback_data="budget:back")])
        
        await query.edit_message_text(
            "📂 *Kategoriya tanlang:*",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    elif data.startswith("budget:set:"):
        category = data.split(":")[2]
        if category == "general":
            category = None
        context.user_data['budget_category'] = category
        
        cat_name = EXPENSE_CATEGORIES.get(category, "Umumiy") if category else "Umumiy"
        
        await query.edit_message_text(
            f"💰 *{cat_name} uchun budjet*\n\n"
            "Oylik limitni kiriting:\n"
            "Masalan: `2000000` yoki `200 usd`",
            parse_mode="Markdown"
        )
        return BUDGET_AMOUNT
    
    elif data == "budget:delete":
        budgets = get_user_budgets(user_id)
        if not budgets:
            await query.edit_message_text("📭 O'chirish uchun budjet yo'q!")
            return
        
        keyboard = []
        for b in budgets:
            cat_name = EXPENSE_CATEGORIES.get(b['category'], "Umumiy") if b['category'] else "Umumiy"
            keyboard.append([InlineKeyboardButton(
                f"🗑 {cat_name}", 
                callback_data=f"budget:del:{b['id']}"
            )])
        keyboard.append([InlineKeyboardButton("⬅️ Orqaga", callback_data="budget:back")])
        
        await query.edit_message_text(
            "🗑 *Qaysi budjetni o'chirish?*",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    elif data.startswith("budget:del:"):
        budget_id = int(data.split(":")[2])
        delete_budget(budget_id)
        await query.edit_message_text("✅ Budjet o'chirildi!")
        await show_budget_menu(update, context)
    
    elif data == "budget:back":
        await show_budget_menu(update, context)


async def budget_amount_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Budjet summasi kiritildi"""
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
            "❌ Noto'g'ri format!\nMasalan: `5000000` yoki `500 usd`",
            parse_mode="Markdown"
        )
        return BUDGET_AMOUNT
    
    category = context.user_data.get('budget_category')
    
    create_budget(user_id, amount, currency, category)
    
    cat_name = EXPENSE_CATEGORIES.get(category, "Umumiy") if category else "Umumiy"
    
    await update.message.reply_text(
        f"✅ *Budjet saqlandi!*\n\n"
        f"📂 Kategoriya: {cat_name}\n"
        f"💰 Limit: {format_money(amount, currency)}/oy",
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(lang)
    )
    
    return ConversationHandler.END


async def cancel_budget(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Budjetni bekor qilish"""
    lang = get_user_language(update.effective_user.id)
    await update.message.reply_text(
        "❌ Bekor qilindi",
        reply_markup=main_menu_keyboard(lang)
    )
    return ConversationHandler.END
