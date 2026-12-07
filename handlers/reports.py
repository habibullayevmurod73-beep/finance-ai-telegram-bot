"""Aqilli Hisobchi Bot - Hisobotlar handler (rasm ko'rinishda)"""

import logging
from datetime import datetime
from telegram import Update
from telegram.ext import ContextTypes

from database import (
    get_transactions, get_total_by_type, get_expenses_by_category,
    get_total_debts, get_overdue_debts
)
from keyboards import reports_menu_keyboard, main_menu_keyboard
from utils import (
    format_money, format_date, get_category_name,
    get_start_of_day, get_end_of_day, get_start_of_week, get_start_of_month,
    get_progress_bar
)
from config import EXPENSE_CATEGORIES
from handlers.report_images import (
    generate_daily_report_image, generate_weekly_report_image,
    generate_monthly_report_image, generate_overall_stats_image,
    generate_category_report_image
)

logger = logging.getLogger(__name__)


async def show_reports_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Hisobotlar menyusini ko'rsatish"""
    await update.message.reply_text(
        "📊 *Hisobotlar*\n\n"
        "Qaysi hisobotni ko'rmoqchisiz?",
        parse_mode="Markdown",
        reply_markup=reports_menu_keyboard()
    )


async def handle_report_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Hisobot callback"""
    query = update.callback_query
    await query.answer("⏳ Hisobot tayyorlanmoqda...")
    
    data = query.data
    user_id = update.effective_user.id
    
    if data == "report:today":
        await show_daily_report(query, user_id)
    
    elif data == "report:week":
        await show_weekly_report(query, user_id)
    
    elif data == "report:month":
        await show_monthly_report(query, user_id)
    
    elif data == "report:all":
        await show_overall_stats(query, user_id)
    
    elif data == "report:category":
        await show_category_report(query, user_id)
    
    elif data == "report:charts":
        # Grafiklar menyusiga o'tish
        from keyboards import charts_menu_keyboard
        await query.edit_message_text(
            "📊 *Grafik Statistika*\n\n"
            "Qaysi grafikni ko'rmoqchisiz?",
            parse_mode="Markdown",
            reply_markup=charts_menu_keyboard()
        )


async def show_daily_report(query, user_id: int):
    """Kunlik hisobot - rasm ko'rinishda"""
    today_start = get_start_of_day()
    today_end = get_end_of_day()
    
    income_total = get_total_by_type(user_id, "income", today_start, today_end)
    expense_total = get_total_by_type(user_id, "expense", today_start, today_end)
    transactions = get_transactions(user_id, start_date=today_start, end_date=today_end)
    
    try:
        buf = generate_daily_report_image(income_total, expense_total, transactions)
        
        await query.message.reply_photo(
            photo=buf,
            caption=f"📅 *Bugungi hisobot*\n"
                    f"_{format_date(datetime.now())}_\n"
                    f"Jami: {len(transactions)} ta operatsiya",
            parse_mode="Markdown"
        )
        
        await query.edit_message_text(
            "✅ Hisobot yuborildi!\n\n"
            "Boshqa hisobotni ko'rish uchun tanlang:",
            reply_markup=reports_menu_keyboard()
        )
    except Exception as e:
        logger.error(f"Kunlik hisobot rasm xatosi: {e}")
        # Text fallback
        await _show_daily_text(query, user_id, income_total, expense_total, transactions)


