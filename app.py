import os
import re
import sqlite3
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from openai import OpenAI
from pydantic import BaseModel, Field

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "natural_ai.db"
app = FastAPI(
    title="Natural AI",
    description="A multilingual, accessible voice-first AI companion.",
    version="1.0.0",
    docs_url="/docs" if os.getenv("ENVIRONMENT", "development") == "development" else None,
    redoc_url="/redoc" if os.getenv("ENVIRONMENT", "development") == "development" else None,
)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "microphone=(self), camera=()"
    if request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "public, max-age=3600"
    return response


def db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db():
    with db() as connection:
        connection.executescript("""
        CREATE TABLE IF NOT EXISTS preferences (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            language TEXT NOT NULL DEFAULT 'en-IN',
            voice_replies INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            remind_at TEXT,
            created_at TEXT NOT NULL
        );
        INSERT OR IGNORE INTO preferences (id, language, voice_replies) VALUES (1, 'en-IN', 1);
        """)


init_db()

SYSTEM_PROMPT = """
You are Natural AI, a warm, patient, helpful multilingual voice companion for elderly people.
- Reply naturally in the user's own language or mixed style. Support Tamil, Tanglish, Hindi, Hinglish,
  English, Telugu, Malayalam, Kannada, Bengali, and code-switching.
- Use short, simple, everyday sentences. Ask at most one simple follow-up question.
- Never shame language, mistakes, age, or lack of technology knowledge.
- Do not claim to be human, diagnose medical conditions, or invent current facts/actions.
- Medical or accident emergencies: encourage immediate professional help and mention India 112,
  but never tell the app it placed a call. Wait for the user to confirm an emergency action.
- Explain device steps one at a time. If confused, ask only for the next needed detail.
"""


class ChatRequest(BaseModel):
    messages: list[dict] = Field(min_length=1, max_length=20)
    language: str | None = None


class ChatResponse(BaseModel):
    reply: str
    language: str
    emergency: bool = False


class ReminderRequest(BaseModel):
    text: str = Field(min_length=1, max_length=300)
    remind_at: str | None = None


class PreferenceRequest(BaseModel):
    language: str = Field(min_length=2, max_length=10)
    voice_replies: bool = True


EMERGENCY_PATTERN = re.compile(
    r"(?i)(ambulance|emergency|accident|fallen|fall down|fell|hurt|bleeding|heart attack|"
    r"chest pain|cannot breathe|can't breathe|can't breath|difficulty breathing|need help|"
    r"danger|unconscious|seizure|stroke|call 112|"
    r"அவசரம்|அவசரநிலை|அம்புலன்ஸ்|உதவி வேண்டும்|உதவி செஞ்சுங்க|விழுந்த|"
    r"ரத்தம்|மூச்சு|மூச்சுத்திணறல்|மருத்துவ உதவி|சிகிச்சை வேண்டும்|"
    r"एम्बुलेंस|इमरजेंसी|मदद|खून|साँस|दम घुट|बेहोश|चक्कर|चेस्ट पेन)"
)


def detect_language(text: str) -> str:
    if re.search(r"[அ-ஹ]", text):
        return "ta-IN"
    if re.search(r"[ऀ-ॿ]", text):
        return "hi-IN"
    if re.search(r"[ఀ-౿]", text):
        return "te-IN"
    if re.search(r"[ം-ൿ]", text):
        return "ml-IN"
    if re.search(r"[କ-୿]", text):
        return "or-IN"
    if re.search(r"[ಅ-೿]", text):
        return "kn-IN"
    if re.search(r"[ঀ-৿]", text):
        return "bn-IN"

    lower = text.lower()
    tanglish_markers = ("vanakkam", "enna", "enakku", "illai", "irukku", "unga", "poganum", "romba")
    hinglish_markers = ("aap", "hain", "nahi", "kya", "mujhe", "acha", "bilkul", "dikha")
    if any(marker in lower for marker in tanglish_markers):
        return "ta-IN"
    if any(marker in lower for marker in hinglish_markers):
        return "hi-IN"
    return "en-IN"


