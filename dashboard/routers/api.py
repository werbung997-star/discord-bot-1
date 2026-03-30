from fastapi import APIRouter, Request, Depends, HTTPException
from sqlalchemy import select, delete, func as sqlfunc, update as squpdate
from database.connection import AsyncSessionLocal
from database.models import (
    GuildSettings, Warning, AutoReply, StickyMessage,
    ReactionRole, SocialSubscription, TeamEntry, Ticket, UserLevel, CustomEmbed, InviteUse,
    DashboardKey, HostedBot,
)
from dashboard.security import (
    require_api_key, sanitize, sanitize_url, sanitize_embed,
    validate_snowflake, limiter
)
from pydantic import BaseModel, field_validator, model_validator
from typing import Optional
import re
import os
import json
import aiohttp

router = APIRouter()


@router.get("/health")
async def api_health():
    return {"status": "ok"}


_SNOWFLAKE_RE = re.compile(r"^\d{15,20}$")


def _sf(v) -> Optional[int]:
    return validate_snowflake(v)

def _sf_str(v) -> Optional[str]:
    val = validate_snowflake(v)
    return str(val) if val else None


async def _get_or_create(guild_id: int) -> GuildSettings:
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(GuildSettings).where(GuildSettings.id == guild_id))
        s = result.scalar_one_or_none()
        if not s:
            s = GuildSettings(id=guild_id)
            session.add(s)
            await session.commit()
            await session.refresh(s)
        return s


# ── Settings ──────────────────────────────────────────────────────────────────
@router.get("/guild/{guild_id}/settings")
@limiter.limit("60/minute")
async def get_settings(request: Request, guild_id: int, _=Depends(require_api_key)):
    s = await _get_or_create(guild_id)
    return {
        "join_enabled": s.join_enabled, "join_channel": _sf_str(s.join_channel),
        "join_message": s.join_message, "join_embed": s.join_embed,
        "join_title": s.join_title, "join_banner": s.join_banner,
        "join_color": s.join_color, "join_emoji": s.join_emoji,
        "leave_enabled": s.leave_enabled, "leave_channel": _sf_str(s.leave_channel),
        "leave_message": s.leave_message, "leave_embed": s.leave_embed,
        "leave_title": s.leave_title, "leave_banner": s.leave_banner,
        "leave_color": s.leave_color, "leave_emoji": s.leave_emoji,
        "boost_enabled": s.boost_enabled, "boost_channel": _sf_str(s.boost_channel),
        "boost_message": s.boost_message, "boost_embed": s.boost_embed,
        "boost_title": s.boost_title, "boost_banner": s.boost_banner,
        "boost_color": s.boost_color,
        "show_server_field": s.show_server_field if s.show_server_field is not None else True,
        "show_member_count": s.show_member_count if s.show_member_count is not None else True,
        "members_emoji": s.members_emoji, "server_emoji": s.server_emoji,
        "antispam_enabled": s.antispam_enabled, "antispam_threshold": s.antispam_threshold,
        "antispam_interval": s.antispam_interval, "antiad_enabled": s.antiad_enabled,
        "verify_enabled": s.verify_enabled, "verify_channel": _sf_str(s.verify_channel),
        "verify_role": _sf_str(s.verify_role), "verify_message": s.verify_message,
        "levels_enabled": s.levels_enabled, "levels_channel": _sf_str(s.levels_channel),
        "levels_message": s.levels_message, "xp_per_message": s.xp_per_message,
        "xp_cooldown": s.xp_cooldown,
        "tickets_enabled": s.tickets_enabled, "tickets_category": _sf_str(s.tickets_category),
        "tickets_log_channel": _sf_str(s.tickets_log_channel), "tickets_support_role": _sf_str(s.tickets_support_role),
        "log_channel": _sf_str(s.log_channel), "log_events": s.log_events or {},
        "status_rotation": s.status_rotation or [], "status_enabled": s.status_enabled,
        "status_rotation_interval": s.status_rotation_interval,
        "mod_log_channel": _sf_str(s.mod_log_channel), "mute_role": _sf_str(s.mute_role),
        # Moderation Log Channels
        "role_log_channel": _sf_str(s.role_log_channel),
        "joinleave_log_channel": _sf_str(s.joinleave_log_channel),
        "voice_log_channel": _sf_str(s.voice_log_channel),
        "message_log_channel": _sf_str(s.message_log_channel),
        "ban_kick_log_channel": _sf_str(s.ban_kick_log_channel),
        "channel_log_channel": _sf_str(s.channel_log_channel),
        "nickname_log_channel": _sf_str(s.nickname_log_channel),
        "server_log_channel": _sf_str(s.server_log_channel),
        "ghostping_log_channel": _sf_str(s.ghostping_log_channel),
        # Auto-Moderation
        "automod_log_channel": _sf_str(s.automod_log_channel),
        "automod_bypass_roles": s.automod_bypass_roles or [],
        "blacklisted_words": s.blacklisted_words or [],
        "blocked_links": s.blocked_links or [],
        # Warning System
        "warn_log_channel": _sf_str(s.warn_log_channel),
        "warn_max_warnings": s.warn_max_warnings or 3,
        "warn_auto_action": s.warn_auto_action or "none",
        "warn_authorized_roles": s.warn_authorized_roles or [],
        "warn_embed_color": s.warn_embed_color or "#FEE75C",
        "warn_title": s.warn_title or "Warning",
        "warn_dm_title": s.warn_dm_title or "Warning received",
        "warn_showwarns_title": s.warn_showwarns_title or "Warnings — {user}",
        "warn_field_user": s.warn_field_user or "User",
        "warn_field_moderator": s.warn_field_moderator or "Moderator",
        "warn_field_reason": s.warn_field_reason or "Reason",
        "warn_field_warnings": s.warn_field_warnings or "Warnings",
        "warn_field_removed_by": s.warn_field_removed_by or "Removed by",
        "warn_field_reason_was": s.warn_field_reason_was or "Reason was",
        "warn_field_remaining": s.warn_field_remaining or "Remaining",
        "warn_no_permission": s.warn_no_permission or "You don't have permission...",
        "warn_dm_on_warn": s.warn_dm_on_warn or False,
        "warn_dm_message": s.warn_dm_message,
        "warn_dm_on_action": s.warn_dm_on_action or False,
        "warn_dm_action_message": s.warn_dm_action_message,
        "warn_emoji": s.warn_emoji or "⚠️",
        "warn_list_emoji": s.warn_list_emoji or "📋",
        "warn_reason_emoji": s.warn_reason_emoji or "📛",
        "warn_moderator_emoji": s.warn_moderator_emoji or "🔵",
        # Ticket System
        "tickets_enabled": s.tickets_enabled,
        "tickets_category": _sf_str(s.tickets_category),
        "tickets_log_channel": _sf_str(s.tickets_log_channel),
        "tickets_feedback_channel": _sf_str(s.tickets_feedback_channel),
        "tickets_feedback_voice_channel": _sf_str(s.tickets_feedback_voice_channel),
        "tickets_support_role": _sf_str(s.tickets_support_role),
        "tickets_panel_channel": _sf_str(s.tickets_panel_channel),
        "tickets_max_per_user": s.tickets_max_per_user or 1,
        "tickets_categories": s.tickets_categories or [],
        "tickets_panel_title": s.tickets_panel_title or "Ticket-System",
        "tickets_panel_desc": s.tickets_panel_desc or "Wähle eine Kategorie für dein Anliegen:",
        "tickets_panel_color": s.tickets_panel_color or "#5865F2",
        "tickets_thumbnail": s.tickets_thumbnail,
        "tickets_panel_image": s.tickets_panel_image,
        "tickets_panel_footer": s.tickets_panel_footer,
        "tickets_warning": s.tickets_warning or "⚠ Missbrauch führt zu einem Ban!",
        "tickets_embed_title": s.tickets_embed_title or "Ticket erstellt",
        "tickets_embed_desc": s.tickets_embed_desc or "Willkommen in deinem Ticket!",
        "tickets_embed_color": s.tickets_embed_color or "#57F287",
        "tickets_close_emoji": s.tickets_close_emoji or "🔒",
        "tickets_claim_emoji": s.tickets_claim_emoji or "🎧",
        "tickets_unclaim_emoji": s.tickets_unclaim_emoji or "🔓",
        "tickets_cat_emoji": s.tickets_cat_emoji or "📋",
        "tickets_user_emoji": s.tickets_user_emoji or "👤",
        "tickets_star_emoji": s.tickets_star_emoji or "⭐",
        "tickets_feedback_emoji": s.tickets_feedback_emoji or "📋",
        "tickets_warning_emoji": s.tickets_warning_emoji or "⚠️",
        "tickets_activity_emoji": s.tickets_activity_emoji or "🟢",
        "tickets_total_emoji": s.tickets_total_emoji or "📋",
        "tickets_open_emoji": s.tickets_open_emoji or "🟢",
        "tickets_closed_emoji": s.tickets_closed_emoji or "🔴",
        "tickets_unclaimed_emoji": s.tickets_unclaimed_emoji or "⏰",
        "tickets_claim_role": _sf_str(s.tickets_claim_role),
        "tickets_checkclaim_role": _sf_str(s.tickets_checkclaim_role),
        "tickets_reminder_enabled": s.tickets_reminder_enabled or False,
        "tickets_reminder_emoji": s.tickets_reminder_emoji or "🔔",
        "tickets_reminder_title": s.tickets_reminder_title or "🔔 Erinnerung",
        "tickets_reminder_desc": s.tickets_reminder_desc,
        "tickets_autoclose_enabled": s.tickets_autoclose_enabled or False,
        "tickets_autoclose_emoji": s.tickets_autoclose_emoji or "⏰",
        "tickets_autoclose_title": s.tickets_autoclose_title or "⏰ Automatische Schließung",
        "tickets_autoclose_desc": s.tickets_autoclose_desc,
        "tickets_autoclose_cancelled_title": s.tickets_autoclose_cancelled_title or "✅ Ticket bleibt geöffnet",
        "tickets_autoclose_cancelled_text": s.tickets_autoclose_cancelled_text,
        "tickets_notify_enabled": s.tickets_notify_enabled or False,
        "tickets_notify_role": _sf_str(s.tickets_notify_role),
        "tickets_notify_emoji": s.tickets_notify_emoji or "🔔",
        "tickets_notify_title": s.tickets_notify_title or "Ticket Benachrichtigung",
        "tickets_notify_desc": s.tickets_notify_desc,
        "tickets_notify_color": s.tickets_notify_color or "#FFA500",
        "tickets_closereq_enabled": s.tickets_closereq_enabled or False,
        "tickets_closereq_emoji1": s.tickets_closereq_emoji1,
        "tickets_closereq_emoji2": s.tickets_closereq_emoji2 or "⭐",
        "tickets_closereq_title": s.tickets_closereq_title or "Close Request",
        "tickets_closereq_text": s.tickets_closereq_text,
        "tickets_closereq_footer": s.tickets_closereq_footer,
        "tickets_feedback_enabled": s.tickets_feedback_enabled or False,
        "tickets_feedback_title": s.tickets_feedback_title or "Ein neues Feedback ist eingegangen",
        "tickets_feedback_color": s.tickets_feedback_color or "#FFD700",
        "tickets_feedback_footer": s.tickets_feedback_footer or "Vielen Dank für dein Feedback!",
        # Slash-Command Rolle
        "tickets_slash_role":           _sf_str(s.tickets_slash_role),
        # DM bei Join
        "dm_join_enabled":       getattr(s, "dm_join_enabled", False) or False,
        "dm_join_title":         getattr(s, "dm_join_title", None),
        "dm_join_message":       getattr(s, "dm_join_message", None),
        "dm_join_banner_url":    getattr(s, "dm_join_banner_url", None),
        "dm_join_thumbnail_url": getattr(s, "dm_join_thumbnail_url", None),
        "dm_join_color":         getattr(s, "dm_join_color", None) or "#5865F2",
        "dm_join_footer":        getattr(s, "dm_join_footer", None),
        "dm_join_emoji_welcome": getattr(s, "dm_join_emoji_welcome", None) or "👋",
        "dm_join_emoji_server":  getattr(s, "dm_join_emoji_server",  None) or "🏠",
        "dm_join_emoji_members": getattr(s, "dm_join_emoji_members", None) or "👥",
        # Invite Tracker
        "invite_tracker_enabled":           getattr(s, "invite_tracker_enabled", False) or False,
        "invite_tracker_channel":           _sf_str(getattr(s, "invite_tracker_channel", None)),
        "invite_tracker_join_title":        getattr(s, "invite_tracker_join_title", None),
        "invite_tracker_join_message":      getattr(s, "invite_tracker_join_message", None),
        "invite_tracker_embed_color":       getattr(s, "invite_tracker_embed_color", None) or "#5865F2",
        "invite_tracker_thumbnail_url":     getattr(s, "invite_tracker_thumbnail_url", None),
        "invite_tracker_banner_url":        getattr(s, "invite_tracker_banner_url", None),
        "invite_tracker_footer_text":       getattr(s, "invite_tracker_footer_text", None),
        "invite_tracker_emoji_join":        getattr(s, "invite_tracker_emoji_join", None) or "👋",
        "invite_tracker_emoji_inviter":     getattr(s, "invite_tracker_emoji_inviter", None) or "👤",
        "invite_tracker_emoji_code":        getattr(s, "invite_tracker_emoji_code", None) or "🔗",
        "invite_tracker_emoji_total":       getattr(s, "invite_tracker_emoji_total", None) or "🎟",
        "invite_tracker_emoji_leaderboard": getattr(s, "invite_tracker_emoji_leaderboard", None) or "🏆",
        "invite_tracker_emoji_top1":        getattr(s, "invite_tracker_emoji_top1", None) or "🥇",
        "invite_tracker_emoji_top2":        getattr(s, "invite_tracker_emoji_top2", None) or "🥈",
        "invite_tracker_emoji_top3":        getattr(s, "invite_tracker_emoji_top3", None) or "🥉",
        # Reaction Roles
        "rr_channel":          _sf_str(getattr(s, "rr_channel", None)),
        "rr_embed_title":      getattr(s, "rr_embed_title", None),
        "rr_embed_desc":       getattr(s, "rr_embed_desc", None),
        "rr_embed_color":      getattr(s, "rr_embed_color", None) or "#5865F2",
        "rr_footer":           getattr(s, "rr_footer", None),
        "rr_banner_url":       getattr(s, "rr_banner_url", None),
        "rr_thumbnail_url":    getattr(s, "rr_thumbnail_url", None),
        "rr_use_buttons":      getattr(s, "rr_use_buttons", True),
        "rr_panel_message_id": _sf_str(getattr(s, "rr_panel_message_id", None)),
        # Bot Einstellungen
        "bot_status":   getattr(s, "bot_status", "online") or "online",
        "embed_mode":   getattr(s, "embed_mode", "components_v2") or "components_v2",
        "bot_language": getattr(s, "bot_language", "de") or "de",
    }


