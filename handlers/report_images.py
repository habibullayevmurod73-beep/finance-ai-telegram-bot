"""Aqilli Hisobchi Bot - Hisobotlar uchun rasm generatsiya (v2 - fixed spacing)"""

import io
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch
from datetime import datetime

from utils import format_money, get_category_name
from config import EXPENSE_CATEGORIES


# ==================== DIZAYN TIZIMI ====================

COLORS = {
    'bg_dark': '#0f0f23',
    'bg_card': '#1a1a3e',
    'accent_green': '#00d2a0',
    'accent_red': '#ff6b6b',
    'accent_blue': '#4ecdc4',
    'accent_orange': '#ffa726',
    'accent_purple': '#ab47bc',
    'text_white': '#ffffff',
    'text_gray': '#8e8ea0',
    'text_light': '#c5c5d2',
    'border': '#2a2a4a',
}

CATEGORY_COLORS = [
    '#00d2a0', '#ff6b6b', '#4ecdc4', '#ffa726',
    '#ab47bc', '#ffee58', '#42a5f5', '#ef5350',
    '#66bb6a', '#ffa000', '#7e57c2', '#26c6da'
]

plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['axes.unicode_minus'] = False


def _save_figure(fig):
    """Figurani buffer ga saqlash"""
    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=150, bbox_inches='tight',
                facecolor=fig.get_facecolor(), edgecolor='none',
                pad_inches=0.3)
    buf.seek(0)
    plt.close(fig)
    return buf


def _style_chart_ax(ax, title=None):
    """Chart axes ni stilizatsiya qilish"""
    ax.set_facecolor(COLORS['bg_dark'])
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color(COLORS['border'])
    ax.spines['bottom'].set_color(COLORS['border'])
    ax.tick_params(colors=COLORS['text_gray'], labelsize=9)
    if title:
        ax.set_title(title, fontsize=11, color=COLORS['text_light'],
                     fontweight='bold', pad=8)


# ==================== HISOBOT RASMLARI ====================


