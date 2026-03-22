# LexAI — AI Legislative Analyser

Paste any law or legal clause and get a plain-English explanation — no lawyer needed.
Built with Python (Flask) + Google Gemini AI (free tier).

---

## Project Structure

```
lexai/
├── app.py                  ← Main Python/Flask server
├── requirements.txt        ← Python packages to install
├── .env.example            ← Template for your private config
├── .env                    ← YOUR private config (never share this)
├── .gitignore              ← Keeps .env out of GitHub
├── README.md               ← This file
├── templates/
│   └── index.html          ← Main HTML page
└── static/
    ├── css/
    │   └── style.css       ← All styles
    └── js/
        └── main.js         ← Frontend JavaScript
```

---

## Setup (Step by Step)

### Step 1 — Get a free Gemini API key
1. Go to **https://aistudio.google.com/app/apikey**
2. Sign in with any Google account
3. Click **Create API Key**
4. Copy the key (it starts with `AIzaSy...`)

### Step 2 — Create your `.env` file
Copy the example file and fill in your key:
```bash
cp .env.example .env
```
Open `.env` in any text editor and replace `AIzaSy_PASTE_YOUR_KEY_HERE` with your actual key:
```
GEMINI_API_KEY=AIzaSyYourActualKeyHere
```

### Step 3 — Install Python packages
Make sure you have Python 3.8+ installed, then run:
```bash
pip install -r requirements.txt
```

### Step 4 — Run the app
```bash
python app.py
```

### Step 5 — Open in browser
Visit: **http://localhost:5000**

---

## How to Use

1. Paste any legal text into the box (or click one of the examples)
2. Choose a mode:
   - **Summary** — plain English explanation of the whole law
   - **Rights** — focuses on what rights you have
   - **Watch out** — focuses on risks and red flags
3. Click **Explain this law**
4. After the analysis appears, ask follow-up questions in the chat box

---

## API Endpoints

| Method | URL | What it does |
|--------|-----|--------------|
| GET | `/` | Serves the main page |
| GET | `/api/examples` | Returns the example legislation texts |
| POST | `/api/analyse` | Analyses a piece of legislation |
| POST | `/api/ask` | Answers a follow-up question |

**POST /api/analyse** — body:
```json
{ "text": "The legal text...", "mode": "summary" }
```

**POST /api/ask** — body:
```json
{ "question": "Does this apply to me?" }
```

---

## Troubleshooting

**"No API key found"** — Make sure you created `.env` and added your Gemini key.

**"Invalid API key"** — Double-check you copied the full key from Google AI Studio.

**"Too many requests"** — The free Gemini tier has rate limits. Wait a minute and try again.

**Page not loading** — Make sure Flask is running (`python app.py`) and visit `http://localhost:5000`.

---

## Security Notes

- Your `.env` file contains your private API key 
- The API key is only used server-side (in `app.py`), never sent to the browser
