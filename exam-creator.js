const $ = (id) => document.getElementById(id);
const container = $("exam-builder-sections");
const importInput = $("exam-import");
let nextSectionId = 1;
const QUESTION_TEMPLATE = `
<div class="exam-builder-question">
<div class="creator-card-header"><strong class="exam-q-number"></strong><button type="button" class="remove-q-btn">Remove question</button></div>
<label class="field-label">Question</label><textarea class="field-input q-text" rows="2"></textarea>
<label class="field-label">Options (one per line)</label><textarea class="field-input q-options" rows="4"></textarea>
<div class="creator-row"><div><label class="field-label">Correct Answer</label><input class="field-input q-answer"></div><div><label class="field-label">Difficulty (1-3)</label><input class="field-input q-difficulty" type="number" min="1" max="3" value="1"></div></div>
<label class="field-label">Explanation</label><textarea class="field-input q-explanation" rows="2"></textarea>
</div>`;
function renumber() {
    [...container.querySelectorAll(".exam-builder-section")].forEach((section, index) => {
        section.querySelector(".exam-section-number").textContent = "Section " + (index + 1);
        [...section.querySelectorAll(".exam-builder-question")].forEach((card, qIndex) => {
            card.querySelector(".exam-q-number").textContent = "Question " + (qIndex + 1);
        });
    });
}
function addQuestion(section, data = {}) {
    const wrapper = document.createElement("div");
    wrapper.className = "exam-question-wrap";
    wrapper.innerHTML = QUESTION_TEMPLATE;
    wrapper.querySelector(".q-text").value = data.question || "";
    wrapper.querySelector(".q-options").value = (data.options || []).join("\n");
    wrapper.querySelector(".q-answer").value = data.answer || "";
    wrapper.querySelector(".q-difficulty").value = data.difficulty ?? 1;
    wrapper.querySelector(".q-explanation").value = data.explanation || "";
    wrapper.querySelector(".remove-q-btn").addEventListener("click", () => {
        if (section.querySelectorAll(".exam-builder-question").length === 1) return alert("Every section must contain at least one question.");
        wrapper.remove(); renumber();
    });
    section.querySelector(".exam-section-questions").appendChild(wrapper);
    renumber();
}
function addSection(data = {}) {
    const section = document.createElement("section");
    section.className = "exam-builder-section";
    section.dataset.sectionId = data.id || ("section_" + nextSectionId++);
    section.innerHTML = `
<div class="creator-card-header"><h3 class="exam-section-number">Section</h3><div class="exam-section-actions"><button type="button" class="section-up outline">Move up</button><button type="button" class="section-down outline">Move down</button><button type="button" class="remove-q-btn remove-section">Remove section</button></div></div>
<label class="field-label">Section Name</label><input class="field-input section-name" placeholder="e.g. Mathematics">
<label class="exam-randomize"><input type="checkbox" class="section-randomize" checked> Randomize question order in this section</label>
<div class="exam-section-questions"></div><button type="button" class="btn-primary blue add-section-question">+ Add Question</button>`;
    section.querySelector(".section-name").value = data.name || "";
    section.querySelector(".section-randomize").checked = data.randomize_questions !== false;
    section.querySelector(".add-section-question").addEventListener("click", () => addQuestion(section));
    section.querySelector(".remove-section").addEventListener("click", () => {
        if (container.querySelectorAll(".exam-builder-section").length === 1) return alert("An exam must contain at least one section.");
        section.remove(); renumber();
    });
    section.querySelector(".section-up").addEventListener("click", () => {
        const previous = section.previousElementSibling;
        if (previous) container.insertBefore(section, previous);
        renumber();
    });
    section.querySelector(".section-down").addEventListener("click", () => {
        const next = section.nextElementSibling;
        if (next) container.insertBefore(next, section);
        renumber();
    });
    container.appendChild(section);
    (data.questions || [{}]).forEach((question) => addQuestion(section, question));
    renumber();
}
function readQuestion(card, sectionNumber, questionNumber) {
    const question = card.querySelector(".q-text").value.trim();
    const options = card.querySelector(".q-options").value.split("\n").map((value) => value.trim()).filter(Boolean);
    const answer = card.querySelector(".q-answer").value.trim();
    const difficulty = Number(card.querySelector(".q-difficulty").value);
    const explanation = card.querySelector(".q-explanation").value.trim();
    const fail = (message) => { throw new Error("Section " + sectionNumber + ", question " + questionNumber + ": " + message); };
    if (!question) fail("question text is required.");
    if (options.length < 2) fail("provide at least two options.");
    if (new Set(options).size !== options.length) fail("options must be unique.");
    if (!options.includes(answer)) fail("correct answer must exactly match an option.");
    if (!Number.isInteger(difficulty) || difficulty < 1 || difficulty > 3) fail("difficulty must be between 1 and 3.");
    return { question, options, answer, difficulty, explanation };
}
function buildExam() {
    const title = $("exam-name").value.trim();
    const minutes = Number($("exam-duration").value);
    if (!title) throw new Error("Enter an exam name.");
    if (!Number.isInteger(minutes) || minutes < 1) throw new Error("Time limit must be at least one whole minute.");
    const sections = [...container.querySelectorAll(".exam-builder-section")].map((section, index) => {
        const number = index + 1;
        const name = section.querySelector(".section-name").value.trim();
        const cards = [...section.querySelectorAll(".exam-builder-question")];
        if (!name) throw new Error("Section " + number + ": enter a section name.");
        if (!cards.length) throw new Error("Section " + number + ": add at least one question.");
        return {
            id: section.dataset.sectionId, name,
            randomize_questions: section.querySelector(".section-randomize").checked,
            questions: cards.map((card, qIndex) => readQuestion(card, number, qIndex + 1))
        };
    });
    if (!sections.length) throw new Error("Add at least one section.");
    return { version: 1, type: "exam", metadata: { title, description: "" }, time_limit: minutes * 60, sections };
}
$("add-exam-section").addEventListener("click", () => addSection());
$("exam-export").addEventListener("click", () => {
    try {
        const exam = buildExam();
        const blob = new Blob([JSON.stringify(exam, null, 2)], { type: "application/json" });
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = exam.metadata.title.toLowerCase().replace(/[^a-z0-9]+/g, "-") + ".json";
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (error) { alert(error.message); }
});
importInput.addEventListener("change", async () => {
    const file = importInput.files[0];
    if (!file) return;
    try {
        const data = JSON.parse(await file.text());
        if (!data || data.version !== 1 || data.type !== "exam" || !Array.isArray(data.sections) || !data.sections.length) throw new Error("Expected a version 1 exam JSON file with at least one section.");
        $("exam-name").value = data.metadata?.title || "Untitled Examination";
        $("exam-duration").value = Math.max(1, Math.ceil(data.time_limit / 60));
        container.replaceChildren();
        nextSectionId = data.sections.length + 1;
        data.sections.forEach(addSection);
    } catch (error) { alert("Could not import exam: " + error.message); }
    finally { importInput.value = ""; }
});
document.addEventListener("DOMContentLoaded", () => addSection());