def generate_daily_report_image(income_total, expense_total, transactions):
    """Kunlik hisobot rasmi"""
    # Tranzaksiyalar soniga qarab balandlikni hisoblash
    num_trans = min(len(transactions), 8)
    fig_h = 6.5 + num_trans * 0.35
    
    fig = plt.figure(figsize=(11, fig_h))
    fig.patch.set_facecolor(COLORS['bg_dark'])
    
    income_sum = income_total.get('sum', 0)
    income_usd = income_total.get('usd', 0)
    expense_sum = expense_total.get('sum', 0)
    expense_usd = expense_total.get('usd', 0)
    balance_sum = income_sum - expense_sum
    balance_usd = income_usd - expense_usd

    # ---- HEADER ----
    fig.text(0.05, 0.96, "📅  Kunlik Hisobot",
             fontsize=20, color=COLORS['text_white'], fontweight='bold',
             va='top', transform=fig.transFigure)
    fig.text(0.05, 0.92, datetime.now().strftime("%d.%m.%Y, %A"),
             fontsize=11, color=COLORS['text_gray'],
             va='top', transform=fig.transFigure)

    # ---- 3 TA SUMMARY CARD ---- (gridspec yo'q, alohida axes)
    card_top = 0.82
    card_h = 0.08
    card_data = [
        ("💵 KIRIM", format_money(income_sum, 'sum'),
         format_money(income_usd, 'usd') if income_usd else "", COLORS['accent_green']),
        ("💸 CHIQIM", format_money(expense_sum, 'sum'),
         format_money(expense_usd, 'usd') if expense_usd else "", COLORS['accent_red']),
        ("📊 BALANS", f"{'+'if balance_sum>=0 else ''}{format_money(balance_sum, 'sum')}",
         f"{'+'if balance_usd>=0 else ''}{format_money(balance_usd, 'usd')}" if (income_usd or expense_usd) else "",
         COLORS['accent_green'] if balance_sum >= 0 else COLORS['accent_red']),
    ]

    for i, (label, value, sub, color) in enumerate(card_data):
        left = 0.05 + i * 0.315
        ax_card = fig.add_axes([left, card_top, 0.28, card_h])
        ax_card.set_facecolor(COLORS['bg_card'])
        ax_card.set_xlim(0, 1)
        ax_card.set_ylim(0, 1)
        ax_card.axis('off')
        # rang chizig'i
        ax_card.add_patch(FancyBboxPatch((0, 0), 0.02, 1, boxstyle="round,pad=0",
                          facecolor=color, edgecolor='none'))
        ax_card.text(0.06, 0.75, label, fontsize=9, color=COLORS['text_gray'], va='center')
        ax_card.text(0.06, 0.30, value, fontsize=14, color=COLORS['text_white'],
                     fontweight='bold', va='center')
        if sub:
            ax_card.text(0.95, 0.30, sub, fontsize=9, color=COLORS['text_gray'],
                         ha='right', va='center')

    # ---- BAR CHART (chap tomon) ----
    chart_bottom = 0.35 if num_trans <= 4 else 0.25
    chart_height = card_top - 0.05 - chart_bottom
    
    if income_sum > 0 or expense_sum > 0:
        ax_bar = fig.add_axes([0.08, chart_bottom, 0.35, chart_height])
        _style_chart_ax(ax_bar, "Kirim vs Chiqim (so'm)")
        
        cats = ['Kirim', 'Chiqim']
        vals = [income_sum, expense_sum]
        cols = [COLORS['accent_green'], COLORS['accent_red']]
        bars = ax_bar.bar(cats, vals, color=cols, width=0.45, edgecolor='none', alpha=0.85)
        for bar, val in zip(bars, vals):
            if val > 0:
                ax_bar.text(bar.get_x() + bar.get_width()/2, bar.get_height(),
                           f"{val:,.0f}", ha='center', va='bottom',
                           fontsize=9, color=COLORS['text_white'], fontweight='bold')

    # ---- OXIRGI OPERATSIYALAR (o'ng tomon) ----
    list_left = 0.55
    list_top = card_top - 0.03
    
    fig.text(list_left, list_top, "📝 Oxirgi operatsiyalar",
             fontsize=12, color=COLORS['text_light'], fontweight='bold',
             va='top', transform=fig.transFigure)

    if transactions:
        display_trans = transactions[:num_trans]
        line_height = 0.04
        start_y = list_top - 0.05
        
        for i, t in enumerate(display_trans):
            y_pos = start_y - i * line_height
            is_income = t.is_income()
            icon = "💵" if is_income else "💸"
            color = COLORS['accent_green'] if is_income else COLORS['accent_red']
            cat_name = get_category_name(t.category, "income" if is_income else "expense")
            amount_text = format_money(t.amount, t.currency)
            sign = "+" if is_income else "-"

            fig.text(list_left, y_pos, f"{icon} {cat_name}",
                     fontsize=9, color=COLORS['text_light'],
                     va='top', transform=fig.transFigure)
            fig.text(0.95, y_pos, f"{sign}{amount_text}",
                     fontsize=9, color=color, ha='right',
                     va='top', fontweight='bold', transform=fig.transFigure)
    else:
        fig.text(list_left, list_top - 0.05, "Bugun operatsiya yo'q",
                 fontsize=10, color=COLORS['text_gray'], style='italic',
                 va='top', transform=fig.transFigure)

    # ---- FOOTER ----
    fig.text(0.5, 0.02, f"Jami: {len(transactions)} ta  •  Aqilli Hisobchi Bot  •  {datetime.now().strftime('%H:%M')}",
             fontsize=9, color=COLORS['text_gray'], ha='center',
             va='bottom', transform=fig.transFigure)

    return _save_figure(fig)


