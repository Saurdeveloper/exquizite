const questionsContainer = document.getElementById('creator-questions-container');
const addQuestionBtn = document.getElementById('add-question-form-btn');
const exportBtn = document.getElementById('export-quiz-btn');
const importInput = document.getElementById('import-quiz-file');

const CARD_TEMPLATE = \`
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
\`;

function addQuestionCard(data = {}) {
    const card = document.createElement('div');
    card.className = 'question-card creator-question-card';
    card.innerHTML = CARD_TEMPLATE;

    card.querySelector('.q-text-input').value = data.question || '';
    card.querySelector('.q-options-input').value = (data.options || []).join('\\n');
    card.querySelector('.q-answer-input').value = data.answer || '';
    card.querySelector('.q-diff-input').value = data.difficulty ?? 1;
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
        card.querySelector('.q-number').textContent = \`Question \${i + 1}\`;
    });
}

function readCard(card, number) {
    const val = (selector) => card.querySelector(selector).value.trim();
    const question = val('.q-text-input');
    const answer = val('.q-answer-input');
    const explanation = val('.q-explanation-input');
    const options = card.querySelector('.q-options-input').value
        .split('\\n').map((option) => option.trim()).filter(Boolean);
    const difficulty = Number(val('.q-diff-input')) || 1;

    const fail = (message) => { throw new Error(\`Question \${number}: \${message}\`); };

    if (!question) fail('question text is empty.');
    if (options.length < 2) fail('add at least 2 options (one per line).');
    if (new Set(options).size !== options.length) fail('options must be unique.');
    if (!answer) fail('correct answer is empty.');
    if (!options.includes(answer)) fail('correct answer must exactly match one of the options.');
    if (!Number.isInteger(difficulty) || difficulty < 1 || difficulty > 3) {
        fail('difficulty must be an integer from 1 to 3.');
    }

    return { question, options, answer, difficulty, explanation };
}

function validateQuestionBank(data) {
    if (!data || typeof data !== 'object' || Array.isArray(data)) {
        throw new Error('The file must contain a JSON object.');
    }
    if (data.version !== 1 || data.type !== 'question_bank') {
        throw new Error('Unsupported file. Expected a version 1 question_bank JSON file.');
    }
    if (!Array.isArray(data.questions) || data.questions.length === 0) {
        throw new Error('The question bank must contain at least one question.');
    }

    return data.questions.map((question, index) => {
        const number = index + 1;
        if (!question || typeof question !== 'object' || Array.isArray(question)) {
            throw new Error(\`Question \${number} must be a JSON object.\`);
        }
        if (typeof question.question !== 'string' || !question.question.trim()) {
            throw new Error(\`Question \${number}: question text is missing.\`);
        }
        if (!Array.isArray(question.options) || question.options.length < 2 ||
            question.options.some((option) => typeof option !== 'string' || !option.trim())) {
            throw new Error(\`Question \${number}: provide at least two non-empty options.\`);
        }
        if (new Set(question.options).size !== question.options.length) {
            throw new Error(\`Question \${number}: options must be unique.\`);
        }
        if (typeof question.answer !== 'string' || !question.options.includes(question.answer)) {
            throw new Error(\`Question \${number}: answer must exactly match one of its options.\`);
        }
        const difficulty = question.difficulty ?? 1;
        if (!Number.isInteger(difficulty) || difficulty < 1 || difficulty > 3) {
            throw new Error(\`Question \${number}: difficulty must be an integer from 1 to 3.\`);
        }
        if (question.explanation !== undefined && typeof question.explanation !== 'string') {
            throw new Error(\`Question \${number}: explanation must be a string.\`);
        }
        return {
            question: question.question,
            options: question.options,
            answer: question.answer,
            difficulty,
            explanation: question.explanation || '',
        };
    });
}

importInput.addEventListener('change', async (event) => {
    const file = event.target.files[0];
    if (!file) return;

    try {
        const data = JSON.parse(await file.text());
        const questions = validateQuestionBank(data);
        questionsContainer.querySelectorAll('.creator-question-card').forEach((card) => card.remove());
        questions.forEach(addQuestionCard);
    } catch (error) {
        alert(\`Could not import question bank: \${error.message}\`);
    } finally {
        importInput.value = '';
    }
});

exportBtn.addEventListener('click', () => {
    const cards = [...questionsContainer.querySelectorAll('.creator-question-card')];
    if (!cards.length) {
        alert('Please add at least one question to export.');
        return;
    }

    let questions;
    try {
        questions = cards.map((card, index) => readCard(card, index + 1));
    } catch (error) {
        alert(error.message);
        return;
    }

    const questionBank = {
        version: 1,
        type: 'question_bank',
        metadata: {
            title: 'Custom Question Bank',
            description: '',
        },
        questions,
    };
    const blob = new Blob([JSON.stringify(questionBank, null, 2)], {
        type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'custom_question_bank.json';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
});

addQuestionBtn.addEventListener('click', () => addQuestionCard());
document.addEventListener('DOMContentLoaded', () => addQuestionCard());
