from database.connection import Base
from sqlalchemy import (
    Column, Integer, BigInteger, String, Boolean,
    DateTime, Text, JSON, Float, ForeignKey, UniqueConstraint
)
from sqlalchemy.sql import func


class GuildSettings(Base):
    __tablename__ = "guild_settings"

    id = Column(BigInteger, primary_key=True)

    # ── Moderation ────────────────────────────────────────────────────────────
    mod_log_channel = Column(BigInteger, nullable=True)
    mute_role = Column(BigInteger, nullable=True)

    # ── Anti-Spam / Anti-Ad ───────────────────────────────────────────────────
    antispam_enabled = Column(Boolean, default=False)
    antispam_threshold = Column(Integer, default=5)
    antispam_interval = Column(Integer, default=5)
    antiad_enabled = Column(Boolean, default=False)
    antiad_whitelist = Column(JSON, default=list)

    # ── Join / Leave / Boost ──────────────────────────────────────────────────
    join_enabled = Column(Boolean, default=False)
    join_channel = Column(BigInteger, nullable=True)
    join_message = Column(Text, nullable=True)
    join_embed = Column(JSON, nullable=True)
    join_title = Column(Text, nullable=True)
    join_banner = Column(Text, nullable=True)
    join_color = Column(String(7), nullable=True)
    join_emoji = Column(String(50), nullable=True)

    leave_enabled = Column(Boolean, default=False)
    leave_channel = Column(BigInteger, nullable=True)
    leave_message = Column(Text, nullable=True)
    leave_embed = Column(JSON, nullable=True)
    leave_title = Column(Text, nullable=True)
    leave_banner = Column(Text, nullable=True)
    leave_color = Column(String(7), nullable=True)
    leave_emoji = Column(String(50), nullable=True)

    boost_enabled = Column(Boolean, default=False)
    boost_channel = Column(BigInteger, nullable=True)
    boost_message = Column(Text, nullable=True)
    boost_embed = Column(JSON, nullable=True)
    boost_title = Column(Text, nullable=True)
    boost_banner = Column(Text, nullable=True)
    boost_color = Column(String(7), nullable=True)

    # ── DM bei Join ───────────────────────────────────────────────────────────
    dm_join_enabled         = Column(Boolean, default=False)
    dm_join_title           = Column(Text, nullable=True)
    dm_join_message         = Column(Text, nullable=True)
    dm_join_banner_url      = Column(Text, nullable=True)
    dm_join_thumbnail_url   = Column(Text, nullable=True)
    dm_join_color           = Column(String(10), nullable=True)
    dm_join_footer          = Column(Text, nullable=True)
    dm_join_emoji_welcome   = Column(String(50), nullable=True)
    dm_join_emoji_server    = Column(String(50), nullable=True)
    dm_join_emoji_members   = Column(String(50), nullable=True)
    dm_join_emoji_info      = Column(String(50), nullable=True)

    show_server_field = Column(Boolean, default=True)
    show_member_count = Column(Boolean, default=True)
    members_emoji = Column(String(50), nullable=True)
    server_emoji = Column(String(50), nullable=True)

    # ── Verify ────────────────────────────────────────────────────────────────
    verify_enabled = Column(Boolean, default=False)
    verify_channel = Column(BigInteger, nullable=True)
    verify_role = Column(BigInteger, nullable=True)
    verify_message = Column(Text, nullable=True)
    verify_message_id = Column(BigInteger, nullable=True)
    verify_count = Column(Integer, default=0)

    verify_embed_title   = Column(Text, nullable=True)
    verify_embed_desc    = Column(Text, nullable=True)
    verify_embed_content = Column(Text, nullable=True)
    verify_embed_color   = Column(String(7), nullable=True)
    verify_footer_text   = Column(Text, nullable=True)
    verify_banner_url    = Column(Text, nullable=True)
    verify_thumbnail_url = Column(Text, nullable=True)

    verify_title_emoji   = Column(String(50), nullable=True)
    verify_stats_emoji   = Column(String(50), nullable=True)
    verify_button_emoji  = Column(String(50), nullable=True)
    verify_counter_emoji = Column(String(50), nullable=True)

    verify_en_enabled    = Column(Boolean, default=False)
    verify_en_title      = Column(Text, nullable=True)
    verify_en_desc       = Column(Text, nullable=True)
    verify_en_content    = Column(Text, nullable=True)

    # ── Levels ────────────────────────────────────────────────────────────────
    levels_enabled = Column(Boolean, default=False)
    levels_channel = Column(BigInteger, nullable=True)
    levels_message = Column(Text, default="GG {user.mention}! Du bist jetzt Level **{level}**!")
    xp_per_message = Column(Integer, default=15)
    xp_cooldown = Column(Integer, default=60)

    # ── Tickets ───────────────────────────────────────────────────────────────
    tickets_enabled                   = Column(Boolean, default=False)
    tickets_category                  = Column(BigInteger, nullable=True)
    tickets_log_channel               = Column(BigInteger, nullable=True)
    tickets_feedback_channel          = Column(BigInteger, nullable=True)
    tickets_feedback_voice_channel    = Column(BigInteger, nullable=True)
    tickets_support_role              = Column(BigInteger, nullable=True)
    tickets_panel_channel             = Column(BigInteger, nullable=True)
    tickets_panel_message_id          = Column(BigInteger, nullable=True)
    tickets_max_per_user              = Column(Integer, default=1)
    tickets_categories                = Column(JSON, default=list)
    # Panel embed
    tickets_panel_title               = Column(Text, nullable=True)
    tickets_panel_desc                = Column(Text, nullable=True)
    tickets_panel_color               = Column(String(7), default="#5865F2")
    tickets_thumbnail                 = Column(Text, nullable=True)
    tickets_panel_image               = Column(Text, nullable=True)
    tickets_panel_footer              = Column(Text, nullable=True)
    tickets_warning                   = Column(Text, nullable=True)
    # Ticket embed
    tickets_embed_title               = Column(Text, nullable=True)
    tickets_embed_desc                = Column(Text, nullable=True)
    tickets_embed_color               = Column(String(7), default="#57F287")
    tickets_close_emoji               = Column(String(50), default="🔒")
    tickets_claim_emoji               = Column(String(50), default="🎧")
    tickets_unclaim_emoji             = Column(String(50), default="🔓")
    # General emojis
    tickets_cat_emoji                 = Column(String(50), default="📋")
    tickets_user_emoji                = Column(String(50), default="👤")
    tickets_star_emoji                = Column(String(50), default="⭐")
    tickets_feedback_emoji            = Column(String(50), default="📋")
    tickets_warning_emoji             = Column(String(50), default="⚠️")
    tickets_activity_emoji            = Column(String(50), default="🟢")
    # Claimstats emojis
    tickets_total_emoji               = Column(String(50), default="📋")
    tickets_open_emoji                = Column(String(50), default="🟢")
    tickets_closed_emoji              = Column(String(50), default="🔴")
    tickets_unclaimed_emoji           = Column(String(50), default="⏰")
    # Admin roles
    tickets_claim_role                = Column(BigInteger, nullable=True)
    tickets_checkclaim_role           = Column(BigInteger, nullable=True)
    # Reminder
    tickets_reminder_enabled          = Column(Boolean, default=False)
    tickets_reminder_emoji            = Column(String(50), default="🔔")
    tickets_reminder_title            = Column(Text, default="🔔 Erinnerung")
    tickets_reminder_desc             = Column(Text, nullable=True)
    # Autoclose
    tickets_autoclose_enabled         = Column(Boolean, default=False)
    tickets_autoclose_emoji           = Column(String(50), default="⏰")
    tickets_autoclose_title           = Column(Text, default="⏰ Automatische Schließung")
    tickets_autoclose_desc            = Column(Text, nullable=True)
    tickets_autoclose_cancelled_title = Column(Text, default="✅ Ticket bleibt geöffnet")
    tickets_autoclose_cancelled_text  = Column(Text, nullable=True)
    # Notify (24h no answer)
    tickets_notify_enabled            = Column(Boolean, default=False)
    tickets_notify_role               = Column(BigInteger, nullable=True)
    tickets_notify_emoji              = Column(String(50), default="🔔")
    tickets_notify_title              = Column(Text, default="Ticket Benachrichtigung")
    tickets_notify_desc               = Column(Text, nullable=True)
    tickets_notify_color              = Column(String(7), default="#FFA500")
    # Close Request
    tickets_closereq_enabled          = Column(Boolean, default=False)
    tickets_closereq_emoji1           = Column(String(50), nullable=True)
    tickets_closereq_emoji2           = Column(String(50), default="⭐")
    tickets_closereq_title            = Column(Text, default="Close Request")
    tickets_closereq_text             = Column(Text, nullable=True)
    tickets_closereq_footer           = Column(Text, nullable=True)
    # Feedback System
    tickets_feedback_enabled          = Column(Boolean, default=False)
    tickets_feedback_title            = Column(Text, default="Ein neues Feedback ist eingegangen")
    tickets_feedback_color            = Column(String(7), default="#FFD700")
    tickets_feedback_footer           = Column(Text, default="Vielen Dank für dein Feedback!")
    # Slash-Command Rolle (eine Rolle für alle Commands)
    tickets_slash_role                = Column(BigInteger, nullable=True)

    # ── Moderation Log Channels ───────────────────────────────────────────────
    role_log_channel       = Column(BigInteger, nullable=True)
    joinleave_log_channel  = Column(BigInteger, nullable=True)
    voice_log_channel      = Column(BigInteger, nullable=True)
    message_log_channel    = Column(BigInteger, nullable=True)
    ban_kick_log_channel   = Column(BigInteger, nullable=True)
    channel_log_channel    = Column(BigInteger, nullable=True)
    nickname_log_channel   = Column(BigInteger, nullable=True)
    server_log_channel     = Column(BigInteger, nullable=True)
    ghostping_log_channel  = Column(BigInteger, nullable=True)

    # ── Auto-Moderation ───────────────────────────────────────────────────────
    automod_log_channel    = Column(BigInteger, nullable=True)
    automod_bypass_roles   = Column(JSON, default=list)
    blacklisted_words      = Column(JSON, default=list)
    blocked_links          = Column(JSON, default=list)

    # ── Warning System ────────────────────────────────────────────────────────
    warn_log_channel       = Column(BigInteger, nullable=True)
    warn_max_warnings      = Column(Integer, default=3)
    warn_auto_action       = Column(String(10), default="none")
    warn_authorized_roles  = Column(JSON, default=list)
    warn_embed_color       = Column(String(7), default="#FEE75C")
    warn_title             = Column(Text, default="Warning")
    warn_dm_title          = Column(Text, default="Warning received")
    warn_showwarns_title   = Column(Text, default="Warnings — {user}")
    warn_field_user        = Column(Text, default="User")
    warn_field_moderator   = Column(Text, default="Moderator")
    warn_field_reason      = Column(Text, default="Reason")
    warn_field_warnings    = Column(Text, default="Warnings")
    warn_field_removed_by  = Column(Text, default="Removed by")
    warn_field_reason_was  = Column(Text, default="Reason was")
    warn_field_remaining   = Column(Text, default="Remaining")
    warn_no_permission     = Column(Text, default="You don't have permission...")
    warn_dm_on_warn        = Column(Boolean, default=False)
    warn_dm_message        = Column(Text, nullable=True)
    warn_dm_on_action      = Column(Boolean, default=False)
    warn_dm_action_message = Column(Text, nullable=True)
    warn_emoji             = Column(String(50), default="⚠️")
    warn_list_emoji        = Column(String(50), default="📋")
    warn_reason_emoji      = Column(String(50), default="📛")
    warn_moderator_emoji   = Column(String(50), default="🔵")

    # ── Server Logs ───────────────────────────────────────────────────────────
    log_channel = Column(BigInteger, nullable=True)
    log_events = Column(JSON, default=dict)

    # ── Status Manager ────────────────────────────────────────────────────────
    status_rotation = Column(JSON, default=list)
    status_rotation_interval = Column(Integer, default=300)
    status_enabled = Column(Boolean, default=False)

    # ── Bot Einstellungen ─────────────────────────────────────────────────────
    bot_status    = Column(String(20),  default="online")
    embed_mode    = Column(String(30),  default="components_v2")
    bot_language  = Column(String(10),  default="de")

    # ── Support Queue ─────────────────────────────────────────────────────────
    # ── Role-All ──────────────────────────────────────────────────────────────
    roleall_log_channel    = Column(BigInteger, nullable=True)
    roleall_allowed_roles  = Column(JSON, default=list)
    roleall_embed_color    = Column(String(10), nullable=True)
    roleall_emoji_title    = Column(String(50), nullable=True)
    roleall_emoji_progress = Column(String(50), nullable=True)
    roleall_emoji_done     = Column(String(50), nullable=True)

    # ── Invite Tracker ────────────────────────────────────────────────────────
    invite_tracker_enabled          = Column(Boolean, default=False)
    invite_tracker_channel          = Column(BigInteger, nullable=True)
    invite_tracker_join_title       = Column(Text, nullable=True)
    invite_tracker_join_message     = Column(Text, nullable=True)
    invite_tracker_embed_color      = Column(String(10), nullable=True)
    invite_tracker_thumbnail_url    = Column(Text, nullable=True)
    invite_tracker_banner_url       = Column(Text, nullable=True)
    invite_tracker_footer_text      = Column(Text, nullable=True)
    invite_tracker_emoji_join       = Column(String(50), nullable=True)
    invite_tracker_emoji_inviter    = Column(String(50), nullable=True)
    invite_tracker_emoji_code       = Column(String(50), nullable=True)
    invite_tracker_emoji_total      = Column(String(50), nullable=True)
    invite_tracker_emoji_leaderboard = Column(String(50), nullable=True)
    invite_tracker_emoji_top1       = Column(String(50), nullable=True)
    invite_tracker_emoji_top2       = Column(String(50), nullable=True)
    invite_tracker_emoji_top3       = Column(String(50), nullable=True)

    # ── Reaction Roles ────────────────────────────────────────────────────────
    rr_channel          = Column(BigInteger, nullable=True)
    rr_embed_title      = Column(Text, nullable=True)
    rr_embed_desc       = Column(Text, nullable=True)
    rr_embed_color      = Column(String(10), nullable=True)
    rr_footer           = Column(Text, nullable=True)
    rr_banner_url       = Column(Text, nullable=True)
    rr_thumbnail_url    = Column(Text, nullable=True)
    rr_use_buttons      = Column(Boolean, default=True)
    rr_panel_message_id = Column(BigInteger, nullable=True)

    queue_enabled = Column(Boolean, default=False)
    queue_channel = Column(BigInteger, nullable=True)

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Warning(Base):
    __tablename__ = "warnings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False, index=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    moderator_id = Column(BigInteger, nullable=False)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())


