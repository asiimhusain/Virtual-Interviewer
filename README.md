# Virtual Interviewer

[![Python](https://img.shields.io/badge/Python-3.8+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-2.3.3-000?logo=flask)](https://flask.palletsprojects.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-DB-336791?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Deployed on Vercel](https://img.shields.io/badge/Deploy-Vercel-000?logo=vercel)](https://vercel.com/)

AI-assisted interview practice meets timed quizzes, real-time analytics, and admin tooling — all powered by a Flask backend and a lightweight JavaScript front-end.

---

## Table of Contents
- [Overview](#overview)
- [Feature Highlights](#feature-highlights)
- [Tech Stack](#tech-stack)
- [Architecture Overview](#architecture-overview)
- [API Surface](#api-surface)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Environment Variables](#environment-variables)
- [Local Development](#local-development)
- [Running Tests](#running-tests)
- [Data & Assets](#data--assets)
- [Deployment](#deployment)
- [License](#license)

---

## Overview
Virtual Interviewer is a full-stack practice platform that delivers role-based interview sessions and dataset-driven quizzes. Users can speak or type their answers, receive structured feedback and tone analysis, and review detailed histories. Admins can manage accounts, reset credentials, and inspect activity, while the system enforces session limits, timed questions, and cached question pools for resilience.

[Live InterviewBot](https://intervbot.vercel.app)

---

## Feature Highlights

### AI Interview Mode
- Draws from 10,300 local interview questions across 20 roles in `data/ai_questions.json`, filtered by role and difficulty. Database-backed history tracks which questions each account has seen, using the oldest questions again only when there are too few unseen ones.
- Per-question timers (Easy 60s, Medium 90s, Hard 120s) with automatic progression on timeout.
- Typed answers, live speech recognition (Web Speech API),.
- **Next** saves the current answer. Final **Submit** evaluates all saved answers with OpenRouter and displays scores, feedback, tone, and suggested answers from the question bank. Successfully scored answers are retained if a submission needs a retry.
- Saves results for authenticated users to support longitudinal progress tracking.

### Timed Quiz Mode
- Curated multiple-choice questions from `data/questions.json` with deduplication and role/difficulty filters.
- API-first retrieval with automatic fallback to the local dataset if the API is unavailable.
- Timed questions, direct submission, question-by-question review, and optional PDF exports (jsPDF and html2canvas).
- Saves quiz outcomes for logged-in users, contributing to analytics.

### Analytics & Dashboard
- Dashboard charts (Chart.js), detailed result tables, and transcript downloads.
- Continuous time-on-platform logging every 15 seconds for daily activity insights.

### Account & Identity
- Email/password authentication with bcrypt hashing and OTP verification.
- Password reset flow that emails a temporary password through SMTP.
- Optional Google and GitHub OAuth sign-in with auto-provisioning and avatar import.
- Profile management: bio, socials, location, and avatar uploads stored in the database.

### Admin Controls
- Dedicated admin-only sign-in at `/admin/login` and a protected console at `/admin/` with an overview and searchable user directory.
- User management: grant/revoke admin access, reset passwords, update profile data, delete accounts.
- Demo/test account exclusions for analytics and admin actions.

### UX & Safety
- Dark/light theming, animated CTA buttons, cursor effects, and accessible toast messaging.
- Session TTL enforcement, max active session limits, and cache-control hardening for protected pages.

---

## Tech Stack
- Backend: Flask, SQLAlchemy, Flask-Bcrypt, Authlib
- AI & NLP: OpenRouter API, TextBlob + NLTK
- Database: PostgreSQL (via DATABASE_URL); SQLite is supported if configured
- Frontend: Vanilla JavaScript, Chart.js, jsPDF, html2canvas
- Deployment: Vercel (@vercel/python)

---

## Architecture Overview

| Layer | Responsibilities | Key Files |
| --- | --- | --- |
| Backend (Flask) | HTTP routing, session/auth, SQLAlchemy models, admin blueprint, REST APIs, OTP, OAuth integration | app.py |
| Services | Local question selection, OpenRouter answer evaluation, legacy tone analysis, and dataset caching | services/api_service.py |
| Frontend JS | Interview & quiz controllers, timers, voice I/O, result rendering, dashboard interactivity | static/js/app.js, static/js/quiz.js, static/js/start.js |
| Styling | Core theme, quiz/interview layouts, admin UI, responsive adjustments | static/css/style.css, static/css/quiz.css, static/css/start.css, etc. |
| Templates | Landing/start flow, quiz shell, dashboard, admin panel, auth pages | templates/index.html, templates/dashboard.html, others |
| Data | PostgreSQL/SQLite database, cached question JSON, profile media blobs | `data/questions.json`, `data/ai_questions.json`, ProfileMedia table |
| Testing | Unittest suites for API helpers and Flask routes, with external services mocked | tests/test_api_service.py, tests/test_app.py |

---

## API Surface

| Endpoint | Method(s) | Description |
| --- | --- | --- |
| /api/start_interview | POST | Start an interview session, sample local questions, and return a session ID. |
| /api/submit_answer | POST | Save the current response. The final request evaluates all saved answers and returns the results. |
| /api/get_question/<session_id>/<int:index> | GET | Fetch a specific interview question from an active session. |
| /api/session/<session_id> | GET | Inspect session state (role, difficulty, progress). |
| /api/end_session/<session_id> | DELETE | End and clean up an interview session. |
| /api/questions | GET | Retrieve quiz questions filtered by role/difficulty, with deduplication metadata. |
| /questions.json | GET | Serve the raw quiz dataset for client-side fallback. |
| /api/save_quiz_result | POST | Persist quiz scores, selections, and duration for authenticated users. |
| /api/results | GET | Return the authenticated user’s interview & quiz history. |
| /api/results/<id> | DELETE | Remove a stored result (used for dashboard deletions). |
| /api/profile | GET/POST | Fetch or update profile metadata. |
| /api/profile_picture | POST/DELETE | Upload or remove profile avatars (validated & size-limited). |
| /api/profile_update | POST | Update extended profile details used by dashboard forms. |
| /api/change_password | POST | Change the current user’s password (bcrypt hashing). |
| /api/time_log | POST | Increment time-on-platform counters for the active user. |
| /api/time_stats | GET | Fetch recent time log series for charting. |

Auth, OTP, signup, password reset, and admin management endpoints are exposed via HTML routes rendered from app.py templates.

---

## Project Structure

```
Virtual-Interviewer/
├── app.py                     # Flask application entry point and route handlers
├── services/
│   └── api_service.py         # OpenRouter integration, dataset helpers, evaluation logic
├── static/
│   ├── css/                   # Core styling (start, quiz, admin, error pages, etc.)
│   ├── js/                    # Vanilla JS controllers for interviews, quizzes, start page
│   └── assets/                # Icons, ambient imagery, badges
├── templates/
│   ├── index.html             # Intro page, interview screen, quiz shell, and shared page layout
│   ├── dashboard.html         # Authenticated user dashboard
│   └── ...                    # Includes admin-panel.html
├── tests/
│   ├── test_api_service.py    # Unit tests for data selection and evaluation helpers
│   └── test_app.py            # Flask endpoint tests with extensive mocking
├── data/
│   ├── questions.json         # Quiz question bank
│   ├── ai_questions.json      # AI Interview question bank
│   └── users.db               # Optional local SQLite database
├── requirements.txt           # Python dependencies
└── vercel.json                # Vercel deployment configuration
```

---

## Getting Started

### Prerequisites
- Python 3.11 or 3.12 recommended for the pinned dependencies
- pip (bundled with modern Python)
- (Optional) A virtual environment tool such as venv or virtualenv

### Installation
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Configure the database
The application reads its database connection string from DATABASE_URL. To use SQLite locally, set it to the absolute path to `data/users.db`. For example, on Windows:

```
DATABASE_URL=sqlite:///C:/path/to/Virtual-Interviewer/data/users.db
```

### PostgreSQL on Supabase (Detailed Setup)
This project runs against PostgreSQL in production. If you are using Supabase, use the steps below to configure `DATABASE_URL`.

#### 1) Open your Supabase project connection settings
- Supabase Dashboard → Project Settings → Database.
- Copy the PostgreSQL connection string (pooled or direct).

#### 2) Build the DATABASE_URL
Use the SQLAlchemy-compatible PostgreSQL format with SSL enabled:

```
DATABASE_URL=postgresql://<user>:<password>@<host>:6543/<db_name>?sslmode=require
```

Notes:
- If your password contains special characters, URL-encode it.
- Keep `sslmode=require` for hosted Supabase Postgres.

#### 3) Apply the connection string
- Local development: put the value in `.env` and restart the app.
- Vercel deployment: set `DATABASE_URL` in Project → Settings → Environment Variables.

#### 4) First run / schema creation
When the app starts, SQLAlchemy creates this app's tables if they do not already exist (based on models in `app.py`).

#### 5) Validate connectivity
- Launch the app and sign up a user.
- Confirm rows appear in this app's tables in Supabase SQL Editor.

If you hit connection errors, verify the connection string, SSL setting, and that the database host/port are correct.

---

## Environment Variables

Create a .env file (loaded via python-dotenv) and provide the variables relevant to your deployment.

Where to add environment variables:
- Local development: add them to .env in the project root.
- Vercel deployment: Project → Settings → Environment Variables.
- Other hosts: add them to the platform’s environment configuration (never hardcode secrets).

| Variable | Required | Description |
| --- | --- | --- |
| SECRET_KEY | ✅ | Flask session secret; set to a strong random string. |
| DATABASE_URL | ✅ | SQLAlchemy database URL. For Supabase PostgreSQL use: postgresql://<user>:<password>@<host>:6543/<db_name>?sslmode=require |
| OPENROUTER_EVALUATION_API_KEY | Required for AI scoring | Primary key for interview evaluation through the OpenRouter Responses API, with a 350-token output limit per attempt. |
| OPENROUTER_EVALUATION_API_KEY2 | Optional | Secondary key for retrying interview answer evaluation. |
| OPENROUTER_EVALUATION_API_KEY3 | Optional | Third key for evaluation if the first two attempts produce no usable result. |
| OPENROUTER_BACKUP_MODEL | Optional | Model to use on the second evaluation attempt. |
| DEFAULT_ADMIN_USERID | Optional | Sign-in ID for the reserved admin account created on startup. |
| DEFAULT_ADMIN_PASSWORD | Optional | Password for the reserved admin account, applied on startup (at least 12 characters). |
| GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET | ⚙️ | Enable Google OAuth sign-in. |
| GITHUB_CLIENT_ID / GITHUB_CLIENT_SECRET | ⚙️ | Enable GitHub OAuth sign-in. |
| SMTP_EMAIL_ADDRESS / SMTP_APP_PASSWORD | ⚙️ | Gmail SMTP credentials for OTP + reset-password emails. |
| SESSION_TTL_SECONDS | ⛭ | Interview recovery window after the last saved response (default 1800 seconds, minimum 300). |
| MAX_ACTIVE_SESSIONS | ⛭ | Limits active interviews in the database (default 200). |
| MAX_SESSION_QUESTIONS | Optional | Interview question limit (default 10, maximum 25). |
| PROFILE_UPLOAD_MAX_MB | ⛭ | Max avatar upload size in MB (default 5). |
| OTP_MAX_ATTEMPTS | ⛭ | Maximum OTP verification attempts (default 5). |
| DEMO_USER_EMAILS / TEST_USER_EMAIL_PATTERNS | ⛭ | Comma-separated allowlists used to exclude demo/test accounts from analytics. |

Values marked ⚙️ are optional but unlock functionality; ⛭ denotes operational tunables.

---

## Local Development

```powershell
# Install dependencies, including the local WSGI server
python -m pip install -r requirements.txt

# Ensure environment variables are loaded (via .env) then run
python app.py

# The server listens on http://127.0.0.1:5000 by default.
# HOST and PORT can override the bind address and port.
```

- Visiting / opens the start page where you can launch interviews or quizzes.
- Auth routes (/login, /signup, /verify-otp) deliver OTP-guarded forms and OAuth entry points.
- Authenticated users can access /dashboard for analytics.
- The intro page?s Admin icon opens `/admin/login`. Use your configured admin ID and password to reach the console.

---

## Running Tests

The repository ships with unittest suites that rely on extensive mocking of external services, so they can be executed without live API keys:

```powershell
python -m unittest discover -s tests -p "*.py"
```

---

## Data & Assets
- `data/questions.json` contains the curated quiz dataset.
- `data/ai_questions.json` contains open-ended interview questions and suggested answers stored as `correct_answer`. Interview questions are selected locally without an API key.
- Profile media: stored as BLOBs in the database and served via /media/profile/<user_id>.
- Time logs: recorded per day per user, enabling streak analytics and aggregated charts.

Edit the source stylesheets in `static/css/`. After changing a stylesheet included in a bundle, run `python scripts/bundle_css.py` and include the regenerated files in the same change. `python scripts/bundle_css.py --check` verifies that the committed bundles are current. The bundles preserve the original rule order and are served as static files.

---

## Deployment
- Vercel publishes `static/` as static build output and routes application requests to `app.py`. Check that CSS and JavaScript resolve directly in a preview deployment. Their URLs include a content version.
- Restart the local server after editing assets when running outside Flask debug mode so it refreshes asset versions.
- Active interviews and submitted responses are stored in the database. The same browser tab can resume after a reload. Use the same database and a stable `SECRET_KEY` across server processes for signed-in recovery.
- Persistent storage: configure DATABASE_URL for a managed Postgres instance in production.
- For a provisioned database, set `SKIP_DATABASE_INIT=1` to avoid schema checks and admin seeding at every process start. Before enabling it on an installation, run `python -m flask --app app init-db` with the intended database configuration. Run that command again when provisioning a fresh database or changing the seeded admin.
- Existing databases can add the result-history index with `python -m flask --app app index-results`. PostgreSQL builds it concurrently. New databases receive the index at table creation.
- Check that the Vercel function region is close to the database region and that the deployment uses a supported Python version. Local and production runtime versions can differ.

---

## License
No license file is bundled with this repository. Please contact the project owner for licensing details.

---

Author: [Asim Husain](https://www.asimhusain.dev)
