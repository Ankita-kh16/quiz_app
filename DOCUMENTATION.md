# Online Quiz Application - Project Documentation

## 1. Abstract
The Online Quiz Application is a web-based system built with Flask, SQLite and HTML/CSS/JavaScript. Students register, take multiple-choice quizzes and instantly see scores and history. Administrators create and manage quizzes and questions and view all results. Scores are calculated on the server so users cannot change them.

## 2. Problem Statement
Paper-based tests need manual checking, take time, and make result storage and analysis difficult. Institutions need a simple, secure system for conducting quizzes with instant results.

## 3. Objectives
- Provide secure registration, login and logout.
- Let admins create, edit and delete quizzes and questions.
- Evaluate answers automatically and securely on the backend.
- Store attempts and results for students and admins.
- Offer a clean, responsive interface.

## 4. Existing vs Proposed System
| Existing (paper / manual) | Proposed (Online Quiz) |
|---|---|
| Manual checking | Automatic scoring |
| Slow results | Instant results |
| Records hard to search | History stored in database |
| Paper cost | Paperless |

## 5. Requirements
**Software:** Windows/Linux/macOS, Python 3.10+, Flask, SQLite (built into Python), VS Code, any modern browser.
**Hardware:** 4 GB RAM, dual-core processor, 500 MB free disk.

## 6. System Architecture (3-tier)
```
Browser (HTML/CSS/JS)  <-- HTTP -->  Flask app (routes + Jinja2)  <-- SQL -->  SQLite (quiz.db)
```

## 7. Use Cases
- **Student:** Register, Login, View quizzes, Attempt quiz, View result, View history, Logout.
- **Admin:** Login, Add/Edit/Delete quiz, Add/Edit/Delete question, View all results, Logout.

## 8. Database ER Diagram
```
USERS (id PK, name, email UNIQUE, password_hash, role)
  1 ──< ATTEMPTS (id PK, user_id FK, quiz_id FK, total, correct, percentage, attempted_at)
QUIZZES (id PK, title, description)
  1 ──< ATTEMPTS
  1 ──< QUESTIONS (id PK, quiz_id FK, question_text, option_a..d, correct_option)
ATTEMPTS 1 ──< ATTEMPT_ANSWERS (id PK, attempt_id FK, question_id FK, selected_option, is_correct)
QUESTIONS 1 ──< ATTEMPT_ANSWERS
```
Foreign keys use ON DELETE CASCADE, so deleting a quiz removes its questions and attempts.

## 9. Modules
1. **Authentication** - register, login, logout, hashed passwords, session roles.
2. **Student** - dashboard, quiz page (one question at a time), result, history.
3. **Admin** - dashboard with statistics, quiz CRUD, question CRUD, all results.
4. **Security** - login/admin decorators, CSRF token on all forms, server-side scoring, input validation.

## 10. Implementation Notes
- `generate_password_hash` / `check_password_hash` (Werkzeug) protect passwords.
- Quiz page never sends `correct_option` to the browser; the server compares chosen letters with the database.
- SQL uses `?` placeholders to prevent SQL injection; Jinja2 auto-escapes output to prevent XSS.
- JavaScript only handles Next/Previous, progress bar and a submit confirmation.

## 11. Testing and Results
`python tests/test_app.py` runs 37 automated checks (registration, validation, hashing, access control, CSRF, scoring, tampering, history, admin CRUD): **37/37 passed** at time of writing. The manual plan is in README.md. Note: automated tests use Flask's test client; open the app in a real browser once to check the visual layout and the JavaScript Next/Previous navigation, which the tests do not cover.

## 12. Limitations
No timer, no question randomization, no password reset, one fixed admin, no pagination.

## 13. Future Enhancements
Timer, categories and difficulty levels, random questions, email verification, charts and leaderboard, CSV export, deployment on a cloud server.

## 14. Conclusion
The project delivers a working full-stack quiz system showing frontend, backend, database and security concepts.