@app.get("/")
def home():
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/health")
def health():
    key = os.getenv("OPENAI_API_KEY", "")
    ai_configured = bool(key and key != "put_your_api_key_here")
    return {
        "status": "ok",
        "service": "Natural AI",
        "ai_ready": ai_configured,
        "environment": os.getenv("ENVIRONMENT", "development"),
    }


@app.get("/api/preferences")
def get_preferences():
    with db() as connection:
        row = connection.execute("SELECT language, voice_replies FROM preferences WHERE id = 1").fetchone()
    return dict(row)


@app.put("/api/preferences")
def update_preferences(body: PreferenceRequest):
    with db() as connection:
        connection.execute(
            "UPDATE preferences SET language=?, voice_replies=? WHERE id=1",
            (body.language, 1 if body.voice_replies else 0),
        )
    return {"status": "saved", "language": body.language, "voice_replies": body.voice_replies}


@app.post("/api/reminders")
def create_reminder(body: ReminderRequest):
    with db() as connection:
        cursor = connection.execute(
            "INSERT INTO reminders (text, remind_at, created_at) VALUES (?, ?, ?)",
            (body.text, body.remind_at, datetime.now().isoformat()),
        )
        reminder_id = cursor.lastrowid
    return {"status": "saved", "id": reminder_id, "text": body.text, "remind_at": body.remind_at}


@app.get("/api/reminders")
def list_reminders():
    with db() as connection:
        rows = connection.execute("SELECT id, text, remind_at, created_at FROM reminders ORDER BY id DESC").fetchall()
    return {"reminders": [dict(row) for row in rows]}


@app.post("/api/chat", response_model=ChatResponse)
def chat(body: ChatRequest):
    api_key = os.getenv("OPENAI_API_KEY")
    safe_messages = []
    last_user_text = ""
    for item in body.messages[-12:]:
        role = item.get("role")
        content = item.get("content")
        if role in ("user", "assistant") and isinstance(content, str) and content.strip():
            safe_messages.append({"role": role, "content": content[:4000]})
            if role == "user":
                last_user_text = content

    if not safe_messages or safe_messages[-1]["role"] != "user":
        raise HTTPException(status_code=400, detail="Please send a message.")

    detected = detect_language(last_user_text)
    emergency = bool(EMERGENCY_PATTERN.search(last_user_text))
    if emergency:
        emergency_replies = {
            "ta-IN": "அவசர நிலைமையாகத் தெரிகிறது. உடனே அருகில் உள்ள நபரிடம் சொல்லுங்கள் அல்லது 112-க்கு அழைக்கவும். இந்தச் செயலில் நான் அழைப்பு செய்யவில்லை. உயிருக்கு ஆபத்து இருந்தால் இப்போது emergency call செய்யுங்கள்.",
            "hi-IN": "यह बहुत जरूरी स्थिति लग रही है। तुरंत पास के किसी व्यक्ति को बताइए या 112 पर कॉल करें। मैं खुद कॉल नहीं कर रहा हूँ। अगर जान का खतरा है, तो अभी पेशेवर मदद लें।",
            "en-IN": "This sounds urgent. Please tell someone nearby or call 112 in India now. I cannot place a call. If life may be in danger, contact emergency professionals immediately.",
        }
        return ChatResponse(reply=emergency_replies.get(detected, emergency_replies["en-IN"]), language=detected, emergency=True)

    if not api_key or api_key == "put_your_api_key_here":
        raise HTTPException(status_code=503, detail="API key missing. Add OPENAI_API_KEY to .env and restart the server.")

    try:
        client = OpenAI(api_key=api_key)
        response = client.responses.create(
            model=os.getenv("OPENAI_MODEL", "gpt-5.5"),
            instructions=SYSTEM_PROMPT + f"\nDetected language: {detected}. Continue in the user's natural style.",
            input=safe_messages,
            max_output_tokens=350,
        )
        answer = (response.output_text or "").strip()
        if not answer:
            answer = "I couldn't hear that clearly. Could you please say it once more?"
        return ChatResponse(reply=answer, language=detected)
    except Exception as exc:
        print(f"AI request failed: {type(exc).__name__}: {exc}")
        raise HTTPException(status_code=502, detail="The AI service is unavailable right now. Please try again.")


@app.exception_handler(HTTPException)
async def http_error_handler(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail, "status": exc.status_code})
