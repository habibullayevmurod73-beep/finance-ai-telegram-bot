"""Aqilli Hisobchi Bot - Ma'lumotlar bazasi"""

import sqlite3
from datetime import datetime, date
from typing import List, Optional
from contextlib import contextmanager

from config import DATABASE_FILE
from models import User, Transaction, Debt, DebtPayment

# Axlat qutisidagi (yumshoq o'chirilgan) yozuvlarni chiqarib tashlash sharti
NOT_DELETED = "COALESCE(is_deleted, 0) = 0"

DB_DATETIME_FMT = "%Y-%m-%d %H:%M:%S"


@contextmanager
def get_connection():
    """Ma'lumotlar bazasiga ulanish"""
    conn = sqlite3.connect(DATABASE_FILE, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 15000")
    try:
        yield conn
    finally:
        conn.close()


def init_database():
    """Jadvallarni yaratish"""
    with get_connection() as conn:
        cursor = conn.cursor()

        # Foydalanuvchilar jadvali
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                language TEXT DEFAULT 'uz',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Tranzaksiyalar jadvali (kirim/chiqim)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                type TEXT NOT NULL,
                amount REAL NOT NULL,
                currency TEXT DEFAULT 'sum',
                category TEXT NOT NULL,
                description TEXT,
                date DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        # Qarzlar jadvali
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS debts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                type TEXT NOT NULL,
                person_name TEXT NOT NULL,
                phone TEXT,
                amount REAL NOT NULL,
                remaining REAL NOT NULL,
                currency TEXT DEFAULT 'sum',
                description TEXT,
                due_date DATE,
                is_paid BOOLEAN DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        # Qarz to'lovlari jadvali
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS debt_payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                debt_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                date DATETIME DEFAULT CURRENT_TIMESTAMP,
                note TEXT,
                FOREIGN KEY (debt_id) REFERENCES debts(id)
            )
        """)

        # ===================== OBUNA TIZIMI =====================
        # Obunalar jadvali
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS subscriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL UNIQUE,
                expires_at DATETIME NOT NULL,
                is_trial BOOLEAN DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        # To'lov so'rovlari jadvali
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS payment_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                status TEXT DEFAULT 'pending',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                confirmed_at DATETIME,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        # ===================== BUDJET TIZIMI =====================
        # Budjetlar jadvali
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                category TEXT,
                amount REAL NOT NULL,
                currency TEXT DEFAULT 'sum',
                period TEXT DEFAULT 'monthly',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        # ===================== MAQSADLAR TIZIMI =====================
        # Maqsadlar jadvali
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                target_amount REAL NOT NULL,
                current_amount REAL DEFAULT 0,
                currency TEXT DEFAULT 'sum',
                deadline DATE,
                is_completed BOOLEAN DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        # ===================== MIGRATSIYA =====================
        # Mavjud database uchun yangi ustunlarni qo'shish
        migrations = [
            "ALTER TABLE users ADD COLUMN language TEXT DEFAULT 'uz'",
            # Axlat qutisi (yumshoq o'chirish)
            "ALTER TABLE transactions ADD COLUMN is_deleted BOOLEAN DEFAULT 0",
            "ALTER TABLE transactions ADD COLUMN deleted_at DATETIME",
            "ALTER TABLE debts ADD COLUMN is_deleted BOOLEAN DEFAULT 0",
            "ALTER TABLE debts ADD COLUMN deleted_at DATETIME",
        ]
        for sql in migrations:
            try:
                cursor.execute(sql)
            except sqlite3.OperationalError:
                pass  # Ustun allaqachon mavjud

        # Tezlik uchun indekslar
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_trans_user_date ON transactions(user_id, date)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_debts_user ON debts(user_id, is_paid)")

        cursor.execute("PRAGMA journal_mode = WAL")
        conn.commit()


# ===================== FOYDALANUVCHILAR =====================

def get_or_create_user(user_id: int, username: str = None, first_name: str = None) -> User:
    """Foydalanuvchini olish yoki yaratish"""
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()

        if row:
            return User(
                id=row['id'],
                username=row['username'],
                first_name=row['first_name'],
                created_at=datetime.fromisoformat(row['created_at'])
            )
        else:
            cursor.execute(
                "INSERT INTO users (id, username, first_name) VALUES (?, ?, ?)",
                (user_id, username, first_name)
            )
            conn.commit()
            return User(
                id=user_id,
                username=username,
                first_name=first_name,
                created_at=datetime.now()
            )


def get_user_language(user_id: int) -> str:
    """Foydalanuvchi tilini olish"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT language FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        if row and row['language']:
            return row['language']
        return "uz"


