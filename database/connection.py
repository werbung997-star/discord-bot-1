from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./bot_data.db")

_kwargs = {}
if DATABASE_URL.startswith("sqlite"):
    _kwargs["connect_args"] = {"check_same_thread": False}
else:
    _kwargs["pool_pre_ping"] = True

engine = create_async_engine(DATABASE_URL, echo=False, **_kwargs)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


_NEW_COLUMNS = [
    ("join_title",        "TEXT"),
    ("join_banner",       "TEXT"),
    ("join_color",        "VARCHAR(7)"),
    ("join_emoji",        "VARCHAR(50)"),
    ("leave_title",       "TEXT"),
    ("leave_banner",      "TEXT"),
    ("leave_color",       "VARCHAR(7)"),
    ("leave_emoji",       "VARCHAR(50)"),
    ("boost_title",       "TEXT"),
    ("boost_banner",      "TEXT"),
    ("boost_color",       "VARCHAR(7)"),
    ("show_server_field", "BOOLEAN DEFAULT 1"),
    ("show_member_count", "BOOLEAN DEFAULT 1"),
    ("members_emoji",     "VARCHAR(50)"),
    ("server_emoji",      "VARCHAR(50)"),
    ("verify_count",         "INTEGER DEFAULT 0"),
    ("verify_embed_title",   "TEXT"),
    ("verify_embed_desc",    "TEXT"),
    ("verify_embed_content", "TEXT"),
    ("verify_embed_color",   "VARCHAR(7)"),
    ("verify_footer_text",   "TEXT"),
    ("verify_banner_url",    "TEXT"),
    ("verify_thumbnail_url", "TEXT"),
    ("verify_title_emoji",   "VARCHAR(50)"),
    ("verify_stats_emoji",   "VARCHAR(50)"),
    ("verify_button_emoji",  "VARCHAR(50)"),
    ("verify_counter_emoji", "VARCHAR(50)"),
    ("verify_en_enabled",    "BOOLEAN DEFAULT 0"),
    ("verify_en_title",      "TEXT"),
    ("verify_en_desc",       "TEXT"),
    ("verify_en_content",    "TEXT"),
    # Moderation Log Channels
    ("role_log_channel",      "BIGINT"),
    ("joinleave_log_channel", "BIGINT"),
    ("voice_log_channel",     "BIGINT"),
    ("message_log_channel",   "BIGINT"),
    ("ban_kick_log_channel",  "BIGINT"),
    ("channel_log_channel",   "BIGINT"),
    ("nickname_log_channel",  "BIGINT"),
    ("server_log_channel",    "BIGINT"),
    ("ghostping_log_channel", "BIGINT"),
    # Auto-Moderation
    ("automod_log_channel",   "BIGINT"),
    ("automod_bypass_roles",  "JSON DEFAULT '[]'"),
    ("blacklisted_words",     "JSON DEFAULT '[]'"),
    ("blocked_links",         "JSON DEFAULT '[]'"),
    # Warning System
    ("warn_log_channel",       "BIGINT"),
    ("warn_max_warnings",      "INTEGER DEFAULT 3"),
    ("warn_auto_action",       "VARCHAR(10) DEFAULT 'none'"),
    ("warn_authorized_roles",  "JSON DEFAULT '[]'"),
    ("warn_embed_color",       "VARCHAR(7) DEFAULT '#FEE75C'"),
    ("warn_title",             "TEXT DEFAULT 'Warning'"),
    ("warn_dm_title",          "TEXT DEFAULT 'Warning received'"),
    ("warn_showwarns_title",   "TEXT DEFAULT 'Warnings — {user}'"),
    ("warn_field_user",        "TEXT DEFAULT 'User'"),
    ("warn_field_moderator",   "TEXT DEFAULT 'Moderator'"),
    ("warn_field_reason",      "TEXT DEFAULT 'Reason'"),
    ("warn_field_warnings",    "TEXT DEFAULT 'Warnings'"),
    ("warn_field_removed_by",  "TEXT DEFAULT 'Removed by'"),
    ("warn_field_reason_was",  "TEXT DEFAULT 'Reason was'"),
    ("warn_field_remaining",   "TEXT DEFAULT 'Remaining'"),
    ("warn_no_permission",     "TEXT DEFAULT 'You don''t have permission...'"),
    ("warn_dm_on_warn",        "BOOLEAN DEFAULT 0"),
    ("warn_dm_message",        "TEXT"),
    ("warn_dm_on_action",      "BOOLEAN DEFAULT 0"),
    ("warn_dm_action_message", "TEXT"),
    ("warn_emoji",             "VARCHAR(50) DEFAULT '⚠️'"),
    ("warn_list_emoji",        "VARCHAR(50) DEFAULT '📋'"),
    ("warn_reason_emoji",      "VARCHAR(50) DEFAULT '📛'"),
    ("warn_moderator_emoji",   "VARCHAR(50) DEFAULT '🔵'"),
    # Ticket system extras
    ("tickets_categories",               "JSON DEFAULT '[]'"),
    ("tickets_panel_channel",            "BIGINT"),
    ("tickets_feedback_channel",         "BIGINT"),
    ("tickets_feedback_voice_channel",   "BIGINT"),
    ("tickets_max_per_user",             "INTEGER DEFAULT 1"),
    ("tickets_panel_title",              "TEXT"),
    ("tickets_panel_desc",               "TEXT"),
    ("tickets_panel_color",              "VARCHAR(7) DEFAULT '#5865F2'"),
    ("tickets_panel_image",              "TEXT"),
    ("tickets_panel_footer",             "TEXT"),
    ("tickets_warning",                  "TEXT DEFAULT '⚠ Missbrauch führt zu einem Ban!'"),
    ("tickets_thumbnail",                "TEXT"),
    ("tickets_embed_title",              "TEXT DEFAULT 'Ticket erstellt'"),
    ("tickets_embed_desc",               "TEXT"),
    ("tickets_embed_color",              "VARCHAR(7) DEFAULT '#57F287'"),
    ("tickets_close_emoji",              "VARCHAR(50) DEFAULT '🔒'"),
    ("tickets_claim_emoji",              "VARCHAR(50) DEFAULT '🎧'"),
    ("tickets_unclaim_emoji",            "VARCHAR(50) DEFAULT '🔓'"),
    ("tickets_cat_emoji",                "VARCHAR(50) DEFAULT '📋'"),
    ("tickets_user_emoji",               "VARCHAR(50) DEFAULT '👤'"),
    ("tickets_star_emoji",               "VARCHAR(50) DEFAULT '⭐'"),
    ("tickets_feedback_emoji",           "VARCHAR(50) DEFAULT '📋'"),
    ("tickets_warning_emoji",            "VARCHAR(50) DEFAULT '⚠️'"),
    ("tickets_activity_emoji",           "VARCHAR(50) DEFAULT '🟢'"),
    ("tickets_total_emoji",              "VARCHAR(50) DEFAULT '📋'"),
    ("tickets_open_emoji",               "VARCHAR(50) DEFAULT '🟢'"),
    ("tickets_closed_emoji",             "VARCHAR(50) DEFAULT '🔴'"),
    ("tickets_unclaimed_emoji",          "VARCHAR(50) DEFAULT '⏰'"),
    ("tickets_claim_role",               "BIGINT"),
    ("tickets_checkclaim_role",          "BIGINT"),
    ("tickets_reminder_enabled",         "BOOLEAN DEFAULT 0"),
    ("tickets_reminder_emoji",           "VARCHAR(50) DEFAULT '🔔'"),
    ("tickets_reminder_title",           "TEXT DEFAULT '🔔 Erinnerung'"),
    ("tickets_reminder_desc",            "TEXT"),
    ("tickets_autoclose_enabled",        "BOOLEAN DEFAULT 0"),
    ("tickets_autoclose_emoji",          "VARCHAR(50) DEFAULT '⏰'"),
    ("tickets_autoclose_title",          "TEXT DEFAULT '⏰ Automatische Schließung'"),
    ("tickets_autoclose_desc",           "TEXT"),
    ("tickets_autoclose_cancelled_title","TEXT DEFAULT '✅ Ticket bleibt geöffnet'"),
    ("tickets_autoclose_cancelled_text", "TEXT"),
    ("tickets_notify_enabled",           "BOOLEAN DEFAULT 0"),
    ("tickets_notify_role",              "BIGINT"),
    ("tickets_notify_emoji",             "VARCHAR(50) DEFAULT '🔔'"),
    ("tickets_notify_title",             "TEXT DEFAULT 'Ticket Benachrichtigung'"),
    ("tickets_notify_desc",              "TEXT"),
    ("tickets_notify_color",             "VARCHAR(7) DEFAULT '#FFA500'"),
    ("tickets_closereq_enabled",         "BOOLEAN DEFAULT 0"),
    ("tickets_closereq_emoji1",          "VARCHAR(50)"),
    ("tickets_closereq_emoji2",          "VARCHAR(50) DEFAULT '⭐'"),
    ("tickets_closereq_title",           "TEXT DEFAULT 'Close Request'"),
    ("tickets_closereq_text",            "TEXT"),
    ("tickets_closereq_footer",          "TEXT"),
    ("tickets_feedback_enabled",         "BOOLEAN DEFAULT 0"),
    ("tickets_feedback_title",           "TEXT DEFAULT 'Ein neues Feedback ist eingegangen'"),
    ("tickets_feedback_color",           "VARCHAR(7) DEFAULT '#FFD700'"),
    ("tickets_feedback_footer",          "TEXT DEFAULT 'Vielen Dank für dein Feedback!'"),
    # Slash-Command Rolle
    ("tickets_slash_role",               "BIGINT"),
]

_TICKET_NEW_COLUMNS = [
    ("claimed_by_id", "BIGINT"),
    ("closed_by_id",  "BIGINT"),
]


async def _migrate_sqlite(conn):
    from sqlalchemy import text
    result = await conn.execute(text("PRAGMA table_info(guild_settings)"))
    existing = {row[1] for row in result.fetchall()}
    for col_name, col_type in _NEW_COLUMNS:
        if col_name not in existing:
            await conn.execute(
                text(f"ALTER TABLE guild_settings ADD COLUMN {col_name} {col_type}")
            )

    result2 = await conn.execute(text("PRAGMA table_info(tickets)"))
    existing_ticket = {row[1] for row in result2.fetchall()}
    for col_name, col_type in _TICKET_NEW_COLUMNS:
        if col_name not in existing_ticket:
            await conn.execute(
                text(f"ALTER TABLE tickets ADD COLUMN {col_name} {col_type}")
            )


async def init_db():
    from database import models  # noqa: F401
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        if DATABASE_URL.startswith("sqlite"):
            await _migrate_sqlite(conn)
