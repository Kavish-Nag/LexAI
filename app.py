"""
LexAI — AI Legislative Analyser
"""

import os
import json
import re
import textwrap

import requests
from flask import Flask, render_template, request, jsonify, session
from dotenv import load_dotenv

# ── Load .env file ────────────────────────────────────────────────────────────
load_dotenv()

# ── Flask setup ───────────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-change-in-production")

# ── Gemini config ─────────────────────────────────────────────────────────────
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL   = "gemini-2.0-flash"
GEMINI_URL     = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    f"{GEMINI_MODEL}:generateContent"
)

# ── Example legislation texts ─────────────────────────────────────────────────
EXAMPLES = {
    "dpdp": textwrap.dedent("""\
        THE DIGITAL PERSONAL DATA PROTECTION ACT, 2023

        Section 4. When can companies use your personal data?
        A company (called a "Data Fiduciary") can only use your personal information if:
        (a) you have clearly agreed to it, OR
        (b) it is needed for specific government or legal purposes listed in Section 7.

        Before using your data, the company must first tell you:
        — exactly what data they will use and why
        — how you can exercise your rights (like deleting your data)
        — how you can complain if something goes wrong

        Section 11. Your right to know what data a company holds about you.
        You have the right to ask any company:
        (a) a summary of what personal data they have about you
        (b) which other companies they have shared your data with
        (c) any other details about how your data is being used

        Section 13. Your right to delete your data.
        You can ask a company to erase your personal data at any time —
        unless the company is legally required to keep it."""),

    "rte": textwrap.dedent("""\
        THE RIGHT OF CHILDREN TO FREE AND COMPULSORY EDUCATION ACT, 2009

        Section 3. Every child between 6 and 14 years old has the right to free
        education at a local school until they finish elementary school.

        Section 12. What schools must provide:
        (a) Government schools must give free education to every child they admit.
        (b) Private schools built on government land must give free seats to at
            least 25% of their students from poorer families. The school cannot
            charge these children any fees.

        Section 17. Schools are not allowed to hit children or treat them in any
        way that harms them mentally. If a teacher does this, they can be punished
        under service rules.

        Section 18. No school can operate without a government certificate. If a
        school runs without a certificate it can be fined up to 1 lakh rupees, plus
        10,000 rupees for every day it continues illegally."""),

    "gst": textwrap.dedent("""\
        CENTRAL GOODS AND SERVICES TAX (AMENDMENT) — CLAUSE 14

        14A. You CANNOT claim Input Tax Credit (a tax refund for business purchases) if:
        (a) the seller has not paid the GST on that sale to the government;
        (b) your business has not filed GST returns for the 6 months before the
            period you are claiming for;
        (c) the total value of that purchase is over 10 lakh rupees in a financial year.

        Penalty:
        If you claim a tax credit you are not entitled to, you must pay back the
        full credit amount PLUS a penalty of 100% of that amount.
        Example: If you wrongly claimed 50,000 rupees, you will pay 1,00,000 total."""),

    "it": textwrap.dedent("""\
        INFORMATION TECHNOLOGY ACT, 2000 — SECTION 66A
        (Struck down by the Supreme Court in 2015 as unconstitutional)

        Section 66A said that if you send a message using a phone or computer that is:
        (a) grossly offensive or threatening in nature, OR
        (b) something you know is false, sent to cause annoyance or hatred, OR
        (c) an email designed to mislead someone about who sent it

        ...you could be sent to prison for up to 3 years, plus a fine.

        Important: The Supreme Court struck this down in 2015 in the Shreya Singhal
        case because the terms were too vague and the law was silencing free speech.
        This section no longer applies in India."""),
}

# ── Prompt builders ───────────────────────────────────────────────────────────

def build_analysis_prompt(legal_text: str, mode: str) -> str:
    mode_extra = {
        "summary": "Make the summary as clear and simple as possible.",
        "rights":  "Pay extra attention to rights given to individuals. List as many as you can find.",
        "flags":   "Pay extra attention to vague wording, harsh penalties, or clauses that could be misused.",
    }.get(mode, "")

    return f"""\
You are LexAI, a tool that explains laws to ordinary people in very simple everyday language.
Analyse the legal text below and respond ONLY with valid JSON — no extra text, no markdown, no code fences.

Use exactly this structure:
{{
  "summary": "3-4 sentences explaining what this law does in plain everyday English, as if talking to a teenager",
  "simplified": "One single sentence that captures the most important point (start with In short:)",
  "rights": ["short plain-English phrase", "another right"],
  "obligations": ["something you must do", "another duty"],
  "flags": ["short warning or concern", "another concern"],
  "score": 72,
  "scoreLabel": "High impact on everyday life",
  "scoreWhy": "One sentence in plain English explaining how this affects ordinary people"
}}

Rules:
- Use simple, clear everyday language. Avoid legal jargon.
  If you must use a legal term, explain it in brackets.
- Keep rights, obligations, and flags as SHORT phrases (5-8 words max each).
- Score is 0-100: 0 = barely affects anyone, 100 = changes everyday life dramatically.
- {mode_extra}

LEGAL TEXT:
{legal_text[:3500]}
"""