def generate_weekly_report_image(income_total, expense_total, expenses_by_cat, week_start, now):
    """Haftalik hisobot rasmi"""
    num_cats = 0
    if expenses_by_cat:
        num_cats = min(len([c for c, cur in expenses_by_cat.items() if 'sum' in cur]), 8)
    fig_h = 6.0 + num_cats * 0.4
    
    fig = plt.figure(figsize=(11, fig_h))
    fig.patch.set_facecolor(COLORS['bg_dark'])

    income_sum = income_total.get('sum', 0)
    income_usd = income_total.get('usd', 0)
    expense_sum = expense_total.get('sum', 0)
    expense_usd = expense_total.get('usd', 0)
    balance_sum = income_sum - expense_sum

    # ---- HEADER ----
    fig.text(0.05, 0.96, "📅  Haftalik Hisobot",
             fontsize=20, color=COLORS['text_white'], fontweight='bold',
             va='top', transform=fig.transFigure)
    fig.text(0.05, 0.92, f"{week_start.strftime('%d.%m.%Y')} — {now.strftime('%d.%m.%Y')}",
             fontsize=11, color=COLORS['text_gray'],
             va='top', transform=fig.transFigure)

    # ---- 3 TA CARD ----
    card_top = 0.82
    card_h = 0.07
    card_data = [
        ("💵 KIRIM", format_money(income_sum, 'sum'),
         format_money(income_usd, 'usd') if income_usd else "", COLORS['accent_green']),
        ("💸 CHIQIM", format_money(expense_sum, 'sum'),
         format_money(expense_usd, 'usd') if expense_usd else "", COLORS['accent_red']),
        ("📊 BALANS", f"{'+'if balance_sum>=0 else ''}{format_money(balance_sum, 'sum')}",
         "", COLORS['accent_green'] if balance_sum >= 0 else COLORS['accent_red']),
    ]

    for i, (label, value, sub, color) in enumerate(card_data):
        left = 0.05 + i * 0.315
        ax_card = fig.add_axes([left, card_top, 0.28, card_h])
        ax_card.set_facecolor(COLORS['bg_card'])
        ax_card.set_xlim(0, 1); ax_card.set_ylim(0, 1); ax_card.axis('off')
        ax_card.add_patch(FancyBboxPatch((0, 0), 0.02, 1, boxstyle="round,pad=0",
                          facecolor=color, edgecolor='none'))
        ax_card.text(0.06, 0.78, label, fontsize=9, color=COLORS['text_gray'], va='center')
        ax_card.text(0.06, 0.30, value, fontsize=13, color=COLORS['text_white'],
                     fontweight='bold', va='center')
        if sub:
            ax_card.text(0.95, 0.30, sub, fontsize=9, color=COLORS['text_gray'],
                         ha='right', va='center')

    # ---- KATEGORIYA BAR CHART ----
    if expenses_by_cat and num_cats > 0:
        chart_bottom = 0.10
        chart_top = card_top - 0.06
        chart_height = chart_top - chart_bottom

        ax_bar = fig.add_axes([0.12, chart_bottom, 0.82, chart_height])
        _style_chart_ax(ax_bar, "Xarajatlar (kategoriya bo'yicha)")

        sum_expenses = []
        for cat, currencies in expenses_by_cat.items():
            if 'sum' in currencies:
                sum_expenses.append((get_category_name(cat, "expense"), currencies['sum']))
        sum_expenses.sort(key=lambda x: x[1], reverse=True)
        sum_expenses = sum_expenses[:8]

        names = [item[0] for item in reversed(sum_expenses)]
        values = [item[1] for item in reversed(sum_expenses)]
        total = sum(values)
        colors = [CATEGORY_COLORS[i % len(CATEGORY_COLORS)] for i in range(len(names))]
        colors.reverse()

        bars = ax_bar.barh(range(len(names)), values, color=colors, height=0.55, edgecolor='none', alpha=0.85)
        for bar, val in zip(bars, values):
            pct = (val / total * 100) if total > 0 else 0
            ax_bar.text(bar.get_width() + max(values)*0.01, bar.get_y() + bar.get_height()/2,
                       f" {format_money(val, 'sum')} ({pct:.0f}%)",
                       ha='left', va='center', fontsize=9, color=COLORS['text_light'], fontweight='bold')

        ax_bar.set_yticks(range(len(names)))
        ax_bar.set_yticklabels(names, fontsize=10)
        ax_bar.xaxis.set_visible(False)
        # kengaytirish
        if values:
            ax_bar.set_xlim(0, max(values) * 1.5)
    else:
        fig.text(0.5, 0.45, "Bu hafta xarajat yo'q",
                 fontsize=14, color=COLORS['text_gray'], ha='center',
                 style='italic', transform=fig.transFigure)

    # FOOTER
    fig.text(0.5, 0.02, f"Aqilli Hisobchi Bot  •  {datetime.now().strftime('%d.%m.%Y %H:%M')}",
             fontsize=9, color=COLORS['text_gray'], ha='center',
             transform=fig.transFigure)

    return _save_figure(fig)


