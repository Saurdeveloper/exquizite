const questionsContainer = document.getElementById('creator-questions-container');
const addQuestionBtn = document.getElementById('add-question-form-btn');
const exportBtn = document.getElementById('export-quiz-btn');
const importInput = document.getElementById('import-quiz-file');

const VALID_TAGS = ['QUESTION', 'OPTIONS', 'ANSWER', 'DIFFICULTY', 'EXPLANATION'];
const IGNORED_TAGS = ['IMAGE']; // legacy tag: skipped on import
const ALL_TAGS = [...VALID_TAGS, ...IGNORED_TAGS];
const TAG_LINE = /^\[([A-Za-z]+)\]$/;
const SEPARATOR_LINE = /^\s*---\s*$/m;

/* ---------- Card creation ---------- */

// Static markup only; user data is assigned via .value below, so quotes/HTML can't break the form.
const CARD_TEMPLATE = `
    <div class="creator-card-header">
        <span class="q-number"></span>
        <button type="button" class="remove-q-btn">Remove</button>
    </div>
    <div>
        <label class="field-label">Question Text</label>
        <textarea class="field-input q-text-input" rows="2" placeholder="Type your question here..."></textarea>
    </div>
    <div>
        <label class="field-label">Options (one per line)</label>
        <textarea class="field-input q-options-input" rows="4" placeholder="Option A&#10;Option B&#10;Option C&#10;Option D"></textarea>
    </div>
    <div class="creator-row">
        <div>
            <label class="field-label">Correct Answer</label>
            <input type="text" class="field-input q-answer-input" placeholder="Must match one option exactly">
        </div>
        <div>
            <label class="field-label">Difficulty (1-3)</label>
            <input type="number" class="field-input q-diff-input" min="1" max="3">
        </div>
    </div>
    <div>
        <label class="field-label">Explanation</label>
        <textarea class="field-input q-explanation-input" rows="2" placeholder="Explain why the answer is correct..."></textarea>
    </div>
`;

function addQuestionCard(data = {}) {
    const card = document.createElement('div');
    card.className = 'question-card creator-question-card';
    card.innerHTML = CARD_TEMPLATE;

    card.querySelector('.q-text-input').value = data.question || '';
    card.querySelector('.q-options-input').value = (data.options || []).join('\n');
    card.querySelector('.q-answer-input').value = data.answer || '';
    card.querySelector('.q-diff-input').value = data.difficulty || 1;
    card.querySelector('.q-explanation-input').value = data.explanation || '';

    card.querySelector('.remove-q-btn').addEventListener('click', () => {
        card.remove();
        renumberCards();
    });

    questionsContainer.insertBefore(card, addQuestionBtn);
    renumberCards();
}

function renumberCards() {
    questionsContainer.querySelectorAll('.creator-question-card').forEach((card, i) => {
        card.querySelector('.q-number').textContent = `Question ${i + 1}`;
    });
}

/* ---------- Import ---------- */

function parseQuizText(text) {
    const blocks = text.trim().split(/^[ \t]*---[ \t]*$/m);
    const questions = [];

    for (const rawBlock of blocks) {
        const lines = rawBlock.split('\n').map((l) => l.trim()).filter(Boolean);
        if (!lines.length) continue;

        const q = { question: '', options: [], answer: '', difficulty: 1, explanation: '' };
        let tag = null;

        for (const line of lines) {
            const m = line.match(TAG_LINE);
            if (m && ALL_TAGS.includes(m[1].toUpperCase())) {
                tag = m[1].toUpperCase();
                continue;
            }
            if (tag === 'QUESTION') q.question = `${q.question} ${line}`.trim();
            else if (tag === 'OPTIONS') q.options.push(line);
            else if (tag === 'ANSWER') q.answer = `${q.answer} ${line}`.trim();
            else if (tag === 'DIFFICULTY') q.difficulty = Math.min(3, Math.max(1, parseInt(line, 10) || 1));
            else if (tag === 'EXPLANATION') q.explanation = `${q.explanation} ${line}`.trim();
        }

        if (q.question && q.options.length >= 2 && q.answer) questions.push(q);
    }
    return questions;
}

importInput.addEventListener('change', (event) => {
    const file = event.target.files[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = (e) => {
        const parsed = parseQuizText(e.target.result);
        if (!parsed.length) {
            alert('No valid question blocks found in the file.');
        } else {
            questionsContainer.querySelectorAll('.creator-question-card').forEach((c) => c.remove());
            parsed.forEach(addQuestionCard);
        }
        importInput.value = '';
    };
    reader.onerror = () => {
        alert('Could not read that file.');
        importInput.value = '';
    };
    reader.readAsText(file);
});

/* ---------- Export ---------- */

// Text that would be mistaken for file structure when the .quiz is parsed again.
function hasReservedLine(text) {
    return text.split('\n').some((line) => {
        const m = line.trim().match(TAG_LINE);
        return SEPARATOR_LINE.test(line) || (m && ALL_TAGS.includes(m[1].toUpperCase()));
    });
}

function readCard(card, number) {
    const val = (sel) => card.querySelector(sel).value.trim();
    const question = val('.q-text-input');
    const answer = val('.q-answer-input');
    const explanation = val('.q-explanation-input');
    const options = card.querySelector('.q-options-input').value
        .split('\n').map((o) => o.trim()).filter(Boolean);
    const difficulty = Math.min(3, Math.max(1, parseInt(val('.q-diff-input'), 10) || 1));

    const fail = (msg) => { throw new Error(`Question ${number}: ${msg}`); };

    if (!question) fail('question text is empty.');
    if (options.length < 2) fail('add at least 2 options (one per line).');
    if (new Set(options).size !== options.length) fail('options must be unique.');
    if (!answer) fail('correct answer is empty.');
    if (!options.includes(answer)) fail('correct answer must exactly match one of the options.');
    if ([question, explanation, ...options].some(hasReservedLine)) {
        fail('text contains a line that is "---" or a [TAG] like [QUESTION]; please reword it.');
    }
    return { question, options, answer, difficulty, explanation };
}

function serializeQuestion(q) {
    let out = `[QUESTION]\n${q.question}\n[OPTIONS]\n${q.options.join('\n')}\n[ANSWER]\n${q.answer}\n[DIFFICULTY]\n${q.difficulty}\n`;
    if (q.explanation) out += `[EXPLANATION]\n${q.explanation}\n`;
    return `${out}---\n\n`;
}

exportBtn.addEventListener('click', () => {
    const cards = [...questionsContainer.querySelectorAll('.creator-question-card')];
    if (!cards.length) {
        alert('Please add at least one question to export.');
        return;
    }

    let fileContent;
    try {
        fileContent = cards.map((card, i) => serializeQuestion(readCard(card, i + 1))).join('');
    } catch (err) {
        alert(err.message);
        return;
    }

    const url = URL.createObjectURL(new Blob([fileContent], { type: 'text/plain' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'custom_quiz_bank.quiz';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
});

/* ---------- Init ---------- */

addQuestionBtn.addEventListener('click', () => addQuestionCard());
document.addEventListener('DOMContentLoaded', () => addQuestionCard());
