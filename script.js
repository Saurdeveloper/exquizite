const API_BASE_URL = "http://127.0.0.1:8000";
const SECONDS_PER_DIFFICULTY = 15;
const WARNING_THRESHOLD = 5;

const $ = (id) => document.getElementById(id);
const ui = {
    card: document.querySelector('.question-card'),
    questionText: $('question-text'),
    options: $('options-group'),
    tracker: $('question-tracker'),
    correct: $('correct-answers'),
    wrong: $('wrong-answers'),
    timer: $('timer-display'),
    next: $('next-btn'),
};

const state = {
    question: null,
    correct: 0,
    incorrect: 0,
    timeLeft: SECONDS_PER_DIFFICULTY,
    questionStartedAt: 0,
    timerId: null,
    locked: false,
};

async function api(path, options = {}) {
    let response;
    try {
        response = await fetch(`${API_BASE_URL}${path}`, options);
    } catch {
        throw new Error('Could not reach the server. Is the FastAPI backend running?');
    }
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.detail || `Request failed (${response.status})`);
    return data;
}

function typeset(...nodes) {
    if (typeof window.MathJax?.typesetPromise !== 'function') return Promise.resolve();
    return window.MathJax.typesetPromise(nodes).catch((err) => console.warn('MathJax:', err));
}

function el(tag, { text, style, className } = {}, children = []) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (style) node.style.cssText = style;
    if (className) node.className = className;
    children.forEach((child) => node.appendChild(child));
    return node;
}

function stopTimer() {
    clearInterval(state.timerId);
    state.timerId = null;
}

function renderTimer() {
    ui.timer.textContent = `Time Left: ${state.timeLeft}s`;
    ui.timer.classList.toggle('time-warning', state.timeLeft <= WARNING_THRESHOLD);
}

function startTimer() {
    stopTimer();
    state.timeLeft = state.question.difficulty * SECONDS_PER_DIFFICULTY;
    state.questionStartedAt = performance.now();
    renderTimer();
    state.timerId = setInterval(() => {
        state.timeLeft--;
        renderTimer();
        if (state.timeLeft <= 0) lockQuestion(null);
    }, 1000);
}

function renderStats() {
    ui.correct.textContent = `Correct: ${state.correct}`;
    ui.wrong.textContent = `Incorrect: ${state.incorrect}`;
}

function renderQuestion(question, remaining) {
    state.question = question;
    state.locked = false;
    ui.options.classList.remove('disabled');
    ui.options.replaceChildren();
    ui.next.disabled = true;
    ui.next.style.display = '';
    ui.timer.style.display = '';
    ui.tracker.textContent = `Difficulty Level: ${question.difficulty} | Remaining: ${remaining}`;
    ui.questionText.textContent = question.question;
    renderStats();

    question.options.forEach((option) => {
        const button = el('button', { text: option, className: 'option' });
        button.type = 'button';
        button.dataset.value = option;
        ui.options.appendChild(button);
    });
    typeset(ui.questionText, ui.options);
    startTimer();
}

