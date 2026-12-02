# Natural AI

Natural AI is a working, multilingual voice-first companion built with FastAPI and a responsive browser interface. It supports Tamil, English, Hindi, Tanglish, Hinglish, and language detection for additional Indian scripts.

## Features

- Large accessible microphone and elderly-friendly controls
- Continuous browser speech recognition
- Interim listening feedback and spoken replies
- Tap-to-interrupt text-to-speech
- Automatic mixed-language and script detection
- Conversation context for the current session
- Preferences and reminders stored in SQLite
- Emergency phrase detection with explicit 112 confirmation UI
- Text fallback for users who cannot use voice input
- Reading the latest assistant reply aloud

## Requirements

- Windows 10/11
- Python 3.10 or newer
- Google Chrome recommended
- An OpenAI API key for AI-generated replies

## Setup

1. Open this project in VS Code.
2. Create and activate a virtual environment:

```powershell
python3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If activation is blocked, use:

```powershell
.\.venv\Scripts\activate.bat
```

3. Install dependencies:

```powershell
python -m pip install -r requirements.txt
python -m pip install pytest httpx
```

4. Copy `.env.example` to `.env` and add a real key:

```env
OPENAI_API_KEY=your_real_api_key
OPENAI_MODEL=gpt-5.5
```

Never share the API key or commit `.env`.

5. Start the server:

```powershell
python -m uvicorn app:app --reload
```

6. Open `http://127.0.0.1:8000` in Chrome and allow microphone access.

## Voice interaction

- Tap **Talk to AI** or the large microphone to begin listening.
- Recognition remains active across spoken turns in supported Chrome browsers.
- Tap the microphone during speech to interrupt the assistant and speak again.
- Use a language button to change speech recognition and voice output.
- When the voice toggle is off, recognition continues without spoken replies.
- Typed input remains available.

## Emergency assistance

Emergency phrases open guidance and an emergency panel. The app never places a call automatically. Calling 112 or another service requires the user to press the link or dial the number themselves.

The assistant does not diagnose medical conditions and is not a substitute for professional emergency or medical care.

## Testing

Run:

```powershell
python -m pytest -q
```

The test suite verifies health, page loading, language detection, emergency responses, preference storage, and reminder storage.

## Browser support

Browser speech recognition and installed speech voices vary. Chrome on Windows currently provides the most consistent experience. Speech recognition may require a secure local or HTTPS origin and microphone permission.

## GitHub and Render deployment

1. Create a GitHub repository and commit the project.
2. Confirm `.env`, `*.db`, `.venv/`, and caches are ignored.
3. In Render, create a Python Web Service and connect the repository.
4. Set `ENVIRONMENT=production`, `OPENAI_API_KEY` to the real secret, and optionally `OPENAI_MODEL`.
5. Render may use `render.yaml` for the build and start configuration.

Start command:

```text
uvicorn app:app --host 0.0.0.0 --port $PORT
```

API keys belong only in environment variables. Never place them in JavaScript, HTML, GitHub, or committed configuration files.

Browser microphone recognition is reliable on HTTPS or localhost. SQLite is suitable for initial deployment; use a Render persistent disk for durable preferences and reminders.

## Known limitations

- AI replies require internet access and a valid API key.
- Browser speech recognition accuracy varies with accent, language, and background noise.
- Text-to-speech uses voices installed in the browser or operating system.
- The app does not place calls, send messages, or create system reminders automatically.
