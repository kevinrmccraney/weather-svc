import sqlite3

DB_PATH = "/data/weather.db"   # or whatever path you're using

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

rows = conn.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
    ORDER BY name
""").fetchall()

print([row["name"] for row in rows])

conn.close()
