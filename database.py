import aiosqlite
from config import DATABASE_PATH

async def init_db():
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.executescript('''
        CREATE TABLE IF NOT EXISTS users(
          user_id INTEGER PRIMARY KEY, username TEXT, full_name TEXT,
          joined_at TEXT DEFAULT CURRENT_TIMESTAMP, last_seen TEXT DEFAULT CURRENT_TIMESTAMP,
          premium_until TEXT
        );
        CREATE TABLE IF NOT EXISTS movies(
          id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT UNIQUE NOT NULL,
          title TEXT NOT NULL, year INTEGER, genre TEXT, language TEXT,
          quality TEXT, description TEXT, poster TEXT, file_id TEXT,
          category TEXT, is_premium INTEGER DEFAULT 0, views INTEGER DEFAULT 0,
          created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS favorites(
          user_id INTEGER, movie_id INTEGER, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
          PRIMARY KEY(user_id, movie_id)
        );
        CREATE TABLE IF NOT EXISTS searches(
          id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, query TEXT,
          created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS requests(
          id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, request TEXT,
          created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
        ''')
        await db.commit()

async def execute(query, params=()):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cur = await db.execute(query, params)
        await db.commit()
        return cur.lastrowid

async def fetchall(query, params=()):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(query, params)
        return [dict(row) for row in await cur.fetchall()]

async def fetchone(query, params=()):
    rows = await fetchall(query, params)
    return rows[0] if rows else None

async def register_user(user):
    await execute(
        '''INSERT INTO users(user_id,username,full_name,last_seen)
        VALUES(?,?,?,CURRENT_TIMESTAMP)
        ON CONFLICT(user_id) DO UPDATE SET username=excluded.username,
        full_name=excluded.full_name,last_seen=CURRENT_TIMESTAMP''',
        (user.id, user.username or "", user.full_name or "")
    )