class TimedAction(Base):
    __tablename__ = "timed_actions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False)
    user_id = Column(BigInteger, nullable=False)
    action_type = Column(String(20), nullable=False)  # ban, mute
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, server_default=func.now())


class AutoReply(Base):
    __tablename__ = "auto_replies"

    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False, index=True)
    trigger = Column(Text, nullable=False)
    response = Column(Text, nullable=False)
    match_type = Column(String(20), default="contains")  # exact, contains, startswith
    enabled = Column(Boolean, default=True)


class StickyMessage(Base):
    __tablename__ = "sticky_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False)
    channel_id = Column(BigInteger, nullable=False, unique=True)
    content = Column(Text, nullable=False)
    last_message_id = Column(BigInteger, nullable=True)
    enabled = Column(Boolean, default=True)


class ReactionRole(Base):
    __tablename__ = "reaction_roles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False, index=True)
    channel_id = Column(BigInteger, nullable=True)
    message_id = Column(BigInteger, nullable=True)
    emoji = Column(String(100), nullable=True)
    role_id = Column(BigInteger, nullable=False)
    button_text  = Column(String(80), nullable=True)
    button_style = Column(String(20), default="primary")
    sort_order   = Column(Integer, default=0)

    __table_args__ = (UniqueConstraint("guild_id", "role_id"),)