@router.patch("/guild/{guild_id}/settings")
@limiter.limit("30/minute")
async def update_settings(request: Request, guild_id: int, payload: dict, _=Depends(require_api_key)):
    ALLOWED = {
        "join_enabled", "join_channel", "join_message", "join_embed",
        "join_title", "join_banner", "join_color", "join_emoji",
        "leave_enabled", "leave_channel", "leave_message", "leave_embed",
        "leave_title", "leave_banner", "leave_color", "leave_emoji",
        "boost_enabled", "boost_channel", "boost_message", "boost_embed",
        "boost_title", "boost_banner", "boost_color",
        "show_server_field", "show_member_count", "members_emoji", "server_emoji",
        # DM bei Join
        "dm_join_enabled", "dm_join_title", "dm_join_message",
        "dm_join_banner_url", "dm_join_thumbnail_url", "dm_join_color",
        "dm_join_footer", "dm_join_emoji_welcome", "dm_join_emoji_server", "dm_join_emoji_members",
        "antispam_enabled", "antispam_threshold", "antispam_interval", "antiad_enabled",
        "verify_enabled", "verify_channel", "verify_role", "verify_message",
        "verify_embed_title", "verify_embed_desc", "verify_embed_content",
        "verify_embed_color", "verify_footer_text", "verify_banner_url", "verify_thumbnail_url",
        "verify_title_emoji", "verify_stats_emoji", "verify_button_emoji", "verify_counter_emoji",
        "verify_en_enabled", "verify_en_title", "verify_en_desc", "verify_en_content",
        "levels_enabled", "levels_channel", "levels_message", "xp_per_message", "xp_cooldown",
        "tickets_enabled", "tickets_category", "tickets_log_channel", "tickets_support_role",
        "log_channel", "log_events", "status_rotation", "status_enabled",
        "status_rotation_interval", "mod_log_channel", "mute_role",
        # Moderation Log Channels
        "role_log_channel", "joinleave_log_channel", "voice_log_channel",
        "message_log_channel", "ban_kick_log_channel", "channel_log_channel",
        "nickname_log_channel", "server_log_channel", "ghostping_log_channel",
        # Auto-Moderation
        "automod_log_channel", "automod_bypass_roles", "blacklisted_words", "blocked_links",
        # Warning System
        "warn_log_channel", "warn_max_warnings", "warn_auto_action",
        "warn_authorized_roles", "warn_embed_color",
        "warn_title", "warn_dm_title", "warn_showwarns_title",
        "warn_field_user", "warn_field_moderator", "warn_field_reason",
        "warn_field_warnings", "warn_field_removed_by", "warn_field_reason_was",
        "warn_field_remaining", "warn_no_permission",
        "warn_dm_on_warn", "warn_dm_message", "warn_dm_on_action", "warn_dm_action_message",
        "warn_emoji", "warn_list_emoji", "warn_reason_emoji", "warn_moderator_emoji",
        # Ticket System
        "tickets_enabled", "tickets_category", "tickets_log_channel",
        "tickets_feedback_channel", "tickets_feedback_voice_channel",
        "tickets_support_role", "tickets_panel_channel", "tickets_max_per_user", "tickets_categories",
        "tickets_panel_title", "tickets_panel_desc", "tickets_panel_color",
        "tickets_thumbnail", "tickets_panel_image", "tickets_panel_footer", "tickets_warning",
        "tickets_embed_title", "tickets_embed_desc", "tickets_embed_color",
        "tickets_close_emoji", "tickets_claim_emoji", "tickets_unclaim_emoji",
        "tickets_cat_emoji", "tickets_user_emoji", "tickets_star_emoji",
        "tickets_feedback_emoji", "tickets_warning_emoji", "tickets_activity_emoji",
        "tickets_total_emoji", "tickets_open_emoji", "tickets_closed_emoji", "tickets_unclaimed_emoji",
        "tickets_claim_role", "tickets_checkclaim_role",
        "tickets_reminder_enabled", "tickets_reminder_emoji", "tickets_reminder_title", "tickets_reminder_desc",
        "tickets_autoclose_enabled", "tickets_autoclose_emoji", "tickets_autoclose_title",
        "tickets_autoclose_desc", "tickets_autoclose_cancelled_title", "tickets_autoclose_cancelled_text",
        "tickets_notify_enabled", "tickets_notify_role", "tickets_notify_emoji",
        "tickets_notify_title", "tickets_notify_desc", "tickets_notify_color",
        "tickets_closereq_enabled", "tickets_closereq_emoji1", "tickets_closereq_emoji2",
        "tickets_closereq_title", "tickets_closereq_text", "tickets_closereq_footer",
        "tickets_feedback_enabled", "tickets_feedback_title", "tickets_feedback_color", "tickets_feedback_footer",
        # Slash-Command Rolle
        "tickets_slash_role",
        # Invite Tracker
        "invite_tracker_enabled", "invite_tracker_channel",
        "invite_tracker_join_title", "invite_tracker_join_message",
        "invite_tracker_embed_color", "invite_tracker_thumbnail_url",
        "invite_tracker_banner_url", "invite_tracker_footer_text",
        "invite_tracker_emoji_join", "invite_tracker_emoji_inviter",
        "invite_tracker_emoji_code", "invite_tracker_emoji_total",
        "invite_tracker_emoji_leaderboard",
        "invite_tracker_emoji_top1", "invite_tracker_emoji_top2", "invite_tracker_emoji_top3",
        # Reaction Roles
        "rr_channel", "rr_embed_title", "rr_embed_desc", "rr_embed_color",
        "rr_footer", "rr_banner_url", "rr_thumbnail_url",
        "rr_use_buttons", "rr_panel_message_id",
        # Bot Einstellungen
        "bot_status", "embed_mode", "bot_language",
    }
    URL_FIELDS   = {
        "verify_banner_url", "verify_thumbnail_url",
        "join_banner", "leave_banner", "boost_banner",
        "tickets_thumbnail", "tickets_panel_image",
        "rr_banner_url", "rr_thumbnail_url",
    }
    STRING_FIELDS = {
        "join_message", "leave_message", "boost_message", "verify_message", "levels_message",
        "join_title", "leave_title", "boost_title",
        "join_emoji", "leave_emoji", "members_emoji", "server_emoji",
        "verify_embed_title", "verify_embed_desc", "verify_embed_content",
        "verify_footer_text",
        "verify_title_emoji", "verify_stats_emoji", "verify_button_emoji", "verify_counter_emoji",
        "verify_en_title", "verify_en_desc", "verify_en_content",
        "warn_title", "warn_dm_title", "warn_showwarns_title",
        "warn_field_user", "warn_field_moderator", "warn_field_reason",
        "warn_field_warnings", "warn_field_removed_by", "warn_field_reason_was",
        "warn_field_remaining", "warn_no_permission",
        "warn_dm_message", "warn_dm_action_message",
        "warn_emoji", "warn_list_emoji", "warn_reason_emoji", "warn_moderator_emoji",
        "warn_auto_action",
        "tickets_panel_title", "tickets_panel_desc", "tickets_panel_footer", "tickets_warning",
        "tickets_embed_title", "tickets_embed_desc",
        "tickets_close_emoji", "tickets_claim_emoji", "tickets_unclaim_emoji",
        "tickets_cat_emoji", "tickets_user_emoji", "tickets_star_emoji",
        "tickets_feedback_emoji", "tickets_warning_emoji", "tickets_activity_emoji",
        "tickets_total_emoji", "tickets_open_emoji", "tickets_closed_emoji", "tickets_unclaimed_emoji",
        "tickets_reminder_emoji", "tickets_reminder_title", "tickets_reminder_desc",
        "tickets_autoclose_emoji", "tickets_autoclose_title", "tickets_autoclose_desc",
        "tickets_autoclose_cancelled_title", "tickets_autoclose_cancelled_text",
        "tickets_notify_emoji", "tickets_notify_title", "tickets_notify_desc",
        "tickets_closereq_emoji1", "tickets_closereq_emoji2", "tickets_closereq_title",
        "tickets_closereq_text", "tickets_closereq_footer",
        "tickets_feedback_title", "tickets_feedback_footer",
        # DM bei Join
        "dm_join_title", "dm_join_message", "dm_join_footer",
        "dm_join_emoji_welcome", "dm_join_emoji_server", "dm_join_emoji_members",
        # Invite Tracker
        "invite_tracker_join_title", "invite_tracker_join_message", "invite_tracker_footer_text",
        "invite_tracker_emoji_join", "invite_tracker_emoji_inviter", "invite_tracker_emoji_code",
        "invite_tracker_emoji_total", "invite_tracker_emoji_leaderboard",
        "invite_tracker_emoji_top1", "invite_tracker_emoji_top2", "invite_tracker_emoji_top3",
        # Reaction Roles (nur Text-Felder)
        "rr_embed_title", "rr_embed_desc", "rr_footer",
        # Bot Einstellungen (String-Felder)
        "bot_status", "embed_mode", "bot_language",
    }
    EMBED_FIELDS = {"join_embed", "leave_embed", "boost_embed"}
    URL_FIELDS   = {
        "join_banner", "leave_banner", "boost_banner",
        "verify_banner_url", "verify_thumbnail_url",
        "tickets_panel_image", "tickets_thumbnail",
        "dm_join_banner_url", "dm_join_thumbnail_url",
        "invite_tracker_thumbnail_url", "invite_tracker_banner_url",
        "rr_banner_url", "rr_thumbnail_url",
    }
    COLOR_FIELDS = {
        "join_color", "leave_color", "boost_color",
        "verify_embed_color",
        "warn_embed_color",
        "tickets_panel_color", "tickets_embed_color",
        "tickets_notify_color", "tickets_feedback_color",
        "dm_join_color",
        "invite_tracker_embed_color",
        "rr_embed_color",
    }
    SNOWFLAKE_FIELDS = {
        "join_channel", "leave_channel", "boost_channel", "verify_channel",
        "verify_role", "levels_channel", "tickets_category", "tickets_log_channel",
        "tickets_support_role", "log_channel", "mod_log_channel", "mute_role",
        "role_log_channel", "joinleave_log_channel", "voice_log_channel",
        "message_log_channel", "ban_kick_log_channel", "channel_log_channel",
        "nickname_log_channel", "server_log_channel", "ghostping_log_channel",
        "automod_log_channel", "warn_log_channel",
        "tickets_category", "tickets_log_channel", "tickets_feedback_channel",
        "tickets_feedback_voice_channel", "tickets_support_role", "tickets_panel_channel",
        "tickets_claim_role", "tickets_checkclaim_role", "tickets_notify_role",
        "tickets_slash_role",
        "invite_tracker_channel",
        "rr_channel", "rr_panel_message_id",
    }
    INT_FIELDS = {
        "antispam_threshold", "antispam_interval", "xp_per_message", "xp_cooldown",
        "status_rotation_interval", "warn_max_warnings", "tickets_max_per_user",
    }
    JSON_LIST_FIELDS = {"automod_bypass_roles", "blacklisted_words", "blocked_links", "warn_authorized_roles", "tickets_categories"}

    clean = {}
    for k, v in payload.items():
        if k not in ALLOWED:
            continue
        if k in STRING_FIELDS:
            clean[k] = sanitize(str(v), 2000) if v else None
        elif k in COLOR_FIELDS:
            color = str(v).strip() if v else None
            clean[k] = color if color and re.match(r"^#[0-9a-fA-F]{6}$", color) else "#5865F2"
        elif k in URL_FIELDS:
            clean[k] = sanitize_url(str(v)) if v else None
        elif k in EMBED_FIELDS:
            clean[k] = sanitize_embed(v) if isinstance(v, dict) else None
        elif k in SNOWFLAKE_FIELDS:
            clean[k] = _sf(v)
        elif k in INT_FIELDS:
            try:
                val = int(v)
                clean[k] = max(1, min(val, 100000))
            except (TypeError, ValueError):
                pass
        elif k in JSON_LIST_FIELDS:
            if isinstance(v, list):
                processed = []
                for item in v[:50]:
                    if not item:
                        continue
                    if isinstance(item, dict):
                        cleaned = {sanitize(str(dk), 50): sanitize(str(dv), 200) for dk, dv in item.items() if isinstance(dv, (str, int, bool, float))}
                        processed.append(cleaned)
                    else:
                        processed.append(sanitize(str(item), 200))
                clean[k] = processed
            else:
                clean[k] = []
        elif isinstance(v, bool):
            clean[k] = v
        elif k == "log_events" and isinstance(v, dict):
            clean[k] = {sanitize(str(ek), 50): bool(ev) for ek, ev in list(v.items())[:30]}
        elif k == "status_rotation" and isinstance(v, list):
            entries = []
            for entry in v[:20]:
                if isinstance(entry, dict):
                    entries.append({
                        "type": sanitize(entry.get("type", "playing"), 20),
                        "name": sanitize(entry.get("name", ""), 128),
                        "status": sanitize(entry.get("status", "online"), 20),
                    })
            clean[k] = entries

    async with AsyncSessionLocal() as session:
        result = await session.execute(select(GuildSettings).where(GuildSettings.id == guild_id))
        s = result.scalar_one_or_none()
        if not s:
            s = GuildSettings(id=guild_id, **clean)
            session.add(s)
        else:
            for k, v in clean.items():
                setattr(s, k, v)
        await session.commit()
    return {"ok": True}


