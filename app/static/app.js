const statsEl = document.getElementById("stats");
const uploadForm = document.getElementById("upload-form");
const uploadStatus = document.getElementById("upload-status");
const askForm = document.getElementById("ask-form");
const questionEl = document.getElementById("question");
const resultEl = document.getElementById("result");
const answerEl = document.getElementById("answer");
const modeEl = document.getElementById("mode");
const sourcesEl = document.getElementById("sources");
const examplesBtn = document.getElementById("examples");
const exampleList = document.getElementById("example-list");

async function loadStats() {
  try {
    const res = await fetch("/stats");
    const data = await res.json();
    const llm = data.llm_configured ? "LLM включена" : "режим цитат (без LLM)";
    const docs = (data.documents && data.documents.length)
      ? data.documents.join(", ")
      : "нет";
    statsEl.textContent =
      `Чанков в базе: ${data.chunks}. Документы: ${docs}. ${llm}.`;
  } catch {
    statsEl.textContent = "Не удалось получить статистику. Запустите uvicorn.";
  }
}

uploadForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const file = document.getElementById("file").files[0];
  if (!file) return;
  const body = new FormData();
  body.append("file", file);
  uploadStatus.hidden = false;
  uploadStatus.textContent = "Индексация…";
  try {
    const res = await fetch("/documents", { method: "POST", body });
    const data = await res.json();
    if (!res.ok) {
      uploadStatus.textContent = data.detail || "Ошибка загрузки";
      return;
    }
    uploadStatus.textContent =
      `Готово: ${data.filename}, чанков ${data.chunks}, всего в базе ${data.collection_size}.`;
    loadStats();
  } catch {
    uploadStatus.textContent = "Не удалось загрузить файл.";
  }
});

askForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const question = questionEl.value.trim();
  if (!question) return;
  const button = askForm.querySelector("button[type='submit']");
  button.disabled = true;
  resultEl.hidden = false;
  modeEl.textContent = "Ищем фрагменты…";
  answerEl.textContent = "";
  sourcesEl.innerHTML = "";
  try {
    const res = await fetch("/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    const data = await res.json();
    if (!res.ok) {
      modeEl.textContent = "Ошибка";
      answerEl.textContent = data.detail || "Не удалось получить ответ";
      return;
    }
    const labels = {
      llm: "Ответ сгенерирован LLM по найденным фрагментам",
      extractive: "Показаны цитаты из базы (LLM не настроена или недоступна)",
      empty: "В базе нет документов",
    };
    modeEl.textContent = labels[data.mode] || data.mode;
    answerEl.textContent = data.answer;
    sourcesEl.innerHTML = data.sources
      .map((src) => {
        const score = src.score == null ? "" : ` · сходство ${src.score}`;
        const heading = escapeHtml(src.section || src.source);
        return `<article class="source"><div class="meta">${heading}${score}</div><div>${escapeHtml(src.text)}</div></article>`;
      })
      .join("");
  } catch {
    modeEl.textContent = "Ошибка";
    answerEl.textContent = "Не удалось получить ответ.";
  } finally {
    button.disabled = false;
  }
});

examplesBtn.addEventListener("click", () => {
  exampleList.hidden = !exampleList.hidden;
});

exampleList.addEventListener("click", (event) => {
  if (event.target.tagName === "LI") {
    questionEl.value = event.target.textContent;
    exampleList.hidden = true;
    questionEl.focus();
  }
});

function escapeHtml(text) {
  return text
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

loadStats();
