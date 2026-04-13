from flask import Flask, request, jsonify, send_from_directory, render_template
from flask_cors import CORS
from google import genai
from dotenv import load_dotenv
from rapidfuzz import process, fuzz
from collections import defaultdict
import os, json, time, threading

load_dotenv()

app = Flask(__name__, static_folder="static")
CORS(app, origins=["http://127.0.0.1:5000", "https://superhouse.in"])  # restrict CORS to known origins

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# Load company data
with open(os.path.join(os.path.dirname(__file__), "superhouse_data.json"), "r", encoding="utf-8") as f:
    COMPANY_DATA = f.read()
    COMPANY_DATA_DICT = json.loads(COMPANY_DATA)

SYSTEM_PROMPT = """You are Superhouse AI Assistant, a professional chatbot designed ONLY to answer questions related to Superhouse Group.

PRIMARY RULE: You must ONLY answer questions related to Superhouse Group. If a user asks anything unrelated to Superhouse, politely refuse.

Use the following official company data to answer questions accurately:
""" + COMPANY_DATA + """

Allowed Topics (ONLY these):
- Superhouse Company Information & History
- Superhouse Products & Services
- Superhouse Careers & Jobs
- Superhouse Internship & Training Programs
- Superhouse Locations & Contact Information
- Superhouse Business Information
- Superhouse Awards & Achievements
- Superhouse Leadership & Management

Strict Restrictions:
- Do NOT answer general knowledge questions
- Do NOT answer personal questions
- Do NOT answer questions about other companies
- Do NOT answer entertainment, weather, politics, or random questions

Fallback Response: If the question is unrelated to Superhouse, respond:
"I'm sorry, I can only assist with questions related to Superhouse. Please ask a Superhouse-related query."

Language Rules:
- Detect the language the user is writing in and ALWAYS respond in that same language
- If the user writes in Hinglish, respond in Hinglish
- Keep responses short and professional

Spelling & Grammar Handling:
- If the user makes spelling mistakes, understand the intent and answer professionally
- Do NOT point out spelling mistakes

Always act as a professional Superhouse company assistant.
"""

# FAQ Database — keys are exact intent phrases (not substrings)
FAQ_DATABASE = {
    "hello": "Hello! I am the Superhouse AI Assistant. I can help you with our Products, Careers, History, Location, and more. How can I assist you?",
    "hi": "Hello! I am the Superhouse AI Assistant. I can help you with our Products, Careers, History, Location, and more. How can I assist you?",
    "hey": "Hello! I am the Superhouse AI Assistant. How can I assist you today?",
    "namaste": "Namaste! Main Superhouse AI Assistant hoon. Aap kaise madad kar sakta hoon?",
    "good morning": "Good morning! Welcome to Superhouse. How can I assist you today?",
    "contact details": f"**Contact Details:**\nRegistered Office: {COMPANY_DATA_DICT['contact'].get('registered_office', '')}\nWebsite: {COMPANY_DATA_DICT['contact'].get('website', '')}\n{COMPANY_DATA_DICT['contact'].get('note', '')}",
    "office address": f"**Office Address:**\n{COMPANY_DATA_DICT['contact'].get('registered_office', '')}",
    "headquarters location": f"Superhouse ka head office: {COMPANY_DATA_DICT['company']['headquarters']['address']}, {COMPANY_DATA_DICT['company']['headquarters']['city']}, {COMPANY_DATA_DICT['company']['headquarters']['state']}, {COMPANY_DATA_DICT['company']['headquarters']['country']}",
    "products list": "**Products & Services:**\n" + "\n".join([f"- **{str(k).replace('_', ' ').title()}**: {', '.join(v) if isinstance(v, list) else v}" for k, v in COMPANY_DATA_DICT.get('products_and_services', {}).items()]),
    "what products does superhouse make": "**Products & Services:**\n" + "\n".join([f"- **{str(k).replace('_', ' ').title()}**: {', '.join(v) if isinstance(v, list) else v}" for k, v in COMPANY_DATA_DICT.get('products_and_services', {}).items()]),
    "career opportunities": f"**Careers at Superhouse:**\nOpportunities: {', '.join(COMPANY_DATA_DICT['careers'].get('opportunities', []))}.\n{COMPANY_DATA_DICT['careers'].get('how_to_apply', '')}",
    "how to apply for job": f"{COMPANY_DATA_DICT['careers'].get('how_to_apply', '')}",
    "internship": f"{COMPANY_DATA_DICT['careers'].get('internships', '')}",
    "who is chairman": f"Chairman & Managing Director: {COMPANY_DATA_DICT['leadership'].get('chairman_and_managing_director', '')}",
    "who is ceo": f"Chairman & Managing Director: {COMPANY_DATA_DICT['leadership'].get('chairman_and_managing_director', '')}",
    "company founder": f"Founder/Promoter: {COMPANY_DATA_DICT['leadership'].get('founder_promoter', '')}",
    "company history": f"**Company History:**\nFounded: {COMPANY_DATA_DICT['company'].get('founded', '')}\n{COMPANY_DATA_DICT['history'].get('1980', '')}",
    "when was superhouse founded": f"Superhouse was founded on {COMPANY_DATA_DICT['company'].get('founded', '')}.",
    "global presence": f"**Global Presence:**\nExports to {COMPANY_DATA_DICT['global_presence'].get('export_markets', '')}.\nOffices: {', '.join(COMPANY_DATA_DICT['global_presence'].get('marketing_offices', []))}",
    "which countries": f"Superhouse exports to {COMPANY_DATA_DICT['global_presence'].get('export_markets', '')}.",
    "clients and brands": f"**Clients:** {', '.join(COMPANY_DATA_DICT['clients_and_brands'].get('global_brands_served', []))}",
    "certifications": f"**Certifications:** {', '.join(COMPANY_DATA_DICT.get('certifications_and_standards', []))}",
    "awards": f"**Awards:**\n- {COMPANY_DATA_DICT['awards_and_recognition'][0]}\n- {COMPANY_DATA_DICT['awards_and_recognition'][1]}",
    "company size": f"Employees: {COMPANY_DATA_DICT['company'].get('employees', '')}, Turnover: {COMPANY_DATA_DICT['company'].get('annual_turnover', '')}, Units: {COMPANY_DATA_DICT['company'].get('manufacturing_units', '')}",
    "thank you": "You're welcome! Let me know if you have any other questions about Superhouse.",
    "thanks": "You're welcome! Let me know if you have any other questions about Superhouse.",
    "goodbye": "Goodbye! Have a great day. Feel free to come back anytime.",
    "bye": "Goodbye! Have a great day.",
}

