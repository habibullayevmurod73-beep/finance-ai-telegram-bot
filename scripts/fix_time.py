import sys
USER_ID = int(sys.argv[1]) if len(sys.argv) > 1 else 0  # Telegram user ID: python script.py <id>
import sqlite3

conn = sqlite3.connect('finance_data.db')
c = conn.cursor()

# UTC vaqtni mahalliy vaqtga (+5 soat) aylantirish
c.execute("UPDATE transactions SET date = datetime(date, '+5 hours') WHERE user_id = ?", (USER_ID,))
conn.commit()
print("Updated!")

# Tekshirish
c.execute("SELECT * FROM transactions WHERE user_id = ?", (USER_ID,))
for r in c.fetchall():
    print(r)
