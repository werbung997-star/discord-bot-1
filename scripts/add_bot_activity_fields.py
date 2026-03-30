"""
Migration: Fügt activity_type, activity_text, auto_restart zu hosted_bots hinzu.
SQLite-safe – ignoriert Fehler wenn Spalten bereits existieren.
"""
import sys, os, sqlite3

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# DB-Pfad aus Umgebungsvariable ermitteln
db_url = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./bot_data.db")
db_path = db_url.replace("sqlite+aiosqlite:///", "").replace("sqlite:///", "")
if db_path.startswith("./"):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    db_path = os.path.join(root, db_path[2:])

print(f"Verwende DB: {db_path}")

migrations = [
    "ALTER TABLE hosted_bots ADD COLUMN activity_type  TEXT    DEFAULT 'playing'",
    "ALTER TABLE hosted_bots ADD COLUMN activity_text  TEXT",
    "ALTER TABLE hosted_bots ADD COLUMN auto_restart   INTEGER DEFAULT 1",
]

conn = sqlite3.connect(db_path)
for sql in migrations:
    try:
        conn.execute(sql)
        conn.commit()
        print(f"OK: {sql}")
    except Exception as e:
        print(f"SKIP (schon vorhanden?): {e}")
conn.close()
print("Migration abgeschlossen.")