def set_user_language(user_id: int, language: str) -> bool:
    """Foydalanuvchi tilini o'zgartirish"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE users SET language = ? WHERE id = ?",
            (language, user_id)
        )
        conn.commit()
        return cursor.rowcount > 0


# ===================== TRANZAKSIYALAR =====================

def add_transaction(user_id: int, trans_type: str, amount: float,
                   category: str, currency: str = "sum",
                   description: str = None) -> Transaction:
    """Yangi tranzaksiya qo'shish"""
    with get_connection() as conn:
        cursor = conn.cursor()

        # Mahalliy vaqtni ishlatish (UTC emas)
        local_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cursor.execute("""
            INSERT INTO transactions (user_id, type, amount, currency, category, description, date)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (user_id, trans_type, amount, currency, category, description, local_now))

        conn.commit()

        return Transaction(
            id=cursor.lastrowid,
            user_id=user_id,
            type=trans_type,
            amount=amount,
            currency=currency,
            category=category,
            description=description,
            date=datetime.now()
        )


def get_transactions(user_id: int, trans_type: str = None,
                     start_date: datetime = None,
                     end_date: datetime = None) -> List[Transaction]:
    """Tranzaksiyalarni olish"""
    with get_connection() as conn:
        cursor = conn.cursor()

        query = f"SELECT * FROM transactions WHERE user_id = ? AND {NOT_DELETED}"
        params = [user_id]

        if trans_type:
            query += " AND type = ?"
            params.append(trans_type)

        if start_date:
            query += " AND date >= ?"
            params.append(start_date.strftime("%Y-%m-%d %H:%M:%S"))

        if end_date:
            query += " AND date <= ?"
            params.append(end_date.strftime("%Y-%m-%d %H:%M:%S"))

        query += " ORDER BY date DESC"

        cursor.execute(query, params)
        rows = cursor.fetchall()

        return [
            Transaction(
                id=row['id'],
                user_id=row['user_id'],
                type=row['type'],
                amount=row['amount'],
                currency=row['currency'],
                category=row['category'],
                description=row['description'],
                date=datetime.fromisoformat(row['date'])
            )
            for row in rows
        ]


def get_total_by_type(user_id: int, trans_type: str,
                      start_date: datetime = None,
                      end_date: datetime = None) -> dict:
    """Umumiy summani hisoblash (valyuta bo'yicha)"""
    with get_connection() as conn:
        cursor = conn.cursor()

        query = f"""
            SELECT currency, SUM(amount) as total
            FROM transactions
            WHERE user_id = ? AND type = ? AND {NOT_DELETED}
        """
        params = [user_id, trans_type]

        if start_date:
            query += " AND date >= ?"
            params.append(start_date.strftime("%Y-%m-%d %H:%M:%S"))

        if end_date:
            query += " AND date <= ?"
            params.append(end_date.strftime("%Y-%m-%d %H:%M:%S"))

        query += " GROUP BY currency"

        cursor.execute(query, params)
        rows = cursor.fetchall()

        return {row['currency']: row['total'] or 0 for row in rows}


def get_expenses_by_category(user_id: int, start_date: datetime = None,
                             end_date: datetime = None) -> dict:
    """Kategoriya bo'yicha xarajatlar"""
    with get_connection() as conn:
        cursor = conn.cursor()

        query = f"""
            SELECT category, currency, SUM(amount) as total
            FROM transactions
            WHERE user_id = ? AND type = 'expense' AND {NOT_DELETED}
        """
        params = [user_id]

        if start_date:
            query += " AND date >= ?"
            params.append(start_date.strftime("%Y-%m-%d %H:%M:%S"))

        if end_date:
            query += " AND date <= ?"
            params.append(end_date.strftime("%Y-%m-%d %H:%M:%S"))

        query += " GROUP BY category, currency"

        cursor.execute(query, params)
        rows = cursor.fetchall()

        result = {}
        for row in rows:
            cat = row['category']
            if cat not in result:
                result[cat] = {}
            result[cat][row['currency']] = row['total']

        return result


def delete_transaction(transaction_id: int, user_id: int) -> bool:
    """Tranzaksiyani o'chirish"""
    with get_connection() as conn:
        cursor = conn.cursor()
        # Axlat qutisiga ko'chirish (keyin qaytarish mumkin)
        cursor.execute(
            "UPDATE transactions SET is_deleted = 1, deleted_at = ? WHERE id = ? AND user_id = ?",
            (datetime.now().strftime(DB_DATETIME_FMT), transaction_id, user_id)
        )
        conn.commit()
        return cursor.rowcount > 0


def get_transaction_by_id(transaction_id: int, user_id: int) -> Optional[Transaction]:
    """Tranzaksiyani ID bo'yicha olish"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            f"SELECT * FROM transactions WHERE id = ? AND user_id = ? AND {NOT_DELETED}",
            (transaction_id, user_id)
        )
        row = cursor.fetchone()

        if row:
            return Transaction(
                id=row['id'],
                user_id=row['user_id'],
                type=row['type'],
                amount=row['amount'],
                currency=row['currency'],
                category=row['category'],
                description=row['description'],
                date=datetime.fromisoformat(row['date'])
            )
        return None


def update_transaction(transaction_id: int, user_id: int,
                       amount: float = None, category: str = None,
                       description: str = None) -> bool:
    """Tranzaksiyani yangilash"""
    with get_connection() as conn:
        cursor = conn.cursor()

        updates = []
        params = []

        if amount is not None:
            updates.append("amount = ?")
            params.append(amount)

        if category is not None:
            updates.append("category = ?")
            params.append(category)

        if description is not None:
            updates.append("description = ?")
            params.append(description)

        if not updates:
            return False

        params.extend([transaction_id, user_id])

        query = f"UPDATE transactions SET {', '.join(updates)} WHERE id = ? AND user_id = ?"
        cursor.execute(query, params)
        conn.commit()
        return cursor.rowcount > 0


# ===================== QARZLAR =====================

def add_debt(user_id: int, debt_type: str, person_name: str,
             amount: float, currency: str = "sum",
             phone: str = None, description: str = None,
             due_date: date = None) -> Debt:
    """Yangi qarz qo'shish"""
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO debts
            (user_id, type, person_name, phone, amount, remaining, currency, description, due_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (user_id, debt_type, person_name, phone, amount, amount, currency, description,
              due_date.isoformat() if due_date else None))

        conn.commit()

        return Debt(
            id=cursor.lastrowid,
            user_id=user_id,
            type=debt_type,
            person_name=person_name,
            phone=phone,
            amount=amount,
            remaining=amount,
            currency=currency,
            description=description,
            due_date=due_date,
            is_paid=False,
            created_at=datetime.now()
        )


def get_debts(user_id: int, debt_type: str = None,
              only_active: bool = True) -> List[Debt]:
    """Qarzlarni olish"""
    with get_connection() as conn:
        cursor = conn.cursor()

        query = f"SELECT * FROM debts WHERE user_id = ? AND {NOT_DELETED}"
        params = [user_id]

        if debt_type:
            query += " AND type = ?"
            params.append(debt_type)

        if only_active:
            query += " AND is_paid = 0"

        query += " ORDER BY created_at DESC"

        cursor.execute(query, params)
        rows = cursor.fetchall()

        return [
            Debt(
                id=row['id'],
                user_id=row['user_id'],
                type=row['type'],
                person_name=row['person_name'],
                phone=row['phone'],
                amount=row['amount'],
                remaining=row['remaining'],
                currency=row['currency'],
                description=row['description'],
                due_date=date.fromisoformat(row['due_date']) if row['due_date'] else None,
                is_paid=bool(row['is_paid']),
                created_at=datetime.fromisoformat(row['created_at'])
            )
            for row in rows
        ]


def get_debt_by_id(debt_id: int, user_id: int) -> Optional[Debt]:
    """Qarzni ID bo'yicha olish"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            f"SELECT * FROM debts WHERE id = ? AND user_id = ? AND {NOT_DELETED}",
            (debt_id, user_id)
        )
        row = cursor.fetchone()

        if row:
            return Debt(
                id=row['id'],
                user_id=row['user_id'],
                type=row['type'],
                person_name=row['person_name'],
                phone=row['phone'],
                amount=row['amount'],
                remaining=row['remaining'],
                currency=row['currency'],
                description=row['description'],
                due_date=date.fromisoformat(row['due_date']) if row['due_date'] else None,
                is_paid=bool(row['is_paid']),
                created_at=datetime.fromisoformat(row['created_at'])
            )
        return None


def pay_debt(debt_id: int, amount: float, note: str = None) -> bool:
    """Qarzni to'lash (qisman yoki to'liq)"""
    with get_connection() as conn:
        cursor = conn.cursor()

        # Qarzni olish
        cursor.execute("SELECT remaining FROM debts WHERE id = ?", (debt_id,))
        row = cursor.fetchone()

        if not row:
            return False

        remaining = row['remaining']
        new_remaining = max(0, remaining - amount)
        is_paid = 1 if new_remaining <= 0.0001 else 0

        # Qarzni yangilash
        cursor.execute("""
            UPDATE debts
            SET remaining = ?, is_paid = ?
            WHERE id = ?
        """, (new_remaining, is_paid, debt_id))

        # To'lovni qayd qilish
        cursor.execute("""
            INSERT INTO debt_payments (debt_id, amount, note)
            VALUES (?, ?, ?)
        """, (debt_id, amount, note))

        conn.commit()
        return True


def get_total_debts(user_id: int) -> dict:
    """Umumiy qarzlar (berilgan va olingan)"""
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute(f"""
            SELECT type, currency, SUM(remaining) as total
            FROM debts
            WHERE user_id = ? AND is_paid = 0 AND {NOT_DELETED}
            GROUP BY type, currency
        """, (user_id,))

        rows = cursor.fetchall()

        result = {"given": {}, "taken": {}}
        for row in rows:
            result[row['type']][row['currency']] = row['total']

        return result


def get_overdue_debts(user_id: int) -> List[Debt]:
    """Muddati o'tgan qarzlar"""
    with get_connection() as conn:
        cursor = conn.cursor()

        today = date.today().isoformat()

        cursor.execute(f"""
            SELECT * FROM debts
            WHERE user_id = ? AND is_paid = 0 AND due_date < ? AND {NOT_DELETED}
            ORDER BY due_date
        """, (user_id, today))

        rows = cursor.fetchall()

        return [
            Debt(
                id=row['id'],
                user_id=row['user_id'],
                type=row['type'],
                person_name=row['person_name'],
                phone=row['phone'],
                amount=row['amount'],
                remaining=row['remaining'],
                currency=row['currency'],
                description=row['description'],
                due_date=date.fromisoformat(row['due_date']) if row['due_date'] else None,
                is_paid=bool(row['is_paid']),
                created_at=datetime.fromisoformat(row['created_at'])
            )
            for row in rows
        ]


def delete_debt(debt_id: int, user_id: int) -> bool:
    """Qarzni o'chirish"""
    with get_connection() as conn:
        cursor = conn.cursor()
        # Axlat qutisiga ko'chirish (to'lovlar tarixi saqlanadi, qaytarish mumkin)
        cursor.execute(
            "UPDATE debts SET is_deleted = 1, deleted_at = ? WHERE id = ? AND user_id = ?",
            (datetime.now().strftime(DB_DATETIME_FMT), debt_id, user_id)
        )
        conn.commit()
        return cursor.rowcount > 0


def update_debt(debt_id: int, user_id: int,
                person_name: str = None, phone: str = None,
                amount: float = None, due_date: date = None,
                description: str = None) -> bool:
    """Qarzni yangilash"""
    with get_connection() as conn:
        cursor = conn.cursor()

        updates = []
        params = []

        if person_name is not None:
            updates.append("person_name = ?")
            params.append(person_name)

        if phone is not None:
            updates.append("phone = ?")
            params.append(phone)

        if amount is not None:
            # Amount o'zgarganda remaining ham proportional o'zgaradi
            cursor.execute("SELECT amount, remaining FROM debts WHERE id = ? AND user_id = ?", (debt_id, user_id))
            row = cursor.fetchone()
            if row:
                old_amount = row['amount']
                old_remaining = row['remaining']
                # Agar hali to'lanmagan bo'lsa, yangi amount = yangi remaining
                if old_amount == old_remaining:
                    updates.append("amount = ?")
                    params.append(amount)
                    updates.append("remaining = ?")
                    params.append(amount)
                else:
                    # Qisman to'langan, faqat amount o'zgaradi
                    updates.append("amount = ?")
                    params.append(amount)

        if due_date is not None:
            updates.append("due_date = ?")
            params.append(due_date.isoformat() if due_date else None)

        if description is not None:
            updates.append("description = ?")
            params.append(description)

        if not updates:
            return False

        params.extend([debt_id, user_id])

        query = f"UPDATE debts SET {', '.join(updates)} WHERE id = ? AND user_id = ?"
        cursor.execute(query, params)
        conn.commit()
        return cursor.rowcount > 0


# ===================== OBUNA TIZIMI =====================

def get_subscription(user_id: int) -> dict:
    """Foydalanuvchi obunasini olish"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM subscriptions WHERE user_id = ?",
            (user_id,)
        )
        row = cursor.fetchone()

        if row:
            return {
                "id": row['id'],
                "user_id": row['user_id'],
                "expires_at": datetime.fromisoformat(row['expires_at']),
                "is_trial": bool(row['is_trial']),
                "created_at": datetime.fromisoformat(row['created_at'])
            }
        return None


def is_subscription_active(user_id: int) -> bool:
    """Obuna faolmi?"""
    sub = get_subscription(user_id)
    if sub:
        return sub['expires_at'] > datetime.now()
    return False


def create_trial_subscription(user_id: int, trial_days: int = 3) -> bool:
    """Sinov obunasini yaratish"""
    from datetime import timedelta

    with get_connection() as conn:
        cursor = conn.cursor()

        # Avval mavjud obunani tekshirish
        cursor.execute("SELECT id FROM subscriptions WHERE user_id = ?", (user_id,))
        if cursor.fetchone():
            return False  # Allaqachon obuna bor

        expires_at = datetime.now() + timedelta(days=trial_days)

        cursor.execute("""
            INSERT INTO subscriptions (user_id, expires_at, is_trial)
            VALUES (?, ?, 1)
        """, (user_id, expires_at.isoformat()))

        conn.commit()
        return True


def extend_subscription(user_id: int, days: int = 30) -> datetime:
    """Obunani uzaytirish"""
    from datetime import timedelta

    with get_connection() as conn:
        cursor = conn.cursor()

        # Mavjud obunani tekshirish
        cursor.execute(
            "SELECT expires_at FROM subscriptions WHERE user_id = ?",
            (user_id,)
        )
        row = cursor.fetchone()

        if row:
            current_expires = datetime.fromisoformat(row['expires_at'])
            # Agar muddati o'tgan bo'lsa, bugundan boshlaymiz
            if current_expires < datetime.now():
                new_expires = datetime.now() + timedelta(days=days)
            else:
                new_expires = current_expires + timedelta(days=days)

            cursor.execute("""
                UPDATE subscriptions
                SET expires_at = ?, is_trial = 0
                WHERE user_id = ?
            """, (new_expires.isoformat(), user_id))
        else:
            # Yangi obuna yaratish
            new_expires = datetime.now() + timedelta(days=days)
            cursor.execute("""
                INSERT INTO subscriptions (user_id, expires_at, is_trial)
                VALUES (?, ?, 0)
            """, (user_id, new_expires.isoformat()))

        conn.commit()
        return new_expires


def create_payment_request(user_id: int, amount: float) -> int:
    """To'lov so'rovi yaratish"""
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO payment_requests (user_id, amount, status)
            VALUES (?, ?, 'pending')
        """, (user_id, amount))

        conn.commit()
        return cursor.lastrowid


