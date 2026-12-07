import sqlite3

conn = sqlite3.connect('finance_data.db')
c = conn.cursor()

print("So'nggi tranzaksiyalar:")
c.execute('SELECT * FROM transactions ORDER BY date DESC LIMIT 15')
for r in c.fetchall():
    print(f"ID:{r[0]} | User:{r[1]} | Type:{r[2]} | Amount:{r[3]} | Cat:{r[5]} | Date:{r[7]}")

print("\nBarcha user IDlar:")
c.execute('SELECT DISTINCT user_id FROM transactions')
for r in c.fetchall():
    print(f"  User ID: {r[0]}")
