const messagesEl = document.getElementById("messages");
const liveStatus = document.getElementById("liveStatus");
const micButton = document.getElementById("micButton");
const micLabel = document.getElementById("micLabel");
const micIcon = document.getElementById("micIcon");
const messageInput = document.getElementById("messageInput");
const sendButton = document.getElementById("sendButton");
const speakToggle = document.getElementById("speakToggle");
const clearButton = document.getElementById("clearButton");
const emergencyPanel = document.getElementById("emergencyPanel");
const themeToggle = document.getElementById("themeToggle");
const privacyButton = document.getElementById("privacyButton");
const privacyPanel = document.getElementById("privacyPanel");
const connectionStatus = document.getElementById("connectionStatus");
const toast = document.getElementById("toast");

let conversation = [];
let recognition = null;
let listening = false;
let voiceReplies = true;
let selectedLanguage = "ta-IN";
let shouldRestart = false;
let autoListen = true;
let isSpeaking = false;
let restartTimer = null;

function setStatus(text) {
  liveStatus.textContent = text;
  document.getElementById("headerStatus").textContent = text;
}

function addBubble(role, text) {
  const bubble = document.createElement("div");
  bubble.className = `bubble ${role}`;
  const label = document.createElement("span");
  label.textContent = role === "user" ? "You" : "Natural AI";
  const paragraph = document.createElement("p");
  paragraph.textContent = text;
  bubble.append(label, paragraph);
  messagesEl.appendChild(bubble);
  bubble.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function restartListening(delay = 300) {
  if (!autoListen || listening || !recognition) return;
  clearTimeout(restartTimer);
  restartTimer = setTimeout(() => {
    if (!autoListen || listening || isSpeaking) return;
    recognition.lang = selectedLanguage;
    try { recognition.start(); } catch (_) {}
  }, delay);
}

function naturalVoice(text, lang = selectedLanguage) {
  if (!voiceReplies || !("speechSynthesis" in window)) {
    setStatus("I am listening for the next part of our conversation.");
    shouldRestart = true;
    restartListening();
    return;
  }
  window.speechSynthesis.cancel();
  if (listening && recognition) {
    shouldRestart = false;
    recognition.stop();
  }
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = lang;
  utterance.rate = 0.82;
  utterance.pitch = 1.03;
  utterance.onstart = () => {
    isSpeaking = true;
    micButton.classList.remove("listening");
    micLabel.textContent = "SPEAKING...";
    micIcon.textContent = "🔊";
    setStatus("Natural AI is speaking. Tap the microphone to interrupt.");
  };
  utterance.onend = utterance.onerror = () => {
    isSpeaking = false;
    micLabel.textContent = "TAP TO TALK";
    micIcon.textContent = "🎙️";
    setStatus("I am listening for the next part of our conversation.");
    shouldRestart = true;
    restartListening();
  };
  const voices = window.speechSynthesis.getVoices();
  const prefix = lang.split("-")[0].toLowerCase();
  const match = voices.find(v => v.lang.toLowerCase() === lang.toLowerCase())
    || voices.find(v => v.lang.toLowerCase().startsWith(prefix));
  if (match) utterance.voice = match;
  window.speechSynthesis.speak(utterance);
}

async function sendMessage(text, options = {}) {
  const clean = text.trim();
  if (!clean) return;
  addBubble("user", clean);
  conversation.push({ role: "user", content: clean });
  messageInput.value = "";
  setStatus("I'm listening to your words and preparing an answer...");
  micButton.classList.add("processing");
  sendButton.disabled = true;

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ messages: conversation, language: selectedLanguage })
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Something went wrong.");

    selectedLanguage = data.language || selectedLanguage;
    conversation.push({ role: "assistant", content: data.reply });
    conversation = conversation.slice(-12);
    addBubble("assistant", data.reply);

    if (data.emergency) {
      emergencyPanel.hidden = false;
      setStatus("I have shared urgent guidance. Please choose what to do next.");
    } else {
      setStatus("Tap the microphone when you want to reply.");
    }
    naturalVoice(data.reply, selectedLanguage);
  } catch (error) {
    const message = error.message || "Please try again.";
    addBubble("assistant", message);
    setStatus("Please try again when you are ready.");
  } finally {
    micButton.classList.remove("processing");
    sendButton.disabled = false;
  }
}

function setupRecognition() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    micButton.disabled = true;
    setStatus("Voice listening is not supported here. Please type or use Chrome.");
    return;
  }

  recognition = new SpeechRecognition();
  recognition.lang = selectedLanguage;
  recognition.continuous = true;
  recognition.interimResults = true;

  recognition.onstart = () => {
    listening = true;
    micButton.classList.add("listening");
    micLabel.textContent = "LISTENING...";
    micIcon.textContent = "●";
    setStatus("I am listening. Speak slowly or in any language.");
  };

  recognition.onresult = event => {
    let finalText = "";
    let interimText = "";
    for (let i = event.resultIndex; i < event.results.length; i++) {
      if (event.results[i].isFinal) finalText += event.results[i][0].transcript;
      else interimText += event.results[i][0].transcript;
    }
    if (interimText) setStatus(interimText);
    if (finalText.trim()) sendMessage(finalText.trim());
  };

  recognition.onerror = event => {
    if (event.error === "aborted") return;
    listening = false;
    micButton.classList.remove("listening");
    micLabel.textContent = "TAP TO TALK";
    micIcon.textContent = "🎙️";
    if (event.error === "not-allowed") setStatus("Microphone permission is blocked. Please allow it in browser settings.");
    else setStatus("I didn't catch that clearly. Please speak once more.");
  };

  recognition.onend = () => {
    listening = false;
    micButton.classList.remove("listening");
    micLabel.textContent = "TAP TO TALK";
    micIcon.textContent = "🎙️";
    if (shouldRestart) restartListening(350);
  };
}

