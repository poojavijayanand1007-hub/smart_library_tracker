
import os
import sqlite3
from pathlib import Path
from functools import wraps

from flask import (
    Flask, render_template, request, jsonify,
    session, redirect, url_for
)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

# Secure secret key for hosting
app.secret_key = os.environ.get(
    "SECRET_KEY",
    "local-development-key-change-before-deployment"
)

# Database location
DB_PATH = Path(__file__).with_name("library.db")


def connect_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with connect_db() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                subject TEXT,
                edition TEXT,
                total_copies INTEGER NOT NULL DEFAULT 1,
                borrowed INTEGER NOT NULL DEFAULT 0,
                rack TEXT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS loans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                book_id INTEGER NOT NULL,
                returned INTEGER NOT NULL DEFAULT 0
            )
        """)

        # Create demo accounts only if they do not exist
        accounts = [
            ("admin", "admin123", "admin"),
            ("student", "student123", "student")
        ]

        for username, password, role in accounts:
            existing = conn.execute(
                "SELECT id FROM users WHERE username = ?",
                (username,)
            ).fetchone()

            if not existing:
                conn.execute("""
                    INSERT INTO users (username, password, role)
                    VALUES (?, ?, ?)
                """, (
                    username,
                    generate_password_hash(password),
                    role
                ))

        # Insert sample books only when database is empty
        count = conn.execute(
            "SELECT COUNT(*) FROM books"
        ).fetchone()[0]

        if count == 0:
            sample_books = [
                ("Python Programming", "Reema Thareja", "Computer Science", "3rd", 5, 0, "A1"),
                ("Database Management", "Korth", "DBMS", "6th", 4, 0, "A2"),
                ("Computer Networks", "Andrew Tanenbaum", "Networking", "5th", 3, 0, "B1"),
                ("Cyber Security", "William Stallings", "Security", "2nd", 5, 0, "B2"),
                ("Data Structures", "Ellis Horowitz", "Programming", "2nd", 4, 0, "C1")
            ]

            conn.executemany("""
                INSERT INTO books
                (title, author, subject, edition,
                 total_copies, borrowed, rack)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, sample_books)


def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"error": "Please login first"}), 401

        return function(*args, **kwargs)

    return wrapper


def admin_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"error": "Please login first"}), 401

        if session.get("role") != "admin":
            return jsonify({"error": "Admin access required"}), 403

        return function(*args, **kwargs)

    return wrapper


@app.route("/")
def home():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") == "admin":
        return render_template("admin.html")

    return render_template("student.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    data = request.get_json(silent=True) or request.form

    username = data.get("username", "").strip()
    password = data.get("password", "")

    with connect_db() as conn:
        user = conn.execute("""
            SELECT * FROM users
            WHERE username = ?
        """, (username,)).fetchone()

    if user and check_password_hash(user["password"], password):

        session["user_id"] = user["id"]
        session["username"] = user["username"]
        session["role"] = user["role"]

        return jsonify({
            "success": True,
            "role": user["role"]
        })

    return jsonify({
        "success": False,
        "message": "Invalid username or password"
    }), 401


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    return jsonify({"success": True})


@app.route("/api/me")
@login_required
def current_user():
    return jsonify({
        "username": session["username"],
        "role": session["role"]
    })


@app.route("/api/books", methods=["GET"])
@login_required
def get_books():
    with connect_db() as conn:
        books = conn.execute("""
            SELECT * FROM books
            ORDER BY id DESC
        """).fetchall()

    return jsonify([dict(book) for book in books])


@app.route("/api/books", methods=["POST"])
@admin_required
def add_book():
    data = request.get_json(silent=True) or {}

    title = data.get("title", "").strip()
    author = data.get("author", "").strip()
    subject = data.get("subject", "").strip()
    edition = data.get("edition", "").strip()
    rack = data.get("rack", "").strip()

    try:
        total_copies = int(data.get("total_copies", 1))

        if total_copies < 1:
            raise ValueError

    except (TypeError, ValueError):
        return jsonify({
            "error": "Enter a valid number of copies"
        }), 400

    if not title or not author:
        return jsonify({
            "error": "Title and author are required"
        }), 400

    with connect_db() as conn:
        conn.execute("""
            INSERT INTO books
            (title, author, subject, edition,
             total_copies, borrowed, rack)
            VALUES (?, ?, ?, ?, ?, 0, ?)
        """, (
            title, author, subject, edition,
            total_copies, rack
        ))

    return jsonify({
        "success": True,
        "message": "Book added successfully"
    })


@app.route("/api/books/<int:book_id>/borrow", methods=["POST"])
@login_required
def borrow_book(book_id):

    if session.get("role") != "student":
        return jsonify({
            "error": "Only students can issue books"
        }), 403

    with connect_db() as conn:

        book = conn.execute("""
            SELECT * FROM books WHERE id = ?
        """, (book_id,)).fetchone()

        if not book:
            return jsonify({"error": "Book not found"}), 404

        if book["borrowed"] >= book["total_copies"]:
            return jsonify({
                "error": "No copies available"
            }), 400

        active_loan = conn.execute("""
            SELECT id FROM loans
            WHERE user_id = ?
            AND book_id = ?
            AND returned = 0
        """, (session["user_id"], book_id)).fetchone()

        if active_loan:
            return jsonify({
                "error": "You already issued this book"
            }), 400

        conn.execute("""
            INSERT INTO loans (user_id, book_id, returned)
            VALUES (?, ?, 0)
        """, (session["user_id"], book_id))

        conn.execute("""
            UPDATE books
            SET borrowed = borrowed + 1
            WHERE id = ?
        """, (book_id,))

    return jsonify({
        "success": True,
        "message": "Book issued successfully"
    })


@app.route("/api/books/<int:book_id>/return", methods=["POST"])
@login_required
def return_book(book_id):

    if session.get("role") != "student":
        return jsonify({
            "error": "Only students can return books"
        }), 403

    with connect_db() as conn:

        loan = conn.execute("""
            SELECT id FROM loans
            WHERE user_id = ?
            AND book_id = ?
            AND returned = 0
        """, (session["user_id"], book_id)).fetchone()

        if not loan:
            return jsonify({
                "error": "No active issue found for this book"
            }), 400

        conn.execute("""
            UPDATE loans
            SET returned = 1
            WHERE id = ?
        """, (loan["id"],))

        conn.execute("""
            UPDATE books
            SET borrowed = borrowed - 1
            WHERE id = ? AND borrowed > 0
        """, (book_id,))

    return jsonify({
        "success": True,
        "message": "Book returned successfully"
    })


# Initialize database when the application starts
init_db()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
