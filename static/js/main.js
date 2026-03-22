/**
 * LexAI — Frontend JavaScript
 * Talks to the Flask backend (/api/analyse, /api/ask, /api/examples)
 */

/* ── State ─────────────────────────────────────────────────── */
let currentMode = "summary";

const LOAD_STEPS = [
  "Reading the document…",
  "Finding the key sections…",
  "Translating legal jargon…",
  "Identifying your rights…",
  "Checking for red flags…",
  "Writing a plain-English summary…",
];

/* ── DOM refs ───────────────────────────────────────────────── */
const legalTA   = document.getElementById("legal");
const charCount = document.getElementById("charCount");
const clearBtn  = document.getElementById("clearBtn");
const goBtn     = document.getElementById("goBtn");
const errBox    = document.getElementById("errBox");
const loadStep  = document.getElementById("loadStep");

/* ── Boot: load examples from server ───────────────────────── */
let EXAMPLES = {};

fetch("/api/examples")
  .then(r => r.json())
  .then(data => { EXAMPLES = data; })
  .catch(() => {});

/* ── Example chips ──────────────────────────────────────────── */
document.getElementById("chips").addEventListener("click", e => {
  const chip = e.target.closest(".chip");
  if (!chip) return;
  const key = chip.dataset.key;
  if (EXAMPLES[key]) {
    legalTA.value = EXAMPLES[key];
    updateCharCount();
  }
});

/* ── Char counter ───────────────────────────────────────────── */
function updateCharCount() {
  charCount.textContent = legalTA.value.length.toLocaleString() + " chars";
}

legalTA.addEventListener("input", updateCharCount);

/* ── Clear ──────────────────────────────────────────────────── */
clearBtn.addEventListener("click", () => {
  legalTA.value = "";
  updateCharCount();
});

/* ── Mode tabs ──────────────────────────────────────────────── */
document.querySelectorAll(".mode").forEach(btn => {
  btn.addEventListener("click", () => {
    currentMode = btn.dataset.mode;
    document.querySelectorAll(".mode").forEach(b => b.classList.remove("on"));
    btn.classList.add("on");
  });
});

/* ── Error helpers ──────────────────────────────────────────── */
function showErr(msg) {
  errBox.textContent = msg;
  errBox.style.display = "block";
}

function hideErr() {
  errBox.style.display = "none";
}

/* ── Analyse ────────────────────────────────────────────────── */
goBtn.addEventListener("click", analyse);

async function analyse() {
  hideErr();
  const text = legalTA.value.trim();
  if (!text) {
    showErr("Please paste some legal text first.");
    return;
  }

  /* Show loading */
  document.getElementById("emptyState").style.display = "none";
  document.getElementById("results").classList.remove("on");
  document.getElementById("loading").classList.add("on");
  document.getElementById("qaBar").classList.remove("on");
  document.getElementById("qaMsgs").innerHTML = "";
  goBtn.disabled = true;

  /* Animate loading steps */
  let si = 0;
  const timer = setInterval(() => {
    si = (si + 1) % LOAD_STEPS.length;
    loadStep.textContent = LOAD_STEPS[si];
  }, 900);

  try {
    const res = await fetch("/api/analyse", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, mode: currentMode }),
    });

    clearInterval(timer);
    const data = await res.json();

    if (!res.ok) {
      showErr("⚠ " + (data.error || "Something went wrong. Please try again."));
      document.getElementById("loading").classList.remove("on");
      document.getElementById("emptyState").style.display = "block";
      return;
    }

    renderResults(data);

  } catch (err) {
    clearInterval(timer);
    document.getElementById("loading").classList.remove("on");
    document.getElementById("emptyState").style.display = "block";
    showErr("⚠ Could not reach the server. Is Flask running?");
  } finally {
    goBtn.disabled = false;
  }
}

/* ── Render results ─────────────────────────────────────────── */
function renderResults(r) {
  document.getElementById("loading").classList.remove("on");

  document.getElementById("sumText").textContent       = r.summary || "—";
  document.getElementById("simplifiedText").textContent = r.simplified || "";

  fillTags("rTags", r.rights,      "g");
  fillTags("oTags", r.obligations, "a");
  fillTags("fTags", r.flags,       "r");

  const sc  = Math.min(100, Math.max(0, r.score || 50));
  const col = sc >= 70 ? "var(--red)" : sc >= 40 ? "var(--amber)" : "var(--green)";

  document.getElementById("sFill").style.background = col;
  setTimeout(() => { document.getElementById("sFill").style.width = sc + "%"; }, 80);

  const sNum = document.getElementById("sNum");
  sNum.textContent = sc + "/100";
  sNum.style.color = col;

  document.getElementById("sDesc").textContent =
    (r.scoreLabel || "") + (r.scoreWhy ? ": " + r.scoreWhy : "");

  document.getElementById("results").classList.add("on");
  document.getElementById("qaBar").classList.add("on");
}

function fillTags(id, items, cls) {
  const el = document.getElementById(id);
  el.innerHTML = "";
  if (!items || !items.length) {
    el.innerHTML = `<span class="tag none">None found in this text</span>`;
    return;
  }
  items.forEach(t => {
    const s = document.createElement("span");
    s.className = "tag " + cls;
    s.textContent = t;
    el.appendChild(s);
  });
}

/* ── Q&A ────────────────────────────────────────────────────── */
document.getElementById("qaBtn").addEventListener("click", ask);
document.getElementById("qaInput").addEventListener("keydown", e => {
  if (e.key === "Enter") ask();
});

async function ask() {
  const input   = document.getElementById("qaInput");
  const question = input.value.trim();
  if (!question) return;

  input.value = "";
  const msgs = document.getElementById("qaMsgs");

  /* User bubble */
  const uMsg = document.createElement("div");
  uMsg.className = "msg user";
  uMsg.textContent = question;
  msgs.appendChild(uMsg);
  msgs.scrollTop = msgs.scrollHeight;

  /* AI typing bubble */
  const aMsg = document.createElement("div");
  aMsg.className = "msg ai";
  aMsg.textContent = "…";
  msgs.appendChild(aMsg);
  msgs.scrollTop = msgs.scrollHeight;

  try {
    const res = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });

    const data = await res.json();
    aMsg.textContent = res.ok
      ? (data.answer || "Sorry, I couldn't find an answer in this legal text.")
      : "⚠ " + (data.error || "Something went wrong.");

  } catch {
    aMsg.textContent = "⚠ Could not reach the server. Is Flask running?";
  }

  msgs.scrollTop = msgs.scrollHeight;
}