def get_pending_payments() -> list:
    """Kutilayotgan to'lovlar"""
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT pr.*, u.username, u.first_name
            FROM payment_requests pr
            JOIN users u ON pr.user_id = u.id
            WHERE pr.status = 'pending'
            ORDER BY pr.created_at DESC
        """)

        return [dict(row) for row in cursor.fetchall()]


def confirm_payment(payment_id: int) -> dict:
    """To'lovni tasdiqlash"""
    with get_connection() as conn:
        cursor = conn.cursor()

        # To'lov ma'lumotlarini olish
        cursor.execute(
            "SELECT user_id, amount FROM payment_requests WHERE id = ? AND status = 'pending'",
            (payment_id,)
        )
        row = cursor.fetchone()

        if not row:
            return None

        user_id = row['user_id']

        # To'lovni tasdiqlangan qilish
        cursor.execute("""
            UPDATE payment_requests
            SET status = 'confirmed', confirmed_at = ?
            WHERE id = ?
        """, (datetime.now().isoformat(), payment_id))

        conn.commit()

        return {"user_id": user_id, "payment_id": payment_id}


def reject_payment(payment_id: int) -> bool:
    """To'lovni rad etish"""
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE payment_requests
            SET status = 'rejected'
            WHERE id = ? AND status = 'pending'
        """, (payment_id,))

        conn.commit()
        return cursor.rowcount > 0


def get_all_users_count() -> int:
    """Barcha foydalanuvchilar soni"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM users")
        return cursor.fetchone()[0]


