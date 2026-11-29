# Pathwise — Smart Course Prerequisite Planner

Pathwise is a course-prerequisite planner. It stores a directed course graph, computes a valid learning order, and builds a prerequisite path for a chosen target course. A small FastAPI backend serves the existing HTML/CSS/JS frontend and stores accounts plus completed-course progress in SQLite.

## Live demo

https://pathwise-7ah6.onrender.com

Hosted as a free Render web service. The first request after idle time can take a short while to wake the instance. SQLite is stored on the instance filesystem and is reset on a new deploy.

## Stack

- Frontend: static HTML, CSS, and JavaScript (`frontend/`)
- Backend: FastAPI (`backend/main.py`, `backend/auth.py`, `backend/graph.py`)
- Database: SQLite (`backend/pathwise.db`, created on startup)

## Run locally

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Then open http://127.0.0.1:8000/

The frontend is served from the same origin as the API, so no separate static server is needed.

## Routes

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/` | Frontend home page |
| GET | `/login.html`, `/register.html` | Auth pages |
| GET | `/health` | Health check |
| GET | `/courses` | All courses |
| GET | `/roadmap` | Full learning order (Kahn's algorithm) |
| GET | `/graph` | Nodes, edges, and cycle flag |
| POST | `/plan` | Prerequisite path for `{ "target_course": "<id>" }` |
| POST | `/register` | Create an account |
| POST | `/login` | Log in and return the user record |
| GET | `/progress/{user_id}` | Load completed courses for a user |
| POST | `/progress/{user_id}` | Save `{ "completed_courses": ["id", ...] }` |

Logged-in progress is stored in SQLite. Guests keep progress in `localStorage` only.
