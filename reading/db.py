from pathlib import Path
import sqlite3


DB_PATH = Path(__file__).parent / "database.sqlite"

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn



def register(nickname, tg_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR IGNORE INTO users (nickname, tg_id, token_sum)
        VALUES (?, ?, 0)
    """, (nickname, tg_id))
    conn.commit()
    conn.close()


def check_reg(tg_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM users WHERE tg_id = ?", (tg_id,))
    row = cursor.fetchone()
    conn.close()
    return row is not None


def add_token_in_db(tg_id, token_sum):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE users
        SET token_sum = token_sum + ?
        WHERE tg_id = ?
    """, (token_sum, tg_id))
    conn.commit()
    conn.close()