def build_qa_prompt(legal_text: str, question: str) -> str:
    return f"""\
This is the legal text we are discussing:

{legal_text[:2500]}

Answer this question in very simple plain English (2-3 sentences max),
as if explaining to someone with no legal knowledge:

"{question}"
"""


# ── Gemini API call ───────────────────────────────────────────────────────────

def call_gemini(prompt: str) -> str:
    """
    Send a prompt to the Gemini REST API and return the text response.
    Uses the requests library directly — no extra SDK needed.
    """
    key = GEMINI_API_KEY
    if not key or key.startswith("AIzaSy_PASTE"):
        raise ValueError(
            "No Gemini API key configured. "
            "Add GEMINI_API_KEY=your_key to your .env file. "
            "Get a free key at: https://aistudio.google.com/app/apikey"
        )

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.3,
            "maxOutputTokens": 900,
        },
    }

    resp = requests.post(
        GEMINI_URL,
        params={"key": key},
        json=payload,
        timeout=30,
    )

    if resp.status_code == 400:
        raise ValueError("Invalid Gemini API key. Please check your .env file.")
    if resp.status_code == 429:
        raise RuntimeError("Too many requests. Wait a moment and try again.")
    if not resp.ok:
        try:
            err = resp.json().get("error", {}).get("message", "")
        except Exception:
            err = resp.text
        raise RuntimeError(f"Gemini API error {resp.status_code}: {err}")

    data = resp.json()
    text = (
        data.get("candidates", [{}])[0]
        .get("content", {})
        .get("parts", [{}])[0]
        .get("text", "")
    )
    if not text:
        raise RuntimeError("Gemini returned an empty response. Please try again.")
    return text


def parse_json(raw: str) -> dict:
    """Strip markdown code fences and parse JSON from the Gemini response."""
    clean = re.sub(r"```(?:json)?", "", raw).strip().rstrip("`").strip()
    return json.loads(clean)


# ── Routes ────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    """Serve the main page."""
    key_configured = bool(
        GEMINI_API_KEY and not GEMINI_API_KEY.startswith("AIzaSy_PASTE")
    )
    return render_template("index.html", key_configured=key_configured)


@app.route("/api/examples")
def get_examples():
    """Return all example legislation texts as JSON."""
    return jsonify(EXAMPLES)


@app.route("/api/analyse", methods=["POST"])
def analyse():
    """
    Analyse a piece of legislation and return a structured breakdown.

    Request JSON body:
        { "text": "...", "mode": "summary | rights | flags" }

    Success response:
        { "summary": "...", "simplified": "...",
          "rights": [...], "obligations": [...], "flags": [...],
          "score": 72, "scoreLabel": "...", "scoreWhy": "..." }

    Error response:
        { "error": "plain English error message" }
    """
    data       = request.get_json(silent=True) or {}
    legal_text = (data.get("text") or "").strip()
    mode       = data.get("mode", "summary")

    if not legal_text:
        return jsonify({"error": "No legal text provided."}), 400
    if mode not in ("summary", "rights", "flags"):
        mode = "summary"

    # Store text in session so the /api/ask endpoint can use it
    session["legal_text"] = legal_text

    try:
        prompt = build_analysis_prompt(legal_text, mode)
        raw    = call_gemini(prompt)
        result = parse_json(raw)
        return jsonify(result)

    except ValueError as e:
        return jsonify({"error": str(e)}), 503
    except json.JSONDecodeError:
        return jsonify({"error": "The AI returned an unexpected response. Please try again."}), 502
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        return jsonify({"error": f"Something went wrong: {e}"}), 500


@app.route("/api/ask", methods=["POST"])
def ask():
    """
    Answer a follow-up question about the last analysed law.

    Request JSON body:
        { "question": "Does this law apply to me?" }

    Success response:
        { "answer": "Plain English answer..." }

    Error response:
        { "error": "..." }
    """
    data     = request.get_json(silent=True) or {}
    question = (data.get("question") or "").strip()

    if not question:
        return jsonify({"error": "No question provided."}), 400

    legal_text = session.get("legal_text", "")
    if not legal_text:
        return jsonify({
            "error": "No legislation has been analysed yet. Please analyse a law first."
        }), 400

    try:
        prompt = build_qa_prompt(legal_text, question)
        answer = call_gemini(prompt)
        return jsonify({"answer": answer.strip()})

    except (ValueError, RuntimeError) as e:
        return jsonify({"error": str(e)}), 503
    except Exception as e:
        return jsonify({"error": f"Something went wrong: {e}"}), 500


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    port  = int(os.getenv("FLASK_PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"

    print("=" * 55)
    print("  LexAI — AI Legislative Analyser")
    print("=" * 55)

    if not GEMINI_API_KEY or GEMINI_API_KEY.startswith("AIzaSy_PASTE"):
        print("  WARNING: No Gemini API key found.")
        print("  Copy .env.example to .env and add your key.")
        print("  Get a free key: https://aistudio.google.com/app/apikey")
    else:
        print("  Gemini API key loaded successfully")

    print(f"  Open in browser: http://localhost:{port}")
    print("=" * 55)

    app.run(debug=debug, port=port)