# ── Warnings ──────────────────────────────────────────────────────────────────
@router.get("/guild/{guild_id}/warnings/{user_id}")
@limiter.limit("30/minute")
async def get_warnings(request: Request, guild_id: int, user_id: int, _=Depends(require_api_key)):
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Warning).where(Warning.guild_id == guild_id, Warning.user_id == user_id)
        )
        warns = result.scalars().all()
    return [{"id": w.id, "reason": w.reason, "moderator_id": w.moderator_id, "created_at": str(w.created_at)} for w in warns]


# ── Auto-Reply ────────────────────────────────────────────────────────────────
class AutoReplyCreate(BaseModel):
    trigger: str
    response: str
    match_type: str = "contains"

    @field_validator("trigger")
    @classmethod
    def clean_trigger(cls, v: str) -> str:
        return sanitize(v, 200)

    @field_validator("response")
    @classmethod
    def clean_response(cls, v: str) -> str:
        return sanitize(v, 2000)

    @field_validator("match_type")
    @classmethod
    def clean_match_type(cls, v: str) -> str:
        if v not in ("exact", "contains", "startswith"):
            return "contains"
        return v


@router.get("/guild/{guild_id}/autoreplies")
@limiter.limit("30/minute")
async def get_autoreplies(request: Request, guild_id: int, _=Depends(require_api_key)):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(AutoReply).where(AutoReply.guild_id == guild_id))
        items = result.scalars().all()
    return [{"id": i.id, "trigger": i.trigger, "response": i.response, "match_type": i.match_type, "enabled": i.enabled} for i in items]


