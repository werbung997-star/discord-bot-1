"""Erstellt die hosted_bots Tabelle in der Datenbank."""
import asyncio
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database.connection import engine
from database.models import Base

async def migrate():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Migration abgeschlossen: hosted_bots Tabelle erstellt/aktualisiert.")

if __name__ == "__main__":
    asyncio.run(migrate())