def get_active_subscribers_count() -> int:
    """Faol obunadorlar soni"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) FROM subscriptions WHERE expires_at > ?",
            (datetime.now().isoformat(),)
        )
        return cursor.fetchone()[0]


def get_all_users() -> list:
    """Barcha foydalanuvchilarni olish"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT u.id, u.username, u.first_name, u.language, u.created_at,
                   s.expires_at, s.is_trial
            FROM users u
            LEFT JOIN subscriptions s ON u.id = s.user_id
            ORDER BY u.created_at DESC
            LIMIT 50
        """)
        rows = cursor.fetchall()

        users = []
        for row in rows:
            users.append({
                'id': row['id'],
                'username': row['username'],
                'first_name': row['first_name'],
                'language': row['language'],
                'created_at': row['created_at'],
                'expires_at': row['expires_at'],
                'is_trial': row['is_trial']
            })
        return users


# ===================== BUDJET FUNKSIYALARI =====================

def create_budget(user_id: int, amount: float, currency: str = 'sum', category: str = None) -> int:
    """Budjet yaratish"""
    with get_connection() as conn:
        cursor = conn.cursor()

        # Mavjud budjetni tekshirish
        if category:
            cursor.execute(
                "SELECT id FROM budgets WHERE user_id = ? AND category = ?",
                (user_id, category)
            )
        else:
            cursor.execute(
                "SELECT id FROM budgets WHERE user_id = ? AND category IS NULL",
                (user_id,)
            )

        existing = cursor.fetchone()

        if existing:
            # Yangilash
            cursor.execute(
                "UPDATE budgets SET amount = ?, currency = ? WHERE id = ?",
                (amount, currency, existing['id'])
            )
            return existing['id']
        else:
            # Yangi yaratish
            cursor.execute("""
                INSERT INTO budgets (user_id, category, amount, currency)
                VALUES (?, ?, ?, ?)
            """, (user_id, category, amount, currency))
            conn.commit()
            return cursor.lastrowid


def get_user_budgets(user_id: int) -> list:
    """Foydalanuvchi budjetlari"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM budgets WHERE user_id = ? ORDER BY category",
            (user_id,)
        )
        rows = cursor.fetchall()
        return [dict(row) for row in rows]


