import os
import sqlite3
import secrets
import logging
from pathlib import Path
from functools import wraps
from datetime import datetime

import requests
from flask import (
    Flask, request, session, redirect, url_for,
    render_template_string, jsonify, abort
)
from werkzeug.security import generate_password_hash, check_password_hash


# =========================
# ODAI AI V2 - CONFIG
# =========================

APP_NAME = "ODAI AI V2"

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    SECRET_KEY = secrets.token_hex(32)
    logging.warning(
        "SECRET_KEY is not configured. Sessions may reset after restart. "
        "Set SECRET_KEY in Render Environment."
    )

DB_PATH = os.getenv("DB_PATH", "odai_ai.db")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
OWNER_EMAIL = os.getenv("OWNER_EMAIL", "").strip().lower()

app = Flask(__name__)
app.secret_key = SECRET_KEY
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE", "0") == "1",
    MAX_CONTENT_LENGTH=2 * 1024 * 1024
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("odai")


# =========================
# DATABASE - FIXED
# =========================

def get_db():
    """
    Creates the database directory automatically.
    This fixes: sqlite3.OperationalError:
    unable to open database file
    """
    db_file = Path(DB_PATH).expanduser()

    try:
        db_file.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(
            str(db_file),
            timeout=30
        )
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 30000")
        return connection
    except Exception:
        logger.exception("Could not open database at: %s", db_file)
        raise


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
                FOREIGN KEY(user_id) REFERENCES users(id)
                    ON DELETE CASCADE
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
                    REFERENCES conversations(id)
                    ON DELETE CASCADE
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

    logger.info("Database initialized successfully.")


def now():
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")


# =========================
# SECURITY
# =========================

def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


def check_csrf():
    sent = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token")
    saved = session.get("csrf_token")

    if not sent or not saved or not secrets.compare_digest(sent, saved):
        abort(400, description="طلب غير صالح. حدّث الصفحة وحاول مرة أخرى.")


def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            if request.path.startswith("/api/"):
                return jsonify({"error": "سجل دخولك أولاً."}), 401
            return redirect(url_for("login"))
        return func(*args, **kwargs)
    return wrapper


def owner_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not is_owner():
            abort(403)
        return func(*args, **kwargs)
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


# =========================
# HTML TEMPLATE
# =========================

