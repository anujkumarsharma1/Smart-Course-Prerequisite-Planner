import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "pathwise.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_db():
    connection = get_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS user_progress (
            user_id INTEGER NOT NULL,
            course_id TEXT NOT NULL,
            PRIMARY KEY (user_id, course_id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    connection.commit()
    connection.close()


def create_user(full_name, email, password_hash):
    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO users (full_name, email, password_hash)
            VALUES (?, ?, ?)
            """,
            (full_name, email, password_hash)
        )
        connection.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        connection.close()


def get_user_by_email(email):
    connection = get_connection()
    user = connection.execute(
        "SELECT * FROM users WHERE email = ?",
        (email,)
    ).fetchone()
    connection.close()
    return user


def get_user_by_id(user_id):
    connection = get_connection()
    user = connection.execute(
        "SELECT * FROM users WHERE id = ?",
        (user_id,)
    ).fetchone()
    connection.close()
    return user


def get_progress(user_id):
    connection = get_connection()
    rows = connection.execute(
        "SELECT course_id FROM user_progress WHERE user_id = ? ORDER BY course_id",
        (user_id,)
    ).fetchall()
    connection.close()
    return [row["course_id"] for row in rows]


def set_progress(user_id, course_ids):
    unique_ids = list(dict.fromkeys(course_ids))
    connection = get_connection()

    try:
        connection.execute(
            "DELETE FROM user_progress WHERE user_id = ?",
            (user_id,)
        )
        connection.executemany(
            "INSERT INTO user_progress (user_id, course_id) VALUES (?, ?)",
            [(user_id, course_id) for course_id in unique_ids]
        )
        connection.commit()
    finally:
        connection.close()
