"""Everything about SQLite: the tables, and reading or saving a profile."""

import json
import os
import sqlite3
import uuid
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).parent.parent
VERSION = 2  # raise it when the tables change: old tables are then dropped
TABLES = """
CREATE TABLE IF NOT EXISTS profiles (
    id TEXT PRIMARY KEY, interests TEXT NOT NULL, known TEXT NOT NULL, goal TEXT, about TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS completed (
    profile_id TEXT NOT NULL REFERENCES profiles(id), course_id TEXT NOT NULL,
    PRIMARY KEY (profile_id, course_id)
);
CREATE TABLE IF NOT EXISTS activity (
    profile_id TEXT NOT NULL REFERENCES profiles(id), day TEXT NOT NULL,
    PRIMARY KEY (profile_id, day)
);
DROP TABLE IF EXISTS courses;
CREATE TABLE courses (
    id TEXT PRIMARY KEY, title TEXT NOT NULL, provider TEXT NOT NULL, description TEXT NOT NULL,
    level INTEGER NOT NULL, rating REAL, url TEXT NOT NULL, teaches TEXT NOT NULL,
    project INTEGER NOT NULL, start INTEGER NOT NULL, source TEXT NOT NULL
);
"""


def connect():
    connection = sqlite3.connect(os.getenv("EDUGEN_DB", ROOT / "edugen.db"))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return closing(connection)


def start():
    """Create the tables and load the catalogue. Safe to run at every start."""
    courses = json.loads((ROOT / "data" / "courses.json").read_text(encoding="utf-8"))
    with connect() as db, db:
        if db.execute("PRAGMA user_version").fetchone()[0] != VERSION:
            for table in ("completed", "activity", "courses", "profiles"):
                db.execute(f"DROP TABLE IF EXISTS {table}")
        db.executescript(TABLES + f"PRAGMA user_version = {VERSION};")
        db.executemany(
            """INSERT INTO courses VALUES (:id, :title, :provider, :description, :level, :rating, :url, :teaches,
               :project, :start, :source)""",
            [{**course, "teaches": json.dumps(course["teaches"])} for course in courses],
        )


def all_courses():
    with connect() as db:
        rows = db.execute("SELECT * FROM courses ORDER BY rowid").fetchall()
    return [
        {
            **dict(row),
            "teaches": json.loads(row["teaches"]),
            "project": bool(row["project"]),
            "start": bool(row["start"]),
        }
        for row in rows
    ]


def save_profile(data, profile_id=None):
    """Save the form. For a new profile, data can also bring back completed courses and active days."""
    new = profile_id is None
    profile_id = profile_id or uuid.uuid4().hex
    values = (profile_id, json.dumps(data["interests"]), json.dumps(data["known"]), data["goal"], data["about"])
    with connect() as db, db:
        db.execute(
            """INSERT INTO profiles VALUES (?, ?, ?, ?, ?) ON CONFLICT(id) DO UPDATE SET
               interests=excluded.interests, known=excluded.known, goal=excluded.goal, about=excluded.about""",
            values,
        )
        if new:
            db.executemany("INSERT INTO completed VALUES (?, ?)", [(profile_id, item) for item in data["completed"]])
            db.executemany("INSERT INTO activity VALUES (?, ?)", [(profile_id, item) for item in data["days"]])
    return profile_id


def get_profile(profile_id):
    with connect() as db:
        row = db.execute("SELECT * FROM profiles WHERE id = ?", (profile_id,)).fetchone()
        if row is None:
            return None
        done = db.execute(
            "SELECT course_id FROM completed WHERE profile_id = ? ORDER BY rowid", (profile_id,)
        ).fetchall()
        days = db.execute("SELECT day FROM activity WHERE profile_id = ? ORDER BY day", (profile_id,)).fetchall()
    return {
        **dict(row),
        "interests": json.loads(row["interests"]),
        "known": json.loads(row["known"]),
        "completed": [item["course_id"] for item in done],
        "days": [item["day"] for item in days],
    }


def set_completed(profile_id, course_id, done):
    with connect() as db, db:
        if done:
            db.execute("INSERT OR IGNORE INTO completed VALUES (?, ?)", (profile_id, course_id))
        else:
            db.execute("DELETE FROM completed WHERE profile_id = ? AND course_id = ?", (profile_id, course_id))


def add_day(profile_id, day):
    with connect() as db, db:
        db.execute("INSERT OR IGNORE INTO activity VALUES (?, ?)", (profile_id, day))
