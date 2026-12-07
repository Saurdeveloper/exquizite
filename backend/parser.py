import re


class QuizFormatError(Exception):
    """Raised when a .quiz file violates the expected syntax or schema."""


VALID_TAGS = {"QUESTION", "OPTIONS", "ANSWER", "DIFFICULTY", "EXPLANATION"}
# Legacy tags: recognised so their content is skipped instead of leaking into another section.
IGNORED_TAGS = {"IMAGE"}
MIN_DIFFICULTY, MAX_DIFFICULTY = 1, 3

# A separator is a line containing only '---' (so '---' inside text is safe).
BLOCK_SEPARATOR = re.compile(r"^[ \t]*---[ \t]*$", re.MULTILINE)
TAG_LINE = re.compile(r"^\[([A-Za-z]+)\]$")

MATH_PATTERNS = [
    re.compile(p, re.DOTALL)
    for p in (
        r"\$.*?\$",         # $...$ and $$...$$
        r"\\\(.*?\\\)",     # \( ... \)
        r"\\\[.*?\\\]",     # \[ ... \]
        r"\\begin\{.*?\}",  # \begin{equation}
    )
]


def contains_math(text: str) -> bool:
    """Detects LaTeX math delimiters."""
    return any(p.search(text) for p in MATH_PATTERNS)


def _parse_block(idx: int, raw_block: str) -> dict:
    q = {
        "id": idx,
        "question": "",
        "options": [],
        "answer": "",
        "difficulty": MIN_DIFFICULTY,
        "has_math": False,
        "explanation": "",
    }
    tag = None

    for line in (l.strip() for l in raw_block.splitlines()):
        if not line:
            continue

        match = TAG_LINE.match(line)
        if match and match.group(1).upper() in VALID_TAGS | IGNORED_TAGS:
            tag = match.group(1).upper()
            continue

        if tag is None:
            raise QuizFormatError(f"Block {idx}: text '{line[:30]}' appears before any [TAG].")

        if tag in IGNORED_TAGS:
            continue

        if tag == "QUESTION":
            q["question"] = f"{q['question']} {line}".strip()
        elif tag == "OPTIONS":
            q["options"].append(line)
        elif tag == "ANSWER":
            q["answer"] = f"{q['answer']} {line}".strip()
        elif tag == "EXPLANATION":
            q["explanation"] = f"{q['explanation']} {line}".strip()
        elif tag == "DIFFICULTY":
            try:
                level = int(line)
            except ValueError:
                raise QuizFormatError(f"Block {idx}: [DIFFICULTY] must be an integer.")
            if not MIN_DIFFICULTY <= level <= MAX_DIFFICULTY:
                raise QuizFormatError(
                    f"Block {idx}: [DIFFICULTY] must be between {MIN_DIFFICULTY} and {MAX_DIFFICULTY}."
                )
            q["difficulty"] = level

    # --- Validation ---
    if not q["question"]:
        raise QuizFormatError(f"Block {idx}: Missing [QUESTION] section.")
    if len(q["options"]) < 2:
        raise QuizFormatError(f"Block {idx}: Questions require at least 2 options under [OPTIONS].")
    if len(set(q["options"])) != len(q["options"]):
        raise QuizFormatError(f"Block {idx}: [OPTIONS] contains duplicates.")
    if not q["answer"]:
        raise QuizFormatError(f"Block {idx}: Missing [ANSWER] section.")
    if q["answer"] not in q["options"]:
        raise QuizFormatError(
            f"Block {idx}: Answer '{q['answer']}' does not match any of the provided [OPTIONS]."
        )

    q["has_math"] = contains_math(q["question"] + " " + " ".join(q["options"]))
    return q


def parse_quiz_content(file_content: str) -> list[dict]:
    """
    Parses plaintext .quiz content into structured question dicts.

    Block syntax (blocks separated by a line containing only ---):
      [QUESTION] / [OPTIONS] / [ANSWER] / [DIFFICULTY] / [EXPLANATION]
    """
    blocks = [b for b in BLOCK_SEPARATOR.split(file_content.strip()) if b.strip()]
    questions = [_parse_block(i, block) for i, block in enumerate(blocks, start=1)]

    if not questions:
        raise QuizFormatError("The uploaded file contains no valid question blocks.")
    return questions