#!/usr/bin/env python3
"""Build a self-contained HTML quiz app from the extracted question JSON."""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
SOURCE_JSON = ROOT / "data" / "questions.json"
OUTPUT_FILES = [
    ROOT / "index.html",
    ROOT / "dist" / "sachkundenachweis-quiz.html",
]
PWA_DIR = ROOT / "pwa"
PAGES_DIR = ROOT / "docs"


def data_uri(path: Path) -> str:
    mime = "image/png" if path.suffix.lower() == ".png" else "application/octet-stream"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def load_dataset() -> dict:
    dataset = json.loads(SOURCE_JSON.read_text(encoding="utf-8"))
    for question in dataset["questions"]:
        image_path = question.get("image")
        if image_path:
            question["image"] = data_uri(ROOT / image_path)
    return dataset


def html_template(dataset_json: str, extra_head: str = "", extra_script: str = "") -> str:
    return f"""<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sachkundenachweis Hunde Quiz</title>
{extra_head}
<style>
:root {{
  color-scheme: light;
  --bg: #f8f4ed;
  --panel: #fffdf9;
  --text: #211b16;
  --muted: #74675b;
  --line: #ddd1c3;
  --brand: #295f6f;
  --brand-strong: #174656;
  --accent: #7d5a2f;
  --good: #227447;
  --bad: #b43b35;
  --good-bg: #e9f6ee;
  --bad-bg: #fbebe9;
  --focus: #d99f38;
}}
* {{ box-sizing: border-box; }}
html, body {{ min-height: 100%; }}
body {{
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
  line-height: 1.45;
}}
button, select {{ font: inherit; }}
button {{ border: 0; }}
.app {{
  width: min(980px, 100%);
  margin: 0 auto;
  padding: 20px;
}}
.topbar {{
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 18px;
}}
.title h1 {{
  margin: 0;
  font-size: 1.75rem;
  letter-spacing: 0;
}}
.title p {{
  margin: 4px 0 0;
  color: var(--muted);
}}
.source-note {{
  margin: 10px 0 0;
  color: var(--muted);
  font-size: .85rem;
}}
.source-note a {{
  color: var(--brand-strong);
}}
.screen {{ display: none; }}
.screen.active {{ display: block; }}
.panel {{
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 18px;
  box-shadow: 0 2px 12px rgb(42 34 25 / 8%);
}}
.home-grid {{
  display: grid;
  grid-template-columns: minmax(0, 1fr) 280px;
  gap: 16px;
}}
.controls {{
  display: grid;
  gap: 12px;
}}
.section-title {{
  margin: 0 0 12px;
  font-size: 1rem;
  color: var(--brand-strong);
}}
select {{
  width: 100%;
  min-height: 44px;
  padding: 9px 12px;
  border: 1px solid var(--line);
  border-radius: 6px;
  background: white;
  color: var(--text);
}}
.button-row {{
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}}
.btn {{
  min-height: 42px;
  padding: 10px 14px;
  border-radius: 6px;
  background: #e8e0d7;
  color: var(--text);
  cursor: pointer;
  font-weight: 700;
}}
.btn:hover {{ filter: brightness(.97); }}
.btn:focus-visible, select:focus-visible, .option:focus-visible {{
  outline: 3px solid var(--focus);
  outline-offset: 2px;
}}
.btn.primary {{
  background: var(--brand);
  color: white;
}}
.btn.danger {{
  background: #f1d3cf;
  color: #6f1d18;
}}
.btn.full {{ width: 100%; }}
.stats {{
  display: grid;
  gap: 10px;
}}
.stat {{
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 12px;
  background: white;
}}
.stat strong {{
  display: block;
  font-size: 1.4rem;
  color: var(--brand-strong);
}}
.stat span {{ color: var(--muted); font-size: .9rem; }}
.quiz-head {{
  display: grid;
  gap: 10px;
  margin-bottom: 14px;
}}
.progress {{
  height: 9px;
  overflow: hidden;
  background: #e2d8cb;
  border-radius: 999px;
}}
.progress span {{
  display: block;
  height: 100%;
  width: 0;
  background: var(--brand);
  transition: width .2s ease;
}}
.meta {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  color: var(--muted);
  font-size: .92rem;
}}
.badge {{
  display: inline-flex;
  align-items: center;
  min-height: 28px;
  padding: 4px 10px;
  border-radius: 999px;
  background: #e9dccb;
  color: #593c17;
  font-weight: 700;
  font-size: .86rem;
}}
.question {{
  display: grid;
  gap: 14px;
}}
.question h2 {{
  margin: 0;
  font-size: 1.24rem;
  line-height: 1.35;
}}
.question-image {{
  width: min(100%, 620px);
  max-height: 360px;
  object-fit: contain;
  justify-self: center;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: white;
}}
.options {{
  display: grid;
  gap: 10px;
}}
.option {{
  display: grid;
  grid-template-columns: 34px minmax(0, 1fr);
  gap: 10px;
  align-items: start;
  width: 100%;
  padding: 12px;
  border: 2px solid var(--line);
  border-radius: 8px;
  background: white;
  color: var(--text);
  text-align: left;
  cursor: pointer;
}}
.option:hover {{ border-color: #a9947a; }}
.option.selected {{
  border-color: var(--brand);
  background: #ecf4f6;
}}
.option.correct {{
  border-color: var(--good);
  background: var(--good-bg);
}}
.option.wrong {{
  border-color: var(--bad);
  background: var(--bad-bg);
}}
.letter {{
  display: inline-grid;
  place-items: center;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: #ece3d8;
  font-weight: 800;
  color: var(--accent);
}}
.option.correct .letter {{ background: #cfead9; color: var(--good); }}
.option.wrong .letter {{ background: #f2c8c4; color: var(--bad); }}
.feedback {{
  display: none;
  margin-top: 14px;
  padding: 12px;
  border-radius: 8px;
  font-weight: 700;
}}
.feedback.good {{ display: block; color: var(--good); background: var(--good-bg); }}
.feedback.bad {{ display: block; color: var(--bad); background: var(--bad-bg); }}
.quiz-actions {{
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 16px;
}}
.quiz-actions .exit {{ margin-left: auto; }}
.result-score {{
  margin: 4px 0 0;
  font-size: 3rem;
  font-weight: 800;
  color: var(--brand-strong);
  text-align: center;
}}
.result-note {{
  margin: 0 0 18px;
  text-align: center;
  color: var(--muted);
}}
.wrong-list {{
  display: grid;
  gap: 10px;
  margin-top: 16px;
}}
.wrong-item {{
  border-left: 4px solid var(--bad);
  background: white;
  border-radius: 6px;
  padding: 11px 12px;
}}
.wrong-item strong {{ display: block; margin-bottom: 4px; }}
.wrong-item span {{ color: var(--good); }}
.hidden {{ display: none !important; }}
@media (max-width: 720px) {{
  .app {{ padding: 14px; }}
  .topbar {{ display: block; }}
  .home-grid {{ grid-template-columns: 1fr; }}
  .button-row {{ display: grid; }}
  .btn {{ width: 100%; }}
  .meta {{ display: grid; }}
  .quiz-actions .exit {{ margin-left: 0; }}
  .question h2 {{ font-size: 1.08rem; }}
}}
</style>
</head>
<body>
<main class="app">
  <header class="topbar">
    <div class="title">
      <h1>Sachkundenachweis Hunde</h1>
      <p>Quiz zum privaten Ueben des Fragenkatalogs</p>
      <p class="source-note">
        Quelle:
        <a href="https://www.tieraerztekammer-nordrhein.de/tierhalter/sachkundebescheinigung-lhundg/" target="_blank" rel="noopener">
          Tierärztekammer Nordrhein, Fragebogen und Lösungsschablone
        </a>
        (gültig ab 01.01.2025).
      </p>
    </div>
  </header>

  <section id="home" class="screen active">
    <div class="home-grid">
      <div class="panel">
        <h2 class="section-title">Auswahl</h2>
        <div class="controls">
          <select id="categorySelect" aria-label="Kategorie"></select>
          <div class="button-row">
            <button class="btn primary" type="button" data-start="all">Alle Fragen</button>
            <button class="btn" type="button" data-start="category">Kategorie</button>
            <button class="btn" type="button" data-start="exam">Pruefung</button>
          </div>
          <button class="btn full" id="wrongStart" type="button">Fehler wiederholen</button>
        </div>
      </div>
      <aside class="stats" aria-label="Statistik">
        <div class="stat"><strong id="totalQuestions">0</strong><span>Fragen</span></div>
        <div class="stat"><strong id="categoryCount">0</strong><span>Kategorien</span></div>
        <div class="stat"><strong id="wrongCount">0</strong><span>Gemerkte Fehler</span></div>
      </aside>
    </div>
  </section>

  <section id="quiz" class="screen">
    <div class="quiz-head">
      <div class="progress" aria-hidden="true"><span id="progressFill"></span></div>
      <div class="meta">
        <span id="progressText"></span>
        <span class="badge" id="categoryBadge"></span>
      </div>
    </div>
    <article class="panel question">
      <h2 id="questionText"></h2>
      <img class="question-image hidden" id="questionImage" alt="">
      <div class="options" id="options"></div>
      <div class="feedback" id="feedback"></div>
      <div class="quiz-actions">
        <button class="btn primary" id="checkBtn" type="button">Antwort pruefen</button>
        <button class="btn primary hidden" id="nextBtn" type="button">Weiter</button>
        <button class="btn exit" id="exitBtn" type="button">Beenden</button>
      </div>
    </article>
  </section>

  <section id="results" class="screen">
    <div class="panel">
      <h2 class="section-title">Ergebnis</h2>
      <p class="result-score" id="resultScore"></p>
      <p class="result-note" id="resultNote"></p>
      <div class="button-row">
        <button class="btn primary" id="homeBtn" type="button">Startseite</button>
        <button class="btn" id="retryBtn" type="button">Fehler wiederholen</button>
        <button class="btn danger" id="clearWrongBtn" type="button">Fehlerliste leeren</button>
      </div>
    </div>
    <div class="wrong-list" id="wrongList"></div>
  </section>
</main>

<script>window.__QUESTION_DATA__={dataset_json};</script>
<script>
const DATA = window.__QUESTION_DATA__;
const STORE_KEY = "hund-sachkundenachweis-wrong-ids";
const state = {{
  questions: [],
  index: 0,
  selected: new Set(),
  checked: false,
  correct: 0,
  wrong: [],
}};

const $ = (id) => document.getElementById(id);
const screens = ["home", "quiz", "results"];

function showScreen(id) {{
  screens.forEach((screen) => $(screen).classList.toggle("active", screen === id));
  if (id === "home") renderHomeStats();
}}

function shuffle(items) {{
  const copy = [...items];
  for (let i = copy.length - 1; i > 0; i -= 1) {{
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }}
  return copy;
}}

function getWrongIds() {{
  try {{
    const parsed = JSON.parse(localStorage.getItem(STORE_KEY) || "[]");
    return Array.isArray(parsed) ? parsed.filter(Number.isInteger) : [];
  }} catch {{
    return [];
  }}
}}

function setWrongIds(ids) {{
  try {{
    localStorage.setItem(STORE_KEY, JSON.stringify([...new Set(ids)].sort((a, b) => a - b)));
  }} catch {{
    return;
  }}
  renderHomeStats();
}}

function addWrongId(id) {{
  setWrongIds([...getWrongIds(), id]);
}}

function removeWrongId(id) {{
  setWrongIds(getWrongIds().filter((wrongId) => wrongId !== id));
}}

function selectedCategoryId() {{
  return Number($("categorySelect").value);
}}

function renderHomeStats() {{
  $("totalQuestions").textContent = DATA.questions.length;
  $("categoryCount").textContent = DATA.categories.length;
  $("wrongCount").textContent = getWrongIds().length;
  $("wrongStart").disabled = getWrongIds().length === 0;
}}

function renderCategories() {{
  $("categorySelect").innerHTML = DATA.categories
    .map((category) => {{
      const count = DATA.questions.filter((question) => question.categoryId === category.id).length;
      return `<option value="${{category.id}}">${{category.id}}. ${{category.title}} (${{count}})</option>`;
    }})
    .join("");
}}

function startQuiz(mode) {{
  let questions = [];
  if (mode === "category") {{
    questions = DATA.questions.filter((question) => question.categoryId === selectedCategoryId());
  }} else if (mode === "exam") {{
    questions = shuffle(DATA.questions).slice(0, Math.min(30, DATA.questions.length));
  }} else if (mode === "wrong") {{
    const wrongIds = new Set(getWrongIds());
    questions = DATA.questions.filter((question) => wrongIds.has(question.id));
  }} else {{
    questions = DATA.questions;
  }}

  state.questions = shuffle(questions);
  state.index = 0;
  state.selected = new Set();
  state.checked = false;
  state.correct = 0;
  state.wrong = [];

  if (!state.questions.length) return;
  showScreen("quiz");
  renderQuestion();
}}

function currentQuestion() {{
  return state.questions[state.index];
}}

function renderQuestion() {{
  const question = currentQuestion();
  state.selected = new Set();
  state.checked = false;

  $("progressFill").style.width = `${{(state.index / state.questions.length) * 100}}%`;
  $("progressText").textContent = `Frage ${{state.index + 1}} von ${{state.questions.length}}`;
  $("categoryBadge").textContent = question.category;
  $("questionText").textContent = `${{question.id}}. ${{question.question}}`;

  const image = $("questionImage");
  if (question.image) {{
    image.src = question.image;
    image.alt = `Bild zu Frage ${{question.id}}`;
    image.classList.remove("hidden");
  }} else {{
    image.removeAttribute("src");
    image.alt = "";
    image.classList.add("hidden");
  }}

  $("options").innerHTML = question.options.map((option) => `
    <button class="option" type="button" data-option="${{option.id}}">
      <span class="letter">${{option.id}}</span>
      <span>${{escapeHtml(option.text)}}</span>
    </button>
  `).join("");

  document.querySelectorAll(".option").forEach((button) => {{
    button.addEventListener("click", () => toggleOption(button.dataset.option));
  }});

  $("feedback").className = "feedback";
  $("feedback").textContent = "";
  $("checkBtn").classList.remove("hidden");
  $("nextBtn").classList.add("hidden");
}}

function escapeHtml(value) {{
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}}

function toggleOption(optionId) {{
  if (state.checked) return;
  const question = currentQuestion();
  if (question.correctAnswers.length === 1) {{
    state.selected = new Set([optionId]);
  }} else if (state.selected.has(optionId)) {{
    state.selected.delete(optionId);
  }} else {{
    state.selected.add(optionId);
  }}
  document.querySelectorAll(".option").forEach((button) => {{
    button.classList.toggle("selected", state.selected.has(button.dataset.option));
  }});
}}

function sameAnswers(selected, correct) {{
  if (selected.size !== correct.length) return false;
  return correct.every((answer) => selected.has(answer));
}}

function checkAnswer() {{
  if (state.checked || state.selected.size === 0) return;
  const question = currentQuestion();
  const correctSet = new Set(question.correctAnswers);
  const isCorrect = sameAnswers(state.selected, question.correctAnswers);
  state.checked = true;

  document.querySelectorAll(".option").forEach((button) => {{
    const id = button.dataset.option;
    button.classList.remove("selected");
    if (correctSet.has(id)) button.classList.add("correct");
    if (state.selected.has(id) && !correctSet.has(id)) button.classList.add("wrong");
  }});

  const feedback = $("feedback");
  feedback.className = `feedback ${{isCorrect ? "good" : "bad"}}`;
  feedback.textContent = isCorrect
    ? "Richtig"
    : `Richtig: ${{question.correctAnswers.join(", ")}}`;

  if (isCorrect) {{
    state.correct += 1;
    removeWrongId(question.id);
  }} else {{
    state.wrong.push(question);
    addWrongId(question.id);
  }}

  $("checkBtn").classList.add("hidden");
  $("nextBtn").classList.remove("hidden");
}}

function nextQuestion() {{
  if (state.index + 1 >= state.questions.length) {{
    renderResults();
    showScreen("results");
    return;
  }}
  state.index += 1;
  renderQuestion();
}}

function renderResults() {{
  const total = state.questions.length;
  const percent = Math.round((state.correct / total) * 100);
  $("resultScore").textContent = `${{percent}}%`;
  $("resultNote").textContent = `${{state.correct}} richtig, ${{total - state.correct}} falsch`;
  $("retryBtn").disabled = state.wrong.length === 0 && getWrongIds().length === 0;

  $("wrongList").innerHTML = state.wrong.map((question) => `
    <div class="wrong-item">
      <strong>${{question.id}}. ${{escapeHtml(question.question)}}</strong>
      <span>Richtig: ${{question.correctAnswers.join(", ")}}</span>
    </div>
  `).join("");
}}

function clearWrongList() {{
  setWrongIds([]);
  state.wrong = [];
  renderResults();
}}

function bindEvents() {{
  document.querySelectorAll("[data-start]").forEach((button) => {{
    button.addEventListener("click", () => startQuiz(button.dataset.start));
  }});
  $("wrongStart").addEventListener("click", () => startQuiz("wrong"));
  $("checkBtn").addEventListener("click", checkAnswer);
  $("nextBtn").addEventListener("click", nextQuestion);
  $("exitBtn").addEventListener("click", () => showScreen("home"));
  $("homeBtn").addEventListener("click", () => showScreen("home"));
  $("retryBtn").addEventListener("click", () => startQuiz("wrong"));
  $("clearWrongBtn").addEventListener("click", clearWrongList);
}}

renderCategories();
renderHomeStats();
bindEvents();
{extra_script}
</script>
</body>
</html>
"""


