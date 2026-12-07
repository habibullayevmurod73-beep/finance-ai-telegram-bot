"""Aqilli Hisobchi Bot - Eslatmalar handler"""

from datetime import date, datetime, timedelta
import logging
from telegram import Bot
from telegram.ext import ContextTypes

from database import (
    get_upcoming_debt_reminders, get_user_budgets, 
    get_monthly_spending, get_monthly_summary, get_all_users
)
from utils import format_money
from config import EXPENSE_CATEGORIES


async def send_debt_reminders(bot: Bot):
    """Qarz eslatmalarini yuborish (har kuni)"""
    debts = get_upcoming_debt_reminders(days=3)
    
    for debt in debts:
        try:
            days_left = (date.fromisoformat(debt['due_date'][:10]) - date.today()).days
            
            if days_left <= 0:
                emoji = "🔴"
                urgency = "BUGUN!"
            elif days_left == 1:
                emoji = "🟠"
                urgency = "ERTAGA!"
            else:
                emoji = "🟡"
                urgency = f"{days_left} kun qoldi"
            
            if debt['type'] == 'given':
                debt_type = "📤 Siz bergan qarz — qaytarilishini eslating"
            else:
                debt_type = "📥 Siz olgan qarz — qaytarish vaqti yaqin"
            
            text = (
                f"{emoji} *Qarz eslatmasi!*\n\n"
                f"👤 {debt['person_name']}\n"
                f"💰 {format_money(debt['remaining'], debt['currency'])}\n"
                f"📅 Muddat: {debt['due_date'][:10]}\n"
                f"⏰ *{urgency}*\n\n"
                f"{debt_type}"
            )
            
            await bot.send_message(
                chat_id=debt['user_id'],
                text=text,
                parse_mode="Markdown"
            )
        except Exception as e:
            logging.getLogger(__name__).warning("Qarz eslatma xatosi: %s", e)


async def send_budget_warnings(bot: Bot):
    """Budjet ogohlantirishlarini yuborish"""
    from database import get_connection
    
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT user_id FROM budgets")
        users = [row['user_id'] for row in cursor.fetchall()]
    
    for user_id in users:
        budgets = get_user_budgets(user_id)
        
        warnings = []
        for b in budgets:
            spent = get_monthly_spending(user_id, b['category'])
            spent_amount = spent.get(b['currency'], 0)
            percent = (spent_amount / b['amount'] * 100) if b['amount'] > 0 else 0
            
            if percent >= 100:
                cat_name = EXPENSE_CATEGORIES.get(b['category'], "Umumiy") if b['category'] else "Umumiy"
                warnings.append(f"🔴 *{cat_name}*: {percent:.0f}% - Limit oshdi!")
            elif percent >= 80:
                cat_name = EXPENSE_CATEGORIES.get(b['category'], "Umumiy") if b['category'] else "Umumiy"
                warnings.append(f"🟠 *{cat_name}*: {percent:.0f}% - Limitga yaqin!")
        
        if warnings:
            try:
                text = "⚠️ *Budjet ogohlantirish!*\n\n" + "\n".join(warnings)
                await bot.send_message(
                    chat_id=user_id,
                    text=text,
                    parse_mode="Markdown"
                )
            except Exception as e:
                logging.getLogger(__name__).warning("Budjet ogohlantirish xatosi: %s", e)


async def send_weekly_summary(bot: Bot, user_id: int):
    """Haftalik hisobot yuborish"""
    summary = get_monthly_summary(user_id)
    
    income_sum = summary['income'].get('sum', 0)
    income_usd = summary['income'].get('usd', 0)
    expense_sum = summary['expense'].get('sum', 0)
    expense_usd = summary['expense'].get('usd', 0)
    
    balance_sum = income_sum - expense_sum
    balance_usd = income_usd - expense_usd
    
    # Daromad/xarajat nisbati
    if expense_sum > 0 and income_sum > 0:
        ratio = (expense_sum / income_sum) * 100
        if ratio > 100:
            advice = "🔴 Xarajatlar daromaddan oshib ketdi! Ehtiyot bo'ling."
        elif ratio > 80:
            advice = "🟠 Xarajatlar daromadning 80% dan oshdi. Tejashga harakat qiling."
        elif ratio > 50:
            advice = "🟡 O'rtacha sarflamalar. Davom eting!"
        else:
            advice = "🟢 Ajoyib! Siz yaxshi tejayapsiz!"
    else:
        advice = "ℹ️ Daromad yoki xarajat ma'lumotlari kam."
        ratio = 0
    
    text = (
        f"📊 *Oylik Hisobot*\n\n"
        f"💵 *Daromad:*\n"
        f"   {format_money(income_sum, 'sum')}\n"
        f"   {format_money(income_usd, 'usd')}\n\n"
        f"💸 *Xarajat:*\n"
        f"   {format_money(expense_sum, 'sum')}\n"
        f"   {format_money(expense_usd, 'usd')}\n\n"
        f"💰 *Balans:*\n"
        f"   {format_money(balance_sum, 'sum')}\n"
        f"   {format_money(balance_usd, 'usd')}\n\n"
        f"📈 *Sarflash nisbati:* {ratio:.0f}%\n\n"
        f"{advice}"
    )
    
    try:
        await bot.send_message(
            chat_id=user_id,
            text=text,
            parse_mode="Markdown"
        )
    except Exception as e:
        print(f"Haftalik hisobot xatosi: {e}")


async def check_and_send_reminders(context: ContextTypes.DEFAULT_TYPE):
    """Barcha eslatmalarni tekshirish va yuborish (scheduled)"""
    bot = context.bot
    
    # Qarz eslatmalari
    await send_debt_reminders(bot)
    
    # Budjet ogohlantirishlari
    await send_budget_warnings(bot)


async def send_daily_summary_to_all(context: ContextTypes.DEFAULT_TYPE):
    """Barcha faol foydalanuvchilarga kunlik hisobot"""
    # Bu funksiya juda ko'p xabar yuborishi mumkin,
    # shuning uchun faqat so'rov bo'yicha ishlatiladi
    pass
