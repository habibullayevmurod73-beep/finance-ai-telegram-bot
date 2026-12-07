"""Aqilli Hisobchi Bot - Grafik statistikalar handler (Dark Theme)"""

import io
import matplotlib
matplotlib.use('Agg')  # Non-GUI backend for servers
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
from telegram import Update, InputFile
from telegram.ext import ContextTypes

from database import (
    get_total_by_type, get_expenses_by_category, get_total_debts,
    get_transactions, get_user_goals
)
from keyboards import charts_menu_keyboard, reports_menu_keyboard
from utils import get_start_of_month, get_category_name, format_money
from config import EXPENSE_CATEGORIES

# Dark theme ranglar
DARK_BG = '#0f0f23'
CARD_BG = '#1a1a3e'
GREEN = '#00d2a0'
RED = '#ff6b6b'
BLUE = '#4ecdc4'
ORANGE = '#ffa726'
PURPLE = '#ab47bc'
YELLOW = '#ffee58'
WHITE = '#ffffff'
GRAY = '#8e8ea0'
LIGHT_TEXT = '#c5c5d2'
BORDER = '#2a2a4a'
GRID = '#252552'

CHART_COLORS = [GREEN, RED, BLUE, ORANGE, PURPLE, YELLOW,
                '#42a5f5', '#ef5350', '#66bb6a', '#ffa000', '#7e57c2', '#26c6da']

# Matplotlib sozlamalari
plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['axes.unicode_minus'] = False


def _style_axes(ax, title=None):
    """Axes ni dark theme stilida sozlash"""
    ax.set_facecolor(DARK_BG)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color(BORDER)
    ax.spines['bottom'].set_color(BORDER)
    ax.tick_params(colors=GRAY, labelsize=10)
    ax.yaxis.label.set_color(GRAY)
    ax.xaxis.label.set_color(GRAY)
    if title:
        ax.set_title(title, fontsize=14, fontweight='bold', color=WHITE, pad=12)


def _save_dark(fig):
    """Dark tema bilan saqlash"""
    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=150, bbox_inches='tight',
                facecolor=DARK_BG, edgecolor='none', pad_inches=0.4)
    buf.seek(0)
    plt.close(fig)
    return buf


async def show_charts_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Grafiklar menyusini ko'rsatish"""
    query = update.callback_query
    await query.answer()
    
    await query.edit_message_text(
        "📊 *Grafik Statistika*\n\n"
        "Qaysi grafikni ko'rmoqchisiz?",
        parse_mode="Markdown",
        reply_markup=charts_menu_keyboard()
    )


