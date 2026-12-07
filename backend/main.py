import json
import random
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from parser import QuizFormatError, parse_quiz_content

MIN_DIFFICULTY, MAX_DIFFICULTY = 1, 3
POINTS_CORRECT, POINTS_WRONG = 10, -5
RESULTS_FILE = Path(__file__).with_name("quiz_results.json")

app = FastAPI(title="Exquizite Adaptive API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class Question:
    """One question, including its answer key and metadata."""

    def __init__(self, question_id: int, question: str, options: list[str],
                 answer: str, difficulty: int = MIN_DIFFICULTY,
                 has_math: bool = False, explanation: str = ""):
        self.id = question_id
        self.question = question
        self.options = options
        self.answer = answer
        self.difficulty = difficulty
        self.has_math = has_math
        self.explanation = explanation

    @classmethod
    def from_dict(cls, data: dict) -> "Question":
        return cls(
            data["id"], data["question"], data["options"], data["answer"],
            data.get("difficulty", MIN_DIFFICULTY), data.get("has_math", False),
            data.get("explanation", ""),
        )

    def to_dict(self, include_answer: bool = True) -> dict:
        data = {
            "id": self.id, "question": self.question, "options": self.options,
            "difficulty": self.difficulty, "has_math": self.has_math,
            "explanation": self.explanation,
        }
        if include_answer:
            data["answer"] = self.answer
        return data


class QuestionBank:
    """Owns the collection of questions loaded for a quiz."""

    def __init__(self, questions: list[Question] | None = None):
        self.questions = questions or []
        self.by_id = {question.id: question for question in self.questions}

    def load(self, question_data: list[dict]):
        self.questions = [Question.from_dict(item) for item in question_data]
        self.by_id = {question.id: question for question in self.questions}

    def get(self, question_id: int) -> Question | None:
        return self.by_id.get(question_id)

    def __len__(self) -> int:
        return len(self.questions)


class QuizParser:
    """Converts the project's .quiz text format into Question objects."""

    @staticmethod
    def parse(content: str) -> list[Question]:
        parsed_data = parse_quiz_content(content)
        return [Question.from_dict(item) for item in parsed_data]


class PerformanceReport:
    """Calculates statistics from a completed QuizSession."""

    def __init__(self, session: "QuizSession"):
        self.session = session

    def generate(self) -> dict:
        history = self.session.history
        total = len(history)
        correct = sum(item["is_correct"] for item in history)
        difficulty_stats = {}
        for level in range(MIN_DIFFICULTY, MAX_DIFFICULTY + 1):
            group = [item for item in history if item["difficulty"] == level]
            group_correct = sum(item["is_correct"] for item in group)
            difficulty_stats[str(level)] = {
                "attempted": len(group),
                "correct": group_correct,
                "accuracy": round(group_correct / len(group) * 100, 2) if group else 0.0,
            }

        slowest = sorted(history, key=lambda item: item["time_taken"], reverse=True)[:3]
        missed = [item for item in history if not item["is_correct"]]
        return {
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "total_questions": total,
            "correct": correct,
            "incorrect": total - correct,
            "accuracy": round(correct / total * 100, 2) if total else 0.0,
            "score": self.session.score,
            "average_time": round(sum(x["time_taken"] for x in history) / total, 2) if total else 0.0,
            "difficulty_stats": difficulty_stats,
            "slowest_questions": slowest,
            "missed_questions": missed,
            "history": history,
        }


class QuizSession:
    """Controls question selection, answer history, scoring and adaptive difficulty."""

    def __init__(self, question_bank: QuestionBank | None = None):
        self.question_bank = question_bank or QuestionBank()
        self.restart()

    def load_questions(self, questions: list[Question]):
        self.question_bank = QuestionBank(questions)
        self.restart()

    def restart(self):
        self.answered_ids: set[int] = set()
        self.current_difficulty = MIN_DIFFICULTY
        self.score = 0
        self.history: list[dict] = []
        self.attempt_saved = False

    @property
    def remaining_questions(self) -> list[Question]:
        return [q for q in self.question_bank.questions if q.id not in self.answered_ids]

    def get_next_question(self) -> Question | None:
        remaining = self.remaining_questions
        if not remaining:
            return None
        distance = min(abs(q.difficulty - self.current_difficulty) for q in remaining)
        candidates = [q for q in remaining if abs(q.difficulty - self.current_difficulty) == distance]
        return random.choice(candidates)

    def record_answer(self, question_id: int, selected_answer: str | None,
                      time_taken: float) -> dict:
        question = self.question_bank.get(question_id)
        if question is None:
            raise KeyError(question_id)
        if question_id in self.answered_ids:
            raise ValueError("This question has already been answered.")
        if selected_answer is not None and selected_answer not in question.options:
            raise ValueError("Selected answer is not one of the available options.")

        is_correct = selected_answer == question.answer
        earned = POINTS_CORRECT if is_correct else POINTS_WRONG
        self.score += earned
        self.answered_ids.add(question_id)
        self.current_difficulty = max(
            MIN_DIFFICULTY,
            min(MAX_DIFFICULTY, self.current_difficulty + (1 if is_correct else -1)),
        )
        entry = {
            "question_id": question.id,
            "question": question.question,
            "difficulty": question.difficulty,
            "selected_answer": selected_answer if selected_answer is not None else "Timed Out",
            "correct_answer": question.answer,
            "is_correct": is_correct,
            "points": earned,
            "time_taken": round(max(0.0, time_taken), 2),
            "explanation": question.explanation or "No explanation provided.",
        }
        self.history.append(entry)
        return entry

    def performance_report(self) -> dict:
        return PerformanceReport(self).generate()


class ResultsFile:
    """Persists completed quiz attempts as a JSON list on the server."""

    def __init__(self, path: Path = RESULTS_FILE):
        self.path = path

    def read_all(self) -> list[dict]:
        if not self.path.exists():
            return []
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []

    def save(self, report: dict, quiz_name: str):
        attempts = self.read_all()
        attempts.append({"quiz_name": quiz_name, **report})
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(attempts, indent=2, ensure_ascii=False), encoding="utf-8")