def get_budget(user_id: int, category: str = None) -> dict:
    """Bitta budjet olish"""
    with get_connection() as conn:
        cursor = conn.cursor()
        if category:
            cursor.execute(
                "SELECT * FROM budgets WHERE user_id = ? AND category = ?",
                (user_id, category)
            )
        else:
            cursor.execute(
                "SELECT * FROM budgets WHERE user_id = ? AND category IS NULL",
                (user_id,)
            )
        row = cursor.fetchone()
        return dict(row) if row else None


def delete_budget(budget_id: int) -> bool:
    """Budjetni o'chirish"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM budgets WHERE id = ?", (budget_id,))
        conn.commit()
        return cursor.rowcount > 0


def get_monthly_spending(user_id: int, category: str = None) -> dict:
    """Oylik sarfni hisoblash"""
    with get_connection() as conn:
        cursor = conn.cursor()

        # Joriy oy boshlanishi
        from datetime import datetime
        now = datetime.now()
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        if category:
            cursor.execute("""
                SELECT currency, SUM(amount) as total
                FROM transactions
                WHERE user_id = ? AND type = 'expense'
                AND category = ? AND date >= ? AND COALESCE(is_deleted, 0) = 0
                GROUP BY currency
            """, (user_id, category, month_start.strftime(DB_DATETIME_FMT)))
        else:
            cursor.execute("""
                SELECT currency, SUM(amount) as total
                FROM transactions
                WHERE user_id = ? AND type = 'expense' AND date >= ? AND COALESCE(is_deleted, 0) = 0
                GROUP BY currency
            """, (user_id, month_start.strftime(DB_DATETIME_FMT)))

        rows = cursor.fetchall()
        result = {}
        for row in rows:
            result[row['currency']] = row['total']
        return result


# ===================== MAQSAD FUNKSIYALARI =====================

def create_goal(user_id: int, name: str, target_amount: float, currency: str = 'sum', deadline: str = None) -> int:
    """Maqsad yaratish"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO goals (user_id, name, target_amount, currency, deadline)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, name, target_amount, currency, deadline))
        conn.commit()
        return cursor.lastrowid


