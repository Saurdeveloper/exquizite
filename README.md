# Exquizite

Exquizite is an adaptive quiz practice application. Load a question bank in the plain-text `.quiz` format, answer timed multiple-choice questions, and review a performance report. The built-in Creator Studio lets you create, validate, import, and export quiz banks.

## Features

- **Custom `.quiz` format** with questions, options, answers, difficulty levels, and explanations
- **Adaptive difficulty** that adjusts after each answer
- **Timed questions** with limits based on difficulty (15, 30, or 45 seconds)
- **Scoring** of +10 for a correct answer and -5 for an incorrect answer or timeout
- **Performance reports** with accuracy, difficulty breakdowns, average response time, slowest questions, and answer review
- **Quiz Creator Studio** for authoring and validating question banks
- **Math rendering** through MathJax
- **Recent quizzes** saved in browser local storage
- **Attempt history** persisted by the backend in `quiz_results.json`

## Tech stack

- **Backend:** Python 3.10+, FastAPI, Uvicorn
- **Frontend:** HTML, CSS, and vanilla JavaScript
- **Math rendering:** MathJax 3 (CDN)

## Project structure

```text
exquizite/
├── backend/
│   ├── main.py          # FastAPI application, quiz session, scoring, reports, API
│   └── parser.py        # .quiz parser and validation
├── creator.html         # Quiz Creator Studio
├── creator.js           # Creator import, validation, and export
├── index.html           # Home page, upload, and quiz history
├── quiz.html            # Quiz-taking page
├── requirements.txt     # Python dependencies
├── script.js            # Quiz-taking interface and timer
├── style.css            # Shared styles
├── .gitignore
└── README.md
```

## Getting started

### 1. Set up the backend

Python 3.10 or newer is required.

```bash
git clone https://github.com/Saurdeveloper/exquizite.git
cd exquizite
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --app-dir backend --reload
```

The API runs at `http://127.0.0.1:8000`. FastAPI's interactive API documentation is available at `http://127.0.0.1:8000/docs`.

### 2. Open the frontend

With the backend running, open `index.html` in your browser. Upload a `.quiz` or `.txt` question bank to begin, or open the Creator Studio to make one.

MathJax is loaded from a CDN, so an internet connection is required for mathematical notation to render.

## The `.quiz` format

Each question is a block of tagged sections. Separate question blocks with a line containing only `---`.

```text
[QUESTION]
Which sorting algorithm is guaranteed to be stable?
[OPTIONS]
Quick Sort
Merge Sort
Heap Sort
Selection Sort
[ANSWER]
Merge Sort
[DIFFICULTY]
1
[EXPLANATION]
Merge Sort is stable when its merge step preserves the order of equal elements.
---
```

### Format rules

- `[QUESTION]`, `[OPTIONS]`, and `[ANSWER]` are required.
- Each question must have at least two unique options.
- The answer must exactly match one of the options.
- `[DIFFICULTY]` is an integer from 1 to 3 and defaults to 1.
- `[EXPLANATION]` is optional.
- The legacy `[IMAGE]` tag is ignored.

## How adaptive difficulty works

A session starts at difficulty 1. A correct answer raises the current difficulty by one; an incorrect answer or timeout lowers it by one. The value is clamped between 1 and 3.

The next question is selected randomly from the unanswered questions closest to the current difficulty. The time limit is 15 seconds per difficulty level.

## API overview

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/api/upload` | Validate a question bank and start a session |
| `GET` | `/api/next-question` | Retrieve the next question or final report |
| `POST` | `/api/submit-answer` | Submit an answer and update the session |
| `POST` | `/api/reset` | Restart the loaded quiz |
| `GET` | `/api/attempts` | Retrieve saved attempts |

Correct answers are not sent to the frontend when a question is first retrieved; they are returned after submission.

## Current limitations

- The backend uses one global in-memory quiz session, so it is intended for one active user at a time.
- Attempt history is stored in a local JSON file.
- Recent quiz files are stored in the browser's local storage.
- There is no account system or automated test suite yet.

## Roadmap

- [ ] Database-backed storage and user accounts
- [ ] Topic tags for questions and quizzes
- [ ] Performance dashboard with topic-level trends
- [ ] Timed exam mode
- [ ] Flashcards with spaced repetition
- [ ] Automated tests and Docker support

## About

Exquizite began as a college Quiz Management System mini-project and is being developed into a broader study platform. It was built with AI assistance; the project direction, feature decisions, and quiz format were designed by the author.
