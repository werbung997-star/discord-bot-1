"""Migration: bot_status, embed_mode, bot_language Spalten in guild_settings"""
import sqlite3, os

DB_PATH = os.path.join(os.path.dirname(__file__), "bot_data.db")

NEW_COLS = [
    ("bot_status",   "VARCHAR(20)  DEFAULT 'online'"),
    ("embed_mode",   "VARCHAR(30)  DEFAULT 'components_v2'"),
    ("bot_language", "VARCHAR(10)  DEFAULT 'de'"),
]

con = sqlite3.connect(DB_PATH)
cur = con.cursor()
cur.execute("PRAGMA table_info(guild_settings)")
existing = {row[1] for row in cur.fetchall()}
print(f"guild_settings existing: {len(existing)} cols")

for col, col_def in NEW_COLS:
    if col in existing:
        print(f"  Already exists: {col}")
    else:
        cur.execute(f"ALTER TABLE guild_settings ADD COLUMN {col} {col_def}")
        print(f"  Added: {col}")

con.commit()
con.close()
print("Migration OK")
