import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from parser import QuestionBankFormatError, parse_exam, parse_question_bank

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
        }
        if include_answer:
            data["answer"] = self.answer
            data["explanation"] = self.explanation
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

    def save(self, report: dict, quiz_name: str, attempt_type: str = "quiz"):
        attempts = self.read_all()
        attempts.append({"quiz_name": quiz_name, "attempt_type": attempt_type, **report})
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(attempts, indent=2, ensure_ascii=False), encoding="utf-8")


class AnswerSubmission(BaseModel):
    question_id: int
    selected_answer: str | None = None
    time_taken: float = Field(default=0, ge=0)




class ExamSection:
    """An ordered exam section containing at least one question."""

    def __init__(self, section_id: str, name: str, questions: list[Question],
                 randomize_questions: bool = True):
        self.id = section_id
        self.name = name
        self.questions = questions
        self.randomize_questions = randomize_questions


class Exam:
    """Examination structure; section order is preserved."""

    def __init__(self, name: str, time_limit: int, sections: list[ExamSection]):
        self.name = name
        self.time_limit = time_limit
        self.sections = sections


class ExamSession:
    """Timed exam attempt with revisitable answers and deferred feedback."""

    def __init__(self, exam: Exam):
        self.exam = exam
        self.question_by_id = {
            question.id: question
            for section in exam.sections
            for question in section.questions
        }
        self.question_order = []
        for section in exam.sections:
            questions = list(section.questions)
            if section.randomize_questions:
                random.shuffle(questions)
            self.question_order.append({
                "id": section.id,
                "name": section.name,
                "questions": [question.id for question in questions],
            })
        self.answers: dict[int, str | None] = {}
        self.started_at = datetime.now(timezone.utc)
        self.deadline = self.started_at + timedelta(seconds=exam.time_limit)
        self.submitted = False
        self.report = None

    def remaining_seconds(self) -> int:
        return max(0, int((self.deadline - datetime.now(timezone.utc)).total_seconds()))

    def save_answer(self, question_id: int, selected_answer: str | None) -> None:
        if self.submitted:
            raise ValueError("This examination has already been submitted.")
        if self.remaining_seconds() <= 0:
            raise TimeoutError("The examination time has expired.")
        question = self.question_by_id.get(question_id)
        if question is None:
            raise KeyError(question_id)
        if selected_answer is not None and selected_answer not in question.options:
            raise ValueError("Selected answer is not one of the available options.")
        self.answers[question_id] = selected_answer

    def generate_report(self) -> dict:
        history = []
        correct = 0
        for section in self.question_order:
            for question_id in section["questions"]:
                question = self.question_by_id[question_id]
                selected = self.answers.get(question_id)
                is_correct = selected == question.answer
                correct += int(is_correct)
                history.append({
                    "section": section["name"],
                    "question_id": question.id,
                    "question": question.question,
                    "selected_answer": selected if selected is not None else "Unanswered",
                    "correct_answer": question.answer,
                    "is_correct": is_correct,
                    "explanation": question.explanation or "No explanation provided.",
                })
        total = len(history)
        return {
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "total_questions": total,
            "answered": sum(answer is not None for answer in self.answers.values()),
            "correct": correct,
            "incorrect": total - correct,
            "accuracy": round(correct / total * 100, 2) if total else 0.0,
            "time_limit": self.exam.time_limit,
            "history": history,
        }

    def submit(self) -> dict:
        if self.report is None:
            self.report = self.generate_report()
            self.submitted = True
        return self.report


class ExamAnswerSubmission(BaseModel):
    question_id: int
    selected_answer: str | None = None



session = QuizSession()
exam_session: ExamSession | None = None
current_exam_name = "Untitled exam"
results_file = ResultsFile()
current_quiz_name = "Untitled quiz"


