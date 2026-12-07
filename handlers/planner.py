"""Aqilli Hisobchi Bot - Rejalashtirish handler (Kengaytirilgan)"""

from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler

from database import get_connection, get_user_language
from keyboards import main_menu_keyboard

# Conversation states
TASK_TITLE, TASK_DATE, TASK_TIME, TASK_TYPE = range(50, 54)
TASK_CUSTOM_TIME = 54
EDIT_TASK_TITLE, EDIT_TASK_TIME = range(55, 57)


def init_planner_tables():
    """Rejalashtirish jadvallarini yaratish"""
    with get_connection() as conn:
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                due_date DATE,
                due_time TIME,
                priority TEXT DEFAULT 'normal',
                status TEXT DEFAULT 'pending',
                is_recurring BOOLEAN DEFAULT 0,
                last_notified DATE,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                completed_at DATETIME,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)
        
        # Migratsiya
        try:
            cursor.execute("ALTER TABLE tasks ADD COLUMN status TEXT DEFAULT 'pending'")
        except:
            pass
        try:
            cursor.execute("ALTER TABLE tasks ADD COLUMN is_recurring BOOLEAN DEFAULT 0")
        except:
            pass
        try:
            cursor.execute("ALTER TABLE tasks ADD COLUMN last_notified DATE")
        except:
            pass
        
        # Task Logs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS task_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                status TEXT NOT NULL,
                date DATE NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (task_id) REFERENCES tasks(id)
            )
        """)
        
        conn.commit()


init_planner_tables()


async def show_planner_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Rejalashtirish menyusi"""
    user_id = update.effective_user.id
    
    with get_connection() as conn:
        cursor = conn.cursor()
        today = datetime.now().strftime('%Y-%m-%d')
        
        cursor.execute("""
            SELECT COUNT(*) FROM tasks 
            WHERE user_id = ? AND status = 'pending'
            AND (due_date = ? OR due_date IS NULL OR is_recurring = 1)
        """, (user_id, today))
        today_count = cursor.fetchone()[0]
        
        cursor.execute("""
            SELECT COUNT(*) FROM tasks 
            WHERE user_id = ? AND is_recurring = 1 AND status = 'pending'
        """, (user_id,))
        recurring_count = cursor.fetchone()[0]
        
        cursor.execute("""
            SELECT COUNT(*) FROM tasks 
            WHERE user_id = ? AND status = 'pending'
        """, (user_id,))
        pending_count = cursor.fetchone()[0]
    
    text = "📋 *Rejalashtirish*\n\n"
    text += f"📅 Bugungi: *{today_count}*\n"
    text += f"🔄 Har kungi: *{recurring_count}*\n"
    text += f"⏳ Bajarilmagan: *{pending_count}*\n"
    
    keyboard = [
        [InlineKeyboardButton("➕ Yangi vazifa", callback_data="plan:new")],
        [InlineKeyboardButton("📅 Bugungi", callback_data="plan:today")],
        [InlineKeyboardButton("🔄 Har kungi", callback_data="plan:recurring")],
        [InlineKeyboardButton("📋 Barchasi", callback_data="plan:all")],
        [InlineKeyboardButton("📊 Statistika", callback_data="plan:stats")],
        [InlineKeyboardButton("📅 Tabel", callback_data="plan:table")]
    ]
    
    await update.message.reply_text(
        text,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def handle_planner_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Rejalashtirish callbacklari"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    data = query.data
    
    if data == "plan:new":
        await query.edit_message_text(
            "➕ *Yangi vazifa*\n\nVazifa nomini kiriting:",
            parse_mode="Markdown"
        )
        return TASK_TITLE
    
    elif data == "plan:today":
        await show_today_tasks(query, user_id)
    
    elif data == "plan:recurring":
        await show_recurring_tasks(query, user_id)
    
    elif data == "plan:all":
        await show_all_tasks(query, user_id)
    
    elif data == "plan:stats":
        await show_task_stats(query, user_id)
    
    elif data == "plan:table":
        await show_table_menu(query, user_id)
    
    elif data == "plan:weekly_table":
        await show_weekly_table(query, user_id)
    
    elif data == "plan:monthly_table":
        await show_monthly_table(query, user_id)
    
    elif data.startswith("plan:detail:"):
        task_id = int(data.split(":")[2])
        await show_task_detail(query, user_id, task_id)
    
    elif data.startswith("plan:complete:"):
        task_id = int(data.split(":")[2])
        await complete_task(query, user_id, task_id)
    
    elif data.startswith("plan:fail:"):
        task_id = int(data.split(":")[2])
        await fail_task(query, user_id, task_id)
    
    elif data.startswith("plan:delete:"):
        task_id = int(data.split(":")[2])
        await delete_task(query, user_id, task_id)
    
    elif data.startswith("plan:edit:"):
        task_id = int(data.split(":")[2])
        context.user_data['edit_task_id'] = task_id
        await show_edit_menu(query, user_id, task_id)
    
    elif data.startswith("plan:edit_title:"):
        task_id = int(data.split(":")[2])
        context.user_data['edit_task_id'] = task_id
        await query.edit_message_text("📝 Yangi nomni kiriting:")
        return EDIT_TASK_TITLE
    
    elif data.startswith("plan:edit_time:"):
        task_id = int(data.split(":")[2])
        context.user_data['edit_task_id'] = task_id
        await query.edit_message_text(
            "⏰ Yangi vaqtni kiriting:\n_(Format: HH:MM, masalan 14:30)_",
            parse_mode="Markdown"
        )
        return EDIT_TASK_TIME
    
    elif data == "plan:export_week":
        await export_tasks_excel(query, user_id, "week")
    
    elif data == "plan:export_month":
        await export_tasks_excel(query, user_id, "month")
    
    elif data == "plan:back":
        await show_planner_main(query, user_id)
    
    return ConversationHandler.END


async def show_today_tasks(query, user_id: int):
    """Bugungi vazifalar"""
    today = datetime.now().strftime('%Y-%m-%d')
    
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, title, due_time, is_recurring
            FROM tasks 
            WHERE user_id = ? AND status = 'pending'
            AND (due_date = ? OR due_date IS NULL OR is_recurring = 1)
            ORDER BY due_time ASC
        """, (user_id, today))
        tasks = cursor.fetchall()
    
    if not tasks:
        text = "📅 *Bugungi vazifalar*\n\n✨ Vazifa yo'q!"
    else:
        text = f"📅 *Bugungi vazifalar* ({len(tasks)} ta)\n\n"
        for t in tasks:
            recurring = "🔄" if t[3] else "📌"
            time_str = f"⏰{t[2]}" if t[2] else ""
            text += f"{recurring} {t[1]} {time_str}\n"
    
    keyboard = []
    for t in tasks[:8]:
        keyboard.append([
            InlineKeyboardButton(f"📝 {t[1][:15]}", callback_data=f"plan:detail:{t[0]}")
        ])
    
    keyboard.append([InlineKeyboardButton("➕ Yangi", callback_data="plan:new")])
    keyboard.append([InlineKeyboardButton("⬅️ Orqaga", callback_data="plan:back")])
    
    await query.edit_message_text(
        text, parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def show_recurring_tasks(query, user_id: int):
    """Har kungi vazifalar"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, title, due_time FROM tasks 
            WHERE user_id = ? AND is_recurring = 1 AND status = 'pending'
            ORDER BY due_time ASC
        """, (user_id,))
        tasks = cursor.fetchall()
    
    if not tasks:
        text = "🔄 *Har kungi vazifalar*\n\n_Yo'q_"
    else:
        text = f"🔄 *Har kungi vazifalar* ({len(tasks)} ta)\n\n"
        for t in tasks:
            time_str = f"⏰{t[2]}" if t[2] else ""
            text += f"• {t[1]} {time_str}\n"
    
    keyboard = []
    for t in tasks[:5]:
        keyboard.append([InlineKeyboardButton(f"📝 {t[1][:20]}", callback_data=f"plan:detail:{t[0]}")])
    keyboard.append([InlineKeyboardButton("⬅️ Orqaga", callback_data="plan:back")])
    
    await query.edit_message_text(
        text, parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def show_all_tasks(query, user_id: int):
    """Barcha vazifalar"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, title, due_date, is_recurring FROM tasks 
            WHERE user_id = ? AND status = 'pending'
            ORDER BY due_date ASC LIMIT 15
        """, (user_id,))
        tasks = cursor.fetchall()
    
    if not tasks:
        text = "📋 *Barcha vazifalar*\n\n_Yo'q_"
    else:
        text = f"📋 *Barcha vazifalar* ({len(tasks)} ta)\n\n"
        for t in tasks:
            recurring = "🔄" if t[3] else "📌"
            date_str = t[2] if t[2] else "Sanasiz"
            text += f"{recurring} {t[1]} - _{date_str}_\n"
    
    keyboard = []
    for t in tasks[:5]:
        keyboard.append([InlineKeyboardButton(f"📝 {t[1][:20]}", callback_data=f"plan:detail:{t[0]}")])
    keyboard.append([InlineKeyboardButton("⬅️ Orqaga", callback_data="plan:back")])
    
    await query.edit_message_text(
        text, parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def show_task_detail(query, user_id: int, task_id: int):
    """Vazifa tafsilotlari"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, title, due_date, due_time, is_recurring, status
            FROM tasks WHERE id = ? AND user_id = ?
        """, (task_id, user_id))
        task = cursor.fetchone()
    
    if not task:
        await query.edit_message_text("❌ Vazifa topilmadi")
        return
    
    recurring = "🔄 Har kuni" if task[4] else "📌 Bir martalik"
    date_str = task[2] if task[2] else "Sanasiz"
    time_str = task[3] if task[3] else "Vaqtsiz"
    
    text = f"📝 *{task[1]}*\n\n"
    text += f"📅 Sana: {date_str}\n"
    text += f"⏰ Vaqt: {time_str}\n"
    text += f"🏷 Turi: {recurring}\n"
    
    keyboard = [
        [
            InlineKeyboardButton("✅ Bajarildi", callback_data=f"plan:complete:{task_id}"),
            InlineKeyboardButton("❌ Bajarilmadi", callback_data=f"plan:fail:{task_id}")
        ],
        [InlineKeyboardButton("✏️ Tahrirlash", callback_data=f"plan:edit:{task_id}")],
        [InlineKeyboardButton("🗑 O'chirish", callback_data=f"plan:delete:{task_id}")],
        [InlineKeyboardButton("⬅️ Orqaga", callback_data="plan:today")]
    ]
    
    await query.edit_message_text(
        text, parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def show_edit_menu(query, user_id: int, task_id: int):
    """Tahrirlash menyusi"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT title FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id))
        task = cursor.fetchone()
    
    if not task:
        await query.edit_message_text("❌ Vazifa topilmadi")
        return
    
    keyboard = [
        [InlineKeyboardButton("📝 Nomini o'zgartirish", callback_data=f"plan:edit_title:{task_id}")],
        [InlineKeyboardButton("⏰ Vaqtni o'zgartirish", callback_data=f"plan:edit_time:{task_id}")],
        [InlineKeyboardButton("⬅️ Orqaga", callback_data=f"plan:detail:{task_id}")]
    ]
    
    await query.edit_message_text(
        f"✏️ *{task[0]}* tahrirlash\n\nNimani o'zgartirmoqchisiz?",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def complete_task(query, user_id: int, task_id: int):
    """Vazifani bajarilgan deb belgilash"""
    now = datetime.now()
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT is_recurring FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id))
        row = cursor.fetchone()
        
        if row and row[0]:  # Recurring
            cursor.execute("""
                UPDATE tasks SET last_notified = ? WHERE id = ?
            """, (now.strftime('%Y-%m-%d'), task_id))
        else:
            cursor.execute("""
                UPDATE tasks SET status = 'completed', completed_at = ? WHERE id = ?
            """, (now.strftime('%Y-%m-%d %H:%M:%S'), task_id))
        
        # Log yozish
        cursor.execute("""
            INSERT INTO task_logs (task_id, user_id, status, date)
            VALUES (?, ?, 'completed', ?)
        """, (task_id, user_id, now.strftime('%Y-%m-%d')))
        
        conn.commit()
    
    await query.answer("✅ Bajarildi!")
    await show_today_tasks(query, user_id)


async def fail_task(query, user_id: int, task_id: int):
    """Vazifani bajarilmagan deb belgilash"""
    now = datetime.now()
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE tasks SET status = 'failed', completed_at = ? WHERE id = ?
        """, (now.strftime('%Y-%m-%d %H:%M:%S'), task_id))
        
        # Log yozish
        cursor.execute("""
            INSERT INTO task_logs (task_id, user_id, status, date)
            VALUES (?, ?, 'failed', ?)
        """, (task_id, user_id, now.strftime('%Y-%m-%d')))
        
        conn.commit()
    
    await query.answer("❌ Bajarilmadi deb belgilandi")
    await show_today_tasks(query, user_id)


async def delete_task(query, user_id: int, task_id: int):
    """Vazifani o'chirish"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id))
        conn.commit()
    
    await query.answer("🗑 O'chirildi!")
    await show_today_tasks(query, user_id)


async def show_planner_main(query, user_id: int):
    """Asosiy menyu"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM tasks WHERE user_id = ? AND status = 'pending'", (user_id,))
        pending = cursor.fetchone()[0]
    
    text = f"📋 *Rejalashtirish*\n\n⏳ Bajarilmagan: *{pending}* ta"
    
    keyboard = [
        [InlineKeyboardButton("➕ Yangi vazifa", callback_data="plan:new")],
        [InlineKeyboardButton("📅 Bugungi", callback_data="plan:today")],
        [InlineKeyboardButton("🔄 Har kungi", callback_data="plan:recurring")],
        [InlineKeyboardButton("📋 Barchasi", callback_data="plan:all")],
        [InlineKeyboardButton("📊 Statistika", callback_data="plan:stats")],
        [InlineKeyboardButton("📅 Tabel", callback_data="plan:table")]
    ]
    
    await query.edit_message_text(
        text, parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# ========== STATISTIKA ==========

async def show_task_stats(query, user_id: int):
    """Vazifalar statistikasi"""
    now = datetime.now()
    today = now.strftime('%Y-%m-%d')
    week_ago = (now - timedelta(days=7)).strftime('%Y-%m-%d')
    month_ago = (now - timedelta(days=30)).strftime('%Y-%m-%d')
    
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # Haftalik
        cursor.execute("""
            SELECT status, COUNT(*) FROM task_logs 
            WHERE user_id = ? AND date >= ?
            GROUP BY status
        """, (user_id, week_ago))
        weekly = {r[0]: r[1] for r in cursor.fetchall()}
        
        # Oylik
        cursor.execute("""
            SELECT status, COUNT(*) FROM task_logs 
            WHERE user_id = ? AND date >= ?
            GROUP BY status
        """, (user_id, month_ago))
        monthly = {r[0]: r[1] for r in cursor.fetchall()}
    
    w_completed = weekly.get('completed', 0)
    w_failed = weekly.get('failed', 0)
    w_total = w_completed + w_failed
    w_rate = (w_completed / w_total * 100) if w_total > 0 else 0
    
    m_completed = monthly.get('completed', 0)
    m_failed = monthly.get('failed', 0)
    m_total = m_completed + m_failed
    m_rate = (m_completed / m_total * 100) if m_total > 0 else 0
    
    # Progress bar
    def progress_bar(rate):
        filled = int(rate / 10)
        return "🟩" * filled + "⬜" * (10 - filled)
    
    text = "📊 *Vazifalar statistikasi*\n\n"
    text += f"*📅 Haftalik:*\n"
    text += f"  ✅ Bajarildi: {w_completed}\n"
    text += f"  ❌ Bajarilmadi: {w_failed}\n"
    text += f"  {progress_bar(w_rate)} {w_rate:.0f}%\n\n"
    text += f"*📅 Oylik:*\n"
    text += f"  ✅ Bajarildi: {m_completed}\n"
    text += f"  ❌ Bajarilmadi: {m_failed}\n"
    text += f"  {progress_bar(m_rate)} {m_rate:.0f}%"
    
    keyboard = [
        [InlineKeyboardButton("📅 Haftalik tabel", callback_data="plan:weekly_table")],
        [InlineKeyboardButton("📅 Oylik tabel", callback_data="plan:monthly_table")],
        [InlineKeyboardButton("⬅️ Orqaga", callback_data="plan:back")]
    ]
    
    await query.edit_message_text(
        text, parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def show_table_menu(query, user_id: int):
    """Tabel menyusi"""
    keyboard = [
        [InlineKeyboardButton("📅 Haftalik tabel", callback_data="plan:weekly_table")],
        [InlineKeyboardButton("📅 Oylik tabel", callback_data="plan:monthly_table")],
        [InlineKeyboardButton("📊 Haftalik Excel", callback_data="plan:export_week")],
        [InlineKeyboardButton("📊 Oylik Excel", callback_data="plan:export_month")],
        [InlineKeyboardButton("⬅️ Orqaga", callback_data="plan:back")]
    ]
    
    await query.edit_message_text(
        "📅 *Tabel ko'rinishi*\n\nQaysi davr uchun?",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def show_weekly_table(query, user_id: int):
    """Haftalik tabel"""
    now = datetime.now()
    
    days = []
    for i in range(6, -1, -1):
        day = now - timedelta(days=i)
        days.append(day.strftime('%Y-%m-%d'))
    
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT date as day, status, COUNT(*) 
            FROM task_logs 
            WHERE user_id = ? AND date >= ?
            GROUP BY date, status
        """, (user_id, days[0]))
        results = cursor.fetchall()
    
    # Organize data
    data = {}
    for day in days:
        data[day] = {'completed': 0, 'failed': 0}
    
    for r in results:
        if r[0] in data:
            data[r[0]][r[1]] = r[2]
    
    # Build table
    text = "📅 *Haftalik tabel*\n\n"
    text += "```\n"
    text += "Kun  | ✅ | ❌ | %\n"
    text += "-----+----+----+-----\n"
    
    for day in days:
        d = datetime.strptime(day, '%Y-%m-%d')
        day_name = d.strftime('%a')
        c = data[day]['completed']
        f = data[day]['failed']
        total = c + f
        rate = (c / total * 100) if total > 0 else 0
        text += f"{day_name}  | {c:2} | {f:2} | {rate:3.0f}%\n"
    
    text += "```"
    
    keyboard = [[InlineKeyboardButton("⬅️ Orqaga", callback_data="plan:stats")]]
    
    await query.edit_message_text(
        text, parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def show_monthly_table(query, user_id: int):
    """Oylik tabel"""
    now = datetime.now()
    
    # So'nggi 4 hafta
    weeks = []
    for i in range(3, -1, -1):
        week_start = now - timedelta(days=now.weekday() + 7*i)
        week_end = week_start + timedelta(days=6)
        weeks.append({
            'start': week_start.strftime('%Y-%m-%d'),
            'end': week_end.strftime('%Y-%m-%d'),
            'label': f"{week_start.strftime('%d.%m')}"
        })
    
    with get_connection() as conn:
        cursor = conn.cursor()
        
        week_data = []
        for w in weeks:
            cursor.execute("""
                SELECT status, COUNT(*) FROM task_logs 
                WHERE user_id = ? AND date BETWEEN ? AND ?
                GROUP BY status
            """, (user_id, w['start'], w['end']))
            results = {r[0]: r[1] for r in cursor.fetchall()}
            week_data.append({
                'label': w['label'],
                'completed': results.get('completed', 0),
                'failed': results.get('failed', 0)
            })
    
    text = "📅 *Oylik tabel (4 hafta)*\n\n"
    text += "```\n"
    text += "Hafta  | ✅ | ❌ | %\n"
    text += "-------+----+----+-----\n"
    
    for w in week_data:
        c = w['completed']
        f = w['failed']
        total = c + f
        rate = (c / total * 100) if total > 0 else 0
        text += f"{w['label']} | {c:2} | {f:2} | {rate:3.0f}%\n"
    
    text += "```"
    
    keyboard = [[InlineKeyboardButton("⬅️ Orqaga", callback_data="plan:stats")]]
    
    await query.edit_message_text(
        text, parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# ========== CONVERSATION HANDLERS ==========

async def task_title_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Vazifa nomi"""
    title = update.message.text.strip()
    
    if len(title) < 2:
        await update.message.reply_text("❌ Nom kamida 2 ta harf bo'lishi kerak!")
        return TASK_TITLE
    
    context.user_data['task_title'] = title
    
    keyboard = [
        [InlineKeyboardButton("📌 Bir martalik", callback_data="task_type:once")],
        [InlineKeyboardButton("🔄 Har kuni", callback_data="task_type:daily")]
    ]
    
    await update.message.reply_text(
        f"📝 *{title}*\n\nVazifa turi?",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return TASK_TYPE


async def task_type_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Vazifa turi"""
    query = update.callback_query
    await query.answer()
    
    context.user_data['is_recurring'] = (query.data == "task_type:daily")
    
    keyboard = [
        [InlineKeyboardButton("📅 Bugun", callback_data="task_date:today")],
        [InlineKeyboardButton("📅 Ertaga", callback_data="task_date:tomorrow")],
        [InlineKeyboardButton("⏭ Sanasiz", callback_data="task_date:skip")]
    ]
    
    await query.edit_message_text(
        "📅 Qachon?",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return TASK_DATE


async def task_date_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Sana tanlash"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    if data == "task_date:today":
        context.user_data['due_date'] = datetime.now().date()
    elif data == "task_date:tomorrow":
        context.user_data['due_date'] = (datetime.now() + timedelta(days=1)).date()
    else:
        context.user_data['due_date'] = None
    
    keyboard = [
        [
            InlineKeyboardButton("06:00", callback_data="task_time:06:00"),
            InlineKeyboardButton("07:00", callback_data="task_time:07:00"),
            InlineKeyboardButton("08:00", callback_data="task_time:08:00")
        ],
        [
            InlineKeyboardButton("09:00", callback_data="task_time:09:00"),
            InlineKeyboardButton("10:00", callback_data="task_time:10:00"),
            InlineKeyboardButton("12:00", callback_data="task_time:12:00")
        ],
        [
            InlineKeyboardButton("14:00", callback_data="task_time:14:00"),
            InlineKeyboardButton("16:00", callback_data="task_time:16:00"),
            InlineKeyboardButton("18:00", callback_data="task_time:18:00")
        ],
        [
            InlineKeyboardButton("20:00", callback_data="task_time:20:00"),
            InlineKeyboardButton("22:00", callback_data="task_time:22:00"),
            InlineKeyboardButton("✏️ Boshqa", callback_data="task_time:custom")
        ],
        [InlineKeyboardButton("⏭ O'tkazish", callback_data="task_time:skip")]
    ]
    
    await query.edit_message_text(
        "⏰ Soat nechida eslataylik?",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return TASK_TIME


async def task_time_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Vaqt tanlash"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    data = query.data
    
    if data == "task_time:custom":
        await query.edit_message_text(
            "⏰ *Vaqtni kiriting:*\n_(Format: HH:MM, masalan 14:30)_",
            parse_mode="Markdown"
        )
        return TASK_CUSTOM_TIME
    
    title = context.user_data.get('task_title', 'Vazifa')
    due_date = context.user_data.get('due_date')
    is_recurring = context.user_data.get('is_recurring', False)
    
    if data == "task_time:skip":
        due_time = None
    else:
        due_time = data.replace("task_time:", "")
    
    # Saqlash
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO tasks (user_id, title, due_date, due_time, is_recurring)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, title, due_date, due_time, is_recurring))
        conn.commit()
    
    context.user_data.clear()
    
    type_text = "🔄 Har kuni" if is_recurring else "📌 Bir martalik"
    time_text = due_time if due_time else "Vaqtsiz"
    date_text = str(due_date) if due_date else "Sanasiz"
    
    await query.edit_message_text(
        f"✅ *Vazifa qo'shildi!*\n\n"
        f"📝 {title}\n"
        f"📅 {date_text}\n"
        f"⏰ {time_text}\n"
        f"{type_text}",
        parse_mode="Markdown"
    )
    return ConversationHandler.END


async def task_custom_time_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Ixtiyoriy vaqt kiritish"""
    user_id = update.effective_user.id
    text = update.message.text.strip()
    
    # Vaqtni tekshirish
    try:
        if ":" in text:
            parts = text.split(":")
            hour = int(parts[0])
            minute = int(parts[1])
            if 0 <= hour <= 23 and 0 <= minute <= 59:
                due_time = f"{hour:02d}:{minute:02d}"
            else:
                raise ValueError()
        else:
            raise ValueError()
    except:
        await update.message.reply_text(
            "❌ Noto'g'ri format!\n\n"
            "Masalan: 14:30 yoki 09:00"
        )
        return TASK_CUSTOM_TIME
    
    title = context.user_data.get('task_title', 'Vazifa')
    due_date = context.user_data.get('due_date')
    is_recurring = context.user_data.get('is_recurring', False)
    
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO tasks (user_id, title, due_date, due_time, is_recurring)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, title, due_date, due_time, is_recurring))
        conn.commit()
    
    context.user_data.clear()
    
    type_text = "🔄 Har kuni" if is_recurring else "📌 Bir martalik"
    date_text = str(due_date) if due_date else "Sanasiz"
    
    await update.message.reply_text(
        f"✅ *Vazifa qo'shildi!*\n\n"
        f"📝 {title}\n"
        f"📅 {date_text}\n"
        f"⏰ {due_time}\n"
        f"{type_text}",
        parse_mode="Markdown"
    )
    return ConversationHandler.END


async def edit_task_title_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Vazifa nomini tahrirlash"""
    user_id = update.effective_user.id
    task_id = context.user_data.get('edit_task_id')
    new_title = update.message.text.strip()
    
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE tasks SET title = ? WHERE id = ? AND user_id = ?", 
                      (new_title, task_id, user_id))
        conn.commit()
    
    await update.message.reply_text(f"✅ Nom yangilandi: {new_title}")
    return ConversationHandler.END


async def edit_task_time_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Vazifa vaqtini tahrirlash"""
    user_id = update.effective_user.id
    task_id = context.user_data.get('edit_task_id')
    text = update.message.text.strip()
    
    try:
        parts = text.split(":")
        hour = int(parts[0])
        minute = int(parts[1])
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            new_time = f"{hour:02d}:{minute:02d}"
        else:
            raise ValueError()
    except:
        await update.message.reply_text("❌ Noto'g'ri format! Masalan: 14:30")
        return EDIT_TASK_TIME
    
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE tasks SET due_time = ? WHERE id = ? AND user_id = ?", 
                      (new_time, task_id, user_id))
        conn.commit()
    
    await update.message.reply_text(f"✅ Vaqt yangilandi: {new_time}")
    return ConversationHandler.END


async def cancel_task(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Bekor qilish"""
    context.user_data.clear()
    lang = get_user_language(update.effective_user.id)
    await update.message.reply_text(
        "❌ Bekor qilindi",
        reply_markup=main_menu_keyboard(lang)
    )
    return ConversationHandler.END


# ========== ESLATMALAR ==========

async def check_task_reminders(application):
    """Eslatmalar va 10 daqiqa keyin so'rash"""
    now = datetime.now()
    current_time = now.strftime('%H:%M')
    today = now.strftime('%Y-%m-%d')
    
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # 1. Yangi eslatmalar (o'z vaqtida)
        cursor.execute("""
            SELECT id, user_id, title, due_time, is_recurring FROM tasks 
            WHERE status = 'pending' AND due_time = ?
            AND (
                (is_recurring = 1 AND (last_notified IS NULL OR last_notified != ?))
                OR (is_recurring = 0 AND due_date = ?)
            )
        """, (current_time, today, today))
        tasks = cursor.fetchall()
        
        for task in tasks:
            task_id, user_id, title, due_time, is_recurring = task
            try:
                type_text = "🔄 Har kungi" if is_recurring else "📌"
                await application.bot.send_message(
                    chat_id=user_id,
                    text=f"⏰ *Vazifa eslatmasi!*\n\n{type_text} *{title}*\n⏰ {due_time}",
                    parse_mode="Markdown"
                )
                cursor.execute("UPDATE tasks SET last_notified = ? WHERE id = ?", (today, task_id))
                conn.commit()
            except Exception as e:
                print(f"Eslatma xatosi: {e}")
        
        # 2. 10 daqiqa keyin so'rash (vaqt + 10 daqiqa)
        check_time = (now - timedelta(minutes=10)).strftime('%H:%M')
        
        cursor.execute("""
            SELECT id, user_id, title, due_time, is_recurring FROM tasks 
            WHERE status = 'pending' AND due_time = ?
            AND last_notified = ?
            AND (
                (is_recurring = 1)
                OR (is_recurring = 0 AND due_date = ?)
            )
        """, (check_time, today, today))
        tasks_to_check = cursor.fetchall()
        
        for task in tasks_to_check:
            task_id, user_id, title, due_time, is_recurring = task
            try:
                keyboard = InlineKeyboardMarkup([
                    [
                        InlineKeyboardButton("✅ Bajarildi", callback_data=f"task_check:done:{task_id}"),
                        InlineKeyboardButton("❌ Bajarilmadi", callback_data=f"task_check:fail:{task_id}")
                    ]
                ])
                
                await application.bot.send_message(
                    chat_id=user_id,
                    text=f"❓ *Vazifa bajarildimi?*\n\n📝 *{title}*\n⏰ {due_time}",
                    parse_mode="Markdown",
                    reply_markup=keyboard
                )
                
                # Bugun yana so'ramaslik uchun vaqtni o'zgartirish
                cursor.execute("UPDATE tasks SET last_notified = ? WHERE id = ?", (today + "_checked", task_id))
                conn.commit()
            except Exception as e:
                print(f"So'rash xatosi: {e}")


async def handle_task_check_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """10 daqiqa keyin so'rashga javob"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    data = query.data  # task_check:done:123 yoki task_check:fail:123
    
    parts = data.split(":")
    action = parts[1]
    task_id = int(parts[2])
    
    now = datetime.now()
    today = now.strftime('%Y-%m-%d')
    
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # Vazifa tekshirish
        cursor.execute("SELECT title, is_recurring FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id))
        row = cursor.fetchone()
        
        if not row:
            await query.edit_message_text("❌ Vazifa topilmadi")
            return
        
        title, is_recurring = row
        
        if action == "done":
            if is_recurring:
                # Har kungi - faqat bugun bajarildi
                cursor.execute("UPDATE tasks SET last_notified = ? WHERE id = ?", (today, task_id))
            else:
                # Bir martalik - butunlay bajarildi
                cursor.execute("""
                    UPDATE tasks SET status = 'completed', completed_at = ? WHERE id = ?
                """, (now.strftime('%Y-%m-%d %H:%M:%S'), task_id))
            
            # Log
            cursor.execute("""
                INSERT INTO task_logs (task_id, user_id, status, date)
                VALUES (?, ?, 'completed', ?)
            """, (task_id, user_id, today))
            
            await query.edit_message_text(f"✅ *{title}* bajarildi!", parse_mode="Markdown")
        
        else:  # fail
            if is_recurring:
                # Har kungi - bugun bajarilmadi
                cursor.execute("UPDATE tasks SET last_notified = ? WHERE id = ?", (today, task_id))
            else:
                cursor.execute("""
                    UPDATE tasks SET status = 'failed', completed_at = ? WHERE id = ?
                """, (now.strftime('%Y-%m-%d %H:%M:%S'), task_id))
            
            # Log
            cursor.execute("""
                INSERT INTO task_logs (task_id, user_id, status, date)
                VALUES (?, ?, 'failed', ?)
            """, (task_id, user_id, today))
            
            await query.edit_message_text(f"❌ *{title}* bajarilmadi", parse_mode="Markdown")
        
        conn.commit()


# ========== EXCEL EXPORT ==========

async def export_tasks_excel(query, user_id: int, period: str = "month"):
    """Vazifalarni Excel ga eksport qilish - har oy alohida sheet"""
    import os
    import tempfile
    import calendar
    
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
        from openpyxl.utils import get_column_letter
    except ImportError:
        await query.edit_message_text("⚠️ Excel eksport uchun openpyxl kerak!")
        return
    
    now = datetime.now()
    current_year = now.year
    
    # O'zbek tilidagi oy nomlari
    MONTH_NAMES = {
        1: "Yanvar", 2: "Fevral", 3: "Mart", 4: "Aprel",
        5: "May", 6: "Iyun", 7: "Iyul", 8: "Avgust",
        9: "Sentyabr", 10: "Oktyabr", 11: "Noyabr", 12: "Dekabr"
    }
    
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # Foydalanuvchi har kungi vazifalarini olish
        cursor.execute("""
            SELECT id, title FROM tasks 
            WHERE user_id = ? AND is_recurring = 1
            ORDER BY title
        """, (user_id,))
        tasks = cursor.fetchall()
        
        if not tasks:
            await query.edit_message_text("📭 Har kungi vazifalar topilmadi")
            return
        
        # Barcha loglarni olish
        task_logs = {}
        for task in tasks:
            task_id, title = task
            task_logs[task_id] = {'title': title, 'dates': {}}
            
            # Task loglaridan olish
            cursor.execute("""
                SELECT date, status FROM task_logs 
                WHERE task_id = ? AND strftime('%Y', date) = ?
            """, (task_id, str(current_year)))
            
            logs = cursor.fetchall()
            for log in logs:
                task_logs[task_id]['dates'][log[0]] = log[1]
                
            # Eskidan qolgan last_notified ni ham tekshirish (fallback)
            cursor.execute("SELECT last_notified FROM tasks WHERE id = ?", (task_id,))
            row = cursor.fetchone()
            if row and row[0] and not row[0].endswith('_checked'):
                if row[0] not in task_logs[task_id]['dates']:
                    task_logs[task_id]['dates'][row[0]] = 'completed'
    
    # Workbook yaratish
    wb = Workbook()
    wb.remove(wb.active)  # Default sheetni o'chirish
    
    # Styles
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    green_fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
    red_fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
    center = Alignment(horizontal="center", vertical="center")
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # Har bir oy uchun sheet yaratish (joriy yil)
    for month in range(1, 13):
        month_name = MONTH_NAMES[month]
        ws = wb.create_sheet(title=month_name)
        
        # Oydagi kunlar soni
        days_in_month = calendar.monthrange(current_year, month)[1]
        
        # Header - Vazifa
        cell = ws.cell(row=1, column=1, value="Vazifa")
        cell.font = header_font
        cell.fill = header_fill
        cell.border = thin_border
        cell.alignment = center
        
        # Header - kunlar (1, 2, 3, ...)
        for day in range(1, days_in_month + 1):
            cell = ws.cell(row=1, column=day + 1, value=day)
            cell.font = header_font
            cell.fill = header_fill
            cell.border = thin_border
            cell.alignment = center
        
        # Header - Foiz
        percent_col = days_in_month + 2
        cell = ws.cell(row=1, column=percent_col, value="Foiz")
        cell.font = header_font
        cell.fill = header_fill
        cell.border = thin_border
        cell.alignment = center
        
        # Data
        row_idx = 2
        for task_id, data in task_logs.items():
            # Vazifa nomi
            ws.cell(row=row_idx, column=1, value=data['title']).border = thin_border
            
            completed_count = 0
            
            # Har bir kun uchun
            for day in range(1, days_in_month + 1):
                date_str = f"{current_year}-{month:02d}-{day:02d}"
                cell = ws.cell(row=row_idx, column=day + 1)
                cell.border = thin_border
                cell.alignment = center
                
                status = data['dates'].get(date_str)
                if status == 'completed':
                    cell.value = "+"
                    cell.fill = green_fill
                    completed_count += 1
                elif status == 'failed':
                    cell.value = "-"
                    cell.fill = red_fill
                else:
                    cell.value = ""
            
            # Foiz
            percent = (completed_count / days_in_month * 100) if days_in_month > 0 else 0
            percent_cell = ws.cell(row=row_idx, column=percent_col, value=f"{percent:.0f}%")
            percent_cell.border = thin_border
            percent_cell.alignment = center
            
            if percent >= 80:
                percent_cell.fill = green_fill
            elif percent < 50:
                percent_cell.fill = red_fill
            
            row_idx += 1
        
        # Column width
        ws.column_dimensions['A'].width = 25
        for col in range(2, percent_col + 1):
            ws.column_dimensions[get_column_letter(col)].width = 4
    
    # Faylni saqlash
    filename = f"vazifalar_tabel_{current_year}.xlsx"
    
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
        tmp_path = tmp.name
        wb.save(tmp_path)
    
    # Faylni yuborish
    await query.delete_message()
    
    await query.message.reply_document(
        document=open(tmp_path, 'rb'),
        filename=filename,
        caption=f"✅ *{current_year}-yil vazifalar tabeli tayyor!*\n\n"
                f"📊 12 ta sheet: Yanvar - Dekabr\n"
                f"+ = bajarildi, - = bajarilmadi\n"
                f"Oxirgi ustunda foiz",
        parse_mode="Markdown"
    )
    
    os.unlink(tmp_path)