def get_user_goals(user_id: int, include_completed: bool = False) -> list:
    """Foydalanuvchi maqsadlari"""
    with get_connection() as conn:
        cursor = conn.cursor()
        if include_completed:
            cursor.execute(
                "SELECT * FROM goals WHERE user_id = ? ORDER BY is_completed, created_at DESC",
                (user_id,)
            )
        else:
            cursor.execute(
                "SELECT * FROM goals WHERE user_id = ? AND is_completed = 0 ORDER BY created_at DESC",
                (user_id,)
            )
        rows = cursor.fetchall()
        return [dict(row) for row in rows]


def get_goal(goal_id: int) -> dict:
    """Bitta maqsad olish"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM goals WHERE id = ?", (goal_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def add_to_goal(goal_id: int, amount: float) -> dict:
    """Maqsadga pul qo'shish"""
    with get_connection() as conn:
        cursor = conn.cursor()

        # Joriy holatni olish
        cursor.execute("SELECT * FROM goals WHERE id = ?", (goal_id,))
        goal = cursor.fetchone()

        if not goal:
            return None

        new_amount = goal['current_amount'] + amount
        is_completed = new_amount >= goal['target_amount']

        cursor.execute("""
            UPDATE goals SET current_amount = ?, is_completed = ? WHERE id = ?
        """, (new_amount, is_completed, goal_id))
        conn.commit()

        return {
            'id': goal_id,
            'current_amount': new_amount,
            'target_amount': goal['target_amount'],
            'is_completed': is_completed,
            'name': goal['name']
        }


