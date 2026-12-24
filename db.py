import sqlite3
from datetime import datetime

DB = "database.db"

def conn():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    c = conn()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(
        tg_id INTEGER PRIMARY KEY,
        username TEXT,
        first_name TEXT,
        balance REAL DEFAULT 0,
        tasks_done INTEGER DEFAULT 0,
        referrals INTEGER DEFAULT 0,
        invite_code TEXT UNIQUE,
        invited_by INTEGER,
        last_daily TEXT,
        daily_count INTEGER DEFAULT 0,
        created_at TEXT
    );

    CREATE TABLE IF NOT EXISTS withdrawals(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tg_id INTEGER,
        amount REAL,
        method TEXT,
        account TEXT,
        full_name TEXT,
        status TEXT DEFAULT 'pending',
        created_at TEXT
    );

    CREATE TABLE IF NOT EXISTS tx(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tg_id INTEGER,
        type TEXT,
        amount REAL,
        created_at TEXT
    );
    """)
    c.commit()
    c.close()

def now():
    return datetime.now().isoformat()

def get_user(tg_id):
    c = conn()
    r = c.execute("SELECT * FROM users WHERE tg_id=?", (tg_id,)).fetchone()
    c.close()
    return r

def add_balance(tg_id, amount):
    c = conn()
    c.execute("UPDATE users SET balance = balance + ? WHERE tg_id=?", (amount, tg_id))
    c.commit()
    c.close()

def add_tx(tg_id, type_, amount):
    c = conn()
    c.execute("INSERT INTO tx(tg_id, type, amount, created_at) VALUES(?,?,?,?)",
              (tg_id, type_, amount, now()))
    c.commit()
    c.close()
