import os
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "pathwise.db"
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
USE_POSTGRES = bool(DATABASE_URL)


def _postgres_url():
    url = DATABASE_URL
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    return url


def get_connection():
    if USE_POSTGRES:
        import psycopg
        from psycopg.rows import dict_row

        return psycopg.connect(_postgres_url(), row_factory=dict_row)

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def _sql(query):
    return query.replace("?", "%s") if USE_POSTGRES else query


def initialize_db():
    connection = get_connection()

    if USE_POSTGRES:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                full_name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login_at TIMESTAMP
            )
        """)
        connection.execute("""
            ALTER TABLE users
            ADD COLUMN IF NOT EXISTS last_login_at TIMESTAMP
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS user_progress (
                user_id INTEGER NOT NULL,
                course_id TEXT NOT NULL,
                PRIMARY KEY (user_id, course_id),
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)
    else:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login_at TIMESTAMP
            )
        """)
        columns = [
            row[1] for row in connection.execute("PRAGMA table_info(users)").fetchall()
        ]
        if "last_login_at" not in columns:
            connection.execute(
                "ALTER TABLE users ADD COLUMN last_login_at TIMESTAMP"
            )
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
            _sql("""
                INSERT INTO users (full_name, email, password_hash, last_login_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            """),
            (full_name, email, password_hash)
        )
        connection.commit()
        return True
    except Exception as error:
        if _is_unique_error(error):
            return False
        raise
    finally:
        connection.close()


def get_user_by_email(email):
    connection = get_connection()
    user = connection.execute(
        _sql("SELECT * FROM users WHERE email = ?"),
        (email,)
    ).fetchone()
    connection.close()
    return user


def get_user_by_id(user_id):
    connection = get_connection()
    user = connection.execute(
        _sql("SELECT * FROM users WHERE id = ?"),
        (user_id,)
    ).fetchone()
    connection.close()
    return user


def record_login(user_id):
    connection = get_connection()
    connection.execute(
        _sql("UPDATE users SET last_login_at = CURRENT_TIMESTAMP WHERE id = ?"),
        (user_id,)
    )
    connection.commit()
    connection.close()


def get_progress(user_id):
    connection = get_connection()
    rows = connection.execute(
        _sql("SELECT course_id FROM user_progress WHERE user_id = ? ORDER BY course_id"),
        (user_id,)
    ).fetchall()
    connection.close()
    return [row["course_id"] for row in rows]


def set_progress(user_id, course_ids):
    unique_ids = list(dict.fromkeys(course_ids))
    connection = get_connection()

    try:
        connection.execute(
            _sql("DELETE FROM user_progress WHERE user_id = ?"),
            (user_id,)
        )
        if unique_ids:
            connection.executemany(
                _sql("INSERT INTO user_progress (user_id, course_id) VALUES (?, ?)"),
                [(user_id, course_id) for course_id in unique_ids]
            )
        connection.commit()
    finally:
        connection.close()


def list_users_for_admin():
    connection = get_connection()
    rows = connection.execute("""
        SELECT
            u.id,
            u.full_name,
            u.email,
            u.created_at,
            u.last_login_at,
            (
                SELECT COUNT(*)
                FROM user_progress p
                WHERE p.user_id = u.id
            ) AS completed_count
        FROM users u
        ORDER BY u.id ASC
    """).fetchall()
    connection.close()

    users = []
    for row in rows:
        users.append({
            "id": row["id"],
            "full_name": row["full_name"],
            "email": row["email"],
            "created_at": _format_time(row["created_at"]),
            "last_login_at": _format_time(row["last_login_at"]),
            "completed_count": int(row["completed_count"] or 0)
        })
    return users


def _format_time(value):
    if value is None or value == "":
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat(sep=" ", timespec="seconds")
    return str(value)


def _is_unique_error(error):
    if USE_POSTGRES:
        import psycopg
        return isinstance(error, psycopg.errors.UniqueViolation)
    return isinstance(error, sqlite3.IntegrityError)
