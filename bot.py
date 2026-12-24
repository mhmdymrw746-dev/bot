import os
import sqlite3
import secrets
import logging
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime
from functools import wraps

import requests
from flask import (
    Flask, request, session, redirect, url_for,
    render_template_string, jsonify, abort
)
from werkzeug.security import generate_password_hash, check_password_hash


# ==================================================
# ODAI AI V2 - SETTINGS
# ==================================================

APP_NAME = "ODAI AI V2"
APP_VERSION = "2.1.0"

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    SECRET_KEY = secrets.token_hex(32)
    logging.warning("Set a permanent SECRET_KEY in Render Environment.")

DB_PATH = os.getenv("DB_PATH", "odai_ai.db")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b").strip()
OWNER_EMAIL = os.getenv("OWNER_EMAIL", "").strip().lower()

app = Flask(__name__)
app.secret_key = SECRET_KEY

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE", "0") == "1",
    MAX_CONTENT_LENGTH=2 * 1024 * 1024,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("odai")


# ==================================================
# DATABASE
# ==================================================

@contextmanager
def get_db():
    """Open, commit/rollback, and always close SQLite connection."""
    db_file = Path(DB_PATH).expanduser()
    connection = None

    try:
        db_file.parent.mkdir(parents=True, exist_ok=True)

        connection = sqlite3.connect(
            str(db_file),
            timeout=30
        )
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 30000")

        yield connection
        connection.commit()

    except Exception:
        if connection:
            connection.rollback()
        logger.exception("Database operation failed")
        raise

    finally:
        if connection:
            connection.close()


def now():
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")


def init_database():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL DEFAULT 'محادثة جديدة',
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id)
                    REFERENCES users(id) ON DELETE CASCADE
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(conversation_id)
                    REFERENCES conversations(id) ON DELETE CASCADE
            )
        """)

        db.execute("""
            CREATE INDEX IF NOT EXISTS idx_conversations_user
            ON conversations(user_id)
        """)

        db.execute("""
            CREATE INDEX IF NOT EXISTS idx_messages_conversation
            ON messages(conversation_id)
        """)

    logger.info("ODAI database initialized.")


# ==================================================
# SECURITY
# ==================================================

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

    if (
        not supplied
        or not saved
        or not secrets.compare_digest(supplied, saved)
    ):
        abort(400, description="انتهت صلاحية الطلب. حدّث الصفحة وحاول مرة أخرى.")


def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            if request.path.startswith("/api/"):
                return jsonify({"error": "سجل دخولك أولاً."}), 401
            return redirect(url_for("login"))
        return function(*args, **kwargs)
    return wrapper


def owner_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not is_owner():
            abort(403)
        return function(*args, **kwargs)
    return wrapper


def is_owner():
    email = session.get("email", "").strip().lower()
    return bool(OWNER_EMAIL and email == OWNER_EMAIL)


def current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None

    with get_db() as db:
        return db.execute(
            "SELECT id, name, email FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()


# ==================================================
# DESIGN / HTML
# ==================================================

PAGE = r"""
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#090d18">
<title>{{ title }} | ODAI AI V2</title>