def pwa_head() -> str:
    return """<meta name="theme-color" content="#295f6f">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Hunde Quiz">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="icons/icon-192.png">"""


def pwa_service_worker_registration() -> str:
    return """
if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("./service-worker.js").catch(() => {});
  });
}"""


def pwa_manifest() -> str:
    manifest = {
        "name": "Sachkundenachweis Hunde Quiz",
        "short_name": "Hunde Quiz",
        "description": "Quiz zum privaten Ueben des Sachkundenachweis-Fragenkatalogs.",
        "start_url": "./",
        "scope": "./",
        "display": "standalone",
        "background_color": "#f8f4ed",
        "theme_color": "#295f6f",
        "icons": [
            {
                "src": "icons/icon-192.png",
                "sizes": "192x192",
                "type": "image/png",
                "purpose": "any maskable",
            },
            {
                "src": "icons/icon-512.png",
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "any maskable",
            },
        ],
    }
    return json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"


def pwa_service_worker(cache_name: str) -> str:
    return """const CACHE_NAME = "__CACHE_NAME__";
const ASSETS = [
  "./",
  "./index.html",
  "./manifest.webmanifest",
  "./icons/icon-192.png",
  "./icons/icon-512.png"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => cache.addAll(ASSETS))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((key) => key !== CACHE_NAME).map((key) => caches.delete(key))
      ))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  if (event.request.method !== "GET") return;
  event.respondWith(
    caches.match(event.request).then((cached) => {
      if (cached) return cached;
      return fetch(event.request).then((response) => {
        const copy = response.clone();
        caches.open(CACHE_NAME).then((cache) => cache.put(event.request, copy));
        return response;
      });
    })
  );
});
""".replace("__CACHE_NAME__", cache_name)


