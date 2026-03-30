import sqlite3

db = r'C:\Users\hesse\OneDrive\Desktop\f\bot_data.db'
conn = sqlite3.connect(db)

cols = [row[1] for row in conn.execute('PRAGMA table_info(guild_settings)').fetchall()]
print("Existing columns:", len(cols))

new_cols = [
    ('dm_join_enabled', 'BOOLEAN DEFAULT 0'),
    ('dm_join_title', 'TEXT'),
    ('dm_join_message', 'TEXT'),
    ('dm_join_banner_url', 'TEXT'),
    ('dm_join_thumbnail_url', 'TEXT'),
    ('dm_join_color', 'VARCHAR(10)'),
    ('dm_join_footer', 'TEXT'),
    ('dm_join_emoji_welcome', 'VARCHAR(50)'),
    ('dm_join_emoji_server', 'VARCHAR(50)'),
    ('dm_join_emoji_members', 'VARCHAR(50)'),
    ('dm_join_emoji_info', 'VARCHAR(50)'),
    # roleall
    ('roleall_log_channel', 'BIGINT'),
    ('roleall_allowed_roles', 'JSON DEFAULT "[]"'),
    ('roleall_embed_color', 'VARCHAR(10)'),
    ('roleall_emoji_title', 'VARCHAR(50)'),
    ('roleall_emoji_progress', 'VARCHAR(50)'),
    ('roleall_emoji_done', 'VARCHAR(50)'),
]

for col, typ in new_cols:
    if col not in cols:
        conn.execute(f'ALTER TABLE guild_settings ADD COLUMN {col} {typ}')
        print(f'Added: {col}')
    else:
        print(f'Already exists: {col}')

conn.execute('''CREATE TABLE IF NOT EXISTS custom_embeds (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id INTEGER NOT NULL,
    name VARCHAR(100) DEFAULT 'Embed',
    channel_id VARCHAR(30),
    title VARCHAR(256) DEFAULT '',
    description TEXT DEFAULT '',
    color VARCHAR(10) DEFAULT '#5865F2',
    banner_url VARCHAR(500),
    logo_url VARCHAR(500),
    buttons JSON DEFAULT '[]',
    footer TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
)''')

conn.commit()
conn.close()
print('Migration OK')
