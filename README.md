# Exquizite

An adaptive quiz practice app. Upload a question bank as a plain-text `.quiz` file, answer timed multiple-choice questions that get harder or easier depending on how you're doing, and get a performance report at the end. A built-in creator studio lets you write and export your own quizzes.

Started as a college mini-project (Quiz Management System) and now being expanded into a fuller study platform.

<!-- Add screenshots to a docs/ folder and update these paths -->
![Home page](docs/home.png)
![Quiz in progress](docs/quiz.png)

## Features

- **Custom `.quiz` format**: write questions in plain text, with explanations and difficulty levels
- **Adaptive difficulty**: starts easy; a correct answer raises the difficulty, a wrong one lowers it
- **Timed questions**: the time limit scales with difficulty (15s / 30s / 45s)
- **Scoring**: +10 for a correct answer, -5 for a wrong answer or a timeout
- **Performance report**: accuracy, per-difficulty breakdown, average time, slowest questions, missed questions with explanations
- **Quiz Creator Studio**: build quizzes in the browser, with validation, then import/export `.quiz` files
- **Math support**: LaTeX in questions and options (`$...$` or `\( ... \)`) rendered with MathJax
- **Recent quizzes**: the last five quizzes are saved in the browser and can be reopened in one click
- **Attempt history**: every completed attempt is saved server-side to `quiz_results.json`

## Tech stack

- **Backend:** Python, FastAPI (requires Python 3.10+)
- **Frontend:** HTML, CSS, vanilla JavaScript (no framework)
- **Math rendering:** MathJax (loaded from a CDN)

## Getting started

```bash
git clone https://github.com/Saurdeveloper/exquizite.git
cd exquizite
pip install -r requirements.txt
python3 main.py
```

This starts the API at `http://127.0.0.1:8000` (interactive API docs at `/docs`).
Then open `index.html` in your browser, upload one of the sample quizzes from `examples/`, and start practicing.

An internet connection is needed for math rendering (MathJax loads from a CDN).

## Project structure

```
exquizite/
├── main.py          # FastAPI app: question bank, quiz session, scoring, reports, API routes
├── parser.py        # Parses and validates .quiz files
├── index.html       # Home page: upload a quiz, recent quizzes
├── quiz.html        # Quiz-taking page
├── creator.html     # Quiz Creator Studio
├── script.js        # Quiz page logic (timer, answers, results screen)
├── creator.js       # Creator logic (import, export, validation)
├── style.css        # Shared styles
├── examples/        # Sample .quiz files
└── requirements.txt
```

## The `.quiz` format

A quiz is a plain text file. Each question is a block of tagged sections, and blocks are separated by a line containing only `---`.

```
[QUESTION]
Which sorting algorithm has a worst-case time complexity of $O(n \log n)$ and is guaranteed to be stable?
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
Merge Sort consistently divides the array in half and merges sorted subarrays in $O(n)$ time.

---
```

Rules, enforced by the parser with clear error messages:
- `[QUESTION]`, `[OPTIONS]` (at least 2, all unique), and `[ANSWER]` are required
- `[ANSWER]` must exactly match one of the options
- `[DIFFICULTY]` is an integer from 1 to 3 (defaults to 1)
- `[EXPLANATION]` is optional and shown in the results screen
- Anything before the first tag is an error; the legacy `[IMAGE]` tag is ignored

## How it works

**Adaptive difficulty.** The session starts at difficulty 1. After each answer the current level moves up by one (correct) or down by one (wrong or timed out), clamped between 1 and 3. The next question is chosen at random from the unanswered questions whose difficulty is closest to the current level.

**API.** The frontend talks to a small REST API:

| Endpoint | Purpose |
| --- | --- |
| `POST /api/upload` | Upload and validate a `.quiz` file, start a new session |
| `GET /api/next-question` | Get the next question (answers are never sent to the client until submitted), or the final report |
| `POST /api/submit-answer` | Record an answer, update score and difficulty |
| `POST /api/reset` | Restart the current quiz |
| `GET /api/attempts` | List past attempts |

## Known limitations

These are the reasons for the roadmap below:

- The server keeps a single global quiz session, so it supports one user at a time
- Attempt history is a local JSON file, and recent quizzes live in browser localStorage
- No accounts, and no tests yet

## Roadmap

Planned expansion (not built yet):

- [ ] Database and user accounts, with per-user attempt history (replacing localStorage and the JSON file)
- [ ] Topic tags on questions and quizzes
- [ ] Performance dashboard: accuracy by topic and difficulty over time
- [ ] Timed exam mode
- [ ] Flashcards with spaced repetition
- [ ] Automated tests and a Docker setup

## About this project

Exquizite was built with AI assistance. I designed the features and made the design decisions (the `.quiz` format, adaptive difficulty, timing and scoring rules), and I'm continuing to develop it.

## License

[Choose one, e.g. MIT, and add a LICENSE file]
