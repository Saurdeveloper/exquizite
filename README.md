# Exquizite

Exquizite is a study platform built around question banks. Load a JSON question bank, practise timed multiple-choice questions, and review a performance report. The built-in Creator Studio lets you author, validate, import, and export question banks.

## Features

- **Versioned JSON question banks** with questions, options, answers, difficulty levels, and explanations
- **Adaptive difficulty** that adjusts after each answer
- **Timed questions** with limits based on difficulty (15, 30, or 45 seconds)
- **Scoring** of +10 for a correct answer and -5 for an incorrect answer or timeout
- **Performance reports** with accuracy, difficulty breakdowns, average response time, slowest questions, and answer review
- **Quiz Creator Studio** for authoring and validating question banks
- **Math rendering** through MathJax
- **Recent question banks** saved in browser local storage
- **Attempt history** persisted by the backend in \`quiz_results.json\`

## Tech stack

- **Backend:** Python 3.10+, FastAPI, Uvicorn
- **Frontend:** HTML, CSS, and vanilla JavaScript
- **Math rendering:** MathJax 3 (CDN)

## Project structure

\`\`\`text
exquizite/
├── backend/
│   ├── main.py          # FastAPI application, quiz session, scoring, reports, API
│   └── parser.py        # JSON question-bank validation
├── creator.html         # Quiz Creator Studio
├── creator.js           # Creator import, validation, and export
├── index.html           # Home page, upload, and recent question banks
├── quiz.html            # Quiz-taking page
├── requirements.txt     # Python dependencies
├── script.js            # Quiz-taking interface and timer
├── style.css            # Shared styles
├── .gitignore
└── README.md
\`\`\`

## Getting started

### 1. Set up the backend

Python 3.10 or newer is required.

\`\`\`bash
git clone https://github.com/Saurdeveloper/exquizite.git
cd exquizite
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --app-dir backend --reload
\`\`\`

The API runs at \`http://127.0.0.1:8000\`. FastAPI's interactive API documentation is available at \`http://127.0.0.1:8000/docs\`.

### 2. Open the frontend

With the backend running, open \`index.html\` in your browser. Upload a \`.json\` question bank to begin, or open the Creator Studio to create one.

MathJax is loaded from a CDN, so an internet connection is required for mathematical notation to render.

## JSON question-bank format

Question banks use UTF-8 JSON. The top-level \`version\` and \`type\` fields identify the schema; \`metadata\` holds descriptive information, and \`questions\` contains the question entries.

\`\`\`json
{
  "version": 1,
  "type": "question_bank",
  "metadata": {
    "title": "Data Structures",
    "description": "Practice questions for data structures."
  },
  "questions": [
    {
      "question": "Which data structure uses FIFO?",
      "options": [
        "Stack",
        "Queue",
        "Tree",
        "Graph"
      ],
      "answer": "Queue",
      "difficulty": 1,
      "explanation": "Queues follow First In, First Out."
    }
  ]
}
\`\`\`

### Format rules

- \`version\` must be \`1\`.
- \`type\` must be \`"question_bank"\`.
- \`metadata\` is an optional JSON object.
- \`questions\` must be a non-empty array.
- Each question requires a non-empty \`question\), at least two unique non-empty strings in \`options\`, and an \`answer\` that exactly matches one option.
- \`difficulty\` is an integer from 1 to 3 and defaults to 1.
- \`explanation\` is an optional string.
- Question IDs are assigned by the application when the file is loaded.

## How adaptive difficulty works

A session starts at difficulty 1. A correct answer raises the current difficulty by one; an incorrect answer or timeout lowers it by one. The value is clamped between 1 and 3.

The next question is selected randomly from the unanswered questions closest to the current difficulty. The time limit is 15 seconds per difficulty level.

## API overview

| Method | Endpoint | Purpose |
| --- | --- | --- |
| \`POST\` | \`/api/upload\` | Validate a JSON question bank and start a session |
| \`GET\` | \`/api/next-question\` | Retrieve the next question or final report |
| \`POST\` | \`/api/submit-answer\` | Submit an answer and update the session |
| \`POST\` | \`/api/reset\` | Restart the loaded quiz |
| \`GET\` | \`/api/attempts\` | Retrieve saved attempts |

Correct answers are not sent to the frontend when a question is first retrieved; they are returned after submission.

## Current limitations

- The backend uses one global in-memory quiz session, so it is intended for one active user at a time.
- Attempt history is stored in a local JSON file.
- Recent question-bank files are stored in the browser's local storage.
- There is no account system or automated test suite yet.

## Roadmap

- [ ] Database-backed storage and user accounts
- [ ] Topic tags for questions and question banks
- [ ] Performance dashboard with topic-level trends
- [ ] Timed exam mode
- [ ] Flashcards with spaced repetition
- [ ] Automated tests and Docker support

## About

Exquizite began as a college Quiz Management System mini-project and is being developed into a broader study platform. It was built with AI assistance; the project direction and feature decisions were designed by the author.
