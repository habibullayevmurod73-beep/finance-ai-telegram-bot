"""Aqilli Hisobchi Bot - Odat Kuzatuvi (Habit Tracker)"""

from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler

from database import get_connection, get_user_language
from keyboards import main_menu_keyboard

# States
HABIT_NAME, HABIT_TARGET, HABIT_PERIOD = range(70, 73)


def init_habits_table():
    """Odatlar jadvalini yaratish"""
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # Odatlar jadvali
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS habits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                target_count INTEGER DEFAULT 0,
                period TEXT DEFAULT 'month',
                habit_type TEXT DEFAULT 'reduce',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)
        
        # Odat loglari
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS habit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                habit_id INTEGER NOT NULL,
                log_date DATE NOT NULL,
                did_happen BOOLEAN DEFAULT 1,
                note TEXT,
                FOREIGN KEY (habit_id) REFERENCES habits(id)
            )
        """)
        
        conn.commit()


init_habits_table()


async def show_habits_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Odatlar menyusi"""
    user_id = update.effective_user.id
    
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, target_count, period FROM habits WHERE user_id = ?", (user_id,))
        habits = cursor.fetchall()
    
    text = "📊 *Odat Kuzatuvi*\n\n"
    
    if habits:
        text += "*Sizning odatlaringiz:*\n"
        for h in habits:
            text += f"• {h[1]} (oyiga max {h[2]} marta)\n"
    else:
        text += "_Hozircha odat yo'q_\n"
    
    text += "\n👇 Tanlang:"
    
    keyboard = [
        [InlineKeyboardButton("➕ Yangi odat", callback_data="habit:new")],
    ]
    
    if habits:
        keyboard.append([InlineKeyboardButton("📝 Bugun belgilash", callback_data="habit:log")])
        keyboard.append([InlineKeyboardButton("📊 Statistika", callback_data="habit:stats")])
        keyboard.append([InlineKeyboardButton("🗑 O'chirish", callback_data="habit:delete")])
    
    keyboard.append([InlineKeyboardButton("⬅️ Orqaga", callback_data="habit:back")])
    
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


async def handle_habit_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Odat callbacklari"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    data = query.data
    
    if data == "habit:new":
        await query.edit_message_text(
            "📊 *Yangi odat*\n\n"
            "Odat nomini kiriting:\n"
            "_Masalan: Cola ichish, Sigaret chekish, Fastfood_",
            parse_mode="Markdown"
        )
        return HABIT_NAME
    
    elif data == "habit:log":
        await show_habits_for_log(query, user_id)
    
    elif data.startswith("habit:logit:"):
        habit_id = int(data.split(":")[2])
        await show_log_options(query, user_id, habit_id)
    
    elif data.startswith("habit:mark:"):
        parts = data.split(":")
        habit_id = int(parts[2])
        did_happen = parts[3] == "yes"
        await mark_habit(query, user_id, habit_id, did_happen)
    
    elif data == "habit:stats":
        await show_habits_stats(query, user_id)
    
    elif data.startswith("habit:stat:"):
        habit_id = int(data.split(":")[2])
        await show_habit_detail_stats(query, user_id, habit_id)
    
    elif data == "habit:delete":
        await show_habits_for_delete(query, user_id)
    
    elif data.startswith("habit:del:"):
        habit_id = int(data.split(":")[2])
        await delete_habit(query, user_id, habit_id)
    
    elif data == "habit:back":
        await show_habits_menu(update, context)
    
    return ConversationHandler.END