class Ticket(Base):
    __tablename__ = "tickets"

    id            = Column(Integer, primary_key=True, autoincrement=True)
    guild_id      = Column(BigInteger, nullable=False, index=True)
    channel_id    = Column(BigInteger, nullable=False, unique=True)
    user_id       = Column(BigInteger, nullable=False)
    category      = Column(String(100), nullable=True)
    status        = Column(String(20), default="open")
    claimed_by_id = Column(BigInteger, nullable=True)
    closed_by_id  = Column(BigInteger, nullable=True)
    transcript    = Column(Text, nullable=True)
    created_at    = Column(DateTime, server_default=func.now())
    closed_at     = Column(DateTime, nullable=True)


class UserLevel(Base):
    __tablename__ = "user_levels"

    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False, index=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    xp = Column(Integer, default=0)
    level = Column(Integer, default=0)
    last_xp_at = Column(DateTime, nullable=True)

    __table_args__ = (UniqueConstraint("guild_id", "user_id"),)


class Giveaway(Base):
    __tablename__ = "giveaways"

    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False, index=True)
    channel_id = Column(BigInteger, nullable=False)
    message_id = Column(BigInteger, nullable=False, unique=True)
    host_id = Column(BigInteger, nullable=False)
    prize = Column(Text, nullable=False)
    winners_count = Column(Integer, default=1)
    ends_at = Column(DateTime, nullable=False)
    ended = Column(Boolean, default=False)
    winners = Column(JSON, default=list)
    created_at = Column(DateTime, server_default=func.now())


