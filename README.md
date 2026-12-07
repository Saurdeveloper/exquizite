# Exquizite

A quiz practice app that adapts to how you're doing. Load a quiz from a simple `.quiz` text file, answer timed questions, and get a performance report at the end. A built-in creator page lets you write your own quizzes.

Started as a college mini-project (Quiz Management System) and now being expanded into a fuller study platform.

<!-- Replace with a real screenshot or GIF: put images in a /docs folder -->
![Exquizite quiz page](docs/quiz.png)

## Features

- **Custom `.quiz` file format**: write questions in plain text and load them straight into the app
- **Adaptive difficulty**: question difficulty adjusts based on your answers
- **Timed questions**: the time limit scales with difficulty (15s / 30s / 45s)
- **Scoring and performance report** at the end of each quiz
- **Quiz creator page** for building quizzes in the browser
- **Math support** with MathJax, so formulas render properly
- **Recent quizzes** on the home page, so you can reopen a quiz quickly

## Tech stack

- **Backend:** Python, FastAPI
- **Frontend:** HTML, CSS, vanilla JavaScript (no framework)
- **Math rendering:** MathJax

## Getting started

```bash
git clone https://github.com/Saurdeveloper/exquizite.git
cd exquizite
pip install -r requirements.txt
uvicorn main:app --reload
```

Then open `http://127.0.0.1:8000` in your browser.

## Project structure

```
exquizite/
├── main.py          # FastAPI app and routes
├── parser.py        # Parses .quiz files into questions
├── index.html       # Home page
├── quiz.html        # Quiz-taking page
├── creator.html     # Quiz creator page
├── script.js        # Frontend logic for the quiz pages
├── creator.js       # Frontend logic for the creator
└── style.css        # Shared styles
```

## The `.quiz` format

Quizzes are plain text files that `parser.py` reads into questions with answers and difficulty levels.

```
[Paste a short, real example from one of your .quiz files here]
```

A full description of the format will live in `docs/quiz-format.md`.

## How adaptive difficulty works

[Two or three sentences in your own words: what counts as a correct/incorrect streak, how the next difficulty level is chosen, and what the levels are.]

## Roadmap

Planned expansion (not built yet):

- [ ] Database and user accounts (replacing browser localStorage), with attempt history
- [ ] Topic tags on questions and quizzes
- [ ] Performance dashboard: accuracy by topic and difficulty over time
- [ ] Timed exam mode
- [ ] Flashcards with spaced repetition
- [ ] Tests and Docker setup
