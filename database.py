"""Database helpers: connection, table creation and sample data."""
import os
import random
import sqlite3
from werkzeug.security import generate_password_hash

DB_PATH = os.environ.get("QUIZ_DB", os.path.join(os.path.dirname(__file__), "quiz.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'student' CHECK (role IN ('student','admin')),
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS quizzes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    category TEXT NOT NULL DEFAULT 'General',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    quiz_id INTEGER NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
    question_text TEXT NOT NULL,
    option_a TEXT NOT NULL, option_b TEXT NOT NULL,
    option_c TEXT NOT NULL, option_d TEXT NOT NULL,
    correct_option TEXT NOT NULL CHECK (correct_option IN ('A','B','C','D'))
);
CREATE TABLE IF NOT EXISTS attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    quiz_id INTEGER NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
    total INTEGER NOT NULL, correct INTEGER NOT NULL, percentage REAL NOT NULL,
    attempted_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS attempt_answers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    attempt_id INTEGER NOT NULL REFERENCES attempts(id) ON DELETE CASCADE,
    question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    selected_option TEXT,
    is_correct INTEGER NOT NULL
);
"""

SAMPLE = [
    ("Which keyword defines a function in Python?", "func", "def", "define", "fun", "B"),
    ("Which symbol starts a comment in Python?", "//", "/*", "#", "--", "C"),
    ("What is the output of len([1, 2, 3])?", "2", "3", "4", "Error", "B"),
    ("Which data type is immutable?", "list", "dict", "set", "tuple", "D"),
    ("Which Flask function renders an HTML template?", "render_template", "redirect", "url_for", "jsonify", "A"),
]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def seed_ready_made_quizzes(conn):
    """Add the ready-made quizzes from quiz_data.py once (options are shuffled)."""
    from quiz_data import QUIZZES
    if conn.execute("SELECT 1 FROM meta WHERE key='seed_v2'").fetchone():
        return
    for category, title, desc, questions in QUIZZES:
        if conn.execute("SELECT 1 FROM quizzes WHERE title=?", (title,)).fetchone():
            continue
        qid = conn.execute("INSERT INTO quizzes (title,description,category) VALUES (?,?,?)",
                           (title, desc, category)).lastrowid
        for text, right, *wrong in questions:
            options = [right] + wrong
            random.Random(text).shuffle(options)   # same shuffle every time
            letter = "ABCD"[options.index(right)]
            conn.execute("INSERT INTO questions (quiz_id,question_text,option_a,option_b,option_c,option_d,correct_option)"
                         " VALUES (?,?,?,?,?,?,?)", (qid, text, *options, letter))
    conn.execute("INSERT INTO meta (key,value) VALUES ('seed_v2','done')")


def init_db():
    conn = get_db()
    conn.executescript(SCHEMA)
    # older databases do not have the category column yet: add it
    cols = [r["name"] for r in conn.execute("PRAGMA table_info(quizzes)")]
    if "category" not in cols:
        conn.execute("ALTER TABLE quizzes ADD COLUMN category TEXT NOT NULL DEFAULT 'General'")
    if not conn.execute("SELECT 1 FROM users WHERE role='admin'").fetchone():
        conn.execute("INSERT INTO users (name,email,password_hash,role) VALUES (?,?,?,'admin')",
                     ("Administrator", "admin@quiz.com", generate_password_hash("admin123")))
    if not conn.execute("SELECT 1 FROM quizzes").fetchone():
        qid = conn.execute("INSERT INTO quizzes (title,description,category) VALUES (?,?,?)",
                           ("Python Basics", "Five simple questions on Python and Flask.", "Programming")).lastrowid
        for q in SAMPLE:
            conn.execute("INSERT INTO questions (quiz_id,question_text,option_a,option_b,option_c,option_d,correct_option)"
                         " VALUES (?,?,?,?,?,?,?)", (qid, *q))
    conn.execute("UPDATE quizzes SET category='Programming' WHERE title='Python Basics' AND category='General'")
    seed_ready_made_quizzes(conn)
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Database ready:", DB_PATH)