def write_icon(path: Path, size: int) -> None:
    image = Image.new("RGB", (size, size), "#295f6f")
    draw = ImageDraw.Draw(image)
    padding = max(16, size // 12)
    draw.rounded_rectangle(
        (padding, padding, size - padding, size - padding),
        radius=size // 7,
        fill="#fffdf9",
    )
    draw.ellipse(
        (size * 0.24, size * 0.18, size * 0.76, size * 0.70),
        fill="#7d5a2f",
    )
    draw.ellipse(
        (size * 0.32, size * 0.30, size * 0.68, size * 0.80),
        fill="#f8f4ed",
    )
    draw.ellipse(
        (size * 0.38, size * 0.44, size * 0.45, size * 0.51),
        fill="#211b16",
    )
    draw.ellipse(
        (size * 0.55, size * 0.44, size * 0.62, size * 0.51),
        fill="#211b16",
    )
    draw.rounded_rectangle(
        (size * 0.44, size * 0.56, size * 0.56, size * 0.64),
        radius=size // 35,
        fill="#211b16",
    )
    try:
        font = ImageFont.truetype("Arial Bold.ttf", size // 5)
    except OSError:
        font = ImageFont.load_default()
    text = "SK"
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    draw.text(
        ((size - text_width) / 2, size * 0.76 - text_height / 2),
        text,
        fill="#295f6f",
        font=font,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def write_pwa_site(target_dir: Path, html: str, cache_name: str) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)
    (target_dir / "index.html").write_text(html, encoding="utf-8")
    (target_dir / "manifest.webmanifest").write_text(pwa_manifest(), encoding="utf-8")
    (target_dir / "service-worker.js").write_text(
        pwa_service_worker(cache_name),
        encoding="utf-8",
    )
    (target_dir / ".nojekyll").write_text("", encoding="utf-8")
    write_icon(target_dir / "icons" / "icon-192.png", 192)
    write_icon(target_dir / "icons" / "icon-512.png", 512)


def main() -> None:
    dataset = load_dataset()
    dataset_json = json.dumps(dataset, ensure_ascii=False, separators=(",", ":"))
    dataset_json = dataset_json.replace("</", "<\\/")
    cache_name = "hund-sachkundenachweis-pwa-" + hashlib.sha256(
        dataset_json.encode("utf-8")
    ).hexdigest()[:12]
    html = html_template(dataset_json)
    pwa_html = html_template(
        dataset_json,
        extra_head=pwa_head(),
        extra_script=pwa_service_worker_registration(),
    )
    for output_file in OUTPUT_FILES:
        output_file.parent.mkdir(parents=True, exist_ok=True)
        output_file.write_text(html, encoding="utf-8")
        print(f"Wrote {output_file.relative_to(ROOT)}")
    write_pwa_site(PWA_DIR, pwa_html, cache_name)
    print(f"Wrote {PWA_DIR.relative_to(ROOT)}")
    write_pwa_site(PAGES_DIR, pwa_html, cache_name)
    print(f"Wrote {PAGES_DIR.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