def delete_goal(goal_id: int) -> bool:
    """Maqsadni o'chirish"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM goals WHERE id = ?", (goal_id,))
        conn.commit()
        return cursor.rowcount > 0


def update_goal(goal_id: int, name: str = None, target_amount: float = None,
                deadline: str = None) -> bool:
    """Maqsadni yangilash"""
    with get_connection() as conn:
        cursor = conn.cursor()

        updates = []
        params = []

        if name is not None:
            updates.append("name = ?")
            params.append(name)

        if target_amount is not None:
            updates.append("target_amount = ?")
            params.append(target_amount)
            # Agar current >= new target bo'lsa, completed
            cursor.execute("SELECT current_amount FROM goals WHERE id = ?", (goal_id,))
            row = cursor.fetchone()
            if row and row['current_amount'] >= target_amount:
                updates.append("is_completed = ?")
                params.append(True)

        if deadline is not None:
            updates.append("deadline = ?")
            params.append(deadline)

        if not updates:
            return False

        params.append(goal_id)

        query = f"UPDATE goals SET {', '.join(updates)} WHERE id = ?"
        cursor.execute(query, params)
        conn.commit()
        return cursor.rowcount > 0


def get_recent_transactions(user_id: int, limit: int = 10) -> list:
    """Oxirgi tranzaksiyalarni olish"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            f"SELECT * FROM transactions WHERE user_id = ? AND {NOT_DELETED} ORDER BY date DESC LIMIT ?",
            (user_id, limit)
        )
        rows = cursor.fetchall()
        return [
            Transaction(
                id=row['id'],
                user_id=row['user_id'],
                type=row['type'],
                amount=row['amount'],
                currency=row['currency'],
                category=row['category'],
                description=row['description'],
                date=datetime.fromisoformat(row['date'])
            )
            for row in rows
        ]