@router.post("/guild/{guild_id}/autoreplies")
@limiter.limit("20/minute")
async def create_autoreply(request: Request, guild_id: int, body: AutoReplyCreate, _=Depends(require_api_key)):
    async with AsyncSessionLocal() as session:
        session.add(AutoReply(guild_id=guild_id, trigger=body.trigger, response=body.response, match_type=body.match_type))
        await session.commit()
    return {"ok": True}


@router.delete("/guild/{guild_id}/autoreplies/{ar_id}")
@limiter.limit("20/minute")
async def delete_autoreply(request: Request, guild_id: int, ar_id: int, _=Depends(require_api_key)):
    async with AsyncSessionLocal() as session:
        await session.execute(delete(AutoReply).where(AutoReply.id == ar_id, AutoReply.guild_id == guild_id))
        await session.commit()
    return {"ok": True}


# ── Social ────────────────────────────────────────────────────────────────────
class SocialCreate(BaseModel):
    platform: str
    handle: str
    channel_id: int
    mention_role_id: Optional[int] = None

    @field_validator("platform")
    @classmethod
    def clean_platform(cls, v: str) -> str:
        allowed = {"youtube", "twitch", "instagram", "tiktok", "kick"}
        v = v.lower().strip()
        if v not in allowed:
            raise ValueError("Ungültige Plattform")
        return v

    @field_validator("handle")
    @classmethod
    def clean_handle(cls, v: str) -> str:
        return sanitize(v, 200)


@router.get("/guild/{guild_id}/social")
@limiter.limit("30/minute")
async def get_social(request: Request, guild_id: int, _=Depends(require_api_key)):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(SocialSubscription).where(SocialSubscription.guild_id == guild_id))
        subs = result.scalars().all()
    return [{"id": s.id, "platform": s.platform, "handle": s.handle, "channel_id": s.channel_id, "enabled": s.enabled} for s in subs]


@router.post("/guild/{guild_id}/social")
@limiter.limit("10/minute")
async def create_social(request: Request, guild_id: int, body: SocialCreate, _=Depends(require_api_key)):
    async with AsyncSessionLocal() as session:
        session.add(SocialSubscription(
            guild_id=guild_id, platform=body.platform, handle=body.handle,
            channel_id=body.channel_id, mention_role_id=body.mention_role_id
        ))
        await session.commit()
    return {"ok": True}


@router.delete("/guild/{guild_id}/social/{sub_id}")
@limiter.limit("10/minute")
async def delete_social(request: Request, guild_id: int, sub_id: int, _=Depends(require_api_key)):
    async with AsyncSessionLocal() as session:
        await session.execute(delete(SocialSubscription).where(SocialSubscription.id == sub_id, SocialSubscription.guild_id == guild_id))
        await session.commit()
    return {"ok": True}


# ── Team ──────────────────────────────────────────────────────────────────────
@router.get("/guild/{guild_id}/team")
@limiter.limit("30/minute")
async def get_team(request: Request, guild_id: int, _=Depends(require_api_key)):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(TeamEntry).where(TeamEntry.guild_id == guild_id))
        entries = result.scalars().all()
    return [{"id": e.id, "user_id": e.user_id, "role_label": e.role_label, "note": e.note} for e in entries]


# ── Tickets ───────────────────────────────────────────────────────────────────
@router.get("/guild/{guild_id}/tickets")
@limiter.limit("30/minute")
async def get_tickets(request: Request, guild_id: int, _=Depends(require_api_key)):
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Ticket).where(Ticket.guild_id == guild_id).order_by(Ticket.created_at.desc()).limit(50)
        )
        tickets = result.scalars().all()
    return [{"id": t.id, "user_id": t.user_id, "status": t.status, "created_at": str(t.created_at)} for t in tickets]


# ── Leaderboard ───────────────────────────────────────────────────────────────
@router.get("/guild/{guild_id}/leaderboard")
@limiter.limit("20/minute")
async def get_leaderboard(request: Request, guild_id: int, _=Depends(require_api_key)):
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(UserLevel).where(UserLevel.guild_id == guild_id).order_by(UserLevel.xp.desc()).limit(25)
        )
        rows = result.scalars().all()
    return [{"user_id": r.user_id, "level": r.level, "xp": r.xp} for r in rows]


# ── Embed Creator ──────────────────────────────────────────────────────────────
def _embed_to_dict(e: CustomEmbed) -> dict:
    return {
        "id":          e.id,
        "name":        e.name or "Embed",
        "channel_id":  str(e.channel_id) if e.channel_id else "",
        "title":       e.title or "",
        "description": e.description or "",
        "color":       e.color or "#5865F2",
        "banner_url":  e.banner_url or "",
        "logo_url":    e.logo_url or "",
        "buttons":     e.buttons or [],
        "footer":      e.footer or "",
    }

@router.get("/guild/{guild_id}/embeds")
@limiter.limit("30/minute")
async def list_embeds(request: Request, guild_id: int, _=Depends(require_api_key)):
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(CustomEmbed).where(CustomEmbed.guild_id == guild_id).order_by(CustomEmbed.id)
        )
        return [_embed_to_dict(e) for e in result.scalars().all()]

@router.post("/guild/{guild_id}/embeds")
@limiter.limit("20/minute")
async def create_embed(request: Request, guild_id: int, _=Depends(require_api_key)):
    payload = await request.json()
    async with AsyncSessionLocal() as session:
        emb = CustomEmbed(
            guild_id    = guild_id,
            name        = sanitize(str(payload.get("name", "Embed")), 100),
            channel_id  = str(payload.get("channel_id", "")).strip() or None,
            title       = sanitize(str(payload.get("title", "")), 256),
            description = sanitize(str(payload.get("description", "")), 4096),
            color       = str(payload.get("color", "#5865F2"))[:10],
            banner_url  = sanitize_url(str(payload.get("banner_url", ""))),
            logo_url    = sanitize_url(str(payload.get("logo_url", ""))),
            buttons     = payload.get("buttons", [])[:5],
            footer      = sanitize(str(payload.get("footer", "")), 2048) or None,
        )
        session.add(emb)
        await session.commit()
        await session.refresh(emb)
        return _embed_to_dict(emb)

