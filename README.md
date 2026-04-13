# Superhouse Group AI Chatbot 🤖👞

A state-of-the-art, **"Smart Hybrid"** offline-and-online AI chatbot designed exclusively for the Superhouse Group of Institutions and corporate websites. This system is heavily optimized to run reliably at scale using negligible API costs while delivering a gorgeous user interface.

## 🌟 Key Features

* **Smart Hybrid Architecture (Offline & Online):** 
  Equipped with a `rapidfuzz` engine, the bot parses user spelling mistakes and conversational typos instantly, answering 90% of structural queries offline securely from its JSON database—yielding *zero API calls*.
* **Highly Available Auto-Failover:** 
  If a complex multi-lingual query runs into Google Server load limits (HTTP 503 errors on `gemini-2.5-flash`), the backend gracefully cycles seamlessly to `gemini-1.5-flash` to fetch the response smoothly without notifying the user.
* **Graceful Degradation:** 
  In the rare case of a total external AI blackout, the chatbot never throws technical errors. It falls back to a polite interface message pointing the user securely to the offline system.
* **Cross-Domain Embeddable UI:**
  The `widget.js` script features true cross-domain auto-discovery. Drop the script tag into ANY site (Wix, Wordpress, custom HTML), and it will magically trace back to the Python backend without hardcoding URLs.
* **Typing Spam Protection:** 
  Built-in Input & Button UI-locking ensures smooth, sequential querying, preventing impatient API request overlapping.

---

## 🛠️ Project Structure
```text
superhouse-chatbot/
│
├── app.py                     # Main Python Flask server (Routing & Hybrid AI Logic)
├── superhouse_data.json       # Structural knowledge database (The "Offline Brain")
├── requirements.txt           # Required Python packages
├── Procfile                   # Server definition for Render/Heroku deployments
├── .gitignore                 # Secures API key hiding .env from version control
└── static/
    ├── widget.js              # Injectable UI controller script
    └── widget.css             # Embedded beautiful UI styles
```

---

## 💻 How to Run Locally

1. **Clone/Download** this repository.
2. Ensure you have Python installed.
3. Open the terminal inside this folder and run:
   ```bash
   pip install -r requirements.txt
   ```
4. Create a `.env` file in the root directory (where `app.py` is) and add your API key:
   ```env
   GEMINI_API_KEY=your_actual_super_secret_ai_key_here
   ```
5. **Start the local server:**
   ```bash
   python app.py
   ```
6. Visit `http://127.0.0.1:5000` in your web browser to test the chatbot locally.

---

## 🚀 How to Deploy to Production (Render.com)

This app is production-ready. You can easily host it free of charge on [Render](https://render.com/).

1. **Push to GitHub**: Upload the entire codebase (excluding `.env`, which is safely ignored by `.gitignore`) to a new private GitHub Repository.
2. **Setup Render Web Service**: Login to Render, create a **New Web Service**, and link your new GitHub repository.
3. **Configure Build Settings**:
   * **Language/Env**: Python 3
   * **Build Command**: `pip install -r requirements.txt`
   * **Start Command**: `gunicorn app:app` (Pre-configured via Procfile logic!)
4. **Environment Variables**: Head into the advanced settings on the deployment page and input your `GEMINI_API_KEY` token manually.
5. **Deploy!**

## 🌐 Embedding the Widget Live

Once your backend is hosted (e.g., `https://superhouse-bot.onrender.com`), drop these two lines anywhere into the `<head>` or `<body>` tag of your official company website to instantly activate the UI globally:

```html
<link rel="stylesheet" href="https://superhouse-bot.onrender.com/static/widget.css" />
<script src="https://superhouse-bot.onrender.com/static/widget.js"></script>
```