def get_upcoming_debt_reminders(days: int = 3) -> list:
    """Yaqinlashgan qarz eslatmalari"""
    with get_connection() as conn:
        cursor = conn.cursor()

        from datetime import timedelta
        today = date.today()
        deadline = today + timedelta(days=days)

        # due_date 'YYYY-MM-DD' formatida — bugungi muddatlar ham kiradi
        cursor.execute("""
            SELECT d.*, u.first_name, u.username
            FROM debts d
            JOIN users u ON d.user_id = u.id
            WHERE d.is_paid = 0
            AND COALESCE(d.is_deleted, 0) = 0
            AND d.due_date IS NOT NULL
            AND d.due_date <= ?
            AND d.due_date >= ?
            ORDER BY d.due_date
        """, (deadline.isoformat(), today.isoformat()))

        rows = cursor.fetchall()
        return [dict(row) for row in rows]


def get_monthly_summary(user_id: int) -> dict:
    """Oylik hisobot"""
    with get_connection() as conn:
        cursor = conn.cursor()

        from datetime import datetime
        now = datetime.now()
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        # Daromadlar
        cursor.execute("""
            SELECT currency, SUM(amount) as total
            FROM transactions
            WHERE user_id = ? AND type = 'income' AND date >= ? AND COALESCE(is_deleted, 0) = 0
            GROUP BY currency
        """, (user_id, month_start.strftime(DB_DATETIME_FMT)))
        income = {row['currency']: row['total'] for row in cursor.fetchall()}

        # Xarajatlar
        cursor.execute("""
            SELECT currency, SUM(amount) as total
            FROM transactions
            WHERE user_id = ? AND type = 'expense' AND date >= ? AND COALESCE(is_deleted, 0) = 0
            GROUP BY currency
        """, (user_id, month_start.strftime(DB_DATETIME_FMT)))
        expense = {row['currency']: row['total'] for row in cursor.fetchall()}

        return {'income': income, 'expense': expense}