async def show_habits_for_log(query, user_id: int):
    """Belgilash uchun odatlar"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM habits WHERE user_id = ?", (user_id,))
        habits = cursor.fetchall()
    
    keyboard = []
    for h in habits:
        keyboard.append([InlineKeyboardButton(f"📝 {h[1]}", callback_data=f"habit:logit:{h[0]}")])
    keyboard.append([InlineKeyboardButton("⬅️ Orqaga", callback_data="habit:back")])
    
    await query.edit_message_text(
        "📝 *Qaysi odatni belgilash?*",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def show_log_options(query, user_id: int, habit_id: int):
    """Belgilash opsiyalari"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM habits WHERE id = ? AND user_id = ?", (habit_id, user_id))
        row = cursor.fetchone()
    
    if not row:
        await query.edit_message_text("❌ Odat topilmadi")
        return
    
    name = row[0]
    today = datetime.now().strftime('%d.%m.%Y')
    
    keyboard = [
        [
            InlineKeyboardButton("✅ Ha, qildim", callback_data=f"habit:mark:{habit_id}:yes"),
            InlineKeyboardButton("❌ Yo'q", callback_data=f"habit:mark:{habit_id}:no")
        ],
        [InlineKeyboardButton("⬅️ Orqaga", callback_data="habit:log")]
    ]
    
    await query.edit_message_text(
        f"📝 *{name}*\n\n"
        f"📅 Bugun ({today}):\n"
        f"Bu odatni bajardingizmi?",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def mark_habit(query, user_id: int, habit_id: int, did_happen: bool):
    """Odatni belgilash"""
    today = datetime.now().strftime('%Y-%m-%d')
    
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # Bugun allaqachon belgilanganmi tekshirish
        cursor.execute("""
            SELECT id FROM habit_logs 
            WHERE habit_id = ? AND log_date = ?
        """, (habit_id, today))
        
        existing = cursor.fetchone()
        
        if existing:
            cursor.execute("""
                UPDATE habit_logs SET did_happen = ? WHERE id = ?
            """, (did_happen, existing[0]))
        else:
            cursor.execute("""
                INSERT INTO habit_logs (habit_id, log_date, did_happen)
                VALUES (?, ?, ?)
            """, (habit_id, today, did_happen))
        
        conn.commit()
    
    status = "✅ Belgilandi: bajarildi" if did_happen else "❌ Belgilandi: bajarilmadi"
    
    keyboard = [[InlineKeyboardButton("⬅️ Orqaga", callback_data="habit:back")]]
    
    await query.edit_message_text(
        status,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def show_habits_stats(query, user_id: int):
    """Statistika menyusi"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, target_count FROM habits WHERE user_id = ?", (user_id,))
        habits = cursor.fetchall()
    
    keyboard = []
    for h in habits:
        keyboard.append([InlineKeyboardButton(f"📊 {h[1]}", callback_data=f"habit:stat:{h[0]}")])
    keyboard.append([InlineKeyboardButton("⬅️ Orqaga", callback_data="habit:back")])
    
    await query.edit_message_text(
        "📊 *Qaysi odatning statistikasini ko'rish?*",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def show_habit_detail_stats(query, user_id: int, habit_id: int):
    """Batafsil statistika"""
    now = datetime.now()
    month_start = now.replace(day=1).strftime('%Y-%m-%d')
    
    with get_connection() as conn:
        cursor = conn.cursor()
        
        cursor.execute("SELECT name, target_count FROM habits WHERE id = ? AND user_id = ?", (habit_id, user_id))
        habit = cursor.fetchone()
        
        if not habit:
            await query.edit_message_text("❌ Odat topilmadi")
            return
        
        name, target = habit
        
        # Bu oydagi loglar
        cursor.execute("""
            SELECT log_date, did_happen FROM habit_logs 
            WHERE habit_id = ? AND log_date >= ?
            ORDER BY log_date
        """, (habit_id, month_start))
        logs = cursor.fetchall()
    
    # Hisoblash
    did_count = sum(1 for l in logs if l[1])
    didnt_count = sum(1 for l in logs if not l[1])
    total_days = did_count + didnt_count
    
    text = f"📊 *{name} - Statistika*\n\n"
    text += f"📅 Bu oy ({now.strftime('%B %Y')}):\n\n"
    
    # Progress bar
    if target > 0:
        percent = (did_count / target * 100) if target > 0 else 0
        if percent > 100:
            filled = 10
            bar_color = "🟥"  # Maqsaddan oshdi
        else:
            filled = int(percent / 10)
            bar_color = "🟩" if percent <= 100 else "🟥"
        
        bar = bar_color * min(filled, 10) + "⬜" * max(0, 10 - filled)
        
        text += f"🎯 Maqsad: max {target} marta\n"
        text += f"📈 Hozirgi: {did_count} marta\n"
        text += f"{bar} {percent:.0f}%\n\n"
        
        if did_count <= target:
            text += f"✅ *Ajoyib!* Maqsadga muvofiq\n"
            remaining = target - did_count
            text += f"Qoldi: {remaining} marta ichish mumkin"
        else:
            over = did_count - target
            text += f"⚠️ *Diqqat!* {over} marta oshib ketdi"
    
    # Oxirgi 7 kun
    text += "\n\n*Oxirgi 7 kun:*\n"
    last_week = {}
    for l in logs[-7:]:
        last_week[l[0]] = l[1]
    
    for i in range(6, -1, -1):
        day = (now - timedelta(days=i)).strftime('%Y-%m-%d')
        day_name = (now - timedelta(days=i)).strftime('%a')
        
        if day in last_week:
            status = "✅" if last_week[day] else "❌"
        else:
            status = "⚪"
        
        text += f"{status} "
    
    keyboard = [[InlineKeyboardButton("⬅️ Orqaga", callback_data="habit:stats")]]
    
    await query.edit_message_text(
        text,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def show_habits_for_delete(query, user_id: int):
    """O'chirish uchun odatlar"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM habits WHERE user_id = ?", (user_id,))
        habits = cursor.fetchall()
    
    keyboard = []
    for h in habits:
        keyboard.append([InlineKeyboardButton(f"🗑 {h[1]}", callback_data=f"habit:del:{h[0]}")])
    keyboard.append([InlineKeyboardButton("⬅️ Orqaga", callback_data="habit:back")])
    
    await query.edit_message_text(
        "🗑 *Qaysi odatni o'chirish?*",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def delete_habit(query, user_id: int, habit_id: int):
    """Odatni o'chirish"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM habit_logs WHERE habit_id = ?", (habit_id,))
        cursor.execute("DELETE FROM habits WHERE id = ? AND user_id = ?", (habit_id, user_id))
        conn.commit()
    
    await query.edit_message_text("✅ Odat o'chirildi!")


# ========== CONVERSATION HANDLERS ==========

async def habit_name_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Odat nomi kiritildi"""
    name = update.message.text.strip()
    
    if len(name) < 2:
        await update.message.reply_text("❌ Nom juda qisqa!")
        return HABIT_NAME
    
    context.user_data['habit_name'] = name
    
    await update.message.reply_text(
        f"📊 *Odat:* {name}\n\n"
        "Oyiga maksimum necha marta ruxsat?\n"
        "_Masalan: 2 (oyda 2 marta ichish mumkin)_",
        parse_mode="Markdown"
    )
    return HABIT_TARGET


async def habit_target_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Maqsad soni kiritildi"""
    user_id = update.effective_user.id
    lang = get_user_language(user_id)
    
    try:
        target = int(update.message.text.strip())
        if target < 0:
            raise ValueError()
    except:
        await update.message.reply_text("❌ Faqat son kiriting! Masalan: 2")
        return HABIT_TARGET
    
    name = context.user_data.get('habit_name', 'Odat')
    
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO habits (user_id, name, target_count, period)
            VALUES (?, ?, ?, 'month')
        """, (user_id, name, target))
        conn.commit()
    
    await update.message.reply_text(
        f"✅ *Odat yaratildi!*\n\n"
        f"📊 {name}\n"
        f"🎯 Oyiga max: {target} marta\n\n"
        f"Har kuni belgilab boring!",
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(lang)
    )
    
    return ConversationHandler.END


async def cancel_habit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Bekor qilish"""
    lang = get_user_language(update.effective_user.id)
    await update.message.reply_text("❌ Bekor qilindi", reply_markup=main_menu_keyboard(lang))
    return ConversationHandler.END