HTML = r"""
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#090d18">
<title>{{ title }} - ODAI AI V2</title>

<style>
*{box-sizing:border-box}
body{
    margin:0;
    background:#090d18;
    color:#f5f7ff;
    font-family:Arial,Tahoma,sans-serif;
}
a{color:inherit;text-decoration:none}
button,input,textarea{font:inherit}
.nav{
    height:68px;
    display:flex;
    align-items:center;
    justify-content:space-between;
    padding:0 20px;
    border-bottom:1px solid #20283a;
    background:#0d1321;
    position:sticky;
    top:0;
    z-index:5;
}
.logo{font-size:21px;font-weight:bold;color:#8da7ff}
.logo span{color:white}
.navlinks{display:flex;gap:12px;align-items:center}
.btn{
    border:0;
    border-radius:12px;
    padding:12px 17px;
    background:#617cff;
    color:white;
    cursor:pointer;
    display:inline-block;
}
.btn:hover{filter:brightness(1.12)}
.btn.secondary{background:#202b42}
.btn.danger{background:#a83248}
.container{max-width:1100px;margin:35px auto;padding:0 16px}
.card{
    background:#111a2b;
    border:1px solid #26334c;
    border-radius:20px;
    padding:23px;
    margin-bottom:18px;
}
.hero{text-align:center;padding:65px 20px}
.hero h1{font-size:42px;margin:10px 0}
.hero p{color:#aab5ca;line-height:1.9}
.muted{color:#9eabc3}
.form{max-width:430px;margin:35px auto}
.field{margin:15px 0}
.field label{display:block;margin-bottom:8px;color:#cbd5e8}
.field input{
    width:100%;
    padding:14px;
    border-radius:12px;
    border:1px solid #34415b;
    background:#0b1220;
    color:white;
    outline:none;
}
.field input:focus,.chat-input:focus{border-color:#718cff}
.full{width:100%}
.notice{
    padding:13px;
    background:#182744;
    border-radius:12px;
    color:#c8d6ff;
    margin:12px 0;
}
.chat-layout{
    display:grid;
    grid-template-columns:260px 1fr;
    gap:16px;
    min-height:75vh;
}
.sidebar{height:75vh;overflow:auto}
.conversation{
    display:block;
    padding:12px;
    border-radius:10px;
    margin:5px 0;
    background:#18243a;
    color:#dce4f6;
}
.conversation:hover{background:#263653}
.chat-main{
    display:flex;
    flex-direction:column;
    min-height:75vh;
}
.messages{
    flex:1;
    overflow:auto;
    padding:10px 3px;
}
.message{
    padding:15px;
    border-radius:15px;
    margin:12px 0;
    line-height:1.9;
    white-space:pre-wrap;
    overflow-wrap:anywhere;
}
.message.user{background:#26385b;margin-right:10%}
.message.assistant{background:#172338;margin-left:5%}
.chat-form{
    display:flex;
    gap:10px;
    border-top:1px solid #26334c;
    padding-top:15px;
}
.chat-input{
    flex:1;
    min-width:0;
    resize:vertical;
    min-height:52px;
    max-height:150px;
    padding:14px;
    border:1px solid #34415b;
    border-radius:13px;
    background:#0b1220;
    color:white;
}
.stats{
    display:grid;
    grid-template-columns:repeat(3,1fr);
    gap:12px;
}
.stat strong{font-size:27px;color:#91a7ff;display:block}
.footer{text-align:center;color:#71809a;padding:25px}
@media(max-width:700px){
    .chat-layout{grid-template-columns:1fr}
    .sidebar{height:auto;max-height:180px}
    .chat-main{min-height:65vh}
    .hero h1{font-size:32px}
    .stats{grid-template-columns:1fr}
    .nav{padding:0 12px}
}
</style>
</head>

<body>
<header class="nav">
    <a class="logo" href="/">ODAI <span>AI V2</span></a>
    <div class="navlinks">
    {% if user %}
        <span class="muted">{{ user["name"] }}</span>
        {% if owner %}
            <a class="btn secondary" href="/owner">المالك</a>
        {% endif %}
        <form method="post" action="/logout" style="margin:0">
            <input type="hidden" name="csrf_token" value="{{ csrf }}">
            <button class="btn secondary" type="submit">خروج</button>
        </form>
    {% else %}
        <a class="btn secondary" href="/login">دخول</a>
        <a class="btn" href="/register">حساب جديد</a>
    {% endif %}
    </div>
</header>

<main class="container">
{% if page == "home" %}
    <section class="card hero">
        <div class="logo">ODAI AI V2</div>
        <h1>مساعدك الذكي في مكان واحد</h1>
        <p>
            اسأل، اكتب، تعلّم، برمج، ونظّم أفكارك.
            محادثاتك محفوظة في حسابك.
        </p>
        {% if user %}
            <a class="btn" href="/chat">ابدأ المحادثة</a>
        {% else %}
            <a class="btn" href="/register">ابدأ مجاناً</a>
        {% endif %}
    </section>
    <section class="card">
        <h2>مميزات ODAI AI V2</h2>
        <p>• مساعد ذكاء اصطناعي للمحادثة والأسئلة.</p>
        <p>• كتابة وتلخيص ومساعدة في البرمجة.</p>
        <p>• حفظ المحادثات في حسابك.</p>
        <p>• واجهة عربية متوافقة مع الهاتف والكمبيوتر.</p>
        <p>• لوحة خاصة للمالك وإحصائيات الموقع.</p>
    </section>

{% elif page == "login" or page == "register" %}
    <section class="card form">
        <h2>{{ "إنشاء حساب جديد" if page == "register" else "تسجيل الدخول" }}</h2>
        {% if error %}<div class="notice">{{ error }}</div>{% endif %}
        <form method="post">
            <input type="hidden" name="csrf_token" value="{{ csrf }}">
            {% if page == "register" %}
            <div class="field">
                <label>الاسم</label>
                <input name="name" required maxlength="60" autocomplete="name">
            </div>
            {% endif %}
            <div class="field">
                <label>البريد الإلكتروني</label>
                <input type="email" name="email" required maxlength="180"
                       autocomplete="email">
            </div>
            <div class="field">
                <label>كلمة المرور</label>
                <input type="password" name="password" required minlength="8"
                       autocomplete="{{ 'new-password' if page == 'register' else 'current-password' }}">
            </div>
            <button class="btn full" type="submit">
                {{ "إنشاء الحساب" if page == "register" else "دخول" }}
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
        <aside class="card sidebar">
            <a class="btn full" href="/chat">＋ محادثة جديدة</a>
            <h3>محادثاتي</h3>
            {% for item in conversations %}
                <a class="conversation" href="/chat/{{ item['id'] }}">
                    {{ item["title"] }}
                </a>
            {% else %}
                <p class="muted">لا توجد محادثات حتى الآن.</p>
            {% endfor %}
        </aside>

        <section class="card chat-main">
            <div>
                <h2>ODAI AI V2</h2>
                <p class="muted">اكتب رسالتك وابدأ المحادثة.</p>
            </div>

            <div class="messages" id="messages">
                {% for msg in messages %}
                    <div class="message {{ msg['role'] }}">
                        <b>{{ "أنت" if msg["role"] == "user" else "ODAI" }}</b>
                        <div>{{ msg["content"] }}</div>
                    </div>
                {% endfor %}
            </div>

            <form class="chat-form" id="chatForm">
                <textarea class="chat-input" id="prompt"
                    placeholder="اكتب رسالتك هنا..." required></textarea>
                <button class="btn" id="sendBtn" type="submit">إرسال</button>
            </form>
            <p class="muted" id="status"></p>
        </section>
    </div>

{% elif page == "owner" %}
    <section class="card">
        <h2>لوحة مالك ODAI AI V2</h2>
        <p class="muted">إحصائيات عامة للموقع.</p>
        <div class="stats">
            <div class="card stat">
                <strong>{{ stats.users }}</strong>
                المستخدمون
            </div>
            <div class="card stat">
                <strong>{{ stats.conversations }}</strong>
                المحادثات
            </div>
            <div class="card stat">
                <strong>{{ stats.messages }}</strong>
                الرسائل
            </div>
        </div>
    </section>
{% endif %}
</main>

<footer class="footer">ODAI AI V2 · مساعدك الذكي</footer>

{% if page == "chat" %}
<script>
const csrf = {{ csrf|tojson }};
let conversationId = {{ conversation_id|tojson }};

const form = document.getElementById("chatForm");
const promptBox = document.getElementById("prompt");
const messagesBox = document.getElementById("messages");
const sendBtn = document.getElementById("sendBtn");
const statusBox = document.getElementById("status");

function addMessage(role, text) {
    const item = document.createElement("div");
    item.className = "message " + role;

    const label = document.createElement("b");
    label.textContent = role === "user" ? "أنت" : "ODAI";

    const content = document.createElement("div");
    content.textContent = text;

    item.appendChild(label);
    item.appendChild(content);
    messagesBox.appendChild(item);
    messagesBox.scrollTop = messagesBox.scrollHeight;
}

form.addEventListener("submit", async function(event) {
    event.preventDefault();

    const message = promptBox.value.trim();
    if (!message) return;

    promptBox.value = "";
    addMessage("user", message);
    sendBtn.disabled = true;
    sendBtn.textContent = "جاري الرد...";
    statusBox.textContent = "انتظر رد ODAI AI V2...";

    try {
        const response = await fetch("/api/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRF-Token": csrf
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

        conversationId = data.conversation_id;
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

messagesBox.scrollTop = messagesBox.scrollHeight;
</script>
{% endif %}

</body>
</html>
"""


