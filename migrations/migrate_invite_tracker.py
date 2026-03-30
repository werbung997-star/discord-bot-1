import sqlite3

db = r'C:\Users\hesse\OneDrive\Desktop\f\bot_data.db'
conn = sqlite3.connect(db)

cols = [row[1] for row in conn.execute('PRAGMA table_info(guild_settings)').fetchall()]
print("Existing columns:", len(cols))

new_cols = [
    ('invite_tracker_enabled',           'BOOLEAN DEFAULT 0'),
    ('invite_tracker_channel',           'BIGINT'),
    ('invite_tracker_join_title',        'TEXT'),
    ('invite_tracker_join_message',      'TEXT'),
    ('invite_tracker_embed_color',       'VARCHAR(10)'),
    ('invite_tracker_thumbnail_url',     'TEXT'),
    ('invite_tracker_banner_url',        'TEXT'),
    ('invite_tracker_footer_text',       'TEXT'),
    ('invite_tracker_emoji_join',        'VARCHAR(50)'),
    ('invite_tracker_emoji_inviter',     'VARCHAR(50)'),
    ('invite_tracker_emoji_code',        'VARCHAR(50)'),
    ('invite_tracker_emoji_total',       'VARCHAR(50)'),
    ('invite_tracker_emoji_leaderboard', 'VARCHAR(50)'),
    ('invite_tracker_emoji_top1',        'VARCHAR(50)'),
    ('invite_tracker_emoji_top2',        'VARCHAR(50)'),
    ('invite_tracker_emoji_top3',        'VARCHAR(50)'),
]

for col, typ in new_cols:
    if col not in cols:
        conn.execute(f'ALTER TABLE guild_settings ADD COLUMN {col} {typ}')
        print(f'Added: {col}')
    else:
        print(f'Already exists: {col}')

conn.execute('''CREATE TABLE IF NOT EXISTS invite_uses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id BIGINT NOT NULL,
    inviter_id BIGINT NOT NULL,
    invited_id BIGINT NOT NULL,
    code VARCHAR(20),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(guild_id, invited_id)
)''')
conn.execute('CREATE INDEX IF NOT EXISTS ix_invite_uses_guild_id ON invite_uses (guild_id)')

conn.commit()
conn.close()
print('Migration OK')
