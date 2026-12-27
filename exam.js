const API_BASE_URL = "http://127.0.0.1:8000";
const $ = (id) => document.getElementById(id);
const ui = {
    title: $("exam-title"), timer: $("exam-timer"), nav: $("exam-section-nav"),
    progress: $("exam-progress"), section: $("exam-section-title"), position: $("exam-question-position"),
    question: $("exam-question-text"), options: $("exam-options"), previous: $("exam-previous"),
    next: $("exam-next"), submit: $("submit-exam-btn"), report: $("exam-report"),
    layout: document.querySelector(".exam-layout"),
    questionCard: document.querySelector(".exam-question-card")
};
const state = { sections: [], questions: [], index: 0, seconds: 0, timer: null, saving: false, submitted: false };

async function api(path, options = {}) {
    let response;
    try { response = await fetch(API_BASE_URL + path, options); }
    catch { throw new Error("Could not reach the server. Is the FastAPI backend running?"); }
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.detail || "Request failed (" + response.status + ")");
    return data;
}
function typeset(...nodes) {
    if (typeof window.MathJax?.typesetPromise === "function") window.MathJax.typesetPromise(nodes).catch(console.warn);
}
function formatTime(value) {
    return String(Math.floor(value / 60)).padStart(2, "0") + ":" + String(value % 60).padStart(2, "0");
}
function renderTimer() {
    ui.timer.textContent = formatTime(state.seconds);
    ui.timer.classList.toggle("time-warning", state.seconds <= 60);
}
function renderNav() {
    ui.nav.replaceChildren();
    state.sections.forEach((section) => {
        const group = document.createElement("div");
        group.className = "exam-section-group";
        const heading = document.createElement("h3");
        heading.textContent = section.name;
        group.appendChild(heading);
        section.questions.forEach((question) => {
            const index = state.questions.findIndex((item) => item.id === question.id);
            const button = document.createElement("button");
            button.type = "button";
            button.className = "exam-question-jump";
            button.textContent = String(index + 1);
            const savedQuestion = state.questions.find((item) => item.id === question.id);
            const isCurrent = index === state.index;
            button.classList.toggle("current", isCurrent);
            if (state.submitted) {
                button.classList.toggle("green", Boolean(savedQuestion?.is_correct));
                button.classList.toggle("red", Boolean(savedQuestion?.answered) && !savedQuestion.is_correct);
            } else {
                button.classList.toggle("purple",Boolean(savedQuestion?.answered) && !isCurrent);
                button.classList.toggle("blue", isCurrent);
            }
            button.disabled = state.submitted;
            button.addEventListener("click", () => navigate(index));
            group.appendChild(button);
        });
        ui.nav.appendChild(group);
    });
    const answered = state.questions.filter((question) => question.answered).length;
    ui.progress.textContent = answered + " of " + state.questions.length + " answered";
}
function renderQuestion() {
    const question = state.questions[state.index];
    if (!question) return;
    ui.section.textContent = state.sections[question.sectionIndex].name;
    ui.position.textContent = "Question " + (state.index + 1) + " of " + state.questions.length;
    ui.question.textContent = question.question;
    ui.options.replaceChildren();
    question.options.forEach((option) => {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "option";
        button.textContent = option;
        button.classList.toggle("selected", question.selected_answer === option);
        button.addEventListener("click", () => selectAnswer(question, option));
        ui.options.appendChild(button);
    });
    ui.previous.disabled = false;
    ui.next.disabled = false;
    renderNav();
    typeset(ui.question, ui.options);
}
function navigate(index) {
    if (!state.questions.length || state.saving || state.submitted) return;
    state.index = (index + state.questions.length) % state.questions.length;
    renderQuestion();
}
async function selectAnswer(question, answer) {
    if (state.saving || state.submitted) return;
    state.saving = true;
    ui.options.classList.add("disabled");
    try {
        await api("/api/exam/answer", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ question_id: question.id, selected_answer: answer })
        });
        question.selected_answer = answer;
        question.answered = true;
        renderQuestion();
    } catch (error) { alert(error.message); }
    finally { state.saving = false; ui.options.classList.remove("disabled"); }
}
function renderReport(report) {
    state.submitted = true;
    state.index = -1;
    clearInterval(state.timer);

    const resultsById = new Map(report.history.map((item) => [item.question_id, item]));
    if (!state.questions.length) {
        const sectionMap = new Map();
        report.history.forEach((item) => {
            if (!sectionMap.has(item.section)) {
                const section = { id: "section_" + sectionMap.size, name: item.section, questions: [] };
                sectionMap.set(item.section, section);
                state.sections.push(section);
            }
            sectionMap.get(item.section).questions.push({ id: item.question_id });
            state.questions.push({
                id: item.question_id,
                answered: item.selected_answer !== "Unanswered",
                is_correct: item.is_correct
            });
        });
    } else {
        state.questions.forEach((question) => {
            const result = resultsById.get(question.id);
            question.answered = result?.selected_answer !== "Unanswered";
            question.is_correct = Boolean(result?.is_correct);
        });
    }

    ui.submit.hidden = true;
    ui.questionCard.hidden = true;
    ui.layout.classList.add("submitted");
    ui.layout.appendChild(ui.report);
    ui.report.hidden = false;
    ui.report.replaceChildren();
    renderNav();
    const heading = document.createElement("h2");
    heading.textContent = "Examination submitted";
    ui.report.appendChild(heading);
    const summary = document.createElement("div");
    summary.className = "exam-report-summary";
    [["Score", report.correct + " / " + report.total_questions], ["Accuracy", report.accuracy + "%"], ["Answered", report.answered + " / " + report.total_questions]].forEach(([label, value]) => {
        const card = document.createElement("div");
        card.className = "exam-summary-card";
        const strong = document.createElement("strong");
        strong.textContent = value;
        const caption = document.createElement("span");
        caption.textContent = label;
        card.append(strong, caption);
        summary.appendChild(card);
    });
    ui.report.appendChild(summary);
    const reviewHeading = document.createElement("h3");
    reviewHeading.textContent = "Answer review";
    ui.report.appendChild(reviewHeading);
    report.history.forEach((item, index) => {
        const card = document.createElement("article");
        card.className = "exam-review-card";
        const question = document.createElement("p");
        question.textContent = (index + 1) + ". [" + item.section + "] " + item.question;
        const selected = document.createElement("p");
        selected.textContent = "Your answer: " + item.selected_answer;
        const correct = document.createElement("p");
        correct.textContent = "Correct answer: " + item.correct_answer;
        correct.className = item.is_correct ? "review-correct" : "review-wrong";
        card.append(question, selected, correct);
        if (item.explanation) {
            const explanation = document.createElement("p");
            explanation.textContent = "Explanation: " + item.explanation;
            card.appendChild(explanation);
        }
        ui.report.appendChild(card);
    });
    typeset(ui.report);
}
async function submitExam(expired = false) {
    if (state.submitted) return;
    if (!expired && !confirm("Submit this examination? You will not be able to change your answers afterwards.")) return;
    ui.submit.disabled = true;
    try {
        const data = await api("/api/exam/submit", { method: "POST" });
        renderReport(data.report);
    } catch (error) { ui.submit.disabled = false; alert(error.message); }
}
async function initialize() {
    try {
        const data = await api("/api/exam/state");
        if (data.submitted) {
            ui.title.textContent = "Examination results";
            return renderReport(data.report);
        }
        ui.title.textContent = data.title;
        state.sections = data.sections;
        data.sections.forEach((section, sectionIndex) => section.questions.forEach((question) => {
            state.questions.push({ ...question, sectionIndex });
        }));
        state.seconds = data.remaining_seconds;
        renderTimer();
        renderQuestion();
        state.timer = setInterval(() => {
            state.seconds = Math.max(0, state.seconds - 1);
            renderTimer();
            if (state.seconds === 0) submitExam(true);
        }, 1000);
    } catch (error) {
        ui.question.textContent = error.message === "No exam loaded." ? "Upload an exam JSON file from the home page to begin." : error.message;
        ui.submit.disabled = true;
    }
}
ui.previous.addEventListener("click", () => navigate(state.index - 1));
ui.next.addEventListener("click", () => navigate(state.index + 1));
ui.submit.addEventListener("click", () => submitExam(false));
document.addEventListener("DOMContentLoaded", initialize);

window.addEventListener("load", () => typeset(ui.layout, ui.report));
