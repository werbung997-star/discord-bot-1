import sqlite3

db = r'C:\Users\hesse\OneDrive\Desktop\f\bot_data.db'
conn = sqlite3.connect(db)

# ── guild_settings neue Spalten ────────────────────────────────────────────────
gs_cols = [row[1] for row in conn.execute('PRAGMA table_info(guild_settings)').fetchall()]
print(f"guild_settings existing: {len(gs_cols)} cols")

gs_new = [
    ('rr_channel',          'BIGINT'),
    ('rr_embed_title',      'TEXT'),
    ('rr_embed_desc',       'TEXT'),
    ('rr_embed_color',      'VARCHAR(10)'),
    ('rr_footer',           'TEXT'),
    ('rr_banner_url',       'TEXT'),
    ('rr_thumbnail_url',    'TEXT'),
    ('rr_use_buttons',      'BOOLEAN DEFAULT 1'),
    ('rr_panel_message_id', 'BIGINT'),
]
for col, typ in gs_new:
    if col not in gs_cols:
        conn.execute(f'ALTER TABLE guild_settings ADD COLUMN {col} {typ}')
        print(f'  Added guild_settings.{col}')
    else:
        print(f'  Already exists: {col}')

# ── reaction_roles neue Spalten ────────────────────────────────────────────────
rr_cols = [row[1] for row in conn.execute('PRAGMA table_info(reaction_roles)').fetchall()]
print(f"reaction_roles existing: {len(rr_cols)} cols")

rr_new = [
    ('button_text',  'VARCHAR(80)'),
    ('button_style', "VARCHAR(20) DEFAULT 'primary'"),
    ('sort_order',   'INTEGER DEFAULT 0'),
]
for col, typ in rr_new:
    if col not in rr_cols:
        conn.execute(f'ALTER TABLE reaction_roles ADD COLUMN {col} {typ}')
        print(f'  Added reaction_roles.{col}')
    else:
        print(f'  Already exists: {col}')

# Fix: make existing NOT NULL columns nullable (SQLite doesn't enforce NULL on existing rows)
# Just ensure the table structure is compatible
conn.commit()
conn.close()
print('Migration OK')