---
# PowerPoint Outline (15 slides)
| # | Slide | Content (short points) | Screenshot / Diagram |
|---|-------|------------------------|----------------------|
| 1 | Title | Online Quiz Application, your name, roll no., guide, college | Home page |
| 2 | Introduction | Web quiz system; instant results | - |
| 3 | Problem Statement | Manual checking is slow, error-prone | - |
| 4 | Objectives | 4-5 bullets from section 3 | - |
| 5 | Existing vs Proposed | Table from section 4 | - |
| 6 | Technology Stack | HTML/CSS/JS, Flask, SQLite, Jinja2, VS Code | Logos |
| 7 | System Architecture | 3-tier flow | Architecture diagram |
| 8 | Use-Case Diagram | Student and Admin actions | Use-case diagram |
| 9 | Database Design | 5 tables, keys | ER diagram |
| 10 | Student Module | Register, login, dashboard, history | Dashboard + history screenshots |
| 11 | Quiz and Scoring | One question at a time, server-side scoring | Quiz + result screenshots |
| 12 | Admin Module | Quiz/question CRUD, results | Admin dashboard + question page |
| 13 | Security | Hashing, sessions, CSRF, SQL injection safe | - |
| 14 | Testing, Limitations, Future | 37/37 tests; limits; future ideas | Test output screenshot |
| 15 | Conclusion and Thank You | Summary, Q&A | - |

---
# Viva Questions and Answers
1. **What is full-stack development?** Building both the frontend (what users see) and backend with database (logic and storage).
2. **Why Flask?** It is small, simple and good for beginners; it gives routing and templates without extra complexity.
3. **What is HTML / CSS / JavaScript used for here?** HTML builds page structure, CSS styles it and makes it responsive, JavaScript handles Next/Previous and progress.
4. **What is Jinja2?** Flask's template engine; it puts Python data into HTML using `{{ }}` and `{% %}`.
5. **What is a route?** A URL linked to a Python function using `@app.route`.
6. **GET vs POST?** GET fetches a page; POST sends form data securely to the server.
7. **What is SQLite?** A file-based database that needs no server; the data is in `quiz.db`.
8. **Name the tables.** users, quizzes, questions, attempts, attempt_answers.
9. **Primary key vs foreign key?** Primary key uniquely identifies a row; foreign key links to another table's primary key (e.g. questions.quiz_id).
10. **Relationships used?** One quiz has many questions; one user has many attempts; one attempt has many answers (one-to-many).
11. **What is CRUD?** Create, Read, Update, Delete; admin does this for quizzes and questions.
12. **Give an example SQL query.** `SELECT * FROM questions WHERE quiz_id = ?` and `UPDATE quizzes SET title=? WHERE id=?`.
13. **What is a JOIN?** Combines rows of two tables; used to show quiz title in history.
14. **How are passwords stored?** As hashes using `generate_password_hash`; plain text is never stored.
15. **What is hashing?** One-way conversion; it cannot be reversed, so login compares hashes with `check_password_hash`.
16. **How does login stay active?** Flask `session` stores the user id in a signed cookie.
17. **How are admin pages protected?** The `admin_required` decorator checks `session['role']`.
18. **How is the score calculated?** On submit, the server compares each chosen option with `correct_option` in the database, counts matches and calculates correct x 100 / total.
19. **Why not calculate in JavaScript?** Users can edit JavaScript in the browser; server-side scoring cannot be changed by them.
20. **How do you prevent SQL injection?** Parameterized queries with `?`.
21. **What is CSRF?** An attack that tricks a logged-in user's browser into sending an unwanted request; I add a secret token to every form and verify it.
22. **What validations do you do?** Email format, password length, matching passwords, required fields, valid option letters.
23. **What challenges did you face?** Server-side scoring, keeping answers hidden from the page, deleting related data safely (cascade), and responsive design.
24. **What is future scope?** Timer, random questions, categories, charts, email verification, cloud deployment.