async def show_weekly_report(query, user_id: int):
    """Haftalik hisobot - rasm ko'rinishda"""
    week_start = get_start_of_week()
    now = datetime.now()
    
    income_total = get_total_by_type(user_id, "income", week_start, now)
    expense_total = get_total_by_type(user_id, "expense", week_start, now)
    expenses_by_cat = get_expenses_by_category(user_id, week_start, now)
    
    try:
        buf = generate_weekly_report_image(income_total, expense_total, expenses_by_cat, week_start, now)
        
        await query.message.reply_photo(
            photo=buf,
            caption=f"📅 *Haftalik hisobot*\n"
                    f"_{format_date(week_start)} - {format_date(now)}_",
            parse_mode="Markdown"
        )
        
        await query.edit_message_text(
            "✅ Hisobot yuborildi!\n\n"
            "Boshqa hisobotni ko'rish uchun tanlang:",
            reply_markup=reports_menu_keyboard()
        )
    except Exception as e:
        logger.error(f"Haftalik hisobot rasm xatosi: {e}")
        await _show_weekly_text(query, user_id, income_total, expense_total, expenses_by_cat, week_start, now)


async def show_monthly_report(query, user_id: int):
    """Oylik hisobot - rasm ko'rinishda"""
    month_start = get_start_of_month()
    now = datetime.now()
    
    income_total = get_total_by_type(user_id, "income", month_start, now)
    expense_total = get_total_by_type(user_id, "expense", month_start, now)
    expenses_by_cat = get_expenses_by_category(user_id, month_start, now)
    transactions = get_transactions(user_id, start_date=month_start, end_date=now)
    income_count = len([t for t in transactions if t.is_income()])
    expense_count = len([t for t in transactions if t.is_expense()])
    
    try:
        buf = generate_monthly_report_image(
            income_total, expense_total, expenses_by_cat,
            income_count, expense_count, month_start, now
        )
        
        await query.message.reply_photo(
            photo=buf,
            caption=f"📅 *Oylik hisobot*\n"
                    f"_{format_date(month_start)} - {format_date(now)}_\n"
                    f"Jami: {income_count + expense_count} ta operatsiya",
            parse_mode="Markdown"
        )
        
        await query.edit_message_text(
            "✅ Hisobot yuborildi!\n\n"
            "Boshqa hisobotni ko'rish uchun tanlang:",
            reply_markup=reports_menu_keyboard()
        )
    except Exception as e:
        logger.error(f"Oylik hisobot rasm xatosi: {e}")
        await _show_monthly_text(query, user_id, income_total, expense_total, expenses_by_cat,
                                  income_count, expense_count, month_start, now)


async def show_overall_stats(query, user_id: int):
    """Umumiy statistika - rasm ko'rinishda"""
    income_total = get_total_by_type(user_id, "income")
    expense_total = get_total_by_type(user_id, "expense")
    debts = get_total_debts(user_id)
    overdue = get_overdue_debts(user_id)
    all_transactions = get_transactions(user_id)
    
    try:
        buf = generate_overall_stats_image(
            income_total, expense_total, debts, overdue, len(all_transactions)
        )
        
        await query.message.reply_photo(
            photo=buf,
            caption="📈 *Umumiy statistika*\n"
                    f"Jami: {len(all_transactions)} ta operatsiya",
            parse_mode="Markdown"
        )
        
        await query.edit_message_text(
            "✅ Hisobot yuborildi!\n\n"
            "Boshqa hisobotni ko'rish uchun tanlang:",
            reply_markup=reports_menu_keyboard()
        )
    except Exception as e:
        logger.error(f"Umumiy statistika rasm xatosi: {e}")
        await _show_overall_text(query, user_id, income_total, expense_total, debts, overdue, all_transactions)


async def show_category_report(query, user_id: int):
    """Kategoriya bo'yicha hisobot - rasm ko'rinishda"""
    expenses_by_cat = get_expenses_by_category(user_id)
    
    if not expenses_by_cat:
        await query.edit_message_text(
            "📭 Xarajatlar topilmadi",
            reply_markup=reports_menu_keyboard()
        )
        return
    
    try:
        buf = generate_category_report_image(expenses_by_cat)
        
        await query.message.reply_photo(
            photo=buf,
            caption="📊 *Kategoriya bo'yicha xarajatlar*\n"
                    "Barcha vaqt uchun statistika",
            parse_mode="Markdown"
        )
        
        await query.edit_message_text(
            "✅ Hisobot yuborildi!\n\n"
            "Boshqa hisobotni ko'rish uchun tanlang:",
            reply_markup=reports_menu_keyboard()
        )
    except Exception as e:
        logger.error(f"Kategoriya hisobot rasm xatosi: {e}")
        await _show_category_text(query, user_id, expenses_by_cat)


