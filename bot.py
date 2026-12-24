# ==========================================
# ODAI AI V2 - COMPLETE WEB APP
# Main file: bot.py
# ==========================================

import os
import re
import hmac
import secrets
import sqlite3
from datetime import datetime
from functools import wraps

import requests
from flask import (
    Flask, request, redirect, url_for, session,
    jsonify, flash, render_template
)
from werkzeug.security import generate_password_hash, check_password_hash
from jinja2 import DictLoader

# ---------------- CONFIGURATION ----------------

app = Flask(__name__)

app.secret_key = os.getenv("SECRET_KEY", "CHANGE_THIS_SECRET_KEY")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.getenv("COOKIE_SECURE", "0") == "1"

DB_PATH = os.getenv("DB_PATH", "odai_ai.db")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
OWNER_EMAIL = os.getenv("OWNER_EMAIL", "").strip().lower()

# ---------------- DATABASE ----------------

def get_db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_database():
    with get_db() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(conversation_id)
                    REFERENCES conversations(id)
            )
        """)


init_database()


# ---------------- SECURITY ----------------

def get_user():
    user_id = session.get("user_id")

    if not user_id:
        return None

    with get_db() as con:
        return con.execute(
            "SELECT id, username, email FROM users WHERE id=?",
            (user_id,)
        ).fetchone()


def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not get_user():
            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return wrapper


def owner_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        user = get_user()

        if not user:
            return redirect(url_for("login"))

        if not OWNER_EMAIL or user["email"].lower() != OWNER_EMAIL:
            return "غير مصرح لك بالدخول", 403

        return function(*args, **kwargs)

    return wrapper


def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)

    return session["csrf_token"]


def check_csrf():
    supplied = (
        request.headers.get("X-CSRF-Token")
        or request.form.get("csrf_token")
    )

    saved = session.get("csrf_token")

    return bool(
        saved and supplied
        and hmac.compare_digest(saved, supplied)
    )


@app.before_request
def prepare_session():
    csrf_token()


@app.context_processor
def global_template_values():
    return {
        "signed_user": get_user(),
        "csrf": csrf_token()
    }


# ---------------- DESIGN ----------------

CSS = r"""
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700;800;900&display=swap');

:root {
    --bg:#0d0e14;
    --panel:#171923;
    --panel2:#202331;
    --text:#f4f4fa;
    --muted:#9a9daf;
    --line:#303342;
    --purple:#8970f3;
    --cyan:#65d5cf;
}

* {
    box-sizing:border-box;
}

body {
    margin:0;
    background:var(--bg);
    color:var(--text);
    font-family:'Cairo',sans-serif;
    min-height:100vh;
}

a {
    color:inherit;
    text-decoration:none;
}

button,input,textarea {
    font:inherit;
}

.topbar {
    height:70px;
    display:flex;
    justify-content:space-between;
    align-items:center;
    padding:0 5%;
    border-bottom:1px solid #ffffff12;
}

.brand {
    display:flex;
    align-items:center;
    gap:10px;
    font-size:19px;
    font-weight:900;
}