async def handle_chart_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Chart callback handler"""
    query = update.callback_query
    await query.answer("⏳ Grafik tayyorlanmoqda...")
    
    data = query.data
    user_id = update.effective_user.id
    
    if data == "chart:income_expense":
        await send_income_expense_chart(query, user_id)
    
    elif data == "chart:category_pie":
        await send_category_pie_chart(query, user_id)
    
    elif data == "chart:debts":
        await send_debts_chart(query, user_id)
    
    elif data == "chart:monthly_trend":
        await send_monthly_trend_chart(query, user_id)
    
    elif data == "chart:goals":
        await send_goals_chart(query, user_id)
    
    elif data == "chart:back":
        await query.edit_message_text(
            "📊 *Hisobotlar*\n\n"
            "Qaysi hisobotni ko'rmoqchisiz?",
            parse_mode="Markdown",
            reply_markup=reports_menu_keyboard()
        )


async def send_income_expense_chart(query, user_id: int):
    """Kirim/Chiqim bar chart - Dark Theme"""
    month_start = get_start_of_month()
    now = datetime.now()
    
    income_total = get_total_by_type(user_id, "income", month_start, now)
    expense_total = get_total_by_type(user_id, "expense", month_start, now)
    
    income_sum = income_total.get('sum', 0)
    expense_sum = expense_total.get('sum', 0)
    income_usd = income_total.get('usd', 0)
    expense_usd = expense_total.get('usd', 0)
    
    if income_sum == 0 and expense_sum == 0 and income_usd == 0 and expense_usd == 0:
        await query.edit_message_text(
            "📭 Bu oy uchun ma'lumotlar topilmadi",
            reply_markup=charts_menu_keyboard()
        )
        return
    
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    fig.patch.set_facecolor(DARK_BG)
    
    # So'm grafik
    ax1 = axes[0]
    categories = ['Kirim', 'Chiqim']
    values_sum = [income_sum, expense_sum]
    bars1 = ax1.bar(categories, values_sum, color=[GREEN, RED], width=0.5,
                    edgecolor='none', alpha=0.85)
    _style_axes(ax1, "So'mda (UZS)")
    
    for bar, val in zip(bars1, values_sum):
        if val > 0:
            ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + max(values_sum)*0.02,
                    f"{val:,.0f}", ha='center', va='bottom', fontsize=10,
                    color=WHITE, fontweight='bold')
    
    # Dollar grafik
    ax2 = axes[1]
    values_usd = [income_usd, expense_usd]
    bars2 = ax2.bar(categories, values_usd, color=[GREEN, RED], width=0.5,
                    edgecolor='none', alpha=0.85)
    _style_axes(ax2, "Dollarda (USD)")
    
    for bar, val in zip(bars2, values_usd):
        if val > 0:
            ax2.text(bar.get_x() + bar.get_width()/2,
                    bar.get_height() + max(values_usd)*0.02 if max(values_usd) > 0 else 0,
                    f"${val:,.0f}", ha='center', va='bottom', fontsize=10,
                    color=WHITE, fontweight='bold')
    
    balance_sum = income_sum - expense_sum
    balance_usd = income_usd - expense_usd
    
    fig.suptitle(f"📊 Oylik Kirim/Chiqim\n"
                 f"Balans: {balance_sum:+,.0f} so'm | ${balance_usd:+,.0f}", 
                 fontsize=16, fontweight='bold', color=WHITE)
    
    plt.tight_layout()
    buf = _save_dark(fig)
    
    await query.message.reply_photo(
        photo=buf,
        caption=f"📊 *Oylik kirim va chiqimlar*\n"
                f"_{month_start.strftime('%d.%m.%Y')} - {now.strftime('%d.%m.%Y')}_",
        parse_mode="Markdown"
    )
    
    await query.edit_message_text(
        "✅ Grafik yuborildi!\n\n"
        "Boshqa grafik ko'rish uchun tanlang:",
        reply_markup=charts_menu_keyboard()
    )


async def send_category_pie_chart(query, user_id: int):
    """Kategoriya bo'yicha xarajatlar pie chart - Dark Theme"""
    expenses_by_cat = get_expenses_by_category(user_id)
    
    if not expenses_by_cat:
        await query.edit_message_text(
            "📭 Xarajatlar topilmadi",
            reply_markup=charts_menu_keyboard()
        )
        return
    
    sum_expenses = []
    for cat, currencies in expenses_by_cat.items():
        if 'sum' in currencies:
            cat_name = get_category_name(cat, "expense")
            sum_expenses.append((cat_name, currencies['sum']))
    
    if not sum_expenses:
        await query.edit_message_text(
            "📭 So'mdagi xarajatlar topilmadi",
            reply_markup=charts_menu_keyboard()
        )
        return
    
    sum_expenses.sort(key=lambda x: x[1], reverse=True)
    
    fig, ax = plt.subplots(figsize=(10, 8))
    fig.patch.set_facecolor(DARK_BG)
    ax.set_facecolor(DARK_BG)
    
    labels = [item[0] for item in sum_expenses]
    sizes = [item[1] for item in sum_expenses]
    colors = CHART_COLORS[:len(labels)]
    
    wedges, texts, autotexts = ax.pie(
        sizes, labels=labels, 
        autopct=lambda pct: f'{pct:.1f}%\n({pct/100*sum(sizes):,.0f})',
        colors=colors, startangle=90, pctdistance=0.75,
        textprops={'color': LIGHT_TEXT}
    )
    
    for autotext in autotexts:
        autotext.set_fontsize(9)
        autotext.set_color(WHITE)
        autotext.set_fontweight('bold')
    for text in texts:
        text.set_fontsize(10)
        text.set_color(LIGHT_TEXT)
    
    ax.set_title("📊 Kategoriya bo'yicha xarajatlar (So'm)",
                 fontsize=16, fontweight='bold', pad=20, color=WHITE)
    
    total = sum(sizes)
    ax.text(0, -1.3, f"Jami: {total:,.0f} so'm", ha='center', fontsize=12,
            fontweight='bold', color=BLUE)
    
    plt.tight_layout()
    buf = _save_dark(fig)
    
    await query.message.reply_photo(
        photo=buf,
        caption="🥧 *Kategoriya bo'yicha xarajatlar*\n"
                "Barcha vaqt uchun statistika",
        parse_mode="Markdown"
    )
    
    await query.edit_message_text(
        "✅ Grafik yuborildi!\n\n"
        "Boshqa grafik ko'rish uchun tanlang:",
        reply_markup=charts_menu_keyboard()
    )