# ==================== TEXT FALLBACK FUNKSIYALARI ====================

async def _show_daily_text(query, user_id, income_total, expense_total, transactions):
    """Kunlik hisobot - text fallback"""
    text = f"📅 *Bugungi hisobot*\n"
    text += f"_{format_date(datetime.now())}_\n\n"
    
    text += "💵 *Kirimlar:*\n"
    if income_total:
        for currency, amount in income_total.items():
            text += f"   {format_money(amount, currency)}\n"
    else:
        text += "   _yo'q_\n"
    
    text += "\n💸 *Chiqimlar:*\n"
    if expense_total:
        for currency, amount in expense_total.items():
            text += f"   {format_money(amount, currency)}\n"
    else:
        text += "   _yo'q_\n"
    
    income_sum = income_total.get('sum', 0)
    expense_sum = expense_total.get('sum', 0)
    balance_sum = income_sum - expense_sum
    text += "\n📊 *Balans:*\n"
    if income_sum or expense_sum:
        sign = "+" if balance_sum >= 0 else ""
        text += f"   {sign}{format_money(balance_sum, 'sum')}\n"
    
    text += f"\n📝 Jami operatsiyalar: {len(transactions)} ta"
    
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=reports_menu_keyboard())


async def _show_weekly_text(query, user_id, income_total, expense_total, expenses_by_cat, week_start, now):
    """Haftalik hisobot - text fallback"""
    text = f"📅 *Haftalik hisobot*\n"
    text += f"_{format_date(week_start)} - {format_date(now)}_\n\n"
    
    text += "💵 *Kirimlar:*\n"
    if income_total:
        for currency, amount in income_total.items():
            text += f"   {format_money(amount, currency)}\n"
    else:
        text += "   _yo'q_\n"
    
    text += "\n💸 *Chiqimlar:*\n"
    if expense_total:
        for currency, amount in expense_total.items():
            text += f"   {format_money(amount, currency)}\n"
    else:
        text += "   _yo'q_\n"
    
    if expenses_by_cat:
        text += "\n📊 *Xarajatlar (kategoriya):*\n"
        sum_expenses = []
        for cat, currencies in expenses_by_cat.items():
            if 'sum' in currencies:
                sum_expenses.append((cat, currencies['sum']))
        sum_expenses.sort(key=lambda x: x[1], reverse=True)
        total_sum = expense_total.get('sum', 1)
        for cat, amount in sum_expenses[:5]:
            cat_name = get_category_name(cat, "expense")
            percentage = (amount / total_sum * 100) if total_sum else 0
            bar = get_progress_bar(amount, total_sum, 8)
            text += f"{cat_name}\n   {bar} {percentage:.0f}%\n"
    
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=reports_menu_keyboard())


