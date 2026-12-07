import sys
USER_ID = int(sys.argv[1]) if len(sys.argv) > 1 else 0  # Telegram user ID: python script.py <id>
import sqlite3
from datetime import datetime

conn = sqlite3.connect('finance_data.db')
c = conn.cursor()

# Bugungi sana - to'g'ri format
today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
today_end = datetime.now().replace(hour=23, minute=59, second=59, microsecond=999999)

print(f"Start: {today_start.strftime('%Y-%m-%d %H:%M:%S')}")
print(f"End: {today_end.strftime('%Y-%m-%d %H:%M:%S')}")

# Query - to'g'ri format bilan
c.execute("""
    SELECT SUM(amount), currency 
    FROM transactions 
    WHERE user_id = ? AND type = 'income' 
    AND date >= ? AND date <= ?
    GROUP BY currency
""", (USER_ID, today_start.strftime('%Y-%m-%d %H:%M:%S'), today_end.strftime('%Y-%m-%d %H:%M:%S')))
rows = c.fetchall()
print(f"Result: {rows}")
