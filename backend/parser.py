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



def parse_exam(file_content: str) -> tuple[dict, int, list[dict]]:
    """Validate a versioned exam document and return metadata, duration, and ordered sections."""
    try:
        data = json.loads(file_content)
    except json.JSONDecodeError as error:
        raise QuestionBankFormatError(
            f"Invalid JSON at line {error.lineno}, column {error.colno}: {error.msg}."
        ) from error

    if not isinstance(data, dict):
        raise QuestionBankFormatError("The file must contain a JSON object.")
    if data.get("version") != 1 or data.get("type") != "exam":
        raise QuestionBankFormatError('Expected a version 1 file with type "exam".')

    metadata = data.get("metadata", {})
    if not isinstance(metadata, dict):
        raise QuestionBankFormatError('"metadata" must be a JSON object.')
    for field in ("title", "description"):
        if field in metadata and not isinstance(metadata[field], str):
            raise QuestionBankFormatError(f'"metadata.{field}" must be a string.')

    time_limit = data.get("time_limit")
    if isinstance(time_limit, bool) or not isinstance(time_limit, int) or time_limit <= 0:
        raise QuestionBankFormatError('"time_limit" must be a positive integer number of seconds.')

    raw_sections = data.get("sections")
    if not isinstance(raw_sections, list) or not raw_sections:
        raise QuestionBankFormatError('"sections" must be a non-empty array.')

    sections = []
    seen_section_ids = set()
    next_question_id = 1
    for section_index, raw_section in enumerate(raw_sections, start=1):
        label = f"Section {section_index}"
        if not isinstance(raw_section, dict):
            raise QuestionBankFormatError(f"{label} must be a JSON object.")
        section_id = raw_section.get("id", f"section_{section_index}")
        name = raw_section.get("name")
        randomize = raw_section.get("randomize_questions", True)
        if not isinstance(section_id, str) or not section_id.strip():
            raise QuestionBankFormatError(f"{label}: 'id' must be a non-empty string.")
        if section_id in seen_section_ids:
            raise QuestionBankFormatError(f"{label}: duplicate section id '{section_id}'.")
        seen_section_ids.add(section_id)
        if not isinstance(name, str) or not name.strip():
            raise QuestionBankFormatError(f"{label}: 'name' must be a non-empty string.")
        if not isinstance(randomize, bool):
            raise QuestionBankFormatError(f"{label}: 'randomize_questions' must be a boolean.")

        raw_questions = raw_section.get("questions")
        if not isinstance(raw_questions, list) or not raw_questions:
            raise QuestionBankFormatError(f"{label}: each section must contain at least one question.")

        bank = {"version": 1, "type": "question_bank", "metadata": {}, "questions": raw_questions}
        _, questions = parse_question_bank(json.dumps(bank, ensure_ascii=False))
        for question in questions:
            question["id"] = next_question_id
            next_question_id += 1

        sections.append({
            "id": section_id,
            "name": name.strip(),
            "randomize_questions": randomize,
            "questions": questions,
        })

    return metadata, time_limit, sections