@router.patch("/guild/{guild_id}/embeds/{embed_id}")
@limiter.limit("30/minute")
async def update_embed(request: Request, guild_id: int, embed_id: int, _=Depends(require_api_key)):
    payload = await request.json()
    async with AsyncSessionLocal() as session:
        res = await session.execute(
            select(CustomEmbed).where(CustomEmbed.id == embed_id, CustomEmbed.guild_id == guild_id)
        )
        emb = res.scalar_one_or_none()
        if not emb:
            raise HTTPException(404, "Embed nicht gefunden.")
        if "name"        in payload: emb.name        = sanitize(str(payload["name"]), 100)
        if "channel_id"  in payload: emb.channel_id  = str(payload["channel_id"]).strip() or None
        if "title"       in payload: emb.title       = sanitize(str(payload["title"]), 256)
        if "description" in payload: emb.description = sanitize(str(payload["description"]), 4096)
        if "color"       in payload: emb.color       = str(payload["color"])[:10]
        if "banner_url"  in payload: emb.banner_url  = sanitize_url(str(payload["banner_url"])) or None
        if "logo_url"    in payload: emb.logo_url    = sanitize_url(str(payload["logo_url"])) or None
        if "buttons"     in payload: emb.buttons     = payload["buttons"][:5]
        if "footer"      in payload: emb.footer      = sanitize(str(payload["footer"]), 2048) or None
        await session.commit()
        return _embed_to_dict(emb)

@router.delete("/guild/{guild_id}/embeds/{embed_id}")
@limiter.limit("20/minute")
async def delete_embed(request: Request, guild_id: int, embed_id: int, _=Depends(require_api_key)):
    async with AsyncSessionLocal() as session:
        res = await session.execute(
            select(CustomEmbed).where(CustomEmbed.id == embed_id, CustomEmbed.guild_id == guild_id)
        )
        emb = res.scalar_one_or_none()
        if not emb:
            raise HTTPException(404, "Embed nicht gefunden.")
        await session.delete(emb)
        await session.commit()
    return {"ok": True}

@router.post("/guild/{guild_id}/embeds/{embed_id}/send")
@limiter.limit("10/minute")
async def send_embed(request: Request, guild_id: int, embed_id: int, _=Depends(require_api_key)):
    async with AsyncSessionLocal() as session:
        res = await session.execute(
            select(CustomEmbed).where(CustomEmbed.id == embed_id, CustomEmbed.guild_id == guild_id)
        )
        emb = res.scalar_one_or_none()
        if not emb:
            raise HTTPException(404, "Embed nicht gefunden.")

    if not emb.channel_id:
        raise HTTPException(400, "Keine Channel-ID konfiguriert.")

    try:
        color_int = int(str(emb.color or "#5865F2").lstrip("#"), 16)
    except Exception:
        color_int = 0x5865F2

    embed_payload: dict = {
        "title":       emb.title or "Embed",
        "description": emb.description or "",
        "color":       color_int,
    }
    if emb.banner_url:  embed_payload["image"]     = {"url": emb.banner_url}
    if emb.logo_url:    embed_payload["thumbnail"] = {"url": emb.logo_url}
    if emb.footer:      embed_payload["footer"]    = {"text": emb.footer}

    msg_payload: dict = {"embeds": [embed_payload]}
    buttons = emb.buttons or []
    if buttons:
        comps = []
        for btn in buttons[:5]:
            url = str(btn.get("url", "https://discord.com")).strip()
            if not url.startswith("http"):
                continue
            comps.append({"type": 2, "style": 5, "label": str(btn.get("label", "Link"))[:80], "url": url})
        if comps:
            msg_payload["components"] = [{"type": 1, "components": comps}]

    token = os.getenv("DISCORD_TOKEN", "")
    async with aiohttp.ClientSession() as http:
        async with http.post(
            f"https://discord.com/api/v10/channels/{emb.channel_id}/messages",
            json=msg_payload,
            headers={"Authorization": f"Bot {token}", "Content-Type": "application/json"},
        ) as resp:
            if resp.status not in (200, 201):
                body = await resp.text()
                raise HTTPException(400, f"Discord API Fehler {resp.status}: {body}")
    return {"ok": True}


@router.get("/guild/{guild_id}/invite-leaderboard")
@limiter.limit("30/minute")
async def get_invite_leaderboard(request: Request, guild_id: int, _=Depends(require_api_key)):
    async with AsyncSessionLocal() as session:
        rows = (await session.execute(
            select(InviteUse.inviter_id, sqlfunc.count().label("cnt"))
            .where(InviteUse.guild_id == guild_id)
            .group_by(InviteUse.inviter_id)
            .order_by(sqlfunc.count().desc())
            .limit(10)
        )).all()
    return [{"inviter_id": str(r.inviter_id), "count": r.cnt} for r in rows]


# ── Reaction Roles CRUD ───────────────────────────────────────────────────────

@router.get("/guild/{guild_id}/reaction-roles")
@limiter.limit("60/minute")
async def list_reaction_roles(request: Request, guild_id: int, _=Depends(require_api_key)):
    async with AsyncSessionLocal() as session:
        rows = (await session.execute(
            select(ReactionRole)
            .where(ReactionRole.guild_id == guild_id)
            .order_by(ReactionRole.sort_order)
        )).scalars().all()
    return [
        {
            "id":           r.id,
            "role_id":      str(r.role_id),
            "emoji":        r.emoji,
            "button_text":  r.button_text,
            "button_style": r.button_style or "primary",
            "sort_order":   r.sort_order or 0,
        }
        for r in rows
    ]


@router.post("/guild/{guild_id}/reaction-roles")
@limiter.limit("30/minute")
async def create_reaction_role(request: Request, guild_id: int, _=Depends(require_api_key)):
    try:
        data = await request.json()
    except Exception:
        raise HTTPException(400, "Ungültiger JSON-Body")
    role_id  = data.get("role_id")
    if not role_id:
        raise HTTPException(400, "role_id erforderlich")
    async with AsyncSessionLocal() as session:
        entry = ReactionRole(
            guild_id     = guild_id,
            channel_id   = 0,
            message_id   = 0,
            role_id      = int(str(role_id).strip()),
            emoji        = data.get("emoji") or None,
            button_text  = data.get("button_text") or None,
            button_style = data.get("button_style") or "primary",
            sort_order   = int(data.get("sort_order") or 0),
        )
        session.add(entry)
        try:
            await session.commit()
            await session.refresh(entry)
        except Exception:
            await session.rollback()
            raise HTTPException(409, "Rollen-ID bereits vorhanden")
    return {"id": entry.id, "role_id": str(entry.role_id)}


@router.patch("/guild/{guild_id}/reaction-roles/{entry_id}")
@limiter.limit("30/minute")
async def update_reaction_role(request: Request, guild_id: int, entry_id: int, _=Depends(require_api_key)):
    try:
        data = await request.json()
    except Exception:
        raise HTTPException(400, "Ungültiger JSON-Body")
    async with AsyncSessionLocal() as session:
        row = (await session.execute(
            select(ReactionRole).where(ReactionRole.id == entry_id, ReactionRole.guild_id == guild_id)
        )).scalar_one_or_none()
        if not row:
            raise HTTPException(404, "Nicht gefunden")
        if "emoji"        in data: row.emoji        = data["emoji"] or None
        if "button_text"  in data: row.button_text  = data["button_text"] or None
        if "button_style" in data: row.button_style = data["button_style"] or "primary"
        if "sort_order"   in data: row.sort_order   = int(data["sort_order"] or 0)
        if "role_id"      in data: row.role_id      = int(str(data["role_id"]).strip())
        await session.commit()
    return {"ok": True}


@router.delete("/guild/{guild_id}/reaction-roles/{entry_id}")
@limiter.limit("30/minute")
async def delete_reaction_role(request: Request, guild_id: int, entry_id: int, _=Depends(require_api_key)):
    async with AsyncSessionLocal() as session:
        await session.execute(
            delete(ReactionRole).where(ReactionRole.id == entry_id, ReactionRole.guild_id == guild_id)
        )
        await session.commit()
    return {"ok": True}


# ── Reaction Roles: Panel senden ──────────────────────────────────────────────

_STYLE_MAP = {"primary": 1, "secondary": 2, "success": 3, "danger": 4}

