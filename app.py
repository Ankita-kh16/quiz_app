"""Online Quiz Application - Flask backend."""
import os
import re
import secrets
import sqlite3
from functools import wraps

from flask import (Flask, abort, flash, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from database import get_db, init_db

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-in-production")
OPTIONS = ["A", "B", "C", "D"]
CATEGORIES = ["Programming", "Government Exams", "High School", "Intermediate", "General"]
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ---------- security helpers ----------
def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


app.jinja_env.globals["csrf_token"] = csrf_token


@app.before_request
def check_csrf():
    """Every POST must carry the secret token stored in the session."""
    if request.method == "POST":
        expected = session.get("csrf")
        if not expected or request.form.get("csrf_token") != expected:
            abort(400, "Invalid or missing form token. Please go back and try again.")


def login_required(f):
    @wraps(f)
    def wrapper(*a, **kw):
        if "user_id" not in session:
            flash("Please log in first.", "error")
            return redirect(url_for("login"))
        return f(*a, **kw)
    return wrapper


def admin_required(f):
    @wraps(f)
    def wrapper(*a, **kw):
        if session.get("role") != "admin":
            flash("Administrator access required.", "error")
            return redirect(url_for("admin_login"))
        return f(*a, **kw)
    return wrapper


@app.errorhandler(400)
@app.errorhandler(404)
def error_page(e):
    return render_template("error.html", error=e), e.code


# ---------- public + authentication ----------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        pw = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        error = None
        if len(name) < 2:
            error = "Name must be at least 2 characters."
        elif not EMAIL_RE.match(email):
            error = "Enter a valid email address."
        elif len(pw) < 6:
            error = "Password must be at least 6 characters."
        elif pw != confirm:
            error = "Passwords do not match."
        if not error:
            db = get_db()
            try:
                db.execute("INSERT INTO users (name,email,password_hash) VALUES (?,?,?)",
                           (name, email, generate_password_hash(pw)))
                db.commit()
                flash("Registration successful. Please log in.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                error = "This email is already registered."
            finally:
                db.close()
        flash(error, "error")
    return render_template("register.html")


def do_login(admin_only):
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        pw = request.form.get("password", "")
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        db.close()
        valid = user and check_password_hash(user["password_hash"], pw)
        if valid and admin_only and user["role"] != "admin":
            valid = False
        if valid:
            session.clear()
            session.update(user_id=user["id"], name=user["name"], role=user["role"])
            return redirect(url_for("admin_dashboard" if user["role"] == "admin" else "dashboard"))
        flash("Invalid email or password.", "error")
    return render_template("login.html", admin=admin_only)


@app.route("/login", methods=["GET", "POST"])
def login():
    return do_login(False)


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    return do_login(True)


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))


# ---------- student module ----------
@app.route("/dashboard")
@login_required
def dashboard():
    current = request.args.get("category", "").strip()
    db = get_db()
    categories = [r[0] for r in db.execute("SELECT DISTINCT category FROM quizzes ORDER BY category")]
    sql = """SELECT q.*, (SELECT COUNT(*) FROM questions WHERE quiz_id=q.id) AS qcount FROM quizzes q"""
    if current:
        quizzes = db.execute(sql + " WHERE q.category=? ORDER BY q.id", (current,)).fetchall()
    else:
        quizzes = db.execute(sql + " ORDER BY q.category, q.id").fetchall()
    db.close()
    return render_template("dashboard.html", quizzes=quizzes, categories=categories, current=current)


