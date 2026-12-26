# Online Quiz Application (Flask + SQLite)

## Folder Structure
```
quiz_app/
├── app.py              # Flask routes (all logic)
├── database.py         # SQLite connection, tables, seeding
├── quiz_data.py        # Ready-made quizzes and questions
├── requirements.txt
├── README.md
├── DOCUMENTATION.md    # Report content, PPT outline, viva Q&A
├── tests/test_app.py   # Automated tests (37 checks)
├── templates/          # Jinja2 pages (base.html is the common layout)
└── static/ css/style.css, js/quiz.js, images/
```

## Setup in VS Code
1. Install Python 3.10+ from python.org (tick "Add Python to PATH").
2. Open the `quiz_app` folder in VS Code, then open Terminal > New Terminal.
3. Create a virtual environment and install Flask:
   ```
   python -m venv venv
   venv\Scripts\activate          (Windows)   |   source venv/bin/activate  (Mac/Linux)
   pip install -r requirements.txt
   ```
4. Run: `python app.py`  then open http://127.0.0.1:5000
   (The database `quiz.db` and sample data are created automatically on first run.)
5. Run tests: `python tests/test_app.py`

## Ready-made Quizzes (26 quizzes, 205 questions)
Added automatically on first run (also upgrades an old `quiz.db`). Students can filter by category on the dashboard.
| Category | Quizzes |
|---|---|
| Programming | Python Basics, C, C++, Java, JavaScript, HTML and CSS, SQL, C#, PHP |
| Government Exams | General Knowledge (India), Indian Polity, Indian History, Indian Geography, Reasoning, Quantitative Aptitude, English Grammar, Computer Awareness |
| High School (Class 9-10) | Mathematics, Science, Social Science, English |
| Intermediate (Class 11-12) | Physics, Chemistry, Biology, Mathematics, Economics |

The questions live in `quiz_data.py`. To add more, copy one line: `("question", "correct answer", "wrong1", "wrong2", "wrong3")`. Options are shuffled automatically. Admins can also add quizzes and categories from the admin panel.

## Demo Accounts
| Role    | Email            | Password |
|---------|------------------|----------|
| Admin   | admin@quiz.com   | admin123 (login at /admin/login) |
| Student | register your own at /register (e.g. ravi@test.com / secret1) |

## How to Verify Each Feature (Manual Test Plan)
| # | Test | Steps | Expected |
|---|------|-------|----------|
| 1 | Registration validation | Register with email `abc`, then password `123` | Error messages shown |
| 2 | Registration | Name Ravi, ravi@test.com, secret1 | "Registration successful" |
| 3 | Duplicate email | Register same email again | "already registered" |
| 4 | Login / wrong password | Log in with wrong password | "Invalid email or password" |
| 5 | Route protection | Logged out, open /dashboard; as student open /admin | Redirected to login |
| 6 | Admin login | /admin/login with admin account | Admin dashboard with counts |
| 7 | Manage quizzes | Add quiz, add 3 questions, edit one, delete one | Success messages, list updates |
| 8 | Attempt quiz | Student: Python Basics, use Next/Previous, Submit | Result page |
| 9 | Scoring | Choose B,C,B,A,B (answers are B,C,B,D,A) | 3 correct, 2 incorrect, 60% |
| 10 | Unanswered | Skip questions, submit | Counted incorrect; review shows "Not answered" |
| 11 | History | Open History | All attempts listed with View links |
| 12 | Admin results | Admin > Results | Every student's attempts shown |
| 13 | Tampering | Browser DevTools: add a hidden `score=100` field and submit | Ignored; server score used |

## Known Limitations
Single admin seeded in code, no timer, no password reset, quiz can be retaken unlimited times, uses Flask dev server (use Gunicorn/Waitress for deployment). Change `SECRET_KEY` env variable before real use.
