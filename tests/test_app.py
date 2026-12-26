"""Automated tests. Run:  python tests/test_app.py"""
import os, re, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["QUIZ_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")
import app as appmod
from database import get_db

appmod.app.config["TESTING"] = True
results = []


def check(name, cond):
    results.append(cond)
    print(("PASS  " if cond else "FAIL  ") + name)


def token(c, url):
    html = c.get(url).get_data(as_text=True)
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


def post(c, url, data, page=None):
    data["csrf_token"] = token(c, page or url)
    return c.post(url, data=data, follow_redirects=True)


s = appmod.app.test_client()
text = lambda r: r.get_data(as_text=True)

# registration + validation
check("Register page loads", s.get("/register").status_code == 200)
r = post(s, "/register", dict(name="Ravi", email="bad", password="123456", confirm="123456"))
check("Invalid email rejected", "valid email" in text(r))
r = post(s, "/register", dict(name="Ravi", email="ravi@test.com", password="123", confirm="123"))
check("Short password rejected", "at least 6" in text(r))
r = post(s, "/register", dict(name="Ravi", email="ravi@test.com", password="secret1", confirm="secret1"))
check("Valid registration works", "Registration successful" in text(r))
r = post(s, "/register", dict(name="Ravi", email="ravi@test.com", password="secret1", confirm="secret1"))
check("Duplicate email rejected", "already registered" in text(r))
db = get_db(); h = db.execute("SELECT password_hash FROM users WHERE email='ravi@test.com'").fetchone()[0]; db.close()
check("Password stored hashed", h != "secret1" and "secret1" not in h)

# access control
check("Dashboard needs login", s.get("/dashboard").status_code == 302)
r = post(s, "/login", dict(email="ravi@test.com", password="wrong"))
check("Wrong password rejected", "Invalid email or password" in text(r))
r = post(s, "/login", dict(email="ravi@test.com", password="secret1"))
check("Student login works", "Welcome, Ravi" in text(r))
check("Student blocked from /admin", s.get("/admin").status_code == 302)
check("POST without CSRF token blocked", s.post("/quiz/1", data={}).status_code == 400 and appmod.app.test_client().post("/login", data={}).status_code == 400)

# take quiz: answers B,C,B,D,A are correct -> send 3 right, 2 wrong
ans = {"q_1": "B", "q_2": "C", "q_3": "B", "q_4": "A", "q_5": "B"}
quiz_html = text(s.get("/quiz/1"))
check("Quiz page shows questions", "Which keyword defines a function" in quiz_html)
check("Correct answers not exposed in quiz page", 'correct_option' not in quiz_html)
r = post(s, "/quiz/1", dict(ans), page="/quiz/1")
check("Score computed on server (3/5 = 60%)", "60.0%" in text(r) and "Total Questions" in text(r))
db = get_db(); a = db.execute("SELECT correct,total,percentage FROM attempts").fetchone()
n = db.execute("SELECT COUNT(*) FROM attempt_answers").fetchone()[0]; db.close()
check("Attempt + 5 answers saved", tuple(a) == (3, 5, 60.0) and n == 5)
# tampering attempt: fake score field must be ignored
r = post(s, "/quiz/1", {"score": "100", "correct": "5", "percentage": "100"}, page="/quiz/1")
check("Tampered score ignored (0%)", "0.0%" in text(r))
r = s.get("/history")
check("History lists attempts", text(r).count("View") >= 2)
check("Cannot view other user's result", s.get("/result/9999").status_code == 404)
check("Logout works", s.get("/logout", follow_redirects=True).status_code == 200 and s.get("/dashboard").status_code == 302)

# ready-made quizzes
db = get_db()
nq = db.execute("SELECT COUNT(*) FROM quizzes").fetchone()[0]
cats = {r[0] for r in db.execute("SELECT DISTINCT category FROM quizzes")}
short = db.execute("SELECT q.title FROM quizzes q WHERE (SELECT COUNT(*) FROM questions WHERE quiz_id=q.id) < 5").fetchall()
badq = db.execute("SELECT COUNT(*) FROM questions WHERE correct_option NOT IN ('A','B','C','D') OR option_a=option_b OR option_a=option_c OR option_a=option_d OR option_b=option_c OR option_b=option_d OR option_c=option_d").fetchone()[0]
letters = {r[0] for r in db.execute("SELECT DISTINCT correct_option FROM questions")}
db.close()
check("26 quizzes seeded (Python + 25 new)", nq == 26)
check("4 categories present", {"Programming", "Government Exams", "High School", "Intermediate"} <= cats)
check("Every quiz has at least 5 questions", not short)
check("Questions valid (4 different options, valid answer)", badq == 0)
check("Correct answers spread over A-D", letters == {"A", "B", "C", "D"})
s.post("/login", data={"email": "x", "password": "y", "csrf_token": token(s, "/login")})
r = post(s, "/login", dict(email="ravi@test.com", password="secret1"))
check("Category filter shows only that category", "Government Exams" in text(s.get("/dashboard?category=Government Exams")) and "C Language" not in text(s.get("/dashboard?category=Government Exams")))
s.get("/logout")

# admin
a = appmod.app.test_client()
r = post(a, "/admin/login", dict(email="ravi@test.com", password="secret1"))
check("Student cannot use admin login", "Invalid email or password" in text(r))
r = post(a, "/admin/login", dict(email="admin@quiz.com", password="admin123"))
check("Admin login works", "Admin Dashboard" in text(r))
r = post(a, "/admin/quiz/add", dict(title="AB", description=""))
check("Short quiz title rejected", "at least 3" in text(r))
r = post(a, "/admin/quiz/add", dict(title="My Custom Quiz", description="Test", category="Programming"))
check("Admin creates quiz", "Quiz created" in text(r))
db = get_db(); NQ = db.execute("SELECT id FROM quizzes WHERE title='My Custom Quiz'").fetchone()[0]; db.close()
qpage = f"/admin/quiz/{NQ}/questions"
q = dict(question_text="What does SQL stand for?", option_a="Structured Query Language", option_b="x", option_c="y", option_d="z", correct_option="A")
r = post(a, qpage, dict(q))
check("Admin adds question", "Question added" in text(r))
r = post(a, qpage, dict(q, option_b=""))
check("Incomplete question rejected", "all four options are required" in text(r))
db = get_db(); NQQ = db.execute("SELECT id FROM questions WHERE quiz_id=?", (NQ,)).fetchone()[0]; db.close()
r = post(a, f"/admin/question/{NQQ}/edit", dict(q, question_text="Edited question?"), page=f"/admin/question/{NQQ}/edit")
check("Admin edits question", "Question updated" in text(r) and "Edited question?" in text(r))
r = post(a, f"/admin/question/{NQQ}/delete", {}, page=qpage)
check("Admin deletes question", "Question deleted" in text(r))
r = post(a, "/admin/quiz/1/edit", dict(title="Python Basics v2", description="d"))
check("Admin edits quiz", "Quiz updated" in text(r))
check("Admin sees all results", "ravi@test.com" in text(a.get("/admin/results")))
r = post(a, f"/admin/quiz/{NQ}/delete", {}, page="/admin")
check("Admin deletes quiz", "Quiz deleted" in text(r))
check("Unknown page gives 404 page", a.get("/nope").status_code == 404)

print(f"\n{sum(results)}/{len(results)} tests passed")
sys.exit(0 if all(results) else 1)