def generate_monthly_report_image(income_total, expense_total, expenses_by_cat,
                                   income_count, expense_count, month_start, now):
    """Oylik hisobot rasmi"""
    fig = plt.figure(figsize=(12, 9))
    fig.patch.set_facecolor(COLORS['bg_dark'])

    income_sum = income_total.get('sum', 0)
    income_usd = income_total.get('usd', 0)
    expense_sum = expense_total.get('sum', 0)
    expense_usd = expense_total.get('usd', 0)
    balance_sum = income_sum - expense_sum
    total_ops = income_count + expense_count

    # ---- HEADER ----
    fig.text(0.05, 0.97, "📅  Oylik Hisobot",
             fontsize=20, color=COLORS['text_white'], fontweight='bold',
             va='top', transform=fig.transFigure)
    fig.text(0.05, 0.93, f"{month_start.strftime('%d.%m.%Y')} — {now.strftime('%d.%m.%Y')}",
             fontsize=11, color=COLORS['text_gray'],
             va='top', transform=fig.transFigure)

    # ---- 4 TA CARD ----
    card_top = 0.83
    card_h = 0.065
    card_data = [
        ("💵 KIRIM", format_money(income_sum, 'sum'), f"{income_count} ta", COLORS['accent_green']),
        ("💸 CHIQIM", format_money(expense_sum, 'sum'), f"{expense_count} ta", COLORS['accent_red']),
        ("📊 BALANS", f"{'+'if balance_sum>=0 else ''}{format_money(balance_sum, 'sum')}", "",
         COLORS['accent_green'] if balance_sum >= 0 else COLORS['accent_red']),
        ("📋 JAMI", f"{total_ops} ta operatsiya", "", COLORS['accent_blue']),
    ]

    for i, (label, value, sub, color) in enumerate(card_data):
        left = 0.04 + i * 0.24
        ax_card = fig.add_axes([left, card_top, 0.21, card_h])
        ax_card.set_facecolor(COLORS['bg_card'])
        ax_card.set_xlim(0, 1); ax_card.set_ylim(0, 1); ax_card.axis('off')
        ax_card.add_patch(FancyBboxPatch((0, 0), 0.03, 1, boxstyle="round,pad=0",
                          facecolor=color, edgecolor='none'))
        ax_card.text(0.07, 0.78, label, fontsize=8, color=COLORS['text_gray'], va='center')
        ax_card.text(0.07, 0.28, value, fontsize=11, color=COLORS['text_white'],
                     fontweight='bold', va='center')
        if sub:
            ax_card.text(0.95, 0.28, sub, fontsize=8, color=COLORS['text_gray'],
                         ha='right', va='center')

    # ---- BAR CHART (chap) ----
    if income_sum > 0 or expense_sum > 0:
        ax_bar = fig.add_axes([0.08, 0.12, 0.35, 0.58])
        _style_chart_ax(ax_bar, "Kirim vs Chiqim (so'm)")

        cats = ['Kirim', 'Chiqim']
        vals = [income_sum, expense_sum]
        cols = [COLORS['accent_green'], COLORS['accent_red']]
        bars = ax_bar.bar(cats, vals, color=cols, width=0.45, edgecolor='none', alpha=0.85)
        for bar, val in zip(bars, vals):
            if val > 0:
                ax_bar.text(bar.get_x() + bar.get_width()/2, bar.get_height(),
                           f"{val:,.0f}", ha='center', va='bottom',
                           fontsize=9, color=COLORS['text_white'], fontweight='bold')

    # ---- PIE CHART (o'ng) ----
    if expenses_by_cat:
        sum_expenses = []
        for cat, currencies in expenses_by_cat.items():
            if 'sum' in currencies:
                sum_expenses.append((get_category_name(cat, "expense"), currencies['sum']))
        sum_expenses.sort(key=lambda x: x[1], reverse=True)
        sum_expenses = sum_expenses[:6]

        if sum_expenses:
            ax_pie = fig.add_axes([0.52, 0.15, 0.44, 0.55])
            ax_pie.set_facecolor(COLORS['bg_dark'])
            _style_chart_ax(ax_pie)

            labels = [item[0] for item in sum_expenses]
            sizes = [item[1] for item in sum_expenses]
            colors = CATEGORY_COLORS[:len(labels)]

            wedges, texts, autotexts = ax_pie.pie(
                sizes, labels=None, autopct='%1.0f%%',
                colors=colors, startangle=90, pctdistance=0.78,
                textprops={'fontsize': 9, 'color': COLORS['text_white']}
            )
            for at in autotexts:
                at.set_fontweight('bold')
            ax_pie.legend(wedges, labels, loc='lower center', ncol=2,
                         fontsize=8, frameon=False, labelcolor=COLORS['text_light'],
                         bbox_to_anchor=(0.5, -0.18))
            ax_pie.set_title("Top xarajatlar", fontsize=11,
                           color=COLORS['text_light'], fontweight='bold', pad=10)

    # Dollar info
    if income_usd or expense_usd:
        balance_usd = income_usd - expense_usd
        usd_text = f"USD: Kirim ${income_usd:,.0f}  |  Chiqim ${expense_usd:,.0f}  |  Balans ${balance_usd:+,.0f}"
        fig.text(0.5, 0.06, usd_text, fontsize=10, color=COLORS['accent_blue'],
                 ha='center', transform=fig.transFigure)

    # FOOTER
    fig.text(0.5, 0.02, f"Aqilli Hisobchi Bot  •  {datetime.now().strftime('%d.%m.%Y %H:%M')}",
             fontsize=9, color=COLORS['text_gray'], ha='center',
             transform=fig.transFigure)

    return _save_figure(fig)