@router.post("/guild/{guild_id}/reaction-roles/send-panel")
@limiter.limit("10/minute")
async def send_rr_panel(request: Request, guild_id: int, _=Depends(require_api_key)):
    async with AsyncSessionLocal() as db:
        s = (await db.execute(
            select(GuildSettings).where(GuildSettings.id == guild_id)
        )).scalar_one_or_none()
        if not s:
            raise HTTPException(404, "Server nicht konfiguriert")

        channel_id = getattr(s, "rr_channel", None)
        if not channel_id:
            raise HTTPException(400, "Kein Panel-Kanal konfiguriert")

        rows = (await db.execute(
            select(ReactionRole)
            .where(ReactionRole.guild_id == guild_id)
            .order_by(ReactionRole.sort_order)
        )).scalars().all()

    # ── Embed bauen ──
    raw_color = getattr(s, "rr_embed_color", None) or "#5865F2"
    try:
        color_int = int(raw_color.lstrip("#"), 16)
    except Exception:
        color_int = 0x5865F2

    embed = {
        "title":       (getattr(s, "rr_embed_title", None) or "🎭 Rollen-Auswahl")[:256],
        "description": (getattr(s, "rr_embed_desc",  None) or "Klicke auf einen Button um eine Rolle zu erhalten.")[:4096],
        "color":       color_int,
    }
    footer_text = getattr(s, "rr_footer", None)
    if footer_text:
        embed["footer"] = {"text": footer_text[:2048]}
    banner_url = getattr(s, "rr_banner_url", None)
    if banner_url:
        embed["image"] = {"url": banner_url}
    thumbnail_url = getattr(s, "rr_thumbnail_url", None)
    if thumbnail_url:
        embed["thumbnail"] = {"url": thumbnail_url}

    # ── Buttons bauen (max 25 Buttons = 5 Zeilen × 5) ──
    components = []
    row_buttons: list = []
    for r in rows[:25]:
        style = _STYLE_MAP.get(r.button_style or "primary", 1)
        btn: dict = {
            "type":      2,
            "style":     style,
            "label":     (r.button_text or "Rolle")[:80],
            "custom_id": f"rr_role_{r.role_id}",
        }
        if r.emoji and len(r.emoji.strip()) > 0:
            emoji_str = r.emoji.strip()
            # Nur echte Unicode-Emojis übergeben (kein reiner ASCII-Text)
            if any(ord(c) > 127 for c in emoji_str):
                btn["emoji"] = {"name": emoji_str}
        row_buttons.append(btn)
        if len(row_buttons) == 5:
            components.append({"type": 1, "components": row_buttons})
            row_buttons = []
    if row_buttons:
        components.append({"type": 1, "components": row_buttons})

    payload: dict = {"embeds": [embed]}
    if components:
        payload["components"] = components

    token = os.getenv("DISCORD_TOKEN", "")
    existing_msg_id = getattr(s, "rr_panel_message_id", None)

    async with aiohttp.ClientSession() as http:
        headers = {"Authorization": f"Bot {token}", "Content-Type": "application/json"}

        # Versuche bestehende Nachricht zu editieren
        if existing_msg_id:
            async with http.patch(
                f"https://discord.com/api/v10/channels/{channel_id}/messages/{existing_msg_id}",
                json=payload, headers=headers,
            ) as resp:
                if resp.status in (200, 204):
                    return {"ok": True, "action": "updated"}
                # Nachricht nicht mehr vorhanden → neu senden
                if resp.status == 404:
                    existing_msg_id = None

        # Neue Nachricht senden
        async with http.post(
            f"https://discord.com/api/v10/channels/{channel_id}/messages",
            json=payload, headers=headers,
        ) as resp:
            if resp.status not in (200, 201):
                body = await resp.text()
                raise HTTPException(400, f"Discord API Fehler {resp.status}: {body}")
            msg = await resp.json()
            new_msg_id = int(msg["id"])

    # Message-ID in DB speichern
    async with AsyncSessionLocal() as db:
        row = (await db.execute(
            select(GuildSettings).where(GuildSettings.id == guild_id)
        )).scalar_one_or_none()
        if row:
            row.rr_panel_message_id = new_msg_id
            await db.commit()

    return {"ok": True, "action": "created", "message_id": str(new_msg_id)}


# ══════════════════════════════════════════════════════════════════════════════
# BOT EINSTELLUNGEN
# ══════════════════════════════════════════════════════════════════════════════

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
_IPC_FILE = os.path.join(_PROJECT_ROOT, "bot_ipc.json")
_LOCK_FILE = os.path.join(_PROJECT_ROOT, "bot.lock")

def _read_ipc() -> dict:
    try:
        with open(_IPC_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}

def _write_ipc(data: dict):
    tmp = _IPC_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f)
    os.replace(tmp, _IPC_FILE)

def _bot_pid() -> int | None:
    try:
        with open(_LOCK_FILE) as f:
            return int(f.read().strip())
    except Exception:
        return None

def _bot_alive() -> bool:
    pid = _bot_pid()
    if not pid:
        return False
    try:
        import psutil
        return psutil.pid_exists(pid)
    except ImportError:
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False


@router.get("/bot-config/info")
@limiter.limit("20/minute")
async def bot_config_info(request: Request, _=Depends(require_api_key)):
    token = os.getenv("DISCORD_TOKEN", "")
    result: dict = {
        "alive": _bot_alive(),
        "pid": _bot_pid(),
        "token_masked": ("*" * 24 + token[-6:]) if len(token) > 10 else "",
        "bot_user": None,
        "intents": {},
    }
    if not token:
        return result
    async with aiohttp.ClientSession() as http:
        headers = {"Authorization": f"Bot {token}"}
        # Bot user info
        async with http.get("https://discord.com/api/v10/users/@me", headers=headers) as r:
            if r.status == 200:
                u = await r.json()
                result["bot_user"] = {
                    "id":            u.get("id"),
                    "username":      u.get("username"),
                    "discriminator": u.get("discriminator", "0"),
                    "avatar_url":    f"https://cdn.discordapp.com/avatars/{u['id']}/{u['avatar']}.png" if u.get("avatar") else None,
                }
        # Intents via application info
        async with http.get("https://discord.com/api/v10/applications/@me", headers=headers) as r:
            if r.status == 200:
                app = await r.json()
                flags = app.get("flags", 0)
                result["intents"] = {
                    "presence":        bool(flags & (1 << 12)),
                    "server_members":  bool(flags & (1 << 14)),
                    "message_content": bool(flags & (1 << 18)),
                }
    return result


@router.post("/bot-config/validate-token")
@limiter.limit("5/minute")
async def validate_token(request: Request, _=Depends(require_api_key)):
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(400, "Ungültiger Body")
    token = str(body.get("token", "")).strip()
    if not token:
        raise HTTPException(400, "Kein Token angegeben")
    async with aiohttp.ClientSession() as http:
        async with http.get("https://discord.com/api/v10/users/@me",
                            headers={"Authorization": f"Bot {token}"}) as r:
            if r.status != 200:
                raise HTTPException(400, "Ungültiger Bot-Token")
            u = await r.json()
    return {
        "valid": True,
        "username": u.get("username"),
        "id": u.get("id"),
        "avatar_url": f"https://cdn.discordapp.com/avatars/{u['id']}/{u['avatar']}.png" if u.get("avatar") else None,
    }


