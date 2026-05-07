import sqlite3
from datetime import datetime
from typing import List, Dict, Optional

DB_PATH = "monitoring.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT NOT NULL,
            status_code INTEGER,
            response_time REAL,
            ssl_valid INTEGER,
            timestamp TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

def save_scan(url: str, status_code: Optional[int], response_time: Optional[float], ssl_valid: bool):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO scans (url, status_code, response_time, ssl_valid, timestamp)
        VALUES (?, ?, ?, ?, ?)
    ''', (url, status_code, response_time, 1 if ssl_valid else 0, datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()

def get_scans_last_24h() -> List[Dict]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM scans 
        WHERE timestamp >= datetime('now', '-24 hours')
        ORDER BY timestamp DESC
    ''')
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_uptime_score(url: str) -> float:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('''
        SELECT COUNT(*) as total, SUM(CASE WHEN status_code < 400 THEN 1 ELSE 0 END) as successful
        FROM scans 
        WHERE url = ? AND timestamp >= datetime('now', '-24 hours')
    ''', (url,))
    row = cursor.fetchone()
    conn.close()
    if row['total'] == 0:
        return 0.0
    return (row['successful'] / row['total']) * 100

def get_response_times_last_24h(url: str, limit: int = 50) -> List[Dict]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('''
        SELECT response_time, timestamp FROM scans 
        WHERE url = ? AND timestamp >= datetime('now', '-24 hours')
        ORDER BY timestamp DESC
        LIMIT ?
    ''', (url, limit))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_all_urls() -> List[str]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT DISTINCT url FROM scans ORDER BY url')
    rows = cursor.fetchall()
    conn.close()
    return [row[0] for row in rows]