@app.route("/quiz/<int:quiz_id>", methods=["GET", "POST"])
@login_required
def take_quiz(quiz_id):
    db = get_db()
    quiz = db.execute("SELECT * FROM quizzes WHERE id=?", (quiz_id,)).fetchone()
    if not quiz:
        abort(404)
    questions = db.execute("SELECT * FROM questions WHERE quiz_id=? ORDER BY id", (quiz_id,)).fetchall()
    if not questions:
        db.close()
        flash("This quiz has no questions yet.", "error")
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        # Score is calculated HERE on the server. The browser only sends chosen letters.
        correct = 0
        rows = []
        for q in questions:
            chosen = request.form.get(f"q_{q['id']}")
            if chosen not in OPTIONS:
                chosen = None
            ok = int(chosen == q["correct_option"])
            correct += ok
            rows.append((q["id"], chosen, ok))
        total = len(questions)
        pct = round(correct * 100 / total, 2)
        attempt_id = db.execute("INSERT INTO attempts (user_id,quiz_id,total,correct,percentage) VALUES (?,?,?,?,?)",
                                (session["user_id"], quiz_id, total, correct, pct)).lastrowid
        db.executemany("INSERT INTO attempt_answers (attempt_id,question_id,selected_option,is_correct) VALUES (?,?,?,?)",
                       [(attempt_id, *r) for r in rows])
        db.commit()
        db.close()
        return redirect(url_for("result", attempt_id=attempt_id))

    db.close()
    # correct_option is never sent to the browser in this page
    return render_template("quiz.html", quiz=quiz, questions=questions)


@app.route("/result/<int:attempt_id>")
@login_required
def result(attempt_id):
    db = get_db()
    att = db.execute("""SELECT a.*, q.title FROM attempts a JOIN quizzes q ON q.id=a.quiz_id
                        WHERE a.id=? AND a.user_id=?""", (attempt_id, session["user_id"])).fetchone()
    if not att:
        db.close()
        abort(404)
    review = db.execute("""SELECT qs.*, aa.selected_option, aa.is_correct FROM attempt_answers aa
                           JOIN questions qs ON qs.id=aa.question_id WHERE aa.attempt_id=? ORDER BY qs.id""",
                        (attempt_id,)).fetchall()
    db.close()
    return render_template("result.html", att=att, review=review, wrong=att["total"] - att["correct"])


@app.route("/history")
@login_required
def history():
    db = get_db()
    rows = db.execute("""SELECT a.*, q.title FROM attempts a JOIN quizzes q ON q.id=a.quiz_id
                         WHERE a.user_id=? ORDER BY a.id DESC""", (session["user_id"],)).fetchall()
    db.close()
    return render_template("history.html", rows=rows)


# ---------- admin module ----------
@app.route("/admin")
@admin_required
def admin_dashboard():
    db = get_db()
    stats = {
        "users": db.execute("SELECT COUNT(*) FROM users WHERE role='student'").fetchone()[0],
        "quizzes": db.execute("SELECT COUNT(*) FROM quizzes").fetchone()[0],
        "questions": db.execute("SELECT COUNT(*) FROM questions").fetchone()[0],
        "attempts": db.execute("SELECT COUNT(*) FROM attempts").fetchone()[0],
    }
    quizzes = db.execute("""SELECT q.*, (SELECT COUNT(*) FROM questions WHERE quiz_id=q.id) AS qcount
                            FROM quizzes q ORDER BY q.category, q.id""").fetchall()
    db.close()
    return render_template("admin_dashboard.html", stats=stats, quizzes=quizzes)


@app.route("/admin/quiz/add", methods=["GET", "POST"])
@app.route("/admin/quiz/<int:quiz_id>/edit", methods=["GET", "POST"])
@admin_required
def quiz_form(quiz_id=None):
    db = get_db()
    quiz = db.execute("SELECT * FROM quizzes WHERE id=?", (quiz_id,)).fetchone() if quiz_id else None
    if quiz_id and not quiz:
        db.close()
        abort(404)
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        desc = request.form.get("description", "").strip()
        category = request.form.get("category", "").strip() or "General"
        if len(title) < 3:
            flash("Quiz title must be at least 3 characters.", "error")
        else:
            if quiz:
                db.execute("UPDATE quizzes SET title=?, description=?, category=? WHERE id=?", (title, desc, category, quiz_id))
                flash("Quiz updated.", "success")
            else:
                quiz_id = db.execute("INSERT INTO quizzes (title,description,category) VALUES (?,?,?)", (title, desc, category)).lastrowid
                flash("Quiz created. Now add questions.", "success")
            db.commit()
            db.close()
            return redirect(url_for("quiz_questions", quiz_id=quiz_id))
    db.close()
    return render_template("admin_quiz_form.html", quiz=quiz, cats=CATEGORIES)