.logo {
    width:38px;
    height:38px;
    border-radius:12px;
    background:linear-gradient(140deg,#a18aff,#5d51c9);
    display:grid;
    place-items:center;
    font-weight:900;
}

.brand span:last-child {
    color:#a18aff;
}

.top-actions {
    display:flex;
    align-items:center;
    gap:15px;
    font-size:13px;
}

.top-actions form {
    margin:0;
}

button {
    cursor:pointer;
}

.primary {
    border:0;
    background:linear-gradient(110deg,#9275fa,#6658ce);
    color:white;
    padding:12px 20px;
    border-radius:11px;
    font-weight:800;
}

.secondary {
    border:1px solid var(--line);
    background:transparent;
    color:white;
    padding:11px 18px;
    border-radius:11px;
}

.hero {
    max-width:1100px;
    margin:85px auto;
    padding:0 25px;
    display:grid;
    grid-template-columns:1fr 1fr;
    gap:55px;
    align-items:center;
}

.eyebrow {
    color:#ad9aff;
    font-size:13px;
    font-weight:800;
}

.hero h1 {
    font-size:65px;
    line-height:1.25;
    margin:18px 0;
}

.gradient {
    background:linear-gradient(90deg,#a58cff,#65d7d0);
    -webkit-background-clip:text;
    color:transparent;
}

.hero p {
    color:var(--muted);
    line-height:2;
}

.hero-buttons {
    display:flex;
    gap:12px;
    margin-top:25px;
}

.preview {
    background:#191b27;
    border:1px solid #ffffff18;
    padding:22px;
    border-radius:22px;
    box-shadow:0 25px 80px #0008;
}

.preview-title {
    border-bottom:1px solid var(--line);
    padding-bottom:15px;
    color:#c8c8d6;
}

.preview-message {
    background:#252837;
    padding:15px;
    border-radius:13px;
    margin:18px 0;
    line-height:1.9;
    font-size:13px;
}

.features {
    max-width:1050px;
    margin:0 auto 60px;
    padding:0 20px;
    display:grid;
    grid-template-columns:repeat(3,1fr);
    gap:15px;
}

.feature {
    background:var(--panel);
    border:1px solid #ffffff12;
    padding:20px;
    border-radius:15px;
}

.feature p {
    color:var(--muted);
    font-size:12px;
}

.auth-wrap {
    min-height:calc(100vh - 70px);
    display:grid;
    place-items:center;
    padding:25px;
}

.auth-card {
    width:min(100%,430px);
    background:var(--panel);
    border:1px solid #ffffff15;
    border-radius:22px;
    padding:32px;
}

.auth-card h1 {
    margin-bottom:5px;
}

.auth-card p {
    color:var(--muted);
    font-size:13px;
}

.auth-form {
    display:grid;
    gap:11px;
    margin-top:25px;
}

.auth-form label {
    font-size:12px;
    color:#ccc;
}

.auth-form input {
    width:100%;
    background:#10121b;
    color:white;
    border:1px solid var(--line);
    border-radius:10px;
    padding:13px;
    outline:none;
}

.auth-form input:focus {
    border-color:var(--purple);
}

.auth-form button {
    margin-top:12px;
}

.flash {
    max-width:450px;
    margin:15px auto;
    background:#40272d;
    color:#ffb8c2;
    border-radius:10px;
    padding:12px;
    text-align:center;
    font-size:13px;
}

.app-shell {
    height:calc(100vh - 70px);
    display:flex;
}

.sidebar {
    width:270px;
    flex:none;
    background:#11131b;
    border-left:1px solid var(--line);
    padding:17px;
    display:flex;
    flex-direction:column;
}

.new-chat {
    background:#262139;
    border:1px solid #554b82;
    color:white;
    padding:12px;
    border-radius:10px;
    text-align:right;
    margin:20px 0;
}

.side-label {
    color:#777c90;
    font-size:12px;
    margin-bottom:10px;
}

.conversation-list {
    overflow:auto;
}

.conversation-item {
    width:100%;
    text-align:right;
    padding:10px;
    border:0;
    background:transparent;
    color:#bfc0ce;
    border-radius:9px;
    margin-bottom:4px;
    font-size:12px;
    overflow:hidden;
    white-space:nowrap;
    text-overflow:ellipsis;
}

.conversation-item:hover,
.conversation-item.active {
    background:#252837;
    color:white;
}

.profile {
    margin-top:auto;
    padding-top:15px;
    border-top:1px solid var(--line);
    font-size:12px;
    overflow-wrap:anywhere;
}

.profile small {
    display:block;
    color:var(--muted);
}

.chat-main {
    flex:1;
    min-width:0;
    display:flex;
    flex-direction:column;
}

.chat-content {
    flex:1;
    overflow:auto;
    padding:35px 20px;
}

.welcome {
    max-width:700px;
    margin:9vh auto 20px;
    text-align:center;
}

.welcome-logo {
    width:60px;
    height:60px;
    margin:auto;
    border-radius:18px;
    display:grid;
    place-items:center;
    font-size:28px;
    font-weight:900;
    background:linear-gradient(140deg,#a18aff,#5d51c9);
}

.welcome h1 {
    font-size:36px;
}

.welcome p {
    color:var(--muted);
}

.suggestions {
    display:grid;
    grid-template-columns:1fr 1fr;
    gap:10px;
    margin-top:30px;
}

.suggestions button {
    background:var(--panel);
    border:1px solid var(--line);
    color:#ddd;
    padding:14px;
    border-radius:11px;
    text-align:right;
}

.messages {
    max-width:800px;
    margin:auto;
    display:grid;
    gap:22px;
}

.message {
    display:flex;
    gap:12px;
    line-height:1.9;
    white-space:pre-wrap;
    overflow-wrap:anywhere;
    font-size:14px;
}

.message.user {
    flex-direction:row-reverse;
}

.avatar {
    width:30px;
    height:30px;
    flex:none;
    border-radius:9px;
    background:#7864db;
    display:grid;
    place-items:center;
    font-weight:900;
}

.message.user .avatar {
    background:#28766e;
}

.message-content {
    max-width:calc(100% - 45px);
    padding:5px 0;
}

.message.user .message-content {
    background:#202331;
    padding:10px 14px;
    border-radius:12px;
}

.composer-wrap {
    padding:12px 20px 18px;
}

.composer {
    max-width:800px;
    margin:auto;
    display:flex;
    align-items:flex-end;
    gap:10px;
    background:#191b25;
    border:1px solid #363949;
    border-radius:15px;
    padding:10px;
}

.composer textarea {
    flex:1;
    resize:none;
    max-height:170px;
    background:transparent;
    color:white;
    border:0;
    outline:0;
    padding:8px;
}

.composer button {
    width:38px;
    height:38px;
    border:0;
    border-radius:10px;
    background:var(--purple);
    color:white;
    font-size:22px;
}

.disclaimer {
    text-align:center;
    color:#74798b;
    font-size:10px;
    margin-top:9px;
}

.owner-page {
    max-width:1000px;
    margin:45px auto;
    padding:0 20px;
}

.stats {
    display:grid;
    grid-template-columns:1fr 1fr;
    gap:15px;
    margin:25px 0;
}

.stat {
    background:var(--panel);
    border:1px solid var(--line);
    padding:20px;
    border-radius:14px;
}

.stat strong {
    display:block;
    font-size:30px;
}

table {
    width:100%;
    border-collapse:collapse;
    background:var(--panel);
    font-size:12px;
}

th,td {
    padding:12px;
    text-align:right;
    border-bottom:1px solid var(--line);
}

th {
    color:#b5a4ff;
}

@media(max-width:800px) {
    .hero {
        grid-template-columns:1fr;
        text-align:center;
        margin:45px auto;
    }

    .hero h1 {
        font-size:45px;
    }

    .hero-buttons {
        justify-content:center;
        flex-wrap:wrap;
    }

    .features {
        grid-template-columns:1fr;
    }

    .sidebar {
        position:fixed;
        z-index:10;
        right:0;
        top:0;
        bottom:0;
        height:100vh;
        transform:translateX(110%);
        transition:.2s;
        box-shadow:-15px 0 40px #0008;
    }

    .sidebar.open {
        transform:translateX(0);
    }

    .mobile-head {
        display:flex !important;
    }

    .suggestions {
        grid-template-columns:1fr;
    }

    .welcome h1 {
        font-size:27px;
    }

    .topbar {
        padding:0 15px;
    }

    .user-chip {
        display:none;
    }
}

.mobile-head {
    display:none;
    padding:12px 15px;
    border-bottom:1px solid var(--line);
    align-items:center;
    gap:12px;
}

.mobile-head button {
    background:none;
    color:white;
    border:0;
    font-size:21px;
}
"""

# ---------------- HTML TEMPLATES ----------------

BASE_HTML = r"""
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0d0e14">
<title>{{ title }} - ODAI AI V2</title>
<style>{{ css|safe }}</style>
</head>
<body>

<header class="topbar">
    <a class="brand" href="/">
        <span class="logo">O</span>
        <span>ODAI <span>AI</span> V2</span>
    </a>

    <div class="top-actions">
    {% if signed_user %}
        <span class="user-chip">{{ signed_user.username }}</span>
        {% if owner %}
            <a href="/owner">لوحة المالك</a>
        {% endif %}
        <form method="post" action="/logout">
            <input type="hidden" name="csrf_token" value="{{ csrf }}">
            <button class="secondary">خروج</button>
        </form>
    {% else %}
        <a href="/login">تسجيل الدخول</a>
        <a href="/register" class="primary">إنشاء حساب</a>
    {% endif %}
    </div>
</header>

{% with notices = get_flashed_messages() %}
    {% for notice in notices %}
        <div class="flash">{{ notice }}</div>
    {% endfor %}
{% endwith %}

{{ body|safe }}

</body>
</html>
"""

INDEX_HTML = r"""
<main class="hero">
    <section>
        <div class="eyebrow">✦ مساعدك الذكي الجديد</div>
        <h1>فكرتك تبدأ<br><span class="gradient">من هنا.</span></h1>
        <p>
            اسأل، اتعلم، اكتب، وبرمج.
            مساحة واحدة لمحادثاتك مع الذكاء الاصطناعي.
        </p>

        <div class="hero-buttons">
            <a class="primary" href="/register">ابدأ مجانًا ←</a>
            <a class="secondary" href="/login">عندي حساب</a>
        </div>
    </section>

    <section class="preview">
        <div class="preview-title">ODAI AI — مساعدك الذكي</div>
        <div class="preview-message">
            أهلًا بيك! أنا ODAI AI.
            أقدر أساعدك في الكتابة والبرمجة والتعلم.
        </div>
        <div class="preview-message">
            احكيلي فكرتك، ونقسمها لخطوات واضحة ونبدأ.
        </div>
        <div class="preview-message">اكتب رسالتك هنا... ↑</div>
    </section>
</main>

<section class="features">
    <article class="feature">
        <h3>✦ ذكاء اصطناعي</h3>
        <p>اسأل وتناقش بلغتك المفضلة.</p>
    </article>
    <article class="feature">
        <h3>▤ محادثات محفوظة</h3>
        <p>ارجع لمحادثاتك في أي وقت.</p>
    </article>
    <article class="feature">
        <h3>⌘ مساعد برمجة</h3>
        <p>مساعدة في الأكواد والأفكار والتعلم.</p>
    </article>
</section>
"""

LOGIN_HTML = r"""
<main class="auth-wrap">
<section class="auth-card">
    <div class="logo">O</div>
    <div class="eyebrow">أهلًا بعودتك</div>
    <h1>تسجيل الدخول</h1>
    <p>ادخل لحسابك عشان تكمل محادثاتك.</p>

    <form method="post" class="auth-form">
        <input type="hidden" name="csrf_token" value="{{ csrf }}">

        <label>البريد الإلكتروني</label>
        <input name="email" type="email" required autocomplete="email"
               placeholder="name@example.com">

        <label>كلمة المرور</label>
        <input name="password" type="password" required
               autocomplete="current-password" placeholder="كلمة المرور">

        <button class="primary">دخول إلى حسابي</button>
    </form>

    <p>ليس لديك حساب؟ <a href="/register">إنشاء حساب جديد</a></p>
</section>
</main>
"""

REGISTER_HTML = r"""
<main class="auth-wrap">
<section class="auth-card">
    <div class="logo">O</div>
    <div class="eyebrow">ابدأ رحلتك</div>
    <h1>إنشاء حساب</h1>
    <p>حسابك هيحفظ محادثاتك بشكل خاص.</p>

    <form method="post" class="auth-form">
        <input type="hidden" name="csrf_token" value="{{ csrf }}">

        <label>اسم المستخدم</label>
        <input name="username" required minlength="2" maxlength="32"
               autocomplete="username" placeholder="اسمك">

        <label>البريد الإلكتروني</label>
        <input name="email" type="email" required autocomplete="email"
               placeholder="name@example.com">

        <label>كلمة المرور</label>
        <input name="password" type="password" required minlength="8"
               autocomplete="new-password" placeholder="8 أحرف على الأقل">

        <button class="primary">إنشاء الحساب</button>
    </form>

    <p>عندك حساب بالفعل؟ <a href="/login">سجّل الدخول</a></p>
</section>
</main>
"""

CHAT_HTML = r"""
<div class="app-shell">

<aside class="sidebar" id="sidebar">
    <a class="brand" href="/">
        <span class="logo">O</span>
        <span>ODAI AI V2</span>
    </a>

    <button class="new-chat" id="newChat">＋ محادثة جديدة</button>

    <div class="side-label">محادثاتك السابقة</div>

    <div class="conversation-list" id="conversationList">
        {% for c in conversations %}
        <button class="conversation-item" data-id="{{ c.id }}">
            ◌ {{ c.title }}
        </button>
        {% endfor %}
    </div>

    <div class="profile">
        <b>{{ user.username }}</b>
        <small>{{ user.email }}</small>
    </div>
</aside>

<main class="chat-main">

    <div class="mobile-head">
        <button id="menuToggle">☰</button>
        <b>ODAI AI V2</b>
    </div>

    <div class="chat-content" id="chatContent">

        <div class="welcome" id="welcome">
            <div class="welcome-logo">O</div>
            <div class="eyebrow">جاهز نبدأ؟</div>
            <h1>إيه اللي في بالك <span class="gradient">النهارده؟</span></h1>
            <p>اختار اقتراح أو اكتب سؤالك بنفسك.</p>

            <div class="suggestions">
                <button data-prompt="ساعدني أتعلم مهارة جديدة خطوة بخطوة">
                    ✦ تعلّم حاجة جديدة
                </button>
                <button data-prompt="ساعدني أكتب رسالة احترافية">
                    ✎ اكتبلي حاجة
                </button>
                <button data-prompt="اشرحلي فكرة برمجية بطريقة بسيطة">
                    ⌘ افهم البرمجة
                </button>
                <button data-prompt="اقترح عليّ أفكار لمشروع مميز">
                    ◇ اقترح أفكار
                </button>
            </div>
        </div>

        <div class="messages" id="messages"></div>
    </div>

    <div class="composer-wrap">
        <form class="composer" id="chatForm">
            <textarea id="messageInput" rows="1"
                      placeholder="اكتب رسالتك إلى ODAI AI..."
                      maxlength="12000"></textarea>
            <button id="sendButton" type="submit">↑</button>
        </form>

        <div class="disclaimer">
            قد يخطئ الذكاء الاصطناعي؛ راجع المعلومات المهمة بنفسك.
        </div>
    </div>

</main>
</div>

<script>
window.ODAI_CSRF = {{ csrf|tojson }};
</script>

<script>
const form = document.getElementById("chatForm");

if (form) {
    const input = document.getElementById("messageInput");
    const messages = document.getElementById("messages");
    const welcome = document.getElementById("welcome");
    const sendButton = document.getElementById("sendButton");
    const list = document.getElementById("conversationList");

    let conversationId = null;

    function addMessage(role, text) {
        welcome.style.display = "none";

        const row = document.createElement("div");
        row.className = "message " + role;

        const avatar = document.createElement("div");
        avatar.className = "avatar";
        avatar.textContent = role === "user" ? "أنت" : "O";

        const content = document.createElement("div");
        content.className = "message-content";
        content.textContent = text;

        row.appendChild(avatar);
        row.appendChild(content);
        messages.appendChild(row);

        const area = document.getElementById("chatContent");
        area.scrollTop = area.scrollHeight;

        return content;
    }

    async function sendMessage(text) {
        text = (text || "").trim();

        if (!text || sendButton.disabled) return;

        addMessage("user", text);

        input.value = "";
        input.style.height = "auto";
        sendButton.disabled = true;

        const waiting = addMessage("assistant", "جاري التفكير...");

        try {
            const response = await fetch("/api/chat", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRF-Token": window.ODAI_CSRF
                },
                body: JSON.stringify({
                    message: text,
                    conversation_id: conversationId
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || "حصل خطأ.");
            }

            waiting.textContent = data.answer;
            conversationId = data.conversation_id;

            if (!list.querySelector('[data-id="' + conversationId + '"]')) {
                const item = document.createElement("button");
                item.className = "conversation-item active";
                item.dataset.id = conversationId;
                item.textContent = "◌ " + text.slice(0, 42);
                list.prepend(item);
            }

        } catch (error) {
            waiting.textContent = error.message;
        } finally {
            sendButton.disabled = false;
            input.focus();
        }
    }

    form.addEventListener("submit", function(event) {
        event.preventDefault();
        sendMessage(input.value);
    });

    input.addEventListener("input", function() {
        input.style.height = "auto";
        input.style.height = Math.min(input.scrollHeight, 170) + "px";
    });

    document.querySelectorAll("[data-prompt]").forEach(button => {
        button.addEventListener("click", () => {
            sendMessage(button.dataset.prompt);
        });
    });

    document.getElementById("newChat").addEventListener("click", () => {
        conversationId = null;
        messages.innerHTML = "";
        welcome.style.display = "block";

        document.querySelectorAll(".conversation-item")
            .forEach(item => item.classList.remove("active"));

        document.getElementById("sidebar").classList.remove("open");
        input.focus();
    });

    list.addEventListener("click", async event => {
        const item = event.target.closest("[data-id]");
        if (!item) return;

        try {
            const response = await fetch(
                "/api/conversations/" + item.dataset.id
            );

            const data = await response.json();

            if (!response.ok) throw new Error(data.error);

            conversationId = data.id;
            messages.innerHTML = "";
            welcome.style.display = "none";

            data.messages.forEach(message => {
                addMessage(
                    message.role === "user" ? "user" : "assistant",
                    message.content
                );
            });

            document.querySelectorAll(".conversation-item")
                .forEach(x => x.classList.toggle("active", x === item));

            document.getElementById("sidebar").classList.remove("open");

        } catch (error) {
            alert(error.message || "تعذر فتح المحادثة.");
        }
    });

    document.getElementById("menuToggle").addEventListener("click", () => {
        document.getElementById("sidebar").classList.toggle("open");
    });
}
</script>
"""

OWNER_HTML = r"""
<main class="owner-page">
    <div class="eyebrow">إدارة الموقع</div>
    <h1>لوحة المالك</h1>
    <p>إحصائيات ODAI AI V2.</p>

    <div class="stats">
        <div class="stat">
            <small>عدد المستخدمين</small>
            <strong>{{ user_count }}</strong>
        </div>
        <div class="stat">
            <small>عدد المحادثات</small>
            <strong>{{ chat_count }}</strong>
        </div>
    </div>

    <h2>أحدث المستخدمين</h2>

    <table>
        <thead>
            <tr>
                <th>#</th>
                <th>المستخدم</th>
                <th>البريد الإلكتروني</th>
                <th>تاريخ التسجيل</th>
            </tr>
        </thead>
        <tbody>
        {% for u in users %}
            <tr>
                <td>{{ u.id }}</td>
                <td>{{ u.username }}</td>
                <td>{{ u.email }}</td>
                <td>{{ u.created_at[:10] }}</td>
            </tr>
        {% endfor %}
        </tbody>
    </table>
</main>
"""

# Jinja templates are kept inside this Python file.
app.jinja_loader = DictLoader({
    "base.html": BASE_HTML,
    "index.html": INDEX_HTML,
    "login.html": LOGIN_HTML,
    "register.html": REGISTER_HTML,
    "chat.html": CHAT_HTML,
    "owner.html": OWNER_HTML
})


def render_page(template, title, **kwargs):
    user = get_user()
    is_owner = bool(
        user and OWNER_EMAIL
        and user["email"].lower() == OWNER_EMAIL
    )

    body = render_template(
        template,
        css=CSS,
        csrf=csrf_token(),
        signed_user=user,
        owner=is_owner,
        **kwargs
    )

    return render_template(
        "base.html",
        title=title,
        css=CSS,
        body=body,
        signed_user=user,
        owner=is_owner,
        csrf=csrf_token()
    )

# ---------------- HOME ----------------

@app.route("/")
def index():
    if get_user():
        return redirect(url_for("chat"))

    return render_page("index.html", "الرئيسية")


# ---------------- REGISTER ----------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if get_user():
        return redirect(url_for("chat"))

    if request.method == "POST":

        if not check_csrf():
            flash("طلب غير صالح. حاول مرة أخرى.")
            return redirect(url_for("register"))

        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if len(username) < 2 or len(username) > 32:
            flash("اسم المستخدم لازم يكون من حرفين إلى 32 حرفًا.")

        elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            flash("اكتب بريدًا إلكترونيًا صحيحًا.")

        elif len(password) < 8:
            flash("كلمة المرور لازم تكون 8 أحرف على الأقل.")

        else:
            try:
                with get_db() as con:
                    cursor = con.execute("""
                        INSERT INTO users
                        (username,email,password_hash,created_at)
                        VALUES(?,?,?,?)
                    """, (
                        username,
                        email,
                        generate_password_hash(password),
                        datetime.utcnow().isoformat()
                    ))

                    new_id = cursor.lastrowid

                session.clear()
                session["user_id"] = new_id
                csrf_token()

                return redirect(url_for("chat"))

            except sqlite3.IntegrityError:
                flash("البريد الإلكتروني مستخدم بالفعل.")

    return render_page("register.html", "إنشاء حساب")


# ---------------- LOGIN ----------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if get_user():
        return redirect(url_for("chat"))

    if request.method == "POST":

        if not check_csrf():
            flash("طلب غير صالح. حاول مرة أخرى.")
            return redirect(url_for("login"))

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        with get_db() as con:
            user = con.execute(
                "SELECT * FROM users WHERE email=?",
                (email,)
            ).fetchone()

        if user and check_password_hash(
            user["password_hash"], password
        ):
            session.clear()
            session["user_id"] = user["id"]
            csrf_token()

            return redirect(url_for("chat"))

        flash("البريد الإلكتروني أو كلمة المرور غير صحيحة.")

    return render_page("login.html", "تسجيل الدخول")


# ---------------- LOGOUT ----------------

@app.post("/logout")
@login_required
def logout():

    if not check_csrf():
        return "طلب غير صالح", 400

    session.clear()
    return redirect(url_for("index"))


# ---------------- CHAT PAGE ----------------

@app.route("/chat")
@login_required
def chat():

    user = get_user()

    with get_db() as con:
        conversations = con.execute("""
            SELECT id,title,created_at
            FROM conversations
            WHERE user_id=?
            ORDER BY id DESC
        """, (user["id"],)).fetchall()

    return render_page(
        "chat.html",
        "المحادثة",
        user=user,
        conversations=conversations
    )


# ---------------- LOAD CONVERSATION ----------------

@app.get("/api/conversations/<int:conversation_id>")
@login_required
def load_conversation(conversation_id):

    user = get_user()

    with get_db() as con:

        conversation = con.execute("""
            SELECT id,title
            FROM conversations
            WHERE id=? AND user_id=?
        """, (conversation_id, user["id"])).fetchone()

        if not conversation:
            return jsonify(error="المحادثة غير موجودة."), 404

        messages = con.execute("""
            SELECT role,content
            FROM messages
            WHERE conversation_id=?
            ORDER BY id
        """, (conversation_id,)).fetchall()

    return jsonify({
        "id": conversation["id"],
        "title": conversation["title"],
        "messages": [
            {
                "role": m["role"],
                "content": m["content"]
            }
            for m in messages
        ]
    })


# ---------------- AI CHAT ----------------

@app.post("/api/chat")
@login_required
def api_chat():

    if not check_csrf():
        return jsonify(error="طلب غير صالح."), 400

    if not GROQ_API_KEY:
        return jsonify(
            error="لم يتم إعداد GROQ_API_KEY في إعدادات الموقع."
        ), 503

    payload = request.get_json(silent=True) or {}

    message = str(payload.get("message", "")).strip()
    conversation_id = payload.get("conversation_id")

    if not message:
        return jsonify(error="اكتب رسالتك أولًا."), 400

    if len(message) > 12000:
        return jsonify(error="الرسالة طويلة جدًا."), 400

    user = get_user()

    with get_db() as con:

        if conversation_id:

            conversation = con.execute("""
                SELECT id,title
                FROM conversations
                WHERE id=? AND user_id=?
            """, (conversation_id, user["id"])).fetchone()

            if not conversation:
                return jsonify(error="المحادثة غير موجودة."), 404

        else:

            title = message[:42]

            if len(message) > 42:
                title += "..."

            cursor = con.execute("""
                INSERT INTO conversations
                (user_id,title,created_at)
                VALUES(?,?,?)
            """, (
                user["id"],
                title,
                datetime.utcnow().isoformat()
            ))

            conversation_id = cursor.lastrowid

        history = con.execute("""
            SELECT role,content
            FROM messages
            WHERE conversation_id=?
            ORDER BY id DESC
            LIMIT 16
        """, (conversation_id,)).fetchall()

        history = list(reversed(history))

        api_messages = [{
            "role": "system",
            "content": (
                "أنت ODAI AI V2، مساعد ذكي مفيد وواضح. "
                "تحدث بالعربية المصرية بشكل طبيعي عندما يكتب "
                "المستخدم بالعربية، وبدّل اللغة حسب طلبه. "
                "ساعد في التعلم والكتابة والبرمجة. "
                "لا تدّع تنفيذ شيء لم تنفذه."
            )
        }]

        for item in history:
            api_messages.append({
                "role": item["role"],
                "content": item["content"]
            })

        api_messages.append({
            "role": "user",
            "content": message
        })

        try:

            response = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {GROQ_API_KEY}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": GROQ_MODEL,
                    "messages": api_messages,
                    "temperature": 0.7,
                    "max_tokens": 1800
                },
                timeout=60
            )

            if response.status_code >= 400:

                detail = ""

                try:
                    detail = response.json().get(
                        "error", {}
                    ).get("message", "")
                except Exception:
                    pass

                return jsonify(
                    error=(
                        "تعذر الاتصال بمزود الذكاء الاصطناعي. "
                        + (detail[:200] or str(response.status_code))
                    )
                ), 502

            result = response.json()

            answer = result["choices"][0]["message"]["content"].strip()

            con.execute("""
                INSERT INTO messages
                (conversation_id,role,content,created_at)
                VALUES(?,?,?,?)
            """, (
                conversation_id,
                "user",
                message,
                datetime.utcnow().isoformat()
            ))

            con.execute("""
                INSERT INTO messages
                (conversation_id,role,content,created_at)
                VALUES(?,?,?,?)
            """, (
                conversation_id,
                "assistant",
                answer,
                datetime.utcnow().isoformat()
            ))

        except requests.Timeout:
            return jsonify(error="الرد اتأخر. جرّب مرة تانية."), 504

        except requests.RequestException:
            return jsonify(error="مشكلة في الاتصال. حاول مرة أخرى."), 502

        except (KeyError, ValueError, TypeError):
            return jsonify(error="وصل رد غير مفهوم من مزود الخدمة."), 502

    return jsonify({
        "answer": answer,
        "conversation_id": conversation_id
    })


# ---------------- DELETE CONVERSATION ----------------

@app.post("/api/delete-conversation/<int:conversation_id>")
@login_required
def delete_conversation(conversation_id):

    if not check_csrf():
        return jsonify(error="طلب غير صالح."), 400

    user = get_user()

    with get_db() as con:

        exists = con.execute("""
            SELECT id FROM conversations
            WHERE id=? AND user_id=?
        """, (conversation_id, user["id"])).fetchone()

        if not exists:
            return jsonify(error="المحادثة غير موجودة."), 404

        con.execute(
            "DELETE FROM messages WHERE conversation_id=?",
            (conversation_id,)
        )

        con.execute(
            "DELETE FROM conversations WHERE id=?",
            (conversation_id,)
        )

    return jsonify(ok=True)


# ---------------- OWNER PANEL ----------------

@app.route("/owner")
@login_required
@owner_required
def owner():

    with get_db() as con:

        user_count = con.execute(
            "SELECT COUNT(*) AS n FROM users"
        ).fetchone()["n"]

        chat_count = con.execute(
            "SELECT COUNT(*) AS n FROM conversations"
        ).fetchone()["n"]

        users = con.execute("""
            SELECT id,username,email,created_at
            FROM users
            ORDER BY id DESC
            LIMIT 100
        """).fetchall()

    return render_page(
        "owner.html",
        "لوحة المالك",
        user_count=user_count,
        chat_count=chat_count,
        users=users
    )


# ---------------- HEALTH / VERSION ----------------

@app.get("/health")
def health():
    return jsonify({
        "status": "ok",
        "app": "ODAI AI V2"
    })


@app.get("/version")
def version():
    return jsonify({
        "name": "ODAI AI V2",
        "version": "1.0.0",
        "type": "web"
    })


# ---------------- RUN ----------------

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "10000")),
        debug=False
    )
