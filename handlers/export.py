"""Aqilli Hisobchi Bot - Excel Export handler"""

import os
import tempfile
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from database import get_user_language, get_connection
from keyboards import main_menu_keyboard

# openpyxl import qilib tekshirish
try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False


EXPORT_TEXTS = {
    "title": {
        "uz": "📊 *Ma'lumotlarni eksport qilish*\n\nQuyidagilardan birini tanlang:",
        "ru": "📊 *Экспорт данных*\n\nВыберите опцию:",
        "en": "📊 *Export data*\n\nSelect an option:"
    },
    "income": {"uz": "💵 Kirimlar", "ru": "💵 Доходы", "en": "💵 Income"},
    "expense": {"uz": "💸 Chiqimlar", "ru": "💸 Расходы", "en": "💸 Expenses"},
    "debts": {"uz": "📝 Qarzlar", "ru": "📝 Долги", "en": "📝 Debts"},
    "all": {"uz": "📦 Hammasi", "ru": "📦 Все", "en": "📦 All"},
    "back": {"uz": "⬅️ Orqaga", "ru": "⬅️ Назад", "en": "⬅️ Back"},
    "no_data": {"uz": "📭 Ma'lumot topilmadi", "ru": "📭 Данные не найдены", "en": "📭 No data found"},
    "exported": {"uz": "✅ Eksport tayyor!", "ru": "✅ Экспорт готов!", "en": "✅ Export ready!"},
    "not_available": {
        "uz": "⚠️ Excel eksport hozircha mavjud emas. openpyxl kutubxonasi kerak.",
        "ru": "⚠️ Экспорт Excel недоступен. Требуется библиотека openpyxl.",
        "en": "⚠️ Excel export unavailable. openpyxl library required."
    }
}


def get_text(key: str, lang: str) -> str:
    if key in EXPORT_TEXTS:
        return EXPORT_TEXTS[key].get(lang, EXPORT_TEXTS[key].get("uz", key))
    return key