def generate_overall_stats_image(income_total, expense_total, debts, overdue, total_transactions):
    """Umumiy statistika rasmi"""
    fig = plt.figure(figsize=(12, 10))
    fig.patch.set_facecolor(COLORS['bg_dark'])

    income_sum = income_total.get('sum', 0)
    income_usd = income_total.get('usd', 0)
    expense_sum = expense_total.get('sum', 0)
    expense_usd = expense_total.get('usd', 0)
    balance_sum = income_sum - expense_sum
    balance_usd = income_usd - expense_usd

    # ---- HEADER ----
    fig.text(0.05, 0.97, "📈  Umumiy Statistika",
             fontsize=20, color=COLORS['text_white'], fontweight='bold',
             va='top', transform=fig.transFigure)
    fig.text(0.05, 0.93, "Barcha vaqt uchun",
             fontsize=11, color=COLORS['text_gray'],
             va='top', transform=fig.transFigure)

    # ---- TOP 3 CARD (Kirim, Chiqim, Balans) ----
    card_top = 0.84
    card_h = 0.065
    card_data = [
        ("💵 JAMI KIRIM", format_money(income_sum, 'sum'),
         format_money(income_usd, 'usd') if income_usd else "", COLORS['accent_green']),
        ("💸 JAMI CHIQIM", format_money(expense_sum, 'sum'),
         format_money(expense_usd, 'usd') if expense_usd else "", COLORS['accent_red']),
        ("📊 BALANS", f"{'+'if balance_sum>=0 else ''}{format_money(balance_sum, 'sum')}",
         f"{'+'if balance_usd>=0 else ''}{format_money(balance_usd, 'usd')}" if (income_usd or expense_usd) else "",
         COLORS['accent_green'] if balance_sum >= 0 else COLORS['accent_red']),
    ]

    for i, (label, value, sub, color) in enumerate(card_data):
        left = 0.05 + i * 0.315
        ax_card = fig.add_axes([left, card_top, 0.28, card_h])
        ax_card.set_facecolor(COLORS['bg_card'])
        ax_card.set_xlim(0, 1); ax_card.set_ylim(0, 1); ax_card.axis('off')
        ax_card.add_patch(FancyBboxPatch((0, 0), 0.02, 1, boxstyle="round,pad=0",
                          facecolor=color, edgecolor='none'))
        ax_card.text(0.06, 0.78, label, fontsize=8, color=COLORS['text_gray'], va='center')
        ax_card.text(0.06, 0.30, value, fontsize=13, color=COLORS['text_white'],
                     fontweight='bold', va='center')
        if sub:
            ax_card.text(0.95, 0.30, sub, fontsize=9, color=COLORS['text_gray'],
                         ha='right', va='center')

    # ---- QARZLAR BO'LIMI ----
    given = debts.get("given", {})
    taken = debts.get("taken", {})

    debt_top = 0.75
    fig.text(0.05, debt_top, "📝 Qarzlar holati",
             fontsize=14, color=COLORS['text_light'], fontweight='bold',
             va='top', transform=fig.transFigure)

    # 3 ta debt card
    debt_card_top = 0.66
    debt_card_h = 0.06

    given_sum = given.get('sum', 0)
    given_usd = given.get('usd', 0)
    taken_sum = taken.get('sum', 0)
    taken_usd = taken.get('usd', 0)
    overdue_count = len(overdue) if overdue else 0

    debt_data = [
        ("📤 BERDIM", format_money(given_sum, 'sum') if given_sum else "0 so'm",
         format_money(given_usd, 'usd') if given_usd else "", COLORS['accent_blue']),
        ("📥 OLDIM", format_money(taken_sum, 'sum') if taken_sum else "0 so'm",
         format_money(taken_usd, 'usd') if taken_usd else "", COLORS['accent_orange']),
        ("⚠️ MUDDATI O'TGAN", f"{overdue_count} ta" if overdue_count > 0 else "Yo'q ✅",
         "", COLORS['accent_red'] if overdue_count > 0 else COLORS['accent_green']),
    ]

    for i, (label, value, sub, color) in enumerate(debt_data):
        left = 0.05 + i * 0.315
        ax_card = fig.add_axes([left, debt_card_top, 0.28, debt_card_h])
        ax_card.set_facecolor(COLORS['bg_card'])
        ax_card.set_xlim(0, 1); ax_card.set_ylim(0, 1); ax_card.axis('off')
        ax_card.add_patch(FancyBboxPatch((0, 0), 0.02, 1, boxstyle="round,pad=0",
                          facecolor=color, edgecolor='none'))
        ax_card.text(0.06, 0.78, label, fontsize=8, color=COLORS['text_gray'], va='center')
        ax_card.text(0.06, 0.30, value, fontsize=12, color=COLORS['text_white'],
                     fontweight='bold', va='center')
        if sub:
            ax_card.text(0.95, 0.30, sub, fontsize=9, color=COLORS['text_gray'],
                         ha='right', va='center')

    # ---- BAR CHART (chap) ----
    if income_sum > 0 or expense_sum > 0:
        ax_bar = fig.add_axes([0.08, 0.08, 0.35, 0.45])
        _style_chart_ax(ax_bar, "Kirim vs Chiqim")

        cats = ['Kirim', 'Chiqim']
        vals = [income_sum, expense_sum]
        cols = [COLORS['accent_green'], COLORS['accent_red']]
        bars = ax_bar.bar(cats, vals, color=cols, width=0.45, edgecolor='none', alpha=0.85)
        for bar, val in zip(bars, vals):
            if val > 0:
                ax_bar.text(bar.get_x() + bar.get_width()/2, bar.get_height(),
                           f"{val:,.0f}", ha='center', va='bottom',
                           fontsize=9, color=COLORS['text_white'], fontweight='bold')

    # ---- STATISTIKA (o'ng) ----
    stats_left = 0.55
    stats_top = 0.55

    fig.text(stats_left, stats_top, "📋 Umumiy ma'lumotlar",
             fontsize=13, color=COLORS['text_light'], fontweight='bold',
             va='top', transform=fig.transFigure)

    stats = [
        ("Jami operatsiyalar:", f"{total_transactions} ta"),
        ("Kunlik o'rtacha kirim:", format_money(income_sum / 30, 'sum') if income_sum else "—"),
        ("Kunlik o'rtacha chiqim:", format_money(expense_sum / 30, 'sum') if expense_sum else "—"),
    ]

    for i, (label, value) in enumerate(stats):
        y = stats_top - 0.06 - i * 0.055
        fig.text(stats_left, y, label,
                 fontsize=10, color=COLORS['text_gray'],
                 va='top', transform=fig.transFigure)
        fig.text(0.95, y, value,
                 fontsize=10, color=COLORS['text_white'], ha='right',
                 va='top', fontweight='bold', transform=fig.transFigure)

    # FOOTER
    fig.text(0.5, 0.02, f"Aqilli Hisobchi Bot  •  {datetime.now().strftime('%d.%m.%Y %H:%M')}",
             fontsize=9, color=COLORS['text_gray'], ha='center',
             transform=fig.transFigure)

    return _save_figure(fig)