# =========================
# PAGE RENDERING
# =========================

def render_page(page, title, **kwargs):
    user = current_user()

    return render_template_string(
        HTML,
        page=page,
        title=title,
        user=user,
        owner=is_owner(),
        csrf=csrf_token(),
        **kwargs
    )


# =========================
# HOME
# =========================

@app.route("/")
def home():
    return render_page("home", "الرئيسية")


# =========================
# REGISTER
# =========================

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
            error = "اكتب اسماً صحيحاً."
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
                    user_id = cursor.lastrowid

                session.clear()
                session["user_id"] = user_id
                session["email"] = email
                csrf_token()

                return redirect(url_for("chat"))

            except sqlite3.IntegrityError:
                error = "هذا البريد مسجل بالفعل."
            except Exception:
                logger.exception("Registration error")
                error = "حدث خطأ أثناء إنشاء الحساب."

    return render_page("register", "إنشاء حساب", error=error)


# =========================
# LOGIN
# =========================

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


# =========================
# LOGOUT
# =========================

@app.route("/logout", methods=["POST"])
@login_required
def logout():
    check_csrf()
    session.clear()
    return redirect(url_for("home"))


# =========================
# CHAT PAGE
# =========================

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

        if conversation_id:
            conversation = db.execute("""
                SELECT id FROM conversations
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


# =========================
# GROQ AI
# =========================

def ask_groq(messages):
    if not GROQ_API_KEY:
        raise RuntimeError("مفتاح GROQ_API_KEY غير موجود في Environment.")

    url = "https://api.groq.com/openai/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                    "أنت ODAI AI V2، مساعد ذكاء اصطناعي مفيد. "
                    "تحدث بالعربية المصرية عندما يناسب المستخدم، "
                    "وأجب بوضوح واختصار. ساعد في الدراسة والكتابة "
                    "والبرمجة والأسئلة العامة."
                )
            },
            *messages
        ],
        "temperature": 0.7,
        "max_tokens": 1800
    }

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=90
    )

    if response.status_code != 200:
        logger.error(
            "Groq API error %s: %s",
            response.status_code,
            response.text[:1000]
        )
        raise RuntimeError("خدمة الذكاء الاصطناعي لم تستجب. راجع المفتاح والموديل.")

    data = response.json()
    return data["choices"][0]["message"]["content"].strip()


# =========================
# CHAT API
# =========================

@app.route("/api/chat", methods=["POST"])
@login_required
def api_chat():
    check_csrf()

    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    conversation_id = data.get("conversation_id")

    if not message:
        return jsonify({"error": "اكتب رسالة أولاً."}), 400

    if len(message) > 12000:
        return jsonify({"error": "الرسالة طويلة جداً."}), 400

    user_id = session["user_id"]

    try:
        with get_db() as db:
            conversation = None

            if conversation_id:
                try:
                    conversation_id = int(conversation_id)
                except (TypeError, ValueError):
                    return jsonify({"error": "رقم المحادثة غير صالح."}), 400

                conversation = db.execute("""
                    SELECT id FROM conversations
                    WHERE id = ? AND user_id = ?
                """, (conversation_id, user_id)).fetchone()

                if not conversation:
                    return jsonify({"error": "المحادثة غير موجودة."}), 404

            else:
                title = message[:45]
                cursor = db.execute("""
                    INSERT INTO conversations
                    (user_id, title, created_at)
                    VALUES (?, ?, ?)
                """, (user_id, title, now()))
                conversation_id = cursor.lastrowid

            history_rows = db.execute("""
                SELECT role, content
                FROM messages
                WHERE conversation_id = ?
                ORDER BY id DESC
                LIMIT 20
            """, (conversation_id,)).fetchall()

            history = [
                {"role": row["role"], "content": row["content"]}
                for row in reversed(history_rows)
            ]

            db.execute("""
                INSERT INTO messages
                (conversation_id, role, content, created_at)
                VALUES (?, 'user', ?, ?)
            """, (conversation_id, message, now()))

        history.append({"role": "user", "content": message})

        reply = ask_groq(history)

        with get_db() as db:
            db.execute("""
                INSERT INTO messages
                (conversation_id, role, content, created_at)
                VALUES (?, 'assistant', ?, ?)
            """, (conversation_id, reply, now()))

        return jsonify({
            "reply": reply,
            "conversation_id": conversation_id
        })

    except requests.Timeout:
        return jsonify({
            "error": "استغرق الرد وقتاً طويلاً. حاول مرة أخرى."
        }), 504

    except Exception as exc:
        logger.exception("Chat API error")
        return jsonify({
            "error": str(exc) if app.debug else
            "حدث خطأ في الاتصال بالذكاء الاصطناعي. راجع Logs."
        }), 500


# =========================
# DELETE CONVERSATION
# =========================

@app.route("/api/conversation/<int:conversation_id>/delete", methods=["POST"])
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


# =========================
# OWNER DASHBOARD
# =========================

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


# =========================
# HEALTH CHECK
# =========================

@app.route("/health")
def health():
    try:
        with get_db() as db:
            db.execute("SELECT 1")

        return jsonify({
            "status": "ok",
            "app": APP_NAME,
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
        "version": "2.0.0"
    })


# =========================
# STARTUP
# =========================

with app.app_context():
    init_database()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5000")),
        debug=False
    )
