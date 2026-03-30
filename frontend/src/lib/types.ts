export interface DiscordUser {
  id: string;
  username: string;
  avatar: string | null;
  discriminator: string;
}

export interface DiscordGuild {
  id: string;
  name: string;
  icon: string | null;
  permissions: string;
}

export interface EmbedConfig {
  title?: string;
  description?: string;
  color?: string;
  author_name?: string;
  author_icon?: string;
  footer_text?: string;
  footer_icon?: string;
  thumbnail?: string;
  image?: string;
  fields?: { name: string; value: string; inline: boolean }[];
}

export interface WelcomeEmbedSettings {
  title?: string;
  message?: string;
  banner_url?: string;
  color?: string;
  join_emoji?: string;
  leave_emoji?: string;
  members_emoji?: string;
  server_emoji?: string;
  show_server?: boolean;
  show_member_count?: boolean;
}

export interface GuildSettings {
  join_enabled: boolean;       join_channel: number | null;
  join_message: string | null; join_embed: EmbedConfig | null;
  join_title: string | null;   join_banner: string | null;
  join_color: string | null;   join_emoji: string | null;

  leave_enabled: boolean;      leave_channel: number | null;
  leave_message: string | null;leave_embed: EmbedConfig | null;
  leave_title: string | null;  leave_banner: string | null;
  leave_color: string | null;  leave_emoji: string | null;

  boost_enabled: boolean;      boost_channel: number | null;
  boost_message: string | null;boost_embed: EmbedConfig | null;
  boost_title: string | null;  boost_banner: string | null;
  boost_color: string | null;

  show_server_field: boolean;
  show_member_count: boolean;
  members_emoji: string | null;
  server_emoji: string | null;

  antispam_enabled: boolean;   antispam_threshold: number;
  antispam_interval: number;   antiad_enabled: boolean;

  verify_enabled: boolean;     verify_channel: number | null;
  verify_role: number | null;  verify_message: string | null;

  levels_enabled: boolean;     levels_channel: number | null;
  levels_message: string | null; xp_per_message: number; xp_cooldown: number;

  tickets_enabled: boolean;
  tickets_category: string | null;      tickets_log_channel: string | null;
  tickets_feedback_channel: string | null; tickets_feedback_voice_channel: string | null;
  tickets_support_role: string | null;  tickets_panel_channel: string | null;
  tickets_max_per_user: number;         tickets_categories: Array<{ emoji: string; name: string } | string>;
  tickets_panel_title: string | null;   tickets_panel_desc: string | null;
  tickets_panel_color: string | null;   tickets_thumbnail: string | null;
  tickets_panel_image: string | null;   tickets_panel_footer: string | null;
  tickets_warning: string | null;
  tickets_embed_title: string | null;   tickets_embed_desc: string | null;
  tickets_embed_color: string | null;
  tickets_close_emoji: string | null;   tickets_claim_emoji: string | null;
  tickets_unclaim_emoji: string | null; tickets_cat_emoji: string | null;
  tickets_user_emoji: string | null;    tickets_star_emoji: string | null;
  tickets_feedback_emoji: string | null; tickets_warning_emoji: string | null;
  tickets_activity_emoji: string | null; tickets_total_emoji: string | null;
  tickets_open_emoji: string | null;    tickets_closed_emoji: string | null;
  tickets_unclaimed_emoji: string | null;
  tickets_claim_role: string | null;    tickets_checkclaim_role: string | null;
  tickets_reminder_enabled: boolean;    tickets_reminder_emoji: string | null;
  tickets_reminder_title: string | null; tickets_reminder_desc: string | null;
  tickets_autoclose_enabled: boolean;   tickets_autoclose_emoji: string | null;
  tickets_autoclose_title: string | null; tickets_autoclose_desc: string | null;
  tickets_autoclose_cancelled_title: string | null; tickets_autoclose_cancelled_text: string | null;
  tickets_notify_enabled: boolean;      tickets_notify_role: string | null;
  tickets_notify_emoji: string | null;  tickets_notify_title: string | null;
  tickets_notify_desc: string | null;   tickets_notify_color: string | null;
  tickets_closereq_enabled: boolean;    tickets_closereq_emoji1: string | null;
  tickets_closereq_emoji2: string | null; tickets_closereq_title: string | null;
  tickets_closereq_text: string | null; tickets_closereq_footer: string | null;
  tickets_feedback_enabled: boolean;    tickets_feedback_title: string | null;
  tickets_feedback_color: string | null; tickets_feedback_footer: string | null;

  log_channel: number | null;  log_events: Record<string, boolean>;
  status_rotation: StatusEntry[]; status_enabled: boolean;
  status_rotation_interval: number;

  mod_log_channel: number | null; mute_role: number | null;
}

export interface StatusEntry { type: string; name: string; status: string; }
export interface AutoReply  { id: number; trigger: string; response: string; match_type: string; enabled: boolean; }
export interface SocialSub  { id: number; platform: string; handle: string; channel_id: number; enabled: boolean; }
export interface LeaderboardEntry { user_id: number; level: number; xp: number; }
