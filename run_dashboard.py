import os
from dotenv import load_dotenv

# Absoluten Pfad zur dev.env verwenden damit es auch bei SSH-Starts klappt
_BASE = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(_BASE, "dev.env"))

import uvicorn
import importlib
import glob

def run_migrations():
    """Führt alle Migrationsskripte aus (idempotent — erstellt Tabellen nur wenn nötig)."""
    for path in sorted(glob.glob("migrations/migrate_*.py")):
        mod_name = path.replace("\\", "/").replace("/", ".").replace(".py", "")
        try:
            importlib.import_module(mod_name)
        except Exception as e:
            print(f"  [Migration] {path}: {e}")

if __name__ == "__main__":
    print("Führe Datenbank-Migrationen aus...")
    run_migrations()

    host = os.getenv("DASHBOARD_HOST", "0.0.0.0")
    port = int(os.getenv("DASHBOARD_PORT", 8000))
    uvicorn.run("dashboard.main:app", host=host, port=port, reload=False)