async def send_debts_chart(query, user_id: int):
    """Qarzlar grafik - Dark Theme"""
    debts = get_total_debts(user_id)
    
    given = debts.get("given", {})
    taken = debts.get("taken", {})
    
    if not given and not taken:
        await query.edit_message_text(
            "📭 Qarzlar topilmadi",
            reply_markup=charts_menu_keyboard()
        )
        return
    
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    fig.patch.set_facecolor(DARK_BG)
    
    # So'm qarzlar
    ax1 = axes[0]
    given_sum = given.get('sum', 0)
    taken_sum = taken.get('sum', 0)
    
    categories = ['Berdim\n📤', 'Oldim\n📥']
    values = [given_sum, taken_sum]
    colors = [BLUE, ORANGE]
    
    bars = ax1.bar(categories, values, color=colors, width=0.5,
                   edgecolor='none', alpha=0.85)
    _style_axes(ax1, "Qarzlar (So'm)")
    
    for bar, val in zip(bars, values):
        if val > 0:
            ax1.text(bar.get_x() + bar.get_width()/2,
                    bar.get_height() + max(values)*0.02 if max(values) > 0 else 0,
                    f"{val:,.0f}", ha='center', va='bottom', fontsize=10,
                    fontweight='bold', color=WHITE)
    
    # Dollar qarzlar
    ax2 = axes[1]
    given_usd = given.get('usd', 0)
    taken_usd = taken.get('usd', 0)
    values_usd = [given_usd, taken_usd]
    
    bars2 = ax2.bar(categories, values_usd, color=colors, width=0.5,
                    edgecolor='none', alpha=0.85)
    _style_axes(ax2, "Qarzlar (Dollar)")
    
    for bar, val in zip(bars2, values_usd):
        if val > 0:
            ax2.text(bar.get_x() + bar.get_width()/2,
                    bar.get_height() + max(values_usd)*0.02 if max(values_usd) > 0 else 0,
                    f"${val:,.0f}", ha='center', va='bottom', fontsize=10,
                    fontweight='bold', color=WHITE)
    
    balance_sum = given_sum - taken_sum
    balance_usd = given_usd - taken_usd
    balance_text = f"Balans: {balance_sum:+,.0f} so'm | ${balance_usd:+,.0f}"
    fig.suptitle(f"📝 Qarzlar holati\n{balance_text}",
                 fontsize=16, fontweight='bold', color=WHITE)
    
    plt.tight_layout()
    buf = _save_dark(fig)
    
    await query.message.reply_photo(
        photo=buf,
        caption="💵 *Qarzlar statistikasi*\n"
                "📤 Berdim - sizdan olgan qarzlar\n"
                "📥 Oldim - siz olgan qarzlar",
        parse_mode="Markdown"
    )
    
    await query.edit_message_text(
        "✅ Grafik yuborildi!\n\n"
        "Boshqa grafik ko'rish uchun tanlang:",
        reply_markup=charts_menu_keyboard()
    )