<style>
:root {
    --bg:#080c16;
    --panel:#101827;
    --panel2:#172238;
    --border:#26344d;
    --text:#f4f6ff;
    --muted:#9baac3;
    --accent:#7188ff;
    --accent2:#9b7bff;
    --danger:#e05b75;
}
* { box-sizing:border-box; }
body {
    margin:0;
    background:
        radial-gradient(ellipse at 15% 0%, #1a2450 0%, transparent 36%),
        radial-gradient(ellipse at 90% 30%, #20163e 0%, transparent 30%),
        var(--bg);
    color:var(--text);
    font-family:Arial,Tahoma,sans-serif;
    min-height:100vh;
}
a { color:inherit; text-decoration:none; }
button,input,textarea { font:inherit; }
button { cursor:pointer; }
.topbar {
    height:70px;
    padding:0 5%;
    display:flex;
    align-items:center;
    justify-content:space-between;
    border-bottom:1px solid #ffffff12;
    background:#090e1bd9;
    backdrop-filter:blur(16px);
    position:sticky;
    top:0;
    z-index:10;
}
.brand {
    font-size:22px;
    font-weight:900;
    letter-spacing:-1px;
    color:white;
}
.brand span {
    background:linear-gradient(90deg,#85a0ff,#bd8cff);
    -webkit-background-clip:text;
    background-clip:text;
    color:transparent;
}
.nav-actions {
    display:flex;
    align-items:center;
    gap:10px;
}
.btn {
    display:inline-flex;
    justify-content:center;
    align-items:center;
    gap:8px;
    border:0;
    border-radius:12px;
    padding:12px 18px;
    color:white;
    background:linear-gradient(110deg,var(--accent),var(--accent2));
    font-weight:bold;
    transition:.2s;
}
.btn:hover { transform:translateY(-1px); filter:brightness(1.1); }
.btn.secondary {
    background:#202d45;
    border:1px solid #35445f;
}
.btn.danger { background:#9e354d; }
.btn.small { padding:8px 11px; font-size:13px; }
.btn:disabled { opacity:.5; cursor:not-allowed; transform:none; }
.muted { color:var(--muted); }
.wrap { max-width:1180px; margin:35px auto; padding:0 18px; }
.panel {
    background:linear-gradient(145deg,#131e31ee,#0e1728ee);
    border:1px solid var(--border);
    border-radius:22px;
    box-shadow:0 18px 60px #0003;
}
.hero {
    padding:75px 22px;
    text-align:center;
    overflow:hidden;
    position:relative;
}
.hero:before {
    content:"";
    position:absolute;
    width:300px;
    height:300px;
    border-radius:50%;
    background:#667fff20;
    filter:blur(60px);
    top:-130px;
    right:calc(50% - 150px);
}
.hero-content { position:relative; }
.hero-tag {
    display:inline-block;
    border:1px solid #708bff66;
    background:#7188ff16;
    color:#b8c5ff;
    padding:9px 15px;
    border-radius:30px;
    font-size:13px;
}
.hero h1 {
    font-size:clamp(34px,6vw,60px);
    margin:22px 0 12px;
    line-height:1.2;
}
.gradient-text {
    background:linear-gradient(90deg,#91aaff,#c18bff);
    -webkit-background-clip:text;
    background-clip:text;
    color:transparent;
}
.hero p {
    color:#aab7ce;
    line-height:2;
    max-width:650px;
    margin:15px auto 25px;
}
.features {
    display:grid;
    grid-template-columns:repeat(3,1fr);
    gap:15px;
    margin-top:20px;
}
.feature { padding:22px; }
.feature-icon {
    width:45px;
    height:45px;
    display:grid;
    place-items:center;
    border-radius:14px;
    background:#7188ff20;
    font-size:22px;
    margin-bottom:15px;
}
.feature h3 { margin:5px 0 10px; }
.feature p { color:var(--muted); line-height:1.8; margin:0; }
.auth-card {
    max-width:440px;
    padding:28px;
    margin:45px auto;
}
.auth-card h1 { margin-top:0; }
.field { margin:17px 0; }
.field label {
    display:block;
    color:#d5def0;
    margin-bottom:8px;
}
.field input {
    width:100%;
    padding:14px;
    color:white;
    background:#080f1d;
    border:1px solid #34435d;
    border-radius:12px;
    outline:none;
}
.field input:focus { border-color:var(--accent); }
.notice {
    background:#263b61;
    border:1px solid #45639a;
    padding:12px;
    border-radius:12px;
    line-height:1.7;
    margin:15px 0;
}
.chat-layout {
    display:grid;
    grid-template-columns:270px minmax(0,1fr);
    gap:17px;
    min-height:calc(100vh - 135px);
}
.sidebar {
    padding:16px;
    height:calc(100vh - 135px);
    position:sticky;
    top:87px;
    overflow:auto;
}
.sidebar-title {
    color:#aab8d0;
    font-size:13px;
    margin:24px 5px 10px;
}
.conversation-link {
    display:flex;
    align-items:center;
    justify-content:space-between;
    gap:8px;
    padding:12px;
    border-radius:12px;
    margin:5px 0;
    background:#ffffff08;
    color:#d9e2f5;
    font-size:14px;
    overflow-wrap:anywhere;
}
.conversation-link:hover,
.conversation-link.active { background:#7188ff25; }
.conversation-link span {
    overflow:hidden;
    text-overflow:ellipsis;
    white-space:nowrap;
}
.chat-panel {
    display:flex;
    flex-direction:column;
    min-height:calc(100vh - 135px);
    padding:20px;
}
.chat-heading {
    display:flex;
    align-items:center;
    justify-content:space-between;
    gap:10px;
    border-bottom:1px solid #ffffff12;
    padding-bottom:14px;
}
.chat-heading h2 { margin:0; font-size:20px; }
.chat-heading p { margin:6px 0 0; font-size:12px; }
.messages {
    flex:1;
    overflow:auto;
    padding:20px 2px;
    min-height:300px;
}
.welcome {
    text-align:center;
    max-width:550px;
    margin:65px auto;
}
.welcome .orb {
    width:70px;
    height:70px;
    margin:auto;
    display:grid;
    place-items:center;
    border-radius:23px;
    background:linear-gradient(135deg,#7188ff,#a77bff);
    font-size:28px;
    box-shadow:0 10px 40px #7188ff55;
}
.welcome h2 { margin:20px 0 8px; }
.message {
    max-width:88%;
    padding:15px 17px;
    border-radius:17px;
    margin:13px 0;
    line-height:1.9;
    white-space:pre-wrap;
    overflow-wrap:anywhere;
}
.message.user {
    background:linear-gradient(120deg,#354d80,#293c66);
    margin-right:auto;
    border-bottom-right-radius:5px;
}
.message.assistant {
    background:#1a2940;
    margin-left:auto;
    border:1px solid #34435b;
    border-bottom-left-radius:5px;
}
.message-label {
    display:block;
    font-size:12px;
    color:#aebeff;
    margin-bottom:7px;
    font-weight:bold;
}
.chat-form {
    display:flex;
    gap:10px;
    padding-top:14px;
    border-top:1px solid #ffffff14;
}
.chat-input {
    flex:1;
    min-width:0;
    min-height:54px;
    max-height:160px;
    resize:vertical;
    color:white;
    background:#080f1d;
    border:1px solid #35445f;
    border-radius:14px;
    padding:15px;
    outline:none;
}
.chat-input:focus { border-color:var(--accent); }
.chat-status { min-height:22px; font-size:13px; color:#aebeff; }
.footer {
    text-align:center;
    color:#71809a;
    padding:30px 12px;
    font-size:13px;
}
.stats {
    display:grid;
    grid-template-columns:repeat(3,1fr);
    gap:14px;
}
.stat { padding:24px; }
.stat strong {
    display:block;
    color:#9eafff;
    font-size:32px;
    margin-bottom:8px;
}
.mobile-only { display:none; }
@media(max-width:760px) {
    .topbar { padding:0 13px; }
    .brand { font-size:19px; }
    .nav-actions { gap:6px; }
    .nav-actions .btn { padding:9px 11px; font-size:12px; }
    .wrap { margin:18px auto; padding:0 10px; }
    .hero { padding:55px 15px; }
    .features { grid-template-columns:1fr; }
    .chat-layout { grid-template-columns:1fr; }
    .sidebar {
        position:static;
        height:auto;
        max-height:175px;
    }
    .chat-panel { min-height:65vh; padding:13px; }
    .messages { min-height:280px; }
    .message { max-width:96%; }
    .stats { grid-template-columns:1fr; }
    .mobile-only { display:block; }
}
</style>
</head>

<body>
<header class="topbar">
    <a href="/" class="brand">ODAI <span>AI V2</span></a>

    <div class="nav-actions">
    {% if user %}
        <span class="muted">{{ user["name"] }}</span>
        {% if owner %}
            <a class="btn secondary" href="/owner">لوحة المالك</a>
        {% endif %}
        <form method="post" action="/logout" style="margin:0">
            <input type="hidden" name="csrf_token" value="{{ csrf }}">
            <button class="btn secondary" type="submit">خروج</button>
        </form>
    {% else %}
        <a class="btn secondary" href="/login">دخول</a>
        <a class="btn" href="/register">إنشاء حساب</a>
    {% endif %}
    </div>
</header>

<main class="wrap">

{% if page == "home" %}
    <section class="panel hero">
        <div class="hero-content">
            <div class="hero-tag">✦ مساعد الذكاء الاصطناعي الخاص بك</div>
            <h1>فكّر بشكل أوسع مع<br><span class="gradient-text">ODAI AI V2</span></h1>
            <p>
                مساحة واحدة للأسئلة والأفكار والكتابة والتعلّم والبرمجة.
                ابدأ محادثتك واحفظها في حسابك للرجوع إليها لاحقاً.
            </p>
            {% if user %}
                <a class="btn" href="/chat">ابدأ المحادثة ←</a>
            {% else %}
                <a class="btn" href="/register">ابدأ مجاناً ←</a>
            {% endif %}
        </div>
    </section>

    <section class="features">
        <article class="panel feature">
            <div class="feature-icon">✦</div>
            <h3>مساعد ذكي</h3>
            <p>اسأل عن مواضيع مختلفة واحصل على إجابات ومساعدة في التفكير والتعلّم.</p>
        </article>
        <article class="panel feature">
            <div class="feature-icon">⌘</div>
            <h3>مساعدة في البرمجة</h3>
            <p>مساعدة في فهم الأكواد وكتابة الأمثلة وحل المشكلات البرمجية.</p>
        </article>
        <article class="panel feature">
            <div class="feature-icon">▤</div>
            <h3>محادثات محفوظة</h3>
            <p>أنشئ محادثات متعددة وارجع إليها من حسابك في أي وقت.</p>
        </article>
    </section>

{% elif page == "login" or page == "register" %}
    <section class="panel auth-card">
        <h1>{{ "إنشاء حسابك" if page == "register" else "مرحباً بعودتك" }}</h1>
        <p class="muted">
            {{ "أنشئ حساباً للبدء في استخدام ODAI AI V2." if page == "register" else "سجل الدخول لمتابعة محادثاتك." }}
        </p>

        {% if error %}
            <div class="notice">{{ error }}</div>
        {% endif %}

        <form method="post">
            <input type="hidden" name="csrf_token" value="{{ csrf }}">

            {% if page == "register" %}
            <div class="field">
                <label>الاسم</label>
                <input name="name" required minlength="2" maxlength="60"
                       autocomplete="name" placeholder="اكتب اسمك">
            </div>
            {% endif %}

            <div class="field">
                <label>البريد الإلكتروني</label>
                <input type="email" name="email" required maxlength="180"
                       autocomplete="email" placeholder="name@example.com">
            </div>

            <div class="field">
                <label>كلمة المرور</label>
                <input type="password" name="password" required
                       minlength="8" autocomplete="{{ 'new-password' if page == 'register' else 'current-password' }}"
                       placeholder="8 أحرف على الأقل">
            </div>

            <button class="btn" style="width:100%" type="submit">
                {{ "إنشاء الحساب" if page == "register" else "تسجيل الدخول" }}
            </button>
        </form>

        <p class="muted">
        {% if page == "register" %}
            لديك حساب؟ <a href="/login">سجل الدخول</a>
        {% else %}
            ليس لديك حساب؟ <a href="/register">أنشئ حساباً</a>
        {% endif %}
        </p>
    </section>

{% elif page == "chat" %}
    <div class="chat-layout">
        <aside class="panel sidebar">
            <a class="btn" style="width:100%" href="/chat">＋ محادثة جديدة</a>
            <div class="sidebar-title">محادثاتك السابقة</div>

            <div id="conversationList">
            {% for item in conversations %}
                <a class="conversation-link {% if conversation_id == item['id'] %}active{% endif %}"
                   href="/chat/{{ item['id'] }}">
                    <span>{{ item["title"] }}</span>
                </a>
            {% else %}
                <p class="muted" id="emptyConversations">لا توجد محادثات بعد.</p>
            {% endfor %}
            </div>
        </aside>

        <section class="panel chat-panel">
            <div class="chat-heading">
                <div>
                    <h2>ODAI AI V2</h2>
                    <p class="muted">مساعدك الذكي · متصل</p>
                </div>
                {% if conversation_id %}
                <button class="btn danger small" id="deleteConversation"
                        type="button">حذف المحادثة</button>
                {% endif %}
            </div>

            <div class="messages" id="messages">
                {% if not messages %}
                <div class="welcome" id="welcome">
                    <div class="orb">✦</div>
                    <h2>أهلاً بك في ODAI AI V2</h2>
                    <p class="muted">اكتب سؤالك أو فكرتك، ونبدأ المحادثة.</p>
                </div>
                {% endif %}

                {% for msg in messages %}
                <div class="message {{ msg['role'] }}">
                    <span class="message-label">
                        {{ "أنت" if msg["role"] == "user" else "ODAI AI" }}
                    </span>
                    <div>{{ msg["content"] }}</div>
                </div>
                {% endfor %}
            </div>

            <form class="chat-form" id="chatForm">
                <textarea class="chat-input" id="prompt"
                    placeholder="اكتب رسالتك هنا..." required></textarea>
                <button class="btn" id="sendBtn" type="submit">إرسال</button>
            </form>
            <div class="chat-status" id="status"></div>
            <p class="muted" style="font-size:11px;margin:0">
                قد تحدث أخطاء في إجابات الذكاء الاصطناعي؛ راجع المعلومات المهمة.
            </p>
        </section>
    </div>

{% elif page == "owner" %}
    <section class="panel" style="padding:25px">
        <h1>لوحة تحكم المالك</h1>
        <p class="muted">إحصائيات ODAI AI V2</p>
        <div class="stats">
            <div class="panel stat">
                <strong>{{ stats.users }}</strong>
                <span class="muted">عدد الحسابات</span>
            </div>
            <div class="panel stat">
                <strong>{{ stats.conversations }}</strong>
                <span class="muted">عدد المحادثات</span>
            </div>
            <div class="panel stat">
                <strong>{{ stats.messages }}</strong>
                <span class="muted">عدد الرسائل</span>
            </div>
        </div>
    </section>
{% endif %}

</main>

<footer class="footer">ODAI AI V2 · الإصدار {{ version }}</footer>

{% if page == "chat" %}
<script>
const csrfToken = {{ csrf|tojson }};
let conversationId = {{ conversation_id|tojson }};

const form = document.getElementById("chatForm");
const promptBox = document.getElementById("prompt");
const messagesBox = document.getElementById("messages");
const sendBtn = document.getElementById("sendBtn");
const statusBox = document.getElementById("status");
const conversationList = document.getElementById("conversationList");

function addMessage(role, text) {
    const box = document.createElement("div");
    box.className = "message " + role;

    const label = document.createElement("span");
    label.className = "message-label";
    label.textContent = role === "user" ? "أنت" : "ODAI AI";

    const content = document.createElement("div");
    content.textContent = text;

    box.appendChild(label);
    box.appendChild(content);
    messagesBox.appendChild(box);
    messagesBox.scrollTop = messagesBox.scrollHeight;
}

function addConversationLink(id, title) {
    const empty = document.getElementById("emptyConversations");
    if (empty) empty.remove();

    const link = document.createElement("a");
    link.className = "conversation-link active";
    link.href = "/chat/" + id;

    const span = document.createElement("span");
    span.textContent = title;

    link.appendChild(span);
    conversationList.prepend(link);
}

form.addEventListener("submit", async function(event) {
    event.preventDefault();

    const message = promptBox.value.trim();
    if (!message) return;

    const welcome = document.getElementById("welcome");
    if (welcome) welcome.remove();

    promptBox.value = "";
    addMessage("user", message);

    sendBtn.disabled = true;
    sendBtn.textContent = "انتظر...";
    statusBox.textContent = "ODAI AI V2 يجهز الرد...";

    try {
        const response = await fetch("/api/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRF-Token": csrfToken
            },
            body: JSON.stringify({
                message: message,
                conversation_id: conversationId
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "حدث خطأ أثناء إرسال الرسالة.");
        }

        if (!conversationId) {
            conversationId = data.conversation_id;
            history.replaceState({}, "", "/chat/" + conversationId);
            addConversationLink(conversationId, message.slice(0, 45));

            const heading = document.querySelector(".chat-heading");
            const deleteButton = document.createElement("button");
            deleteButton.type = "button";
            deleteButton.id = "deleteConversation";
            deleteButton.className = "btn danger small";
            deleteButton.textContent = "حذف المحادثة";
            heading.appendChild(deleteButton);
            deleteButton.addEventListener("click", deleteCurrentConversation);
        }

        addMessage("assistant", data.reply);
        statusBox.textContent = "";

    } catch (error) {
        statusBox.textContent = error.message;
    } finally {
        sendBtn.disabled = false;
        sendBtn.textContent = "إرسال";
        promptBox.focus();
    }
});

async function deleteCurrentConversation() {
    if (!conversationId) return;
    if (!confirm("هل تريد حذف هذه المحادثة نهائياً؟")) return;

    try {
        const response = await fetch(
            "/api/conversation/" + conversationId + "/delete",
            {
                method: "POST",
                headers: {"X-CSRF-Token": csrfToken}
            }
        );

        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "تعذر الحذف.");

        window.location.href = "/chat";
    } catch (error) {
        statusBox.textContent = error.message;
    }
}

const deleteButton = document.getElementById("deleteConversation");
if (deleteButton) {
    deleteButton.addEventListener("click", deleteCurrentConversation);
}

messagesBox.scrollTop = messagesBox.scrollHeight;
</script>
{% endif %}

</body>
</html>
"""


# ==================================================
# PAGE RENDERING
# ==================================================

def render_page(page, title, **kwargs):
    return render_template_string(
        PAGE,
        page=page,
        title=title,
        user=current_user(),
        owner=is_owner(),
        csrf=csrf_token(),
        version=APP_VERSION,
        **kwargs
    )


# ==================================================
# HOME
# ==================================================

@app.route("/")
def home():
    return render_page("home", "الرئيسية")


# ==================================================
# REGISTER
# ==================================================

@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("chat"))

    error = None

    if request.method == "POST":
        check_csrf()

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if len(name) < 2 or len(name) > 60:
            error = "الاسم يجب أن يكون بين حرفين و60 حرفاً."
        elif len(email) > 180 or "@" not in email:
            error = "اكتب بريداً إلكترونياً صحيحاً."
        elif len(password) < 8:
            error = "كلمة المرور يجب أن تكون 8 أحرف على الأقل."
        else:
            try:
                with get_db() as db:
                    cursor = db.execute("""
                        INSERT INTO users
                        (name, email, password, created_at)
                        VALUES (?, ?, ?, ?)
                    """, (
                        name,
                        email,
                        generate_password_hash(password),
                        now()
                    ))
                    new_user_id = cursor.lastrowid

                session.clear()
                session["user_id"] = new_user_id
                session["email"] = email
                csrf_token()

                return redirect(url_for("chat"))

            except sqlite3.IntegrityError:
                error = "هذا البريد الإلكتروني مسجل بالفعل."
            except Exception:
                logger.exception("Registration failed")
                error = "حدث خطأ أثناء إنشاء الحساب. حاول مرة أخرى."

    return render_page("register", "إنشاء حساب", error=error)


# ==================================================
# LOGIN
# ==================================================

@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("chat"))

    error = None

    if request.method == "POST":
        check_csrf()

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        with get_db() as db:
            user = db.execute(
                "SELECT * FROM users WHERE email = ?",
                (email,)
            ).fetchone()

        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["email"] = user["email"]
            csrf_token()
            return redirect(url_for("chat"))

        error = "البريد الإلكتروني أو كلمة المرور غير صحيحة."

    return render_page("login", "تسجيل الدخول", error=error)


# ==================================================
# LOGOUT
# ==================================================

@app.route("/logout", methods=["POST"])
@login_required
def logout():
    check_csrf()
    session.clear()
    return redirect(url_for("home"))


# ==================================================
# CHAT PAGE
# ==================================================

@app.route("/chat")
@app.route("/chat/<int:conversation_id>")
@login_required
def chat(conversation_id=None):
    user_id = session["user_id"]
    messages = []
    selected_id = None

    with get_db() as db:
        conversations = db.execute("""
            SELECT id, title, created_at
            FROM conversations
            WHERE user_id = ?
            ORDER BY id DESC
        """, (user_id,)).fetchall()

        if conversation_id is not None:
            conversation = db.execute("""
                SELECT id
                FROM conversations
                WHERE id = ? AND user_id = ?
            """, (conversation_id, user_id)).fetchone()

            if not conversation:
                abort(404)

            selected_id = conversation_id
            messages = db.execute("""
                SELECT role, content
                FROM messages
                WHERE conversation_id = ?
                ORDER BY id ASC
            """, (conversation_id,)).fetchall()

    return render_page(
        "chat",
        "المحادثة",
        conversations=conversations,
        messages=messages,
        conversation_id=selected_id
    )


# ==================================================
# GROQ API
# ==================================================

def ask_groq(history):
    if not GROQ_API_KEY:
        raise RuntimeError("مفتاح GROQ_API_KEY غير مضبوط في Render.")

    endpoint = "https://api.groq.com/openai/v1/chat/completions"

    headers = {
        "Authorization": "Bearer " + GROQ_API_KEY,
        "Content-Type": "application/json"
    }

    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                    "أنت ODAI AI V2، مساعد ذكاء اصطناعي مفيد. "
                    "تحدث بالعربية المصرية عندما يناسب المستخدم. "
                    "كن واضحاً ومنظماً، وساعد في الدراسة والكتابة "
                    "والبرمجة والأسئلة العامة. لا تدّع تنفيذ شيء لم تنفذه."
                )
            },
            *history
        ],
        "temperature": 0.7,
        "max_tokens": 1800
    }

    response = requests.post(
        endpoint,
        headers=headers,
        json=payload,
        timeout=(15, 90)
    )

    if response.status_code != 200:
        logger.error(
            "Groq returned HTTP %s: %s",
            response.status_code,
            response.text[:1200]
        )
        raise RuntimeError(
            "خدمة الذكاء الاصطناعي رفضت الطلب. راجع المفتاح واسم الموديل."
        )

    result = response.json()
    choices = result.get("choices") or []

    if not choices:
        raise RuntimeError("خدمة الذكاء الاصطناعي لم ترسل إجابة.")

    answer = choices[0].get("message", {}).get("content", "")
    if not isinstance(answer, str) or not answer.strip():
        raise RuntimeError("وصل رد فارغ من خدمة الذكاء الاصطناعي.")

    return answer.strip()


# ==================================================
# CHAT API
# ==================================================

@app.route("/api/chat", methods=["POST"])
@login_required
def api_chat():
    check_csrf()

    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    raw_conversation_id = data.get("conversation_id")
    user_id = session["user_id"]

    if not message:
        return jsonify({"error": "اكتب رسالة أولاً."}), 400

    if len(message) > 12000:
        return jsonify({"error": "الرسالة طويلة جداً."}), 400

    try:
        with get_db() as db:
            conversation_id = None

            if raw_conversation_id is not None:
                try:
                    conversation_id = int(raw_conversation_id)
                except (TypeError, ValueError):
                    return jsonify({"error": "رقم المحادثة غير صحيح."}), 400

                conversation = db.execute("""
                    SELECT id
                    FROM conversations
                    WHERE id = ? AND user_id = ?
                """, (conversation_id, user_id)).fetchone()

                if not conversation:
                    return jsonify({"error": "المحادثة غير موجودة."}), 404

            else:
                cursor = db.execute("""
                    INSERT INTO conversations
                    (user_id, title, created_at)
                    VALUES (?, ?, ?)
                """, (user_id, message[:45], now()))
                conversation_id = cursor.lastrowid

            previous = db.execute("""
                SELECT role, content
                FROM messages
                WHERE conversation_id = ?
                ORDER BY id DESC
                LIMIT 20
            """, (conversation_id,)).fetchall()

            history = [
                {"role": row["role"], "content": row["content"]}
                for row in reversed(previous)
            ]

            db.execute("""
                INSERT INTO messages
                (conversation_id, role, content, created_at)
                VALUES (?, 'user', ?, ?)
            """, (conversation_id, message, now()))

        history.append({"role": "user", "content": message})

        answer = ask_groq(history)

        with get_db() as db:
            db.execute("""
                INSERT INTO messages
                (conversation_id, role, content, created_at)
                VALUES (?, 'assistant', ?, ?)
            """, (conversation_id, answer, now()))

        return jsonify({
            "reply": answer,
            "conversation_id": conversation_id
        })

    except requests.Timeout:
        logger.warning("Groq request timed out")
        return jsonify({
            "error": "الرد استغرق وقتاً طويلاً. حاول مرة أخرى."
        }), 504

    except requests.RequestException:
        logger.exception("Network error while contacting Groq")
        return jsonify({
            "error": "تعذر الاتصال بخدمة الذكاء الاصطناعي."
        }), 502

    except Exception:
        logger.exception("Chat request failed")
        return jsonify({
            "error": "حدث خطأ أثناء تجهيز الرد. راجع Logs في Render."
        }), 500


# ==================================================
# DELETE CONVERSATION
# ==================================================

@app.route(
    "/api/conversation/<int:conversation_id>/delete",
    methods=["POST"]
)
@login_required
def delete_conversation(conversation_id):
    check_csrf()

    with get_db() as db:
        result = db.execute("""
            DELETE FROM conversations
            WHERE id = ? AND user_id = ?
        """, (conversation_id, session["user_id"]))

    if result.rowcount == 0:
        return jsonify({"error": "المحادثة غير موجودة."}), 404

    return jsonify({"success": True})


# ==================================================
# OWNER DASHBOARD
# ==================================================

@app.route("/owner")
@login_required
@owner_required
def owner():
    with get_db() as db:
        users_count = db.execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]

        conversations_count = db.execute(
            "SELECT COUNT(*) FROM conversations"
        ).fetchone()[0]

        messages_count = db.execute(
            "SELECT COUNT(*) FROM messages"
        ).fetchone()[0]

    stats = {
        "users": users_count,
        "conversations": conversations_count,
        "messages": messages_count
    }

    return render_page("owner", "لوحة المالك", stats=stats)


# ==================================================
# HEALTH / VERSION
# ==================================================

@app.route("/health")
def health():
    try:
        with get_db() as db:
            db.execute("SELECT 1")

        return jsonify({
            "status": "ok",
            "app": APP_NAME,
            "version": APP_VERSION,
            "database": "connected"
        })

    except Exception:
        logger.exception("Health check failed")
        return jsonify({
            "status": "error",
            "database": "unavailable"
        }), 500


@app.route("/version")
def version():
    return jsonify({
        "name": APP_NAME,
        "version": APP_VERSION
    })


# ==================================================
# START APPLICATION
# ==================================================

init_database()

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5000")),
        debug=False
    )