async def show_export_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Eksport menyusi"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    lang = get_user_language(user_id)
    
    keyboard = [
        [InlineKeyboardButton(get_text("income", lang), callback_data="export:income")],
        [InlineKeyboardButton(get_text("expense", lang), callback_data="export:expense")],
        [InlineKeyboardButton(get_text("debts", lang), callback_data="export:debts")],
        [InlineKeyboardButton(get_text("all", lang), callback_data="export:all")],
        [InlineKeyboardButton(get_text("back", lang), callback_data="settings:back")]
    ]
    
    await query.edit_message_text(
        get_text("title", lang),
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def handle_export(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Ma'lumotlarni Excel ga eksport qilish"""
    query = update.callback_query
    await query.answer()
    
    if not EXCEL_AVAILABLE:
        lang = get_user_language(update.effective_user.id)
        await query.edit_message_text(get_text("not_available", lang))
        return
    
    user_id = update.effective_user.id
    lang = get_user_language(user_id)
    data = query.data
    export_type = data.split(":")[1]
    
    # Ma'lumotlarni olish
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # Workbook yaratish
        wb = Workbook()
        wb.remove(wb.active)  # Default sheetni o'chirish
        
        # Style
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_alignment = Alignment(horizontal="center")
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        has_data = False
        
        # Kirimlar
        if export_type in ["income", "all"]:
            cursor.execute("""
                SELECT amount, currency, category, description, date 
                FROM transactions 
                WHERE user_id = ? AND type = 'income' AND COALESCE(is_deleted, 0) = 0
                ORDER BY date DESC
            """, (user_id,))
            rows = cursor.fetchall()
            
            if rows:
                has_data = True
                ws = wb.create_sheet("Kirimlar" if lang == "uz" else ("Доходы" if lang == "ru" else "Income"))
                
                # Header
                headers = ["Summa", "Valyuta", "Kategoriya", "Izoh", "Sana"]
                if lang == "ru":
                    headers = ["Сумма", "Валюта", "Категория", "Описание", "Дата"]
                elif lang == "en":
                    headers = ["Amount", "Currency", "Category", "Description", "Date"]
                
                for col, header in enumerate(headers, 1):
                    cell = ws.cell(row=1, column=col, value=header)
                    cell.font = header_font
                    cell.fill = header_fill
                    cell.alignment = header_alignment
                    cell.border = thin_border
                
                # Data
                for row_idx, row in enumerate(rows, 2):
                    ws.cell(row=row_idx, column=1, value=row['amount']).border = thin_border
                    ws.cell(row=row_idx, column=2, value=row['currency']).border = thin_border
                    ws.cell(row=row_idx, column=3, value=row['category']).border = thin_border
                    ws.cell(row=row_idx, column=4, value=row['description'] or '').border = thin_border
                    date_val = row['date'][:10] if row['date'] else ''
                    ws.cell(row=row_idx, column=5, value=date_val).border = thin_border
                
                # Column width
                for col in range(1, 6):
                    ws.column_dimensions[chr(64 + col)].width = 15
        
        # Chiqimlar
        if export_type in ["expense", "all"]:
            cursor.execute("""
                SELECT amount, currency, category, description, date 
                FROM transactions 
                WHERE user_id = ? AND type = 'expense' AND COALESCE(is_deleted, 0) = 0
                ORDER BY date DESC
            """, (user_id,))
            rows = cursor.fetchall()
            
            if rows:
                has_data = True
                ws = wb.create_sheet("Chiqimlar" if lang == "uz" else ("Расходы" if lang == "ru" else "Expenses"))
                
                headers = ["Summa", "Valyuta", "Kategoriya", "Izoh", "Sana"]
                if lang == "ru":
                    headers = ["Сумма", "Валюта", "Категория", "Описание", "Дата"]
                elif lang == "en":
                    headers = ["Amount", "Currency", "Category", "Description", "Date"]
                
                for col, header in enumerate(headers, 1):
                    cell = ws.cell(row=1, column=col, value=header)
                    cell.font = header_font
                    cell.fill = header_fill
                    cell.alignment = header_alignment
                    cell.border = thin_border
                
                for row_idx, row in enumerate(rows, 2):
                    ws.cell(row=row_idx, column=1, value=row['amount']).border = thin_border
                    ws.cell(row=row_idx, column=2, value=row['currency']).border = thin_border
                    ws.cell(row=row_idx, column=3, value=row['category']).border = thin_border
                    ws.cell(row=row_idx, column=4, value=row['description'] or '').border = thin_border
                    date_val = row['date'][:10] if row['date'] else ''
                    ws.cell(row=row_idx, column=5, value=date_val).border = thin_border
                
                for col in range(1, 6):
                    ws.column_dimensions[chr(64 + col)].width = 15
        
        # Qarzlar
        if export_type in ["debts", "all"]:
            cursor.execute("""
                SELECT person_name, phone, amount, currency, remaining, type, due_date, is_paid, description
                FROM debts 
                WHERE user_id = ? AND COALESCE(is_deleted, 0) = 0
                ORDER BY created_at DESC
            """, (user_id,))
            rows = cursor.fetchall()
            
            if rows:
                has_data = True
                ws = wb.create_sheet("Qarzlar" if lang == "uz" else ("Долги" if lang == "ru" else "Debts"))
                
                headers = ["Ism", "Telefon", "Summa", "Valyuta", "Qoldi", "Turi", "Muddat", "To'landi", "Izoh"]
                if lang == "ru":
                    headers = ["Имя", "Телефон", "Сумма", "Валюта", "Остаток", "Тип", "Срок", "Оплачено", "Описание"]
                elif lang == "en":
                    headers = ["Name", "Phone", "Amount", "Currency", "Remaining", "Type", "Due Date", "Paid", "Description"]
                
                for col, header in enumerate(headers, 1):
                    cell = ws.cell(row=1, column=col, value=header)
                    cell.font = header_font
                    cell.fill = header_fill
                    cell.alignment = header_alignment
                    cell.border = thin_border
                
                for row_idx, row in enumerate(rows, 2):
                    ws.cell(row=row_idx, column=1, value=row['person_name']).border = thin_border
                    ws.cell(row=row_idx, column=2, value=row['phone'] or '').border = thin_border
                    ws.cell(row=row_idx, column=3, value=row['amount']).border = thin_border
                    ws.cell(row=row_idx, column=4, value=row['currency']).border = thin_border
                    ws.cell(row=row_idx, column=5, value=row['remaining']).border = thin_border
                    ws.cell(row=row_idx, column=6, value=row['type']).border = thin_border
                    due_date = row['due_date'][:10] if row['due_date'] else ''
                    ws.cell(row=row_idx, column=7, value=due_date).border = thin_border
                    paid_text = "Ha" if row['is_paid'] else "Yo'q"
                    ws.cell(row=row_idx, column=8, value=paid_text).border = thin_border
                    ws.cell(row=row_idx, column=9, value=row['description'] or '').border = thin_border
                
                for col in range(1, 10):
                    ws.column_dimensions[chr(64 + col)].width = 12
        
        if not has_data:
            await query.edit_message_text(get_text("no_data", lang))
            return
        
        # Faylni saqlash
        date_str = datetime.now().strftime("%Y-%m-%d")
        filename = f"moliya_{date_str}.xlsx"
        
        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
            tmp_path = tmp.name
            wb.save(tmp_path)
        
        # Faylni yuborish
        await query.delete_message()
        
        await context.bot.send_document(
            chat_id=update.effective_chat.id,
            document=open(tmp_path, 'rb'),
            filename=filename,
            caption=get_text("exported", lang)
        )
        
        # Vaqtinchalik faylni o'chirish
        os.unlink(tmp_path)