async def send_monthly_trend_chart(query, user_id: int):
    """So'nggi oylar trend grafik - Dark Theme"""
    now = datetime.now()
    months_data = []
    
    for i in range(5, -1, -1):
        month_date = now.replace(day=1) - timedelta(days=i*30)
        month_start = month_date.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        if month_start.month == 12:
            next_month = month_start.replace(year=month_start.year + 1, month=1)
        else:
            next_month = month_start.replace(month=month_start.month + 1)
        
        income = get_total_by_type(user_id, "income", month_start, next_month)
        expense = get_total_by_type(user_id, "expense", month_start, next_month)
        
        months_data.append({
            'month': month_start.strftime('%b'),
            'income': income.get('sum', 0),
            'expense': expense.get('sum', 0)
        })
    
    fig, ax = plt.subplots(figsize=(12, 6))
    fig.patch.set_facecolor(DARK_BG)
    _style_axes(ax, "📈 Oylik trend (So'nggi 6 oy)")
    
    months = [d['month'] for d in months_data]
    incomes = [d['income'] for d in months_data]
    expenses = [d['expense'] for d in months_data]
    
    x = range(len(months))
    width = 0.35
    
    bars1 = ax.bar([i - width/2 for i in x], incomes, width, label='Kirim 💵',
                   color=GREEN, edgecolor='none', alpha=0.85)
    bars2 = ax.bar([i + width/2 for i in x], expenses, width, label='Chiqim 💸',
                   color=RED, edgecolor='none', alpha=0.85)
    
    # Trend chiziq
    balances = [inc - exp for inc, exp in zip(incomes, expenses)]
    ax2 = ax.twinx()
    ax2.plot(x, balances, 'o-', color=BLUE, linewidth=2.5, markersize=8,
             label='Balans', zorder=5)
    ax2.axhline(y=0, color=GRAY, linestyle='--', alpha=0.3)
    ax2.set_ylabel('Balans', color=BLUE)
    ax2.spines['top'].set_visible(False)
    ax2.spines['right'].set_color(BORDER)
    ax2.spines['left'].set_color(BORDER)
    ax2.spines['bottom'].set_color(BORDER)
    ax2.tick_params(colors=GRAY)
    
    ax.set_xlabel('Oylar')
    ax.set_ylabel("Summa (so'm)")
    ax.set_xticks(x)
    ax.set_xticklabels(months)
    
    leg1 = ax.legend(loc='upper left', frameon=False, labelcolor=LIGHT_TEXT)
    leg2 = ax2.legend(loc='upper right', frameon=False, labelcolor=LIGHT_TEXT)
    
    # Grid
    ax.yaxis.grid(True, linestyle='--', alpha=0.15, color=GRAY)
    ax.set_axisbelow(True)
    
    plt.tight_layout()
    buf = _save_dark(fig)
    
    await query.message.reply_photo(
        photo=buf,
        caption="📈 *Oylik trend*\n"
                "So'nggi 6 oylik kirim/chiqim dinamikasi",
        parse_mode="Markdown"
    )
    
    await query.edit_message_text(
        "✅ Grafik yuborildi!\n\n"
        "Boshqa grafik ko'rish uchun tanlang:",
        reply_markup=charts_menu_keyboard()
    )


async def send_goals_chart(query, user_id: int):
    """Maqsadlar progress grafik - Dark Theme"""
    goals = get_user_goals(user_id)
    
    if not goals:
        await query.edit_message_text(
            "📭 Maqsadlar topilmadi\n\n"
            "🎯 Maqsadlar bo'limidan yangi maqsad qo'shing!",
            reply_markup=charts_menu_keyboard()
        )
        return
    
    fig, ax = plt.subplots(figsize=(10, max(3, len(goals) * 0.8)))
    fig.patch.set_facecolor(DARK_BG)
    _style_axes(ax, "🎯 Maqsadlar progressi")
    
    names = []
    progress_values = []
    target_values = []
    colors = []
    
    for goal in goals[:10]:
        name = goal[1][:20] + '...' if len(goal[1]) > 20 else goal[1]
        names.append(name)
        current = goal[3]
        target = goal[2]
        progress = min((current / target * 100) if target > 0 else 0, 100)
        progress_values.append(progress)
        target_values.append(100)
        
        if progress >= 100:
            colors.append(GREEN)
        elif progress >= 50:
            colors.append(YELLOW)
        else:
            colors.append(RED)
    
    y_pos = range(len(names))
    
    # Background bar
    ax.barh(y_pos, target_values, color=GRID, height=0.6, edgecolor='none')
    
    # Progress bar
    bars = ax.barh(y_pos, progress_values, color=colors, height=0.6,
                   edgecolor='none', alpha=0.85)
    
    for i, (bar, progress) in enumerate(zip(bars, progress_values)):
        ax.text(bar.get_width() + 2, bar.get_y() + bar.get_height()/2,
               f'{progress:.1f}%', va='center', fontsize=10,
               fontweight='bold', color=WHITE)
    
    ax.set_yticks(y_pos)
    ax.set_yticklabels(names)
    ax.set_xlabel('Progress (%)')
    ax.set_xlim(0, 110)
    
    ax.xaxis.grid(True, linestyle='--', alpha=0.15, color=GRAY)
    ax.set_axisbelow(True)
    
    plt.tight_layout()
    buf = _save_dark(fig)
    
    await query.message.reply_photo(
        photo=buf,
        caption="🎯 *Maqsadlar progressi*\n"
                f"Jami: {len(goals)} ta maqsad",
        parse_mode="Markdown"
    )
    
    await query.edit_message_text(
        "✅ Grafik yuborildi!\n\n"
        "Boshqa grafik ko'rish uchun tanlang:",
        reply_markup=charts_menu_keyboard()
    )
