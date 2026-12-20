import json
import re


class QuestionBankFormatError(Exception):
    """Raised when a JSON question bank violates the expected schema."""


MIN_DIFFICULTY, MAX_DIFFICULTY = 1, 3

MATH_PATTERNS = [
    re.compile(p, re.DOTALL)
    for p in (
        r"\$.*?\$",
        r"\\\(.*?\\\)",
        r"\\\[.*?\\\]",
        r"\\begin\{.*?\}",
    )
]


def contains_math(text: str) -> bool:
    """Detect LaTeX math delimiters."""
    return any(pattern.search(text) for pattern in MATH_PATTERNS)


def parse_question_bank(file_content: str) -> tuple[dict, list[dict]]:
    """Validate a versioned JSON question bank and return metadata and questions."""
    try:
        data = json.loads(file_content)
    except json.JSONDecodeError as error:
        raise QuestionBankFormatError(
            f"Invalid JSON at line {error.lineno}, column {error.colno}: {error.msg}."
        ) from error

    if not isinstance(data, dict):
        raise QuestionBankFormatError("The file must contain a JSON object.")
    if data.get("version") != 1:
        raise QuestionBankFormatError("Unsupported or missing question-bank version. Expected version 1.")
    if data.get("type") != "question_bank":
        raise QuestionBankFormatError('The file type must be "question_bank".')

    metadata = data.get("metadata", {})
    if not isinstance(metadata, dict):
        raise QuestionBankFormatError('"metadata" must be a JSON object.')
    for field in ("title", "description"):
        if field in metadata and not isinstance(metadata[field], str):
            raise QuestionBankFormatError(f'"metadata.{field}" must be a string.')

    raw_questions = data.get("questions")
    if not isinstance(raw_questions, list) or not raw_questions:
        raise QuestionBankFormatError('"questions" must be a non-empty array.')

    questions = []
    for idx, raw in enumerate(raw_questions, start=1):
        label = f"Question {idx}"
        if not isinstance(raw, dict):
            raise QuestionBankFormatError(f"{label} must be a JSON object.")

        question = raw.get("question")
        options = raw.get("options")
        answer = raw.get("answer")
        difficulty = raw.get("difficulty", MIN_DIFFICULTY)
        explanation = raw.get("explanation", "")

        if not isinstance(question, str) or not question.strip():
            raise QuestionBankFormatError(f"{label}: 'question' must be a non-empty string.")
        if not isinstance(options, list) or len(options) < 2:
            raise QuestionBankFormatError(f"{label}: 'options' must be an array with at least two entries.")
        if any(not isinstance(option, str) or not option.strip() for option in options):
            raise QuestionBankFormatError(f"{label}: every option must be a non-empty string.")
        options = [option.strip() for option in options]
        if len(set(options)) != len(options):
            raise QuestionBankFormatError(f"{label}: options must be unique.")
        if not isinstance(answer, str) or answer not in options:
            raise QuestionBankFormatError(f"{label}: 'answer' must exactly match one of the options.")
        if isinstance(difficulty, bool) or not isinstance(difficulty, int) or not MIN_DIFFICULTY <= difficulty <= MAX_DIFFICULTY:
            raise QuestionBankFormatError(
                f"{label}: 'difficulty' must be an integer between {MIN_DIFFICULTY} and {MAX_DIFFICULTY}."
            )
        if not isinstance(explanation, str):
            raise QuestionBankFormatError(f"{label}: 'explanation' must be a string.")

        questions.append({
            "id": idx,
            "question": question.strip(),
            "options": options,
            "answer": answer,
            "difficulty": difficulty,
            "has_math": contains_math(question + " " + " ".join(options)),
            "explanation": explanation.strip(),
        })

    return metadata, questions