def _update_env_key(env_path: str, key: str, value: str) -> None:
    """Liest dev.env, aktualisiert KEY=VALUE und schreibt zurück."""
    try:
        with open(env_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
    except FileNotFoundError:
        lines = []
    found = False
    new_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith(f"{key}=") or stripped == key:
            new_lines.append(f"{key}={value}\n")
            found = True
        else:
            new_lines.append(line)
    if not found:
        new_lines.append(f"{key}={value}\n")
    tmp = env_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.writelines(new_lines)
    os.replace(tmp, env_path)


@router.post("/bot-config/set-token")
@limiter.limit("5/minute")
async def set_bot_token(request: Request, _=Depends(require_api_key)):
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(400, "Ungültiger Body")
    new_token = str(body.get("token", "")).strip()
    env_path = os.path.join(_PROJECT_ROOT, "dev.env")
    if not new_token:
        # Token löschen
        _update_env_key(env_path, "DISCORD_TOKEN", "")
        pid = _bot_pid()
        if pid:
            try:
                import signal as _sig
                os.kill(pid, _sig.SIGTERM)
            except Exception:
                pass
        return {"ok": True, "action": "token_cleared"}
    # Token validieren
    async with aiohttp.ClientSession() as http:
        async with http.get("https://discord.com/api/v10/users/@me",
                            headers={"Authorization": f"Bot {new_token}"}) as r:
            if r.status != 200:
                raise HTTPException(400, "Ungültiger Bot-Token")
            u = await r.json()
    # Token in dev.env speichern
    _update_env_key(env_path, "DISCORD_TOKEN", new_token)
    return {
        "ok": True,
        "action": "token_saved",
        "username": u.get("username"),
        "id": u.get("id"),
    }


@router.post("/bot-config/set-status")
@limiter.limit("10/minute")
async def set_bot_status(request: Request, _=Depends(require_api_key)):
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(400, "Ungültiger Body")
    status = str(body.get("status", "online")).strip()
    if status not in ("online", "idle", "dnd", "invisible"):
        raise HTTPException(400, "Ungültiger Status")
    ipc = _read_ipc()
    ipc["desired_status"] = status
    ipc["desired_status_ts"] = __import__("time").time()
    _write_ipc(ipc)
    return {"ok": True}


@router.post("/bot-config/restart")
@limiter.limit("3/minute")
async def restart_bot(request: Request, _=Depends(require_api_key)):
    pid = _bot_pid()
    if pid:
        try:
            import signal
            os.kill(pid, signal.SIGTERM)
        except Exception:
            pass
    import subprocess, sys
    run_script = os.path.join(os.path.dirname(os.path.dirname(__file__)), "run_bot.py")
    subprocess.Popen([sys.executable, run_script],
                     creationflags=0x00000008 if os.name == "nt" else 0)
    return {"ok": True, "action": "restart_requested"}


@router.post("/bot-config/stop")
@limiter.limit("3/minute")
async def stop_bot(request: Request, _=Depends(require_api_key)):
    pid = _bot_pid()
    if not pid:
        return {"ok": True, "action": "already_stopped"}
    try:
        import signal
        os.kill(pid, signal.SIGTERM)
    except Exception as e:
        raise HTTPException(500, f"Stop fehlgeschlagen: {e}")
    return {"ok": True, "action": "stop_sent"}


# ══════════════════════════════════════════════════════════════════════════════
# ACCESS KEYS
# ══════════════════════════════════════════════════════════════════════════════

from datetime import datetime, timedelta, timezone


@router.post("/admin/verify-password")
@limiter.limit("5/minute")
async def verify_admin_password(request: Request):
    try:
        body = await request.json()
    except Exception:
        return {"ok": False}
    entered  = str(body.get("password", "")).strip()
    expected = os.getenv("ADMIN_PASSWORD", "")
    if not expected:
        return {"ok": False, "reason": "not_configured"}
    if entered != expected:
        return {"ok": False, "reason": "wrong"}
    return {"ok": True}


def _fmt_dt(dt):
    """Gibt UTC-Datetime immer mit +00:00 Suffix zurück (Fix für Browser-Timezone)."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


@router.post("/access-keys/validate")
@limiter.limit("10/minute")
async def validate_access_key(request: Request):
    try:
        body = await request.json()
    except Exception:
        return {"valid": False, "reason": "bad_request"}
    key_input = str(body.get("key", "")).strip()
    if not key_input:
        return {"valid": False, "reason": "empty"}
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(DashboardKey).where(
                DashboardKey.key_value == key_input,
                DashboardKey.is_active.is_(True),
            )
        )
        key = result.scalar_one_or_none()
    if not key:
        return {"valid": False, "reason": "not_found"}
    if key.expires_at is not None:
        exp = key.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if exp < datetime.now(timezone.utc):
            return {"valid": False, "reason": "expired"}
    # last_used_at aktualisieren
    async with AsyncSessionLocal() as session:
        await session.execute(
            squpdate(DashboardKey)
            .where(DashboardKey.id == key.id)
            .values(last_used_at=datetime.now(timezone.utc))
        )
        await session.commit()
    return {
        "valid": True,
        "name": key.name,
        "expires_at": _fmt_dt(key.expires_at),
    }


@router.get("/access-keys")
@limiter.limit("30/minute")
async def list_access_keys(request: Request, _=Depends(require_api_key)):
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(DashboardKey).where(DashboardKey.is_active.is_(True))
            .order_by(DashboardKey.created_at.desc())
        )
        keys = result.scalars().all()
    out = []
    for k in keys:
        v = k.key_value
        masked = (v[:3] + "*" * max(0, len(v) - 6) + v[-3:]) if len(v) > 6 else "***"
        out.append({
            "id": k.id,
            "name": k.name,
            "key_masked": masked,
            "expires_at": _fmt_dt(k.expires_at),
            "created_at":   _fmt_dt(k.created_at),
            "last_used_at": _fmt_dt(k.last_used_at),
        })
    return out


@router.post("/access-keys")
@limiter.limit("10/minute")
async def create_access_key(request: Request, _=Depends(require_api_key)):
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(400, "Ungültiger Body")
    name = sanitize(str(body.get("name", "")).strip(), 100)
    key_value = str(body.get("key_value", "")).strip()
    duration_hours = body.get("duration_hours")  # None = nie ablaufen
    if not name:
        raise HTTPException(400, "Name ist erforderlich")
    if not key_value or len(key_value) < 4:
        raise HTTPException(400, "Key muss mindestens 4 Zeichen lang sein")
    if len(key_value) > 200:
        raise HTTPException(400, "Key zu lang (max 200 Zeichen)")
    expires_at = None
    if duration_hours is not None:
        try:
            hours = float(duration_hours)
            if hours <= 0:
                raise ValueError
            expires_at = datetime.now(timezone.utc) + timedelta(hours=hours)
        except (ValueError, TypeError):
            raise HTTPException(400, "Ungültige Ablaufdauer")
    async with AsyncSessionLocal() as session:
        # Prüfen ob Key-Wert schon existiert
        existing = await session.execute(
            select(DashboardKey).where(DashboardKey.key_value == key_value)
        )
        if existing.scalar_one_or_none():
            raise HTTPException(409, "Dieser Key-Wert ist bereits vergeben")
        new_key = DashboardKey(
            name=name,
            key_value=key_value,
            expires_at=expires_at,
            is_active=True,
        )
        session.add(new_key)
        await session.commit()
        await session.refresh(new_key)
    return {
        "ok": True,
        "id": new_key.id,
        "name": new_key.name,
        "key_value": new_key.key_value,
        "expires_at": _fmt_dt(new_key.expires_at),
    }


@router.delete("/access-keys/{key_id}")
@limiter.limit("10/minute")
async def delete_access_key(request: Request, key_id: int, _=Depends(require_api_key)):
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(DashboardKey).where(DashboardKey.id == key_id)
        )
        key = result.scalar_one_or_none()
        if not key:
            raise HTTPException(404, "Key nicht gefunden")
        await session.execute(
            squpdate(DashboardKey)
            .where(DashboardKey.id == key_id)
            .values(is_active=False)
        )
        await session.commit()
    return {"ok": True}


# ═══════════════════════════════════════════════════════════════════════════════
# BOT-HOSTING  (/bots/*)  — Auth: require_api_key (kein Discord-Session nötig)
# ═══════════════════════════════════════════════════════════════════════════════

def _bot_row(b, mgr) -> dict:
    return {
        "id":            b.id,
        "owner_id":      b.owner_id,
        "bot_name":      b.bot_name,
        "bot_avatar":    b.bot_avatar,
        "bot_discord_id": b.bot_discord_id,
        "guild_id":      b.guild_id,
        "guild_name":    b.guild_name,
        "status":        mgr.status(b.id),
        "pid":           mgr.get_pid(b.id),
        "error_msg":     b.error_msg,
        "activity_type": getattr(b, "activity_type", "playing") or "playing",
        "activity_text": getattr(b, "activity_text", None),
        "auto_restart":  getattr(b, "auto_restart", True),
        "created_at":    _fmt_dt(b.created_at),
    }


@router.post("/bots/validate")
@limiter.limit("10/minute")
async def validate_bot(request: Request):
    """Prüft Token + Guild und liest Intents aus Discord Application Flags."""
    import re as _re
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(400, "Ungültiger Body")

    # Aggressiv bereinigen: Token = alle Whitespace entfernen; Guild-ID = nur ASCII-Ziffern
    raw_token    = str(body.get("token", ""))
    raw_guild_id = str(body.get("guild_id", ""))
    token    = _re.sub(r'\s+', '', raw_token)           # sämtliche Whitespace raus
    guild_id = _re.sub(r'[^\d]', '', raw_guild_id)      # nur ASCII-Ziffern

    if not token:
        raise HTTPException(400, "Token fehlt")
    if not guild_id or len(guild_id) < 15:
        raise HTTPException(400, "Ungültige Guild-ID – bitte die Server-ID aus Discord kopieren (17–19 Ziffern)")

    headers = {"Authorization": f"Bot {token}"}

    async with aiohttp.ClientSession() as http:
        # Bot-User abrufen
        async with http.get("https://discord.com/api/v10/users/@me", headers=headers) as r:
            if r.status == 401:
                raise HTTPException(400, "Ungültiger Bot-Token – überprüfe den Token im Discord Developer Portal")
            if r.status == 429:
                raise HTTPException(400, "Discord Rate-Limit – bitte kurz warten und erneut versuchen")
            if not r.ok:
                body_txt = await r.text()
                raise HTTPException(400, f"Discord API Fehler {r.status}: {body_txt[:200]}")
            bot_user = await r.json()

        # Guild abrufen – benötigt dass der Bot bereits im Server ist
        async with http.get(f"https://discord.com/api/v10/guilds/{guild_id}", headers=headers) as r:
            if r.status == 401:
                raise HTTPException(400, "Ungültiger Bot-Token (bei Guild-Abfrage)")
            if r.status == 403:
                # Bot wurde NOCH NICHT eingeladen → Invite-Link anzeigen
                invite_url = (
                    f"https://discord.com/oauth2/authorize"
                    f"?client_id={bot_user['id']}"
                    f"&permissions=8&scope=bot+applications.commands"
                )
                raise HTTPException(400, (
                    f"Bot ist nicht auf diesem Server.\n"
                    f"Lade den Bot zuerst ein: {invite_url}\n"
                    f"Danach erneut validieren."
                ))
            if r.status == 404:
                raise HTTPException(400, (
                    "Server-ID nicht gefunden. Bitte prüfe:\n"
                    "1. Ist die Server-ID korrekt? (Rechtsklick auf Server → ID kopieren)\n"
                    "2. Wurde der Bot bereits in den Server eingeladen?"
                ))
            if not r.ok:
                body_txt = await r.text()
                raise HTTPException(400, f"Guild-Abfrage fehlgeschlagen ({r.status}): {body_txt[:200]}")
            guild = await r.json()

        # Application Flags abrufen → Intents-Status
        app_flags = 0
        async with http.get("https://discord.com/api/v10/applications/@me", headers=headers) as r:
            if r.ok:
                app_data = await r.json()
                app_flags = app_data.get("flags", 0)

    # Discord Application Flags für Privileged Intents
    # GATEWAY_PRESENCE          = 1 << 12 = 4096
    # GATEWAY_GUILD_MEMBERS     = 1 << 14 = 16384
    # GATEWAY_MESSAGE_CONTENT   = 1 << 18 = 262144
    intents = {
        "presence":        bool(app_flags & (1 << 12)),
        "guild_members":   bool(app_flags & (1 << 14)),
        "message_content": bool(app_flags & (1 << 18)),
    }

    avatar_url = (
        f"https://cdn.discordapp.com/avatars/{bot_user['id']}/{bot_user['avatar']}.png"
        if bot_user.get("avatar") else None
    )

    return {
        "valid": True,
        "bot": {
            "id":     bot_user["id"],
            "name":   bot_user["username"],
            "avatar": avatar_url,
        },
        "guild": {
            "id":   guild["id"],
            "name": guild["name"],
            "icon": f"https://cdn.discordapp.com/icons/{guild['id']}/{guild.get('icon')}.png"
                    if guild.get("icon") else None,
        },
        "intents": intents,
    }


@router.post("/bots")
@limiter.limit("5/minute")
async def create_hosted_bot(request: Request, _=Depends(require_api_key)):
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(400, "Ungültiger Body")

    import re as _re2
    token          = _re2.sub(r'\s+', '', str(body.get("token", "")))
    guild_id       = _re2.sub(r'[^\d]', '', str(body.get("guild_id", "")))
    bot_name       = sanitize(str(body.get("bot_name", "")), 100)
    bot_avatar     = str(body.get("bot_avatar", ""))
    bot_discord_id = str(body.get("bot_discord_id", ""))
    guild_name     = sanitize(str(body.get("guild_name", "")), 100)

    if not token or not guild_id:
        raise HTTPException(400, "Token + Guild-ID erforderlich")

    # Limit: max 20 Bots gesamt
    async with AsyncSessionLocal() as session:
        total = await session.scalar(select(sqlfunc.count()).select_from(HostedBot))
        if (total or 0) >= 20:
            raise HTTPException(400, "Maximale Anzahl Bots (20) erreicht")

    from bot_manager import encrypt_token, bot_manager
    token_enc = encrypt_token(token)

    bot_entry = HostedBot(
        owner_id="system",
        bot_name=bot_name or "Bot",
        bot_avatar=bot_avatar or None,
        bot_discord_id=bot_discord_id or None,
        token_enc=token_enc,
        guild_id=guild_id,
        guild_name=guild_name or None,
        status="starting",
    )
    async with AsyncSessionLocal() as session:
        session.add(bot_entry)
        await session.commit()
        await session.refresh(bot_entry)

    bot_id = bot_entry.id
    try:
        pid = bot_manager.start(bot_id, token)
        async with AsyncSessionLocal() as session:
            await session.execute(
                squpdate(HostedBot).where(HostedBot.id == bot_id)
                .values(status="online", pid=pid, error_msg=None)
            )
            await session.commit()
    except Exception as e:
        async with AsyncSessionLocal() as session:
            await session.execute(
                squpdate(HostedBot).where(HostedBot.id == bot_id)
                .values(status="error", error_msg=str(e))
            )
            await session.commit()
        raise HTTPException(500, f"Bot konnte nicht gestartet werden: {e}")

    return {"ok": True, "bot_id": bot_id, "status": "online"}


@router.get("/bots")
@limiter.limit("30/minute")
async def list_bots(request: Request, _=Depends(require_api_key)):
    """Listet ALLE Bots auf (kein Owner-Filter)."""
    from bot_manager import bot_manager
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(HostedBot).order_by(HostedBot.created_at.desc())
        )
        bots = result.scalars().all()
    return [_bot_row(b, bot_manager) for b in bots]


@router.get("/bots/{bot_id}/status")
@limiter.limit("60/minute")
async def bot_status(request: Request, bot_id: int, _=Depends(require_api_key)):
    async with AsyncSessionLocal() as session:
        b = await session.scalar(select(HostedBot).where(HostedBot.id == bot_id))
    if not b:
        raise HTTPException(404, "Bot nicht gefunden")
    from bot_manager import bot_manager
    return {"status": bot_manager.status(bot_id), "pid": bot_manager.get_pid(bot_id)}


@router.post("/bots/{bot_id}/restart")
@limiter.limit("5/minute")
async def restart_bot(request: Request, bot_id: int, _=Depends(require_api_key)):
    async with AsyncSessionLocal() as session:
        b = await session.scalar(select(HostedBot).where(HostedBot.id == bot_id))
    if not b:
        raise HTTPException(404, "Bot nicht gefunden")
    from bot_manager import decrypt_token, bot_manager
    pid = bot_manager.start(bot_id, decrypt_token(b.token_enc))
    async with AsyncSessionLocal() as session:
        await session.execute(
            squpdate(HostedBot).where(HostedBot.id == bot_id)
            .values(status="online", pid=pid, error_msg=None)
        )
        await session.commit()
    return {"ok": True, "pid": pid}


@router.delete("/bots/{bot_id}")
@limiter.limit("10/minute")
async def delete_bot(request: Request, bot_id: int, _=Depends(require_api_key)):
    async with AsyncSessionLocal() as session:
        b = await session.scalar(select(HostedBot).where(HostedBot.id == bot_id))
    if not b:
        raise HTTPException(404, "Bot nicht gefunden")
    from bot_manager import bot_manager
    bot_manager.stop(bot_id)
    async with AsyncSessionLocal() as session:
        await session.execute(delete(HostedBot).where(HostedBot.id == bot_id))
        await session.commit()
    return {"ok": True}


@router.get("/bots/by-guild/{guild_id}")
@limiter.limit("30/minute")
async def get_bot_by_guild(request: Request, guild_id: str, _=Depends(require_api_key)):
    """Gibt den gehosteten Bot für eine bestimmte Guild zurück, inkl. Intents."""
    async with AsyncSessionLocal() as session:
        b = await session.scalar(
            select(HostedBot).where(HostedBot.guild_id == guild_id)
        )
    if not b:
        raise HTTPException(404, "Kein Bot für diese Guild gefunden")
    from bot_manager import bot_manager, decrypt_token
    row = _bot_row(b, bot_manager)

    # Intents via Discord Application API abrufen
    intents: dict = {}
    try:
        raw_token = decrypt_token(b.token_enc)
        if raw_token:
            async with aiohttp.ClientSession() as http:
                async with http.get(
                    "https://discord.com/api/v10/applications/@me",
                    headers={"Authorization": f"Bot {raw_token}"},
                    timeout=aiohttp.ClientTimeout(total=5),
                ) as r:
                    if r.status == 200:
                        app = await r.json()
                        flags = app.get("flags", 0)
                        intents = {
                            "presence":        bool(flags & (1 << 12)),
                            "server_members":  bool(flags & (1 << 14)),
                            "message_content": bool(flags & (1 << 18)),
                        }
    except Exception:
        pass

    row["intents"] = intents
    return row


@router.patch("/bots/{bot_id}/settings")
@limiter.limit("20/minute")
async def patch_bot_settings(request: Request, bot_id: int, _=Depends(require_api_key)):
    """Aktualisiert activity_type, activity_text und auto_restart eines Bots."""
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(400, "Ungültiger Body")

    allowed = {"activity_type", "activity_text", "auto_restart"}
    updates = {k: v for k, v in body.items() if k in allowed}
    if not updates:
        raise HTTPException(400, "Keine gültigen Felder angegeben")

    async with AsyncSessionLocal() as session:
        b = await session.scalar(select(HostedBot).where(HostedBot.id == bot_id))
        if not b:
            raise HTTPException(404, "Bot nicht gefunden")
        for k, v in updates.items():
            setattr(b, k, v)
        await session.commit()

    # Bot neu starten wenn er läuft, damit Aktivität sofort greift
    from bot_manager import bot_manager
    if bot_manager.status(bot_id) == "online":
        bot_manager.stop(bot_id)
        import asyncio, time
        await asyncio.sleep(1)
        # Bot-Daten für Neustart holen
        async with AsyncSessionLocal() as session:
            b2 = await session.scalar(select(HostedBot).where(HostedBot.id == bot_id))
        if b2:
            from bot_manager import decrypt_token
            token = decrypt_token(b2.token_enc)
            bot_manager.start(
                bot_id=b2.id,
                token=token,
                activity_type=b2.activity_type or "playing",
                activity_text=b2.activity_text or "",
            )

    return {"ok": True, "updated": updates}