micButton.addEventListener("click", () => {
  if (!recognition) setupRecognition();
  if (!recognition) return;
  if (isSpeaking) {
    window.speechSynthesis?.cancel();
    isSpeaking = false;
  }
  if (listening) {
    shouldRestart = false;
    recognition.stop();
  } else {
    shouldRestart = true;
    recognition.lang = selectedLanguage;
    try { recognition.start(); } catch { setStatus("Please wait a moment, then tap the microphone again."); }
  }
});

sendButton.addEventListener("click", () => sendMessage(messageInput.value));
messageInput.addEventListener("keydown", event => {
  if (event.key === "Enter") sendMessage(messageInput.value);
});

document.querySelectorAll(".language").forEach(button => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".language").forEach(item => item.classList.remove("active"));
    button.classList.add("active");
    selectedLanguage = button.dataset.lang;
    if (recognition) recognition.lang = selectedLanguage;
    fetch("/api/preferences", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ language: selectedLanguage, voice_replies: voiceReplies })
    }).catch(() => {});
  });
});

speakToggle.addEventListener("click", () => {
  voiceReplies = !voiceReplies;
  speakToggle.textContent = voiceReplies ? "🔊" : "🔇";
  speakToggle.setAttribute("aria-pressed", String(voiceReplies));
  speakToggle.setAttribute("aria-label", voiceReplies ? "Turn voice replies off" : "Turn voice replies on");
  if (!voiceReplies) window.speechSynthesis?.cancel();
});

clearButton.addEventListener("click", () => {
  conversation = [];
  messagesEl.innerHTML = "";
  addBubble("assistant", "Chat cleared. How can I help you now?");
  setStatus("Tap the microphone and start talking.");
  window.speechSynthesis?.cancel();
});

document.getElementById("talkAction").addEventListener("click", () => {
  micButton.click();
});

document.getElementById("helpAction").addEventListener("click", () => {
  sendMessage("Please help me. I can explain everyday things, phones, messages, directions, cooking or services.");
});

document.getElementById("emergencyAction").addEventListener("click", () => {
  emergencyPanel.hidden = false;
  setStatus("Emergency assistance is open. No call has been placed automatically.");
});

document.getElementById("closeEmergency").addEventListener("click", () => {
  emergencyPanel.hidden = true;
  setStatus("Tap the microphone when you are ready.");
});

document.getElementById("readTextButton").addEventListener("click", () => {
  const lastAssistant = [...messagesEl.querySelectorAll(".bubble.assistant p")].pop();
  if (lastAssistant) naturalVoice(lastAssistant.textContent);
});

function showToast(message) {
  if (!toast) return;
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => toast.classList.remove("show"), 3200);
}

function setConnectionStatus(online) {
  if (!connectionStatus) return;
  connectionStatus.classList.toggle("offline", !online);
  connectionStatus.innerHTML = online ? "<i></i> Connected" : "<i></i> Reconnecting";
}

async function checkConnection() {
  try {
    const response = await fetch("/health", { cache: "no-store" });
    setConnectionStatus(response.ok);
  } catch (_) {
    setConnectionStatus(false);
  }
}

const savedTheme = localStorage.getItem("natural-ai-theme");
if (savedTheme === "dark") document.body.classList.add("dark");

if (themeToggle) {
  themeToggle.textContent = document.body.classList.contains("dark") ? "☀" : "☾";
  themeToggle.addEventListener("click", () => {
    document.body.classList.toggle("dark");
    const dark = document.body.classList.contains("dark");
    localStorage.setItem("natural-ai-theme", dark ? "dark" : "light");
    themeToggle.textContent = dark ? "☀" : "☾";
    themeToggle.setAttribute("aria-label", dark ? "Switch to light theme" : "Switch to dark theme");
  });
}

if (privacyButton) privacyButton.addEventListener("click", () => {
  privacyPanel.hidden = false;
});

document.querySelectorAll("[data-close]").forEach(button => {
  button.addEventListener("click", () => {
    const panel = document.getElementById(button.dataset.close);
    if (panel) panel.hidden = true;
  });
});

window.addEventListener("online", () => { setConnectionStatus(true); showToast("Connection restored"); });
window.addEventListener("offline", () => { setConnectionStatus(false); showToast("You appear to be offline"); });
checkConnection();
setInterval(checkConnection, 30000);

setupRecognition();

fetch("/api/preferences").then(r => r.json()).then(preferences => {
  selectedLanguage = preferences.language || "ta-IN";
  voiceReplies = Boolean(preferences.voice_replies);
  document.querySelectorAll(".language").forEach(button => {
    button.classList.toggle("active", button.dataset.lang === selectedLanguage);
  });
  if (recognition) recognition.lang = selectedLanguage;
}).catch(() => {});