async def _show_monthly_text(query, user_id, income_total, expense_total, expenses_by_cat,
                              income_count, expense_count, month_start, now):
    """Oylik hisobot - text fallback"""
    text = f"📅 *Oylik hisobot*\n"
    text += f"_{format_date(month_start)} - {format_date(now)}_\n\n"
    
    text += "💵 *Kirimlar:*\n"
    if income_total:
        for currency, amount in income_total.items():
            text += f"   {format_money(amount, currency)}\n"
        text += f"   _({income_count} ta operatsiya)_\n"
    else:
        text += "   _yo'q_\n"
    
    text += "\n💸 *Chiqimlar:*\n"
    if expense_total:
        for currency, amount in expense_total.items():
            text += f"   {format_money(amount, currency)}\n"
        text += f"   _({expense_count} ta operatsiya)_\n"
    else:
        text += "   _yo'q_\n"
    
    income_sum = income_total.get('sum', 0)
    expense_sum = expense_total.get('sum', 0)
    balance_sum = income_sum - expense_sum
    sign = "+" if balance_sum >= 0 else ""
    emoji = "📈" if balance_sum >= 0 else "📉"
    text += f"\n📊 *Oylik balans:*\n   {emoji} {sign}{format_money(balance_sum, 'sum')}\n"
    
    if expenses_by_cat:
        text += "\n🏆 *Top xarajatlar:*\n"
        sum_expenses = []
        for cat, currencies in expenses_by_cat.items():
            if 'sum' in currencies:
                sum_expenses.append((cat, currencies['sum']))
        sum_expenses.sort(key=lambda x: x[1], reverse=True)
        for i, (cat, amount) in enumerate(sum_expenses[:3], 1):
            cat_name = get_category_name(cat, "expense")
            text += f"   {i}. {cat_name}: {format_money(amount, 'sum')}\n"
    
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=reports_menu_keyboard())


async def _show_overall_text(query, user_id, income_total, expense_total, debts, overdue, all_transactions):
    """Umumiy statistika - text fallback"""
    text = "📈 *Umumiy statistika*\n\n"
    
    text += "💵 *Jami kirimlar:*\n"
    if income_total:
        for currency, amount in income_total.items():
            text += f"   {format_money(amount, currency)}\n"
    else:
        text += "   _yo'q_\n"
    
    text += "\n💸 *Jami chiqimlar:*\n"
    if expense_total:
        for currency, amount in expense_total.items():
            text += f"   {format_money(amount, currency)}\n"
    else:
        text += "   _yo'q_\n"
    
    text += "\n📊 *Umumiy balans:*\n"
    for currency in set(list(income_total.keys()) + list(expense_total.keys())):
        inc = income_total.get(currency, 0)
        exp = expense_total.get(currency, 0)
        balance = inc - exp
        sign = "+" if balance >= 0 else ""
        emoji = "📈" if balance >= 0 else "📉"
        text += f"   {emoji} {sign}{format_money(balance, currency)}\n"
    
    text += "\n📝 *Qarzlar:*\n"
    given = debts.get("given", {})
    taken = debts.get("taken", {})
    
    if given:
        text += "   📤 Berdim: "
        text += ", ".join(format_money(a, c) for c, a in given.items())
        text += "\n"
    if taken:
        text += "   📥 Oldim: "
        text += ", ".join(format_money(a, c) for c, a in taken.items())
        text += "\n"
    if overdue:
        text += f"   ⚠️ Muddati o'tgan: {len(overdue)} ta\n"
    if not given and not taken:
        text += "   _yo'q_\n"
    
    text += f"\n📋 *Jami operatsiyalar:* {len(all_transactions)} ta"
    
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=reports_menu_keyboard())


async def _show_category_text(query, user_id, expenses_by_cat):
    """Kategoriya bo'yicha hisobot - text fallback"""
    text = "📊 *Kategoriya bo'yicha xarajatlar*\n\n"
    
    sum_total = 0
    sum_expenses = []
    for cat, currencies in expenses_by_cat.items():
        if 'sum' in currencies:
            sum_expenses.append((cat, currencies['sum']))
            sum_total += currencies['sum']
    
    if sum_expenses:
        text += "🇺🇿 *So'mda:*\n"
        sum_expenses.sort(key=lambda x: x[1], reverse=True)
        for cat, amount in sum_expenses:
            cat_name = get_category_name(cat, "expense")
            percentage = (amount / sum_total * 100) if sum_total else 0
            bar = get_progress_bar(amount, sum_total, 8)
            text += f"\n{cat_name}\n{bar} {format_money(amount, 'sum')} ({percentage:.1f}%)\n"
        text += f"\n*Jami:* {format_money(sum_total, 'sum')}\n"
    
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=reports_menu_keyboard())
