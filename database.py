import sqlite3

DB = "voice_logs.db"

def init_db():
    with sqlite3.connect(DB) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                username TEXT,
                channel TEXT,
                join_time TEXT,
                leave_time TEXT,
                duration_seconds INTEGER
            )
        """)

def save_session(user_id, username, channel, join_time, leave_time, duration_seconds):
    with sqlite3.connect(DB) as conn:
        conn.execute("""
            INSERT INTO sessions (user_id, username, channel, join_time, leave_time, duration_seconds)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (user_id, username, channel, join_time, leave_time, duration_seconds))

def get_user_logs(user_id):
    with sqlite3.connect(DB) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM sessions WHERE user_id = ? ORDER BY join_time DESC LIMIT 10",
            (user_id,)
        ).fetchall()
    return [dict(row) for row in rows]

init_db()