function renderReport(report) {
    stopTimer();
    ui.timer.style.display = 'none';
    ui.next.style.display = 'none';
    ui.tracker.textContent = 'Performance Report';
    ui.questionText.textContent = 'Practice Session Complete!';
    ui.options.classList.remove('disabled');

    const summary = el('div', {
        style: 'display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:0.75rem;margin-bottom:1rem;',
    });
    [
        ['Score', `${report.score} points`],
        ['Accuracy', `${report.accuracy}%`],
        ['Correct', report.correct],
        ['Incorrect', report.incorrect],
        ['Average time', `${report.average_time}s`],
    ].forEach(([label, value]) => summary.appendChild(el('div', {
        text: `${label}: ${value}`,
        style: 'background:#fff;padding:0.85rem;border-radius:10px;font-weight:600;',
    })));

    const difficulty = el('div', { style: 'background:#fff;padding:1rem;border-radius:12px;' });
    difficulty.appendChild(el('h3', { text: 'Accuracy by difficulty', style: 'margin-bottom:0.5rem;' }));
    Object.entries(report.difficulty_stats).forEach(([level, stats]) => {
        difficulty.appendChild(el('p', {
            text: `Level ${level}: ${stats.accuracy}% (${stats.correct}/${stats.attempted} correct)`,
            style: 'margin:0.35rem 0;',
        }));
    });

    const details = el('div', { style: 'display:flex;flex-direction:column;gap:0.75rem;' });
    details.appendChild(el('h3', { text: 'Question review' }));
    report.history.forEach((item, index) => {
        const color = item.is_correct ? 'var(--color-correct)' : 'var(--color-wrong)';
        const card = el('div', { style: `background:#fff;padding:1rem;border-radius:12px;border:1px solid ${color};` });
        card.appendChild(el('p', { text: `Q${index + 1}: ${item.question}`, style: 'font-weight:600;margin-bottom:0.4rem;' }));
        card.appendChild(el('p', { text: `Your answer: ${item.selected_answer} ${item.is_correct ? '✔' : '✘'}` }));
        if (!item.is_correct) card.appendChild(el('p', { text: `Correct answer: ${item.correct_answer}` }));
        card.appendChild(el('p', { text: `Time: ${item.time_taken}s · Difficulty: ${item.difficulty} · Points: ${item.points}` }));
        if (item.explanation) card.appendChild(el('p', { text: `Explanation: ${item.explanation}`, style: 'color:var(--steel-blue);margin-top:0.4rem;' }));
        details.appendChild(card);
    });

    const slowest = el('div', { style: 'background:#fff;padding:1rem;border-radius:12px;' });
    slowest.appendChild(el('h3', { text: 'Slowest questions', style: 'margin-bottom:0.5rem;' }));
    if (!report.slowest_questions.length) slowest.appendChild(el('p', { text: 'No timing data.' }));
    report.slowest_questions.forEach((item) => slowest.appendChild(el('p', {
        text: `${item.time_taken}s — ${item.question}`,
        style: 'margin:0.35rem 0;',
    })));

    const restart = el('button', { text: 'Restart Quiz', className: 'btn-primary', style: 'margin-top:1rem;align-self:center;' });
    restart.type = 'button';
    restart.addEventListener('click', async () => {
        try {
            await api('/api/reset', { method: 'POST' });
            location.reload();
        } catch (error) { alert(error.message); }
    });

    ui.options.replaceChildren(summary, difficulty, slowest, details, restart);
    typeset(ui.options);
}

async function fetchNextQuestion() {
    try {
        const data = await api('/api/next-question');
        if (data.completed) return renderReport(data.report);
        renderQuestion(data.question, data.remaining_count);
    } catch (error) {
        stopTimer();
        ui.questionText.textContent = error.message === 'No quiz loaded.'
            ? 'Please upload a JSON question bank from the home page to begin.'
            : `Could not load the next question: ${error.message}`;
    }
}

async function lockQuestion(selectedAnswer) {
    if (state.locked || !state.question) return;
    state.locked = true;
    stopTimer();
    ui.options.classList.add('disabled');
    const question = state.question;
    const timeTaken = (performance.now() - state.questionStartedAt) / 1000;

    try {
        const result = await api('/api/submit-answer', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                question_id: question.id,
                selected_answer: selectedAnswer,
                time_taken: timeTaken,
            }),
        });
        if (result.is_correct) state.correct++;
        else state.incorrect++;

        ui.options.querySelectorAll('.option').forEach((button) => {
            if (button.dataset.value === result.correct_answer) button.classList.add('correct');
            else if (button.dataset.value === selectedAnswer) button.classList.add('wrong');
        });
        renderStats();
        ui.next.disabled = false;
    } catch (error) {
        ui.options.classList.remove('disabled');
        state.locked = false;
        alert(error.message);
    }
}

ui.options.addEventListener('click', (event) => {
    const button = event.target.closest('.option');
    if (button) lockQuestion(button.dataset.value);
});
ui.next.addEventListener('click', fetchNextQuestion);
document.addEventListener('DOMContentLoaded', fetchNextQuestion);
window.addEventListener('load', () => typeset(ui.card));