class AnswerSubmission(BaseModel):
    question_id: int
    selected_answer: str | None = None
    time_taken: float = Field(default=0, ge=0)


session = QuizSession()
results_file = ResultsFile()
current_quiz_name = "Untitled quiz"


@app.post("/api/upload")
async def upload_quiz(file: UploadFile = File(...)):
    global current_quiz_name
    filename = file.filename or "quiz.quiz"
    if not filename.lower().endswith((".quiz", ".txt")):
        raise HTTPException(status_code=400, detail="Invalid file type. Use .quiz or .txt.")
    try:
        content = (await file.read()).decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="File must be UTF-8 text.")
    try:
        questions = QuizParser.parse(content)
    except QuizFormatError as error:
        raise HTTPException(status_code=422, detail=str(error))
    session.load_questions(questions)
    current_quiz_name = filename
    return {"status": "success", "filename": filename, "total_questions": len(session.question_bank)}


@app.get("/api/next-question")
async def get_next_question():
    if not len(session.question_bank):
        raise HTTPException(status_code=400, detail="No quiz loaded.")
    question = session.get_next_question()
    if question is None:
        if not session.attempt_saved:
            report = session.performance_report()
            results_file.save(report, current_quiz_name)
            session.attempt_saved = True
        return {"completed": True, "report": session.performance_report()}
    return {
        "completed": False,
        "question": question.to_dict(include_answer=False),
        "current_difficulty": session.current_difficulty,
        "remaining_count": len(session.remaining_questions),
    }


@app.post("/api/submit-answer")
async def submit_answer(submission: AnswerSubmission):
    try:
        entry = session.record_answer(
            submission.question_id, submission.selected_answer, submission.time_taken
        )
    except KeyError:
        raise HTTPException(status_code=404, detail="Unknown question id.")
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))
    return {
        "status": "updated", "is_correct": entry["is_correct"],
        "correct_answer": entry["correct_answer"],
        "score": session.score, "next_difficulty": session.current_difficulty,
    }


@app.post("/api/reset")
async def reset_session():
    if not len(session.question_bank):
        raise HTTPException(status_code=400, detail="No quiz loaded.")
    session.restart()
    return {"status": "reset"}


@app.get("/api/attempts")
async def get_attempts():
    return {"attempts": list(reversed(results_file.read_all()))}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