@app.post("/api/upload")
async def upload_quiz(file: UploadFile = File(...)):
    global current_quiz_name
    filename = file.filename or "question_bank.json"
    if not filename.lower().endswith(".json"):
        raise HTTPException(status_code=400, detail="Invalid file type. Upload a .json question bank.")
    try:
        content = (await file.read()).decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="File must be UTF-8 encoded.")
    try:
        metadata, question_data = parse_question_bank(content)
        questions = [Question.from_dict(item) for item in question_data]
    except QuestionBankFormatError as error:
        raise HTTPException(status_code=422, detail=str(error))
    session.load_questions(questions)
    current_quiz_name = metadata.get("title") or filename
    return {"status": "success", "filename": filename, "title": current_quiz_name,
            "total_questions": len(session.question_bank)}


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



@app.post("/api/exam/upload")
async def upload_exam(file: UploadFile = File(...)):
    global exam_session, current_exam_name
    filename = file.filename or "exam.json"
    if not filename.lower().endswith(".json"):
        raise HTTPException(status_code=400, detail="Invalid file type. Upload a .json exam.")
    try:
        content = (await file.read()).decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="File must be UTF-8 encoded.")
    try:
        metadata, time_limit, raw_sections = parse_exam(content)
        sections = [
            ExamSection(
                section["id"], section["name"],
                [Question.from_dict(item) for item in section["questions"]],
                section["randomize_questions"],
            )
            for section in raw_sections
        ]
    except QuestionBankFormatError as error:
        raise HTTPException(status_code=422, detail=str(error))
    current_exam_name = metadata.get("title") or filename
    exam_session = ExamSession(Exam(current_exam_name, time_limit, sections))
    return {
        "status": "success",
        "title": current_exam_name,
        "time_limit": time_limit,
        "total_questions": len(exam_session.question_by_id),
        "sections": [{"id": section.id, "name": section.name,
                      "question_count": len(section.questions)} for section in sections],
    }


@app.get("/api/exam/state")
async def get_exam_state():
    if exam_session is None:
        raise HTTPException(status_code=400, detail="No exam loaded.")
    if exam_session.submitted:
        return {"submitted": True, "report": exam_session.report}
    if exam_session.remaining_seconds() <= 0:
        report = exam_session.submit()
        results_file.save(report, current_exam_name, "exam")
        return {"submitted": True, "expired": True, "report": report}

    sections = []
    for section_order in exam_session.question_order:
        questions = []
        for question_id in section_order["questions"]:
            question = exam_session.question_by_id[question_id]
            questions.append({
                **question.to_dict(include_answer=False),
                "selected_answer": exam_session.answers.get(question_id),
                "answered": question_id in exam_session.answers,
            })
        sections.append({"id": section_order["id"], "name": section_order["name"],
                         "questions": questions})
    return {
        "submitted": False,
        "title": exam_session.exam.name,
        "time_limit": exam_session.exam.time_limit,
        "remaining_seconds": exam_session.remaining_seconds(),
        "sections": sections,
    }


@app.post("/api/exam/answer")
async def save_exam_answer(submission: ExamAnswerSubmission):
    if exam_session is None:
        raise HTTPException(status_code=400, detail="No exam loaded.")
    try:
        exam_session.save_answer(submission.question_id, submission.selected_answer)
    except KeyError:
        raise HTTPException(status_code=404, detail="Unknown question id.")
    except TimeoutError as error:
        report = exam_session.submit()
        results_file.save(report, current_exam_name, "exam")
        raise HTTPException(status_code=409, detail=str(error))
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))
    return {"status": "saved", "answered": len(exam_session.answers)}


@app.post("/api/exam/submit")
async def submit_exam():
    if exam_session is None:
        raise HTTPException(status_code=400, detail="No exam loaded.")
    if not exam_session.submitted:
        report = exam_session.submit()
        results_file.save(report, current_exam_name, "exam")
    return {"status": "submitted", "report": exam_session.report}



@app.get("/api/attempts")
async def get_attempts():
    return {"attempts": list(reversed(results_file.read_all()))}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
