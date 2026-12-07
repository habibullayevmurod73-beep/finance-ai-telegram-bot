"""Aqilli Hisobchi Bot - Axlat qutisi (O'chirilgan ma'lumotlarni qaytarish)"""

from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from database import get_connection, get_user_language
from keyboards import main_menu_keyboard
from utils import format_money, format_date


def init_trash_tables():
    """Axlat qutisi uchun is_deleted ustunlarini qo'shish"""
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # transactions jadvaliga is_deleted qo'shish
        try:
            cursor.execute("ALTER TABLE transactions ADD COLUMN is_deleted BOOLEAN DEFAULT 0")
        except:
            pass
        
        # debts jadvaliga is_deleted qo'shish
        try:
            cursor.execute("ALTER TABLE debts ADD COLUMN is_deleted BOOLEAN DEFAULT 0")
        except:
            pass
        
        # deleted_at ustunlarini qo'shish
        try:
            cursor.execute("ALTER TABLE transactions ADD COLUMN deleted_at DATETIME")
        except:
            pass
        
        try:
            cursor.execute("ALTER TABLE debts ADD COLUMN deleted_at DATETIME")
        except:
            pass
        
        conn.commit()


# Ustunlar database.init_database() ichida yaratiladi


async def show_trash_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Axlat qutisi menyusi"""
    user_id = update.effective_user.id
    
    # Statistika
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # O'chirilgan tranzaksiyalar
        cursor.execute("""
            SELECT COUNT(*) FROM transactions 
            WHERE user_id = ? AND is_deleted = 1
        """, (user_id,))
        trans_count = cursor.fetchone()[0]
        
        # O'chirilgan qarzlar
        cursor.execute("""
            SELECT COUNT(*) FROM debts 
            WHERE user_id = ? AND is_deleted = 1
        """, (user_id,))
        debt_count = cursor.fetchone()[0]
    
    total = trans_count + debt_count
    
    text = "🗑 *Axlat Qutisi*\n\n"
    text += f"💵 O'chirilgan kirim/chiqim: *{trans_count}*\n"
    text += f"📝 O'chirilgan qarzlar: *{debt_count}*\n"
    text += f"📊 Jami: *{total}* ta\n\n"
    
    if total > 0:
        text += "⚠️ _30 kundan keyin avtomatik o'chiriladi_"
    else:
        text += "✨ _Axlat qutisi bo'sh_"
    
    keyboard = [
        [InlineKeyboardButton("💵 Kirim/Chiqim", callback_data="trash:transactions")],
        [InlineKeyboardButton("📝 Qarzlar", callback_data="trash:debts")],
        [InlineKeyboardButton("🗑 Hammasini o'chirish", callback_data="trash:empty")]
    ]
    
    if update.callback_query:
        await update.callback_query.edit_message_text(
            text,
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    else:
        await update.message.reply_text(
            text,
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )


async def handle_trash_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Axlat qutisi callbacklari"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    data = query.data
    
    if data == "trash:transactions":
        await show_deleted_transactions(query, user_id)
    
    elif data == "trash:debts":
        await show_deleted_debts(query, user_id)
    
    elif data.startswith("trash:restore_trans:"):
        trans_id = int(data.split(":")[2])
        await restore_transaction(query, user_id, trans_id)
    
    elif data.startswith("trash:restore_debt:"):
        debt_id = int(data.split(":")[2])
        await restore_debt(query, user_id, debt_id)
    
    elif data == "trash:empty":
        await empty_trash(query, user_id)
    
    elif data == "trash:back":
        await show_trash_menu(update, context)


async def show_deleted_transactions(query, user_id: int):
    """O'chirilgan tranzaksiyalar"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, type, amount, currency, category, date
            FROM transactions 
            WHERE user_id = ? AND is_deleted = 1
            ORDER BY deleted_at DESC
            LIMIT 10
        """, (user_id,))
        items = cursor.fetchall()
    
    if not items:
        text = "💵 *O'chirilgan kirim/chiqim*\n\n_Hech narsa topilmadi_"
    else:
        text = f"💵 *O'chirilgan kirim/chiqim* ({len(items)} ta)\n\n"
        for t in items:
            icon = "💵" if t[1] == "income" else "💸"
            text += f"{icon} {format_money(t[2], t[3])} - {t[4]}\n"
    
    keyboard = []
    for t in items[:5]:
        icon = "💵" if t[1] == "income" else "💸"
        keyboard.append([
            InlineKeyboardButton(f"🔄 {icon} {format_money(t[2], t[3])[:15]}", 
                               callback_data=f"trash:restore_trans:{t[0]}")
        ])
    
    keyboard.append([InlineKeyboardButton("⬅️ Orqaga", callback_data="trash:back")])
    
    await query.edit_message_text(
        text,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def show_deleted_debts(query, user_id: int):
    """O'chirilgan qarzlar"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, type, person_name, amount, currency
            FROM debts 
            WHERE user_id = ? AND is_deleted = 1
            ORDER BY deleted_at DESC
            LIMIT 10
        """, (user_id,))
        items = cursor.fetchall()
    
    if not items:
        text = "📝 *O'chirilgan qarzlar*\n\n_Hech narsa topilmadi_"
    else:
        text = f"📝 *O'chirilgan qarzlar* ({len(items)} ta)\n\n"
        for d in items:
            icon = "📤" if d[1] == "given" else "📥"
            text += f"{icon} *{d[2]}* - {format_money(d[3], d[4])}\n"
    
    keyboard = []
    for d in items[:5]:
        icon = "📤" if d[1] == "given" else "📥"
        keyboard.append([
            InlineKeyboardButton(f"🔄 {d[2][:15]}", 
                               callback_data=f"trash:restore_debt:{d[0]}")
        ])
    
    keyboard.append([InlineKeyboardButton("⬅️ Orqaga", callback_data="trash:back")])
    
    await query.edit_message_text(
        text,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def restore_transaction(query, user_id: int, trans_id: int):
    """Tranzaksiyani qaytarish"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE transactions 
            SET is_deleted = 0, deleted_at = NULL
            WHERE id = ? AND user_id = ?
        """, (trans_id, user_id))
        conn.commit()
    
    await query.answer("✅ Qaytarildi!")
    await show_deleted_transactions(query, user_id)


async def restore_debt(query, user_id: int, debt_id: int):
    """Qarzni qaytarish"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE debts 
            SET is_deleted = 0, deleted_at = NULL
            WHERE id = ? AND user_id = ?
        """, (debt_id, user_id))
        conn.commit()
    
    await query.answer("✅ Qaytarildi!")
    await show_deleted_debts(query, user_id)


async def empty_trash(query, user_id: int):
    """Axlat qutisini butunlay tozalash"""
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # Butunlay o'chirish
        cursor.execute("DELETE FROM transactions WHERE user_id = ? AND is_deleted = 1", (user_id,))
        cursor.execute("DELETE FROM debts WHERE user_id = ? AND is_deleted = 1", (user_id,))
        
        conn.commit()
    
    await query.answer("🗑 Axlat qutisi tozalandi!")
    
    await query.edit_message_text(
        "🗑 *Axlat Qutisi*\n\n✨ _Axlat qutisi bo'sh_",
        parse_mode="Markdown"
    )


def soft_delete_transaction(trans_id: int, user_id: int) -> bool:
    """Tranzaksiyani yumshoq o'chirish (axlat qutisiga)"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE transactions 
            SET is_deleted = 1, deleted_at = datetime('now')
            WHERE id = ? AND user_id = ?
        """, (trans_id, user_id))
        conn.commit()
        return cursor.rowcount > 0


def soft_delete_debt(debt_id: int, user_id: int) -> bool:
    """Qarzni yumshoq o'chirish (axlat qutisiga)"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE debts 
            SET is_deleted = 1, deleted_at = datetime('now')
            WHERE id = ? AND user_id = ?
        """, (debt_id, user_id))
        conn.commit()
        return cursor.rowcount > 0