@app.route("/admin/quiz/<int:quiz_id>/delete", methods=["POST"])
@admin_required
def delete_quiz(quiz_id):
    db = get_db()
    db.execute("DELETE FROM quizzes WHERE id=?", (quiz_id,))
    db.commit()
    db.close()
    flash("Quiz deleted.", "success")
    return redirect(url_for("admin_dashboard"))


def read_question_form():
    """Return (values, error) after validating the question form."""
    f = request.form
    vals = [f.get("question_text", "").strip()] + [f.get(f"option_{o.lower()}", "").strip() for o in OPTIONS]
    correct = f.get("correct_option")
    if not all(vals):
        return None, "Question and all four options are required."
    if correct not in OPTIONS:
        return None, "Select the correct option."
    return vals + [correct], None


@app.route("/admin/quiz/<int:quiz_id>/questions", methods=["GET", "POST"])
@admin_required
def quiz_questions(quiz_id):
    db = get_db()
    quiz = db.execute("SELECT * FROM quizzes WHERE id=?", (quiz_id,)).fetchone()
    if not quiz:
        db.close()
        abort(404)
    if request.method == "POST":
        vals, err = read_question_form()
        if err:
            flash(err, "error")
        else:
            db.execute("""INSERT INTO questions (quiz_id,question_text,option_a,option_b,option_c,option_d,correct_option)
                          VALUES (?,?,?,?,?,?,?)""", (quiz_id, *vals))
            db.commit()
            flash("Question added.", "success")
    questions = db.execute("SELECT * FROM questions WHERE quiz_id=? ORDER BY id", (quiz_id,)).fetchall()
    db.close()
    return render_template("admin_questions.html", quiz=quiz, questions=questions, q=None)


@app.route("/admin/question/<int:qid>/edit", methods=["GET", "POST"])
@admin_required
def edit_question(qid):
    db = get_db()
    q = db.execute("SELECT * FROM questions WHERE id=?", (qid,)).fetchone()
    if not q:
        db.close()
        abort(404)
    if request.method == "POST":
        vals, err = read_question_form()
        if err:
            flash(err, "error")
        else:
            db.execute("""UPDATE questions SET question_text=?,option_a=?,option_b=?,option_c=?,option_d=?,
                          correct_option=? WHERE id=?""", (*vals, qid))
            db.commit()
            db.close()
            flash("Question updated.", "success")
            return redirect(url_for("quiz_questions", quiz_id=q["quiz_id"]))
    quiz = db.execute("SELECT * FROM quizzes WHERE id=?", (q["quiz_id"],)).fetchone()
    db.close()
    return render_template("admin_questions.html", quiz=quiz, questions=[], q=q)


@app.route("/admin/question/<int:qid>/delete", methods=["POST"])
@admin_required
def delete_question(qid):
    db = get_db()
    q = db.execute("SELECT quiz_id FROM questions WHERE id=?", (qid,)).fetchone()
    if not q:
        db.close()
        abort(404)
    db.execute("DELETE FROM questions WHERE id=?", (qid,))
    db.commit()
    db.close()
    flash("Question deleted.", "success")
    return redirect(url_for("quiz_questions", quiz_id=q["quiz_id"]))


@app.route("/admin/results")
@admin_required
def admin_results():
    db = get_db()
    rows = db.execute("""SELECT a.*, u.name, u.email, q.title FROM attempts a
                         JOIN users u ON u.id=a.user_id JOIN quizzes q ON q.id=a.quiz_id
                         ORDER BY a.id DESC""").fetchall()
    db.close()
    return render_template("admin_results.html", rows=rows)


init_db()

if __name__ == "__main__":
    app.run(debug=True)
