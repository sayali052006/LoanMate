
from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)
import sqlite3
import os
import re
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)

# Use an environment variable for the secret key.
# The fallback is only for local development.
app.secret_key = os.environ.get(
    "SECRET_KEY",
    "loanmate-local-development-key-change-before-deployment"
)

DATABASE = "database.db"


# Database connection
def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# Create database tables
def create_tables():
    conn = get_db_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS loans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            loan_amount REAL NOT NULL,
            interest_rate REAL NOT NULL,
            tenure INTEGER NOT NULL,
            status TEXT DEFAULT 'Pending',
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    conn.commit()
    conn.close()


# Protect routes that require login
def login_required(route_function):
    @wraps(route_function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to access this page.", "error")
            return redirect(url_for("login"))

        return route_function(*args, **kwargs)

    return wrapper


# Homepage
@app.route("/")
def home():
    return render_template("index.html")


# Registration
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("All fields are required.", "error")
            return render_template("register.html")

        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            flash("Please enter a valid email address.", "error")
            return render_template("register.html")

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
            return render_template("register.html")

        hashed_password = generate_password_hash(password)

        conn = get_db_connection()

        try:
            conn.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, hashed_password)
            )
            conn.commit()

            flash("Registration successful! Please log in.", "success")
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            flash("This email is already registered.", "error")

        finally:
            conn.close()

    return render_template("register.html")


# Login
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db_connection()

        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        conn.close()

        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]

            flash("Welcome back, " + user["name"] + "!", "success")
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")


# User dashboard

@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db_connection()

    loans = conn.execute(
        "SELECT * FROM loans WHERE user_id = ? ORDER BY id DESC",
        (session["user_id"],)
    ).fetchall()

    conn.close()

    return render_template(
        "dashboard.html",
        name=session.get("user_name"),
        loans=loans
    )


# Loan application page
@app.route("/apply-loan", methods=["GET", "POST"])
@login_required
def apply_loan():

    if request.method == "POST":
        try:
            amount = float(request.form.get("loan_amount", 0))
            rate = float(request.form.get("interest_rate", 0))
            tenure = int(request.form.get("tenure", 0))

            if amount <= 0 or rate < 0 or tenure <= 0:
                flash("Please enter valid loan details.", "error")
                return render_template("apply_loan.html")

            if amount > 100000000 or rate > 100 or tenure > 600:
                flash("Please enter values within the allowed limits.", "error")
                return render_template("apply_loan.html")

            conn = get_db_connection()

            conn.execute("""
                INSERT INTO loans
                (user_id, loan_amount, interest_rate, tenure, status)
                VALUES (?, ?, ?, ?, ?)
            """, (
                session["user_id"],
                amount,
                rate,
                tenure,
                "Pending"
            ))

            conn.commit()
            conn.close()

            flash("Loan application submitted successfully!", "success")
            return redirect(url_for("dashboard"))

        except (ValueError, TypeError):
            flash("Please enter valid numeric values.", "error")

    return render_template("apply_loan.html")



# Logout
@app.route("/logout")
@login_required
def logout():
    session.clear()
    flash("You have logged out successfully.", "success")
    return redirect(url_for("home"))


if __name__ == "__main__":
    create_tables()
    app.run(debug=True)
