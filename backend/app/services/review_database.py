"""SQLite persistence layer for ReviewShield product scans and review audit results."""

from __future__ import annotations

import sqlite3
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BACKEND_DIR / "data" / "review_history.db"


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_db() -> None:
    conn = get_connection()

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT,
            product_url TEXT,
            total_reviews INTEGER,
            genuine INTEGER,
            deceptive INTEGER,
            recommendation TEXT,
            scanned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS review_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scan_id INTEGER,
            review_text TEXT,
            reviewer_name TEXT,
            reviewer_id TEXT,
            review_date TEXT,
            prediction TEXT,
            confidence REAL,
            FOREIGN KEY(scan_id) REFERENCES scans(id)
        )
        """
    )

    existing_cols = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(review_results)").fetchall()
    }
    for col_name in ("reviewer_name", "reviewer_id", "review_date"):
        if col_name not in existing_cols:
            conn.execute(f"ALTER TABLE review_results ADD COLUMN {col_name} TEXT")

    conn.commit()
    conn.close()


initialize_db()