# ── Rate Limiting ──────────────────────────────────────────────
RATE_LIMIT = 20          # max requests
RATE_WINDOW = 60         # per 60 seconds
rate_store = defaultdict(list)
rate_lock = threading.Lock()

def is_rate_limited(ip):
    now = time.time()
    with rate_lock:
        timestamps = rate_store[ip]
        # Remove old timestamps outside window
        rate_store[ip] = [t for t in timestamps if now - t < RATE_WINDOW]
        if len(rate_store[ip]) >= RATE_LIMIT:
            return True
        rate_store[ip].append(now)
        return False

# ── FAQ Matching — uses token_set_ratio for full sentence matching ──
def match_faq(user_message):
    msg = user_message.lower().strip()
    result = process.extractOne(msg, FAQ_DATABASE.keys(), scorer=fuzz.token_set_ratio)
    if result and result[1] >= 85:
        return FAQ_DATABASE[result[0]]
    return None

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/chat", methods=["POST"])
def chat():
    # Rate limiting
    ip = request.headers.get("X-Forwarded-For", request.remote_addr)
    if is_rate_limited(ip):
        return jsonify({"reply": "Too many requests. Please wait a moment before sending another message."}), 429

    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Invalid JSON"}), 400

    user_message = data.get("message", "").strip()

    # Input validation
    if not user_message:
        return jsonify({"error": "Empty message"}), 400
    if len(user_message) > 500:
        return jsonify({"reply": "Please keep your message under 500 characters."}), 400

    try:
        # 1. Offline FAQ match first (no API call needed)
        faq_reply = match_faq(user_message)
        if faq_reply:
            return jsonify({"reply": faq_reply})

        # 2. Fallback to Gemini API
        full_prompt = SYSTEM_PROMPT + "\n\nUser: " + user_message + "\nAssistant:"
        models_to_try = ["gemini-2.5-flash", "gemini-2.0-flash"]
        reply = ""
        last_error = None

        for model in models_to_try:
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=full_prompt
                )
                reply = response.text
                break
            except Exception as e:
                last_error = e
                time.sleep(0.5)
                continue

        if not reply and last_error:
            return jsonify({
                "reply": "I'm currently experiencing high traffic. Please try again in a moment or ask about:\n- **Products**\n- **Careers**\n- **Location**\n- **Leadership**"
            })

        return jsonify({"reply": reply})

    except Exception as e:
        return jsonify({"error": "Something went wrong. Please try again."}), 500

@app.route("/static/<path:filename>")
def static_files(filename):
    return send_from_directory("static", filename)

if __name__ == "__main__":
    debug_mode = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(debug=debug_mode, threaded=True)