def generate_category_report_image(expenses_by_cat):
    """Kategoriya bo'yicha hisobot rasmi"""
    sum_expenses = []
    usd_expenses = []
    sum_total = 0
    usd_total = 0

    for cat, currencies in expenses_by_cat.items():
        if 'sum' in currencies:
            sum_expenses.append((cat, get_category_name(cat, "expense"), currencies['sum']))
            sum_total += currencies['sum']
        if 'usd' in currencies:
            usd_expenses.append((cat, get_category_name(cat, "expense"), currencies['usd']))
            usd_total += currencies['usd']

    sum_expenses.sort(key=lambda x: x[2], reverse=True)
    usd_expenses.sort(key=lambda x: x[2], reverse=True)

    num_cats = min(len(sum_expenses), 8)
    fig = plt.figure(figsize=(13, 9))
    fig.patch.set_facecolor(COLORS['bg_dark'])

    # ---- HEADER ----
    fig.text(0.05, 0.97, "📊  Kategoriya Bo'yicha Xarajatlar",
             fontsize=20, color=COLORS['text_white'], fontweight='bold',
             va='top', transform=fig.transFigure)
    fig.text(0.05, 0.93, "Barcha vaqt uchun statistika",
             fontsize=11, color=COLORS['text_gray'],
             va='top', transform=fig.transFigure)

    # ---- SUMMARY CARDS ----
    card_top = 0.84
    card_h = 0.06

    ax_c1 = fig.add_axes([0.05, card_top, 0.42, card_h])
    ax_c1.set_facecolor(COLORS['bg_card'])
    ax_c1.set_xlim(0, 1); ax_c1.set_ylim(0, 1); ax_c1.axis('off')
    ax_c1.add_patch(FancyBboxPatch((0, 0), 0.015, 1, boxstyle="round,pad=0",
                    facecolor=COLORS['accent_red'], edgecolor='none'))
    ax_c1.text(0.04, 0.78, "🇺🇿 JAMI XARAJAT (SO'M)", fontsize=8,
               color=COLORS['text_gray'], va='center')
    ax_c1.text(0.04, 0.28, format_money(sum_total, 'sum'), fontsize=13,
               color=COLORS['text_white'], fontweight='bold', va='center')
    ax_c1.text(0.95, 0.28, f"{len(sum_expenses)} kategoriya", fontsize=8,
               color=COLORS['text_gray'], ha='right', va='center')

    if usd_total > 0:
        ax_c2 = fig.add_axes([0.52, card_top, 0.42, card_h])
        ax_c2.set_facecolor(COLORS['bg_card'])
        ax_c2.set_xlim(0, 1); ax_c2.set_ylim(0, 1); ax_c2.axis('off')
        ax_c2.add_patch(FancyBboxPatch((0, 0), 0.015, 1, boxstyle="round,pad=0",
                        facecolor=COLORS['accent_orange'], edgecolor='none'))
        ax_c2.text(0.04, 0.78, "🇺🇸 JAMI XARAJAT (USD)", fontsize=8,
                   color=COLORS['text_gray'], va='center')
        ax_c2.text(0.04, 0.28, format_money(usd_total, 'usd'), fontsize=13,
                   color=COLORS['text_white'], fontweight='bold', va='center')

    # ---- PIE CHART (chap) ----
    if sum_expenses:
        ax_pie = fig.add_axes([0.02, 0.12, 0.42, 0.58])
        ax_pie.set_facecolor(COLORS['bg_dark'])

        labels = [item[1] for item in sum_expenses[:8]]
        sizes = [item[2] for item in sum_expenses[:8]]
        colors = CATEGORY_COLORS[:len(labels)]

        wedges, texts, autotexts = ax_pie.pie(
            sizes, labels=None, autopct='%1.0f%%',
            colors=colors, startangle=90, pctdistance=0.78,
            textprops={'fontsize': 9, 'color': COLORS['text_white']}
        )
        for at in autotexts:
            at.set_fontweight('bold')

        ax_pie.legend(wedges, labels, loc='lower center', ncol=2,
                     fontsize=8, frameon=False, labelcolor=COLORS['text_light'],
                     bbox_to_anchor=(0.5, -0.12))
        ax_pie.set_title("Kategoriya ulushi", fontsize=11,
                        color=COLORS['text_light'], fontweight='bold', pad=10)

    # ---- HORIZONTAL BAR CHART (o'ng) ----
    if sum_expenses:
        ax_hbar = fig.add_axes([0.52, 0.12, 0.42, 0.58])
        _style_chart_ax(ax_hbar, "Summa bo'yicha")

        display = sum_expenses[:8]
        names = [item[1] for item in reversed(display)]
        values = [item[2] for item in reversed(display)]
        colors = [CATEGORY_COLORS[i % len(CATEGORY_COLORS)] for i in range(len(names))]
        colors.reverse()

        bars = ax_hbar.barh(range(len(names)), values, color=colors,
                           height=0.55, edgecolor='none', alpha=0.85)

        for bar, val in zip(bars, values):
            pct = (val / sum_total * 100) if sum_total > 0 else 0
            ax_hbar.text(bar.get_width() + max(values)*0.01,
                        bar.get_y() + bar.get_height()/2,
                        f" {val:,.0f} ({pct:.0f}%)",
                        ha='left', va='center', fontsize=8,
                        color=COLORS['text_light'], fontweight='bold')

        ax_hbar.set_yticks(range(len(names)))
        ax_hbar.set_yticklabels(names, fontsize=9)
        ax_hbar.xaxis.set_visible(False)
        ax_hbar.spines['bottom'].set_visible(False)
        if values:
            ax_hbar.set_xlim(0, max(values) * 1.55)

    # FOOTER
    fig.text(0.5, 0.02, f"Aqilli Hisobchi Bot  •  {datetime.now().strftime('%d.%m.%Y %H:%M')}",
             fontsize=9, color=COLORS['text_gray'], ha='center',
             transform=fig.transFigure)

    return _save_figure(fig)
