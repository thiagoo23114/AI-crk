import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "crk_memory.db")


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create conversations table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            character_id TEXT NOT NULL,
            role TEXT NOT NULL,
            message TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Create users table for Gmail-based account registration
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Create user_memory table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            character_id TEXT NOT NULL,
            fact_key TEXT NOT NULL,
            fact_value TEXT NOT NULL,
            last_updated DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(character_id, fact_key)
        )
    """)
    
    conn.commit()
    conn.close()

def create_user(email, password_hash):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO users (email, password_hash) VALUES (?, ?)",
        (email.lower().strip(), password_hash),
    )
    conn.commit()
    user_id = cursor.lastrowid
    conn.close()
    return user_id


def get_user_by_email(email):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ?", (email.lower().strip(),))
    user = cursor.fetchone()
    conn.close()
    return dict(user) if user else None


def save_message(character_id, role, message):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO conversations (character_id, role, message) VALUES (?, ?, ?)",
        (character_id, role, message)
    )
    conn.commit()
    conn.close()

def get_history(character_id, limit=15):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT role, message, timestamp FROM conversations WHERE character_id = ? ORDER BY id DESC LIMIT ?",
        (character_id, limit)
    )
    rows = cursor.fetchall()
    conn.close()
    # Return in chronological order
    return [{"role": r["role"], "message": r["message"]} for r in reversed(rows)]

def save_fact(character_id, fact_key, fact_value):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO user_memory (character_id, fact_key, fact_value, last_updated)
        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(character_id, fact_key) DO UPDATE SET
            fact_value = excluded.fact_value,
            last_updated = CURRENT_TIMESTAMP
        """,
        (character_id, fact_key, fact_value)
    )
    conn.commit()
    conn.close()

def delete_fact(character_id, fact_key):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM user_memory WHERE character_id = ? AND fact_key = ?",
        (character_id, fact_key)
    )
    conn.commit()
    conn.close()

def get_memories(character_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT character_id, fact_key, fact_value FROM user_memory WHERE character_id = 'global' OR character_id = ?",
        (character_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    
    global_mem = {}
    char_mem = {}
    for r in rows:
        if r["character_id"] == "global":
            global_mem[r["fact_key"]] = r["fact_value"]
        else:
            char_mem[r["fact_key"]] = r["fact_value"]
            
    return {"global": global_mem, "local": char_mem}

def get_all_memories_structured():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT character_id, fact_key, fact_value FROM user_memory")
    rows = cursor.fetchall()
    conn.close()
    
    structured = {}
    for r in rows:
        cid = r["character_id"]
        if cid not in structured:
            structured[cid] = {}
        structured[cid][r["fact_key"]] = r["fact_value"]
    return structured

def clear_data():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM conversations")
    cursor.execute("DELETE FROM user_memory")
    conn.commit()
    conn.close()

# Initialize on import
init_db()
