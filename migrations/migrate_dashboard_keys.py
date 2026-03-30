"""Migration: Erstellt die Tabelle dashboard_keys (falls nicht vorhanden)."""
import asyncio
from database.connection import engine, Base
from database.models import DashboardKey  # noqa: F401 – registriert das Modell


async def main():
    async with engine.begin() as conn:
        await conn.run_sync(
            lambda sync_conn: Base.metadata.create_all(
                sync_conn,
                tables=[Base.metadata.tables["dashboard_keys"]],
                checkfirst=True,
            )
        )
    print("dashboard_keys Tabelle erstellt (oder war bereits vorhanden).")


if __name__ == "__main__":
    asyncio.run(main())