class GiveawayEntry(Base):
    __tablename__ = "giveaway_entries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    giveaway_id = Column(Integer, ForeignKey("giveaways.id", ondelete="CASCADE"))
    user_id = Column(BigInteger, nullable=False)

    __table_args__ = (UniqueConstraint("giveaway_id", "user_id"),)


class Vouch(Base):
    __tablename__ = "vouches"

    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False, index=True)
    vouched_user_id = Column(BigInteger, nullable=False, index=True)
    voucher_id = Column(BigInteger, nullable=False)
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())


class Poll(Base):
    __tablename__ = "polls"

    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False)
    channel_id = Column(BigInteger, nullable=False)
    message_id = Column(BigInteger, nullable=False, unique=True)
    question = Column(Text, nullable=False)
    options = Column(JSON, nullable=False)
    votes = Column(JSON, default=dict)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())


class SocialSubscription(Base):
    __tablename__ = "social_subscriptions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False, index=True)
    platform = Column(String(30), nullable=False)  # youtube, twitch, instagram, tiktok, kick
    handle = Column(String(200), nullable=False)
    channel_id = Column(BigInteger, nullable=False)
    mention_role_id = Column(BigInteger, nullable=True)
    last_post_id = Column(String(200), nullable=True)
    enabled = Column(Boolean, default=True)


class TeamEntry(Base):
    __tablename__ = "team_entries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False, index=True)
    user_id = Column(BigInteger, nullable=False)
    role_label = Column(String(100), nullable=False)
    note = Column(Text, nullable=True)
    added_at = Column(DateTime, server_default=func.now())


class SupportQueueEntry(Base):
    __tablename__ = "support_queue"

    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False, index=True)
    user_id = Column(BigInteger, nullable=False)
    topic = Column(Text, nullable=True)
    position = Column(Integer, nullable=False)
    notified = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())


class CustomEmbed(Base):
    __tablename__ = "custom_embeds"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    guild_id    = Column(BigInteger, nullable=False, index=True)
    name        = Column(String(100), nullable=False, default="Embed")
    channel_id  = Column(String(30), nullable=True)
    title       = Column(String(256), nullable=False, default="")
    description = Column(Text, nullable=False, default="")
    color       = Column(String(10), nullable=False, default="#5865F2")
    banner_url  = Column(String(500), nullable=True)
    logo_url    = Column(String(500), nullable=True)
    buttons     = Column(JSON, nullable=False, default=list)
    footer      = Column(Text, nullable=True)
    created_at  = Column(DateTime, server_default=func.now())


class InviteUse(Base):
    __tablename__ = "invite_uses"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    guild_id    = Column(BigInteger, nullable=False, index=True)
    inviter_id  = Column(BigInteger, nullable=False)
    invited_id  = Column(BigInteger, nullable=False)
    code        = Column(String(20), nullable=True)
    created_at  = Column(DateTime, server_default=func.now())

    __table_args__ = (UniqueConstraint("guild_id", "invited_id"),)


class DashboardKey(Base):
    __tablename__ = "dashboard_keys"

    id           = Column(Integer, primary_key=True, autoincrement=True)
    name         = Column(String(100), nullable=False)
    key_value    = Column(String(200), nullable=False, unique=True)
    expires_at   = Column(DateTime, nullable=True)
    is_active    = Column(Boolean, default=True)
    created_at   = Column(DateTime, server_default=func.now())
    last_used_at = Column(DateTime, nullable=True)


class HostedBot(Base):  # noqa: E302
    """Repräsentiert einen vom Nutzer gehosteten Discord-Bot."""
    __tablename__ = "hosted_bots"

    id             = Column(Integer, primary_key=True, autoincrement=True)
    owner_id       = Column(String(64), nullable=False, index=True)   # Discord-User-ID des Eigentümers
    bot_name       = Column(String(100), nullable=True)               # Botname (von Discord API)
    bot_avatar     = Column(String(400), nullable=True)               # Avatar-URL
    bot_discord_id = Column(String(64), nullable=True)                # Discord-ID des Bots
    token_enc      = Column(Text, nullable=False)                     # verschlüsselter Token
    guild_id       = Column(String(64), nullable=False)               # Target-Server-ID
    guild_name     = Column(String(100), nullable=True)               # Servername
    status         = Column(String(20), default="offline")            # offline/starting/online/error
    pid            = Column(Integer, nullable=True)                   # Prozess-ID
    error_msg      = Column(Text, nullable=True)
    activity_type  = Column(String(20), default="playing")           # playing/watching/listening/streaming/competing
    activity_text  = Column(String(200), nullable=True)              # Aktivitätstext
    auto_restart   = Column(Boolean, default=True)                   # Auto-Restart bei Absturz
    created_at     = Column(DateTime, server_default=func.now())
    last_online_at = Column(DateTime, nullable=True)
