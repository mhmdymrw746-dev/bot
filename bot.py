
import os
import re
import json
import time
import hmac
import hashlib
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from contextlib import contextmanager
from urllib.parse import parse_qsl

import requests
import telebot
from telebot import types
from flask import Flask, request, jsonify, abort, render_template_string

# ==========================================
# ODAI AI ULTIMATE + GAME STUDIO
# ==========================================

TOKEN = os.getenv("TOKEN", "").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv(
    "GROQ_MODEL", "openai/gpt-oss-20b"
).strip()

OWNER_ID = int(os.getenv("OWNER_ID", "8188263997"))
APP_URL = os.getenv(
    "APP_URL", os.getenv("RENDER_EXTERNAL_URL", "")
).strip().rstrip("/")

PORT = int(os.getenv("PORT", "10000"))
DB_PATH = os.getenv("DB_PATH", "/var/data/odai_ai.db")

FREE_DAILY_MESSAGES = 5
FREE_DAILY_GAMES = 2
PLUS_PRICE = 50
PLUS_DAYS = 30
PAYMENT_NUMBER = "01118093542"

if not TOKEN:
    raise RuntimeError("TOKEN environment variable is missing")

if not GROQ_API_KEY:
    raise RuntimeError("GROQ_API_KEY environment variable is missing")

if not APP_URL.startswith("https://"):
    raise RuntimeError(
        "Set APP_URL to your public HTTPS Render URL"
    )

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

# ==========================================
# DATABASE
# ==========================================

def init_db():
    folder = os.path.dirname(DB_PATH)
    if folder:
        os.makedirs(folder, exist_ok=True)

    with sqlite3.connect(DB_PATH, timeout=30) as con:
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("PRAGMA foreign_keys=ON")

        con.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT DEFAULT '',
            first_name TEXT DEFAULT '',
            premium_until TEXT,
            created_at TEXT
        );

        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            role TEXT,
            content TEXT,
            created_at TEXT
        );

        CREATE TABLE IF NOT EXISTS daily_usage (
            user_id INTEGER,
            usage_date TEXT,
            count INTEGER DEFAULT 0,
            PRIMARY KEY(user_id, usage_date)
        );

        CREATE TABLE IF NOT EXISTS game_usage (
            user_id INTEGER,
            usage_date TEXT,
            count INTEGER DEFAULT 0,
            PRIMARY KEY(user_id, usage_date)
        );

        CREATE TABLE IF NOT EXISTS games (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            html TEXT NOT NULL,
            created_at TEXT,
            updated_at TEXT
        );

        CREATE TABLE IF NOT EXISTS payment_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            username TEXT,
            file_id TEXT,
            status TEXT DEFAULT 'pending',
            created_at TEXT,
            reviewed_at TEXT
        );

        CREATE TABLE IF NOT EXISTS user_states (
            user_id INTEGER PRIMARY KEY,
            state TEXT
        );

        CREATE INDEX IF NOT EXISTS idx_messages_user
        ON messages(user_id);

        CREATE INDEX IF NOT EXISTS idx_games_user
        ON games(user_id);

        CREATE INDEX IF NOT EXISTS idx_payments_status
        ON payment_requests(status);
        """)


@contextmanager
def db():
    con = sqlite3.connect(DB_PATH, timeout=30)
    con.row_factory = sqlite3.Row

    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def current_time():
    return datetime.now(timezone.utc)


def current_iso():
    return current_time().isoformat()


def today():
    return current_time().date().isoformat()


def register_user(user):
    with db() as con:
        con.execute("""
            INSERT INTO users
            (user_id, username, first_name, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
            username=excluded.username,
            first_name=excluded.first_name
        """, (
            user.id,
            user.username or "",
            user.first_name or "",
            current_iso()
        ))


def is_plus(user_id):
    with db() as con:
        row = con.execute(
            "SELECT premium_until FROM users WHERE user_id=?",
            (user_id,)
        ).fetchone()

    if not row or not row["premium_until"]:
        return False

    try:
        return datetime.fromisoformat(
            row["premium_until"]
        ) > current_time()
    except Exception:
        return False


def use_daily_limit(table, user_id, limit):
    if table not in ("daily_usage", "game_usage"):
        return False, 0

    with db() as con:
        row = con.execute(
            f"""SELECT count FROM {table}
            WHERE user_id=? AND usage_date=?""",
            (user_id, today())
        ).fetchone()

        used = row["count"] if row else 0

        if used >= limit:
            return False, 0

        con.execute(f"""
            INSERT INTO {table}
            (user_id, usage_date, count)
            VALUES (?, ?, 1)
            ON CONFLICT(user_id, usage_date)
            DO UPDATE SET count=count+1
        """, (user_id, today()))

        return True, limit - used - 1


def save_message(user_id, role, content):
    with db() as con:
        con.execute("""
            INSERT INTO messages
            (user_id, role, content, created_at)
            VALUES (?, ?, ?, ?)
        """, (
            user_id, role, content[:6000], current_iso()
        ))


def get_history(user_id):
    with db() as con:
        rows = con.execute("""
            SELECT role, content FROM messages
            WHERE user_id=?
            ORDER BY id DESC LIMIT 12
        """, (user_id,)).fetchall()

    return [
        {"role": row["role"], "content": row["content"]}
        for row in reversed(rows)
    ]


def clear_history(user_id):
    with db() as con:
        con.execute(
            "DELETE FROM messages WHERE user_id=?",
            (user_id,)
        )


def set_state(user_id, state):
    with db() as con:
        if state:
            con.execute("""
                INSERT INTO user_states(user_id, state)
                VALUES (?, ?)
                ON CONFLICT(user_id)
                DO UPDATE SET state=excluded.state
            """, (user_id, state))
        else:
            con.execute(
                "DELETE FROM user_states WHERE user_id=?",
                (user_id,)
            )


def get_state(user_id):
    with db() as con:
        row = con.execute(
            "SELECT state FROM user_states WHERE user_id=?",
            (user_id,)
        ).fetchone()

    return row["state"] if row else None


# ==========================================
# GROQ AI
# ==========================================

def groq_call(messages, max_tokens=2500, temperature=0.7):
    response = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={
            "Authorization": "Bearer " + GROQ_API_KEY,
            "Content-Type": "application/json"
        },
        json={
            "model": GROQ_MODEL,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature
        },
        timeout=90
    )

    if response.status_code >= 400:
        raise RuntimeError(
            f"Groq returned HTTP {response.status_code}"
        )

    data = response.json()
    return data["choices"][0]["message"]["content"].strip()


def ask_ai(user_id, prompt):
    messages = [{
        "role": "system",
        "content": (
            "أنت ODAI AI، مساعد ذكي تتحدث باللهجة المصرية "
            "الواضحة. أجب بدقة وبشكل مباشر. لا تدّع تنفيذ "
            "أي شيء لم تنفذه."
        )
    }]

    messages.extend(get_history(user_id))
    messages.append({"role": "user", "content": prompt})

    return groq_call(messages, 1800)


# ==========================================
# TELEGRAM KEYBOARDS
# ==========================================

def main_keyboard(user_id):
    kb = types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        row_width=2
    )

    kb.add("💬 محادثة جديدة", "🎮 Game Studio")
    kb.add("💎 اشتراك Plus", "👤 اشتراكي")
    kb.add("📚 محادثاتي", "🧹 مسح المحادثة")
    kb.add("ℹ️ المساعدة")

    if user_id == OWNER_ID:
        kb.add("👑 لوحة المالك")

    return kb


def studio_keyboard():
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton(
        "🎮 افتح استوديو الألعاب",
        web_app=types.WebAppInfo(url=APP_URL + "/games")
    ))
    return kb


def owner_keyboard():
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton(
            "📊 الإحصائيات",
            callback_data="admin:stats"
        ),
        types.InlineKeyboardButton(
            "🎮 الألعاب",
            callback_data="admin:games"
        )
    )
    kb.add(types.InlineKeyboardButton(
        "💳 طلبات الدفع المعلقة",
        callback_data="admin:payments"
    ))
    return kb


# ==========================================
# START AND COMMANDS
# ==========================================

@bot.message_handler(commands=["start", "help"])
def start(message):
    register_user(message.from_user)

    bot.send_message(
        message.chat.id,
        "╔══════ ODAI AI ══════╗\n\n"
        "أهلاً بيك في ODAI AI 🤖\n\n"
        "💬 اسأل الذكاء الاصطناعي.\n"
        "🎮 أنشئ ألعابك وجربها.\n"
        "💎 تابع اشتراكك.\n\n"
        "FREE: خمس رسائل يوميًا.\n"
        "FREE: لعبتان جديدتان يوميًا.\n"
        "╚════════════════════╝",
        reply_markup=main_keyboard(message.from_user.id)
    )


@bot.message_handler(commands=["games"])
def games_command(message):
    register_user(message.from_user)
    bot.send_message(
        message.chat.id,
        "🎮 افتح ODAI GAME STUDIO:",
        reply_markup=studio_keyboard()
    )


@bot.message_handler(commands=["owner"])
def owner_command(message):
    if message.from_user.id != OWNER_ID:
        return

    bot.send_message(
        message.chat.id,
        "👑 لوحة إدارة ODAI AI",
        reply_markup=owner_keyboard()
    )


@bot.message_handler(commands=["cancel"])
def cancel_command(message):
    set_state(message.from_user.id, None)
    bot.send_message(message.chat.id, "تم إلغاء العملية.")


# ==========================================
# PAYMENT
# ==========================================

def payment_keyboard(request_id):
    kb = types.InlineKeyboardMarkup()
    kb.row(
        types.InlineKeyboardButton(
            "✅ قبول",
            callback_data=f"pay:approve:{request_id}"
        ),
        types.InlineKeyboardButton(
            "❌ رفض",
            callback_data=f"pay:reject:{request_id}"
        )
    )
    return kb


@bot.message_handler(content_types=["photo"])
def receive_photo(message):
    user_id = message.from_user.id
    register_user(message.from_user)

    if get_state(user_id) != "waiting_receipt":
        bot.reply_to(
            message,
            "افتح اشتراك Plus الأول لو عايز تبعت إيصال."
        )
        return

    set_state(user_id, None)

    file_id = message.photo[-1].file_id

    with db() as con:
        cur = con.execute("""
            INSERT INTO payment_requests
            (user_id, username, file_id, status, created_at)
            VALUES (?, ?, ?, 'pending', ?)
        """, (
            user_id,
            message.from_user.username or "",
            file_id,
            current_iso()
        ))
        request_id = cur.lastrowid

    bot.send_message(
        message.chat.id,
        "✅ تم استلام صورة الإيصال.\n"
        "سيتم مراجعة وصول المبلغ قبل تفعيل الاشتراك."
    )

    bot.send_photo(
        OWNER_ID,
        file_id,
        caption=(
            f"طلب اشتراك رقم #{request_id}\n"
            f"المستخدم: {user_id}\n"
            f"المبلغ: {PLUS_PRICE} جنيه\n"
            "تحقق من وصول التحويل فعليًا قبل القبول."
        ),
        reply_markup=payment_keyboard(request_id)
    )


@bot.callback_query_handler(
    func=lambda c: c.data.startswith("pay:")
)
def payment_callback(call):
    if call.from_user.id != OWNER_ID:
        bot.answer_callback_query(
            call.id, "للمالك فقط", show_alert=True
        )
        return

    try:
        _, action, raw_id = call.data.split(":")
        request_id = int(raw_id)
    except Exception:
        bot.answer_callback_query(call.id, "طلب غير صالح.")
        return

    if action not in ("approve", "reject"):
        bot.answer_callback_query(call.id, "إجراء غير صالح.")
        return

    with db() as con:
        req = con.execute("""
            SELECT * FROM payment_requests
            WHERE id=? AND status='pending'
        """, (request_id,)).fetchone()

        if not req:
            bot.answer_callback_query(
                call.id,
                "الطلب تمت مراجعته بالفعل."
            )
            return

        user_id = req["user_id"]

        if action == "approve":
            user = con.execute(
                "SELECT premium_until FROM users WHERE user_id=?",
                (user_id,)
            ).fetchone()

            expiry = None
            if user and user["premium_until"]:
                try:
                    expiry = datetime.fromisoformat(
                        user["premium_until"]
                    )
                except Exception:
                    pass

            start_date = (
                expiry if expiry and expiry > current_time()
                else current_time()
            )

            new_expiry = (
                start_date + timedelta(days=PLUS_DAYS)
            ).isoformat()

            con.execute("""
                UPDATE users SET premium_until=?
                WHERE user_id=?
            """, (new_expiry, user_id))

            new_status = "approved"

        else:
            new_status = "rejected"

        updated = con.execute("""
            UPDATE payment_requests
            SET status=?, reviewed_at=?
            WHERE id=? AND status='pending'
        """, (
            new_status, current_iso(), request_id
        ))

        if updated.rowcount != 1:
            bot.answer_callback_query(
                call.id, "تمت مراجعة الطلب بالفعل."
            )
            return

    bot.answer_callback_query(call.id, "تمت المراجعة.")

    if action == "approve":
        bot.send_message(
            user_id,
            f"🎉 تم تفعيل PLUS لمدة {PLUS_DAYS} يومًا."
        )
    else:
        bot.send_message(
            user_id,
            "تم رفض طلب الاشتراك. يمكنك التواصل مع المسؤول."
        )


# ==========================================
# OWNER PANEL
# ==========================================

@bot.callback_query_handler(
    func=lambda c: c.data.startswith("admin:")
)
def admin_callback(call):
    if call.from_user.id != OWNER_ID:
        bot.answer_callback_query(
            call.id, "للمالك فقط", show_alert=True
        )
        return

    action = call.data.split(":", 1)[1]

    with db() as con:
        users = con.execute(
            "SELECT COUNT(*) n FROM users"
        ).fetchone()["n"]

        games = con.execute(
            "SELECT COUNT(*) n FROM games"
        ).fetchone()["n"]

        pending = con.execute("""
            SELECT COUNT(*) n FROM payment_requests
            WHERE status='pending'
        """).fetchone()["n"]

    if action == "stats":
        text = (
            "📊 إحصائيات ODAI AI\n\n"
            f"👥 المستخدمون: {users}\n"
            f"🎮 الألعاب: {games}\n"
            f"💳 طلبات الدفع المعلقة: {pending}"
        )

    elif action == "games":
        text = f"🎮 إجمالي الألعاب المحفوظة: {games}"

    elif action == "payments":
        text = f"💳 طلبات الدفع المعلقة: {pending}"

    else:
        text = "قسم غير معروف."

    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id, text)


# ==========================================
# TEXT MESSAGES
# ==========================================

@bot.message_handler(content_types=["text"])
def handle_text(message):
    user = message.from_user
    user_id = user.id
    text = (message.text or "").strip()

    register_user(user)

    if text == "🎮 Game Studio":
        bot.send_message(
            message.chat.id,
            "🎮 ODAI GAME STUDIO\n"
            "أنشئ لعبتك وجربها من داخل تيليجرام.",
            reply_markup=studio_keyboard()
        )
        return

    if text == "👑 لوحة المالك":
        if user_id == OWNER_ID:
            owner_command(message)
        return

    if text == "💎 اشتراك Plus":
        set_state(user_id, "waiting_receipt")
        bot.send_message(
            message.chat.id,
            f"💎 ODAI PLUS\n"
            f"السعر: {PLUS_PRICE} جنيه لمدة {PLUS_DAYS} يومًا.\n"
            f"رقم التحويل: {PAYMENT_NUMBER}\n\n"
            "بعد التحويل أرسل صورة الإيصال.\n"
            "⚠️ التفعيل بعد التحقق الفعلي من وصول المبلغ.\n"
            "لا ترسل كلمات مرور أو بيانات دخول."
        )
        return

    if text == "👤 اشتراكي":
        with db() as con:
            row = con.execute(
                "SELECT premium_until FROM users WHERE user_id=?",
                (user_id,)
            ).fetchone()

        if is_plus(user_id):
            bot.send_message(
                message.chat.id,
                "👑 PLUS فعال حتى:\n" + row["premium_until"]
            )
        else:
            bot.send_message(
                message.chat.id,
                "🆓 أنت على الباقة المجانية.\n"
                f"الرسائل: {FREE_DAILY_MESSAGES} يوميًا.\n"
                f"الألعاب: {FREE_DAILY_GAMES} يوميًا."
            )
        return

    if text == "📚 محادثاتي":
        history = get_history(user_id)

        if not history:
            bot.send_message(
                message.chat.id,
                "لا توجد محادثات محفوظة."
            )
            return

        output = []
        for item in history[-6:]:
            name = "أنت" if item["role"] == "user" else "ODAI"
            output.append(
                f"{name}: {item['content'][:250]}"
            )

        bot.send_message(
            message.chat.id,
            "\n\n".join(output)[:4000]
        )
        return

    if text == "🧹 مسح المحادثة":
        clear_history(user_id)
        bot.send_message(
            message.chat.id,
            "تم مسح سجل المحادثة."
        )
        return

    if text == "ℹ️ المساعدة":
        bot.send_message(
            message.chat.id,
            "💬 اكتب سؤالك للمساعد.\n"
            "🎮 اضغط Game Studio لإنشاء لعبة.\n"
            "/games لفتح الاستوديو.\n"
            "/cancel لإلغاء العملية."
        )
        return

    if text == "💬 محادثة جديدة":
        bot.send_message(
            message.chat.id,
            "اكتب سؤالك الجديد 👇"
        )
        return

    if get_state(user_id) == "waiting_receipt":
        bot.send_message(
            message.chat.id,
            "أرسل صورة الإيصال أو /cancel للإلغاء."
        )
        return

    if text.startswith("/"):
        bot.send_message(
            message.chat.id,
            "الأمر غير معروف. استخدم /help"
        )
        return

    if not is_plus(user_id):
        allowed, remaining = use_daily_limit(
            "daily_usage",
            user_id,
            FREE_DAILY_MESSAGES
        )

        if not allowed:
            bot.send_message(
                message.chat.id,
                "وصلت للحد المجاني اليومي للرسائل."
            )
            return
    else:
        remaining = None

    wait = bot.send_message(
        message.chat.id,
        "⏳ ODAI AI بيفكر..."
    )

    try:
        answer = ask_ai(user_id, text)

        save_message(user_id, "user", text)
        save_message(user_id, "assistant", answer)

        if remaining is not None:
            answer += f"\n\n🆓 المتبقي اليوم: {remaining}"

        bot.edit_message_text(
            answer[:4000],
            message.chat.id,
            wait.message_id
        )

    except Exception as exc:
        app.logger.exception("AI request failed")

        bot.edit_message_text(
            "⚠️ حصل خطأ مؤقت في الاتصال. حاول مرة أخرى.",
            message.chat.id,
            wait.message_id
        )

        if user_id == OWNER_ID:
            bot.send_message(
                OWNER_ID,
                "AI error: " + str(exc)[:400]
            )


# ==========================================
# TELEGRAM MINI APP AUTH
# ==========================================

def verify_init_data(init_data):
    if not init_data:
        return None

    try:
        data = dict(parse_qsl(
            init_data,
            keep_blank_values=True
        ))

        received_hash = data.pop("hash", None)

        if not received_hash:
            return None

        auth_date = int(data.get("auth_date", "0"))

        if time.time() - auth_date > 3600:
            return None

        check_string = "\n".join(
            f"{key}={value}"
            for key, value in sorted(data.items())
        )

        secret = hmac.new(
            b"WebAppData",
            TOKEN.encode(),
            hashlib.sha256
        ).digest()

        calculated = hmac.new(
            secret,
            check_string.encode(),
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(
            calculated, received_hash
        ):
            return None

        user_data = json.loads(data["user"])
        return int(user_data["id"])

    except Exception:
        return None


def authenticated_user():
    init_data = request.headers.get(
        "X-Telegram-Init-Data", ""
    )

    user_id = verify_init_data(init_data)

    if not user_id:
        abort(401)

    with db() as con:
        row = con.execute(
            "SELECT user_id FROM users WHERE user_id=?",
            (user_id,)
        ).fetchone()

    if not row:
        abort(403)

    return user_id


# ==========================================
# GAME GENERATION
# ==========================================

GAME_SYSTEM = """
You create small, playable browser games for ODAI GAME STUDIO.

Return ONLY valid JSON:
{
  "title": "Game title",
  "description": "Short description",
  "html": "<!DOCTYPE html> ... complete game ..."
}

Rules:
- Use HTML, CSS and vanilla JavaScript.
- Make the game playable on mobile and desktop.
- Include controls and instructions.
- Include a restart button.
- Keep all code inside the HTML document.
- Do not use external libraries, external scripts or external fonts.
- Do not use network requests, fetch, XMLHttpRequest, WebSocket,
  cookies, localStorage, sessionStorage, or external APIs.
- Do not access Telegram data, server data, credentials or secrets.
- Do not include malware, phishing, data theft or dangerous instructions.
- Use a general-audience theme.
- Keep the game reasonably small.
- Return JSON only, no Markdown.
"""


def make_game(prompt):
    result = groq_call(
        [
            {"role": "system", "content": GAME_SYSTEM},
            {"role": "user", "content": prompt[:2000]}
        ],
        max_tokens=6500,
        temperature=0.8
    )

    result = re.sub(
        r"^```(?:json)?\s*",
        "",
        result.strip()
    )
    result = re.sub(r"\s*```$", "", result)

    data = json.loads(result)

    title = str(data.get("title", "لعبتي"))[:80]
    description = str(
        data.get("description", "")
    )[:300]
    html = str(data.get("html", ""))

    if not html or len(html) > 60000:
        raise ValueError("Invalid game size")

    if "<html" not in html.lower():
        raise ValueError("Missing HTML document")

    # رفض بعض الأنماط غير المسموح بها.
    forbidden = re.search(
        r"<script[^>]+src\s*=|<iframe|<object|<embed|"
        r"\b(fetch|XMLHttpRequest|WebSocket)\b|"
        r"\blocalStorage\b|\bsessionStorage\b",
        html,
        re.IGNORECASE
    )

    if forbidden:
        raise ValueError("Unsupported game code")

    return title, description, html


# ==========================================
# GAME STUDIO PAGE
# ==========================================

GAME_PAGE = r"""
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport"
content="width=device-width,initial-scale=1,maximum-scale=1">

<title>ODAI GAME STUDIO</title>

<script src="https://telegram.org/js/telegram-web-app.js"></script>

<style>
*{box-sizing:border-box}
body{
 margin:0;padding:15px;background:#090d18;
 color:white;font-family:Arial,sans-serif
}
.main{max-width:850px;margin:auto}
.header{
 padding:23px;border-radius:20px;
 background:linear-gradient(120deg,#4820a5,#087f9d);
 margin-bottom:15px
}
.header h1{margin:0 0 8px}
.panel{
 background:#141c2c;border:1px solid #293750;
 border-radius:17px;padding:16px;margin-bottom:15px
}
textarea{
 width:100%;height:120px;resize:vertical;
 padding:13px;border-radius:12px;
 background:#091321;color:white;
 border:1px solid #34425a;font-size:15px
}
button{
 border:0;border-radius:12px;padding:13px;
 font-size:15px;font-weight:bold;cursor:pointer
}
.primary{
 background:#7955ed;color:white;width:100%;
 margin-top:12px
}
.secondary{background:#263750;color:white}
.danger{background:#753447;color:white}
button:disabled{opacity:.5}
.status{font-size:13px;color:#b6c5df;margin-top:12px}
iframe{
 width:100%;height:520px;border:0;
 background:white;border-radius:12px
}
.row{display:flex;gap:8px;margin-top:12px}
.row button{flex:1}
.card{
 background:#0b1423;padding:13px;
 border:1px solid #293750;
 border-radius:12px;margin-top:10px
}
.small{font-size:12px;color:#a6b5d0;margin-top:5px}
</style>
</head>

<body>
<div class="main">

 <div class="header">
  <h1>🎮 ODAI GAME STUDIO</h1>
  <div>اكتب فكرتك وخلي الذكاء الاصطناعي يصمم لعبتك.</div>
 </div>

 <div class="panel">
  <h3>✨ إنشاء لعبة جديدة</h3>

  <textarea id="prompt"
  placeholder="مثال: اعمل لعبة سيارات فيها 3 مراحل ونظام نقاط..."></textarea>

  <button class="primary" id="generate"
  onclick="generateGame()">🚀 إنشاء اللعبة</button>

  <div class="status" id="status">
   اكتب وصف اللعبة واضغط إنشاء.
  </div>
 </div>

 <div class="panel" id="previewPanel" hidden>
  <h3 id="gameTitle">لعبتي</h3>

  <iframe id="preview"
  title="Game preview"
  sandbox="allow-scripts"></iframe>

  <div class="row">
   <button class="secondary" onclick="restartGame()">
    🔄 إعادة التشغيل
   </button>

   <button class="primary" style="margin:0"
   onclick="saveGame()">💾 حفظ اللعبة</button>
  </div>
 </div>

 <div class="panel">
  <h3>🕹️ ألعابي المحفوظة</h3>
  <div id="games">جاري التحميل...</div>
 </div>

</div>

<script>
const tg=window.Telegram.WebApp;
tg.ready();
tg.expand();

let currentGame=null;
let currentId=null;

function headers(){
 return {
  "Content-Type":"application/json",
  "X-Telegram-Init-Data":tg.initData
 };
}

function setStatus(text){
 document.getElementById("status").textContent=text;
}

async function post(url,data){
 const response=await fetch(url,{
  method:"POST",
  headers:headers(),
  body:JSON.stringify(data)
 });

 const result=await response.json();

 if(!response.ok){
  throw new Error(result.error||"حدث خطأ");
 }

 return result;
}

async function generateGame(){
 const prompt=document.getElementById("prompt").value.trim();

 if(prompt.length<8){
  setStatus("اكتب وصفًا أطول للعبة.");
  return;
 }

 const button=document.getElementById("generate");
 button.disabled=true;
 setStatus("⏳ جاري تصميم لعبتك...");

 try{
  const data=await post(
   "/api/games/generate",{prompt}
  );

  currentGame=data;
  currentId=null;
  showGame(data);
  setStatus("✅ اللعبة جاهزة للتجربة!");
  loadGames();

 }catch(error){
  setStatus("⚠️ "+error.message);
 }finally{
  button.disabled=false;
 }
}

function showGame(data){
 document.getElementById("previewPanel").hidden=false;
 document.getElementById("gameTitle").textContent=data.title;

 // CSP إضافي داخل معاينة اللعبة.
 const csp='<meta http-equiv="Content-Security-Policy" '+
 'content="default-src \'none\'; script-src \'unsafe-inline\'; '+
 'style-src \'unsafe-inline\'; img-src data: blob:; '+
 'font-src \'none\'; connect-src \'none\'; '+
 'form-action \'none\'; object-src \'none\';">';

 let html=data.html;

 if(/<head[^>]*>/i.test(html)){
  html=html.replace(/<head[^>]*>/i,match=>match+csp);
 }else{
  html=csp+html;
 }

 document.getElementById("preview").srcdoc=html;
 document.getElementById("previewPanel")
 .scrollIntoView({behavior:"smooth"});
}

function restartGame(){
 if(currentGame){
  showGame(currentGame);
 }
}

async function saveGame(){
 if(!currentGame)return;

 try{
  const data=await post("/api/games/save",{
   id:currentId,
   title:currentGame.title,
   description:currentGame.description,
   html:currentGame.html
  });

  currentId=data.id;
  setStatus("💾 تم حفظ اللعبة.");
  loadGames();

 }catch(error){
  setStatus("⚠️ "+error.message);
 }
}

async function loadGames(){
 const box=document.getElementById("games");

 try{
  const response=await fetch("/api/games/list",{
   headers:headers()
  });

  const data=await response.json();

  if(!response.ok){
   throw new Error(data.error||"تعذر التحميل");
  }

  if(!data.games.length){
   box.textContent="لا توجد ألعاب محفوظة حتى الآن.";
   return;
  }

  box.replaceChildren();

  data.games.forEach(game=>{
   const card=document.createElement("div");
   card.className="card";

   const title=document.createElement("b");
   title.textContent=game.title;

   const date=document.createElement("div");
   date.className="small";
   date.textContent=game.updated_at;

   const row=document.createElement("div");
   row.className="row";

   const open=document.createElement("button");
   open.className="secondary";
   open.textContent="▶️ تجربة";
   open.onclick=()=>openGame(game.id);

   const del=document.createElement("button");
   del.className="danger";
   del.textContent="🗑️ حذف";
   del.onclick=()=>deleteGame(game.id);

   row.append(open,del);
   card.append(title,date,row);
   box.append(card);
  });

 }catch(error){
  box.textContent="⚠️ "+error.message;
 }
}

async function openGame(id){
 try{
  const response=await fetch("/api/games/"+id,{
   headers:headers()
  });

  const data=await response.json();

  if(!response.ok){
   throw new Error(data.error||"تعذر فتح اللعبة");
  }

  currentGame=data;
  currentId=id;
  showGame(data);
  setStatus("تم فتح اللعبة المحفوظة.");

 }catch(error){
  setStatus("⚠️ "+error.message);
 }
}

async function deleteGame(id){
 if(!confirm("هل تريد حذف اللعبة؟"))return;

 try{
  await post("/api/games/delete",{id});
  loadGames();
 }catch(error){
  setStatus("⚠️ "+error.message);
 }
}

loadGames();
</script>
</body>
</html>
"""


# ==========================================
# FLASK PAGES
# ==========================================

@app.get("/")
def home():
    return "ODAI AI is running", 200


@app.get("/health")
def health():
    return jsonify({
        "status": "ok",
        "service": "ODAI AI",
        "studio": "enabled"
    })


@app.get("/version")
def version():
    return jsonify({
        "name": "ODAI AI",
        "version": "GAME-STUDIO-1.0"
    })


@app.get("/games")
def games_page():
    return render_template_string(GAME_PAGE)


# ==========================================
# GAME API
# ==========================================

@app.post("/api/games/generate")
def api_generate():
    user_id = authenticated_user()
    body = request.get_json(silent=True) or {}
    prompt = str(body.get("prompt", "")).strip()

    if len(prompt) < 8 or len(prompt) > 2000:
        return jsonify({
            "error": "وصف اللعبة يجب أن يكون بين 8 و2000 حرف."
        }), 400

    if not is_plus(user_id):
        allowed, _ = use_daily_limit(
            "game_usage",
            user_id,
            FREE_DAILY_GAMES
        )

        if not allowed:
            return jsonify({
                "error": "وصلت لحد إنشاء الألعاب المجاني اليومي."
            }), 429

    try:
        title, description, html = make_game(prompt)

        return jsonify({
            "title": title,
            "description": description,
            "html": html
        })

    except Exception:
        app.logger.exception("Game generation failed")
        return jsonify({
            "error": "تعذر إنشاء اللعبة. جرب وصفًا أبسط."
        }), 502


@app.post("/api/games/save")
def api_save():
    user_id = authenticated_user()
    body = request.get_json(silent=True) or {}

    title = str(body.get("title", "لعبتي"))[:80]
    description = str(body.get("description", ""))[:300]
    html = str(body.get("html", ""))

    if not html or len(html) > 60000:
        return jsonify({"error": "ملف اللعبة غير صالح."}), 400

    game_id = body.get("id")

    with db() as con:
        if game_id:
            row = con.execute("""
                SELECT id FROM games
                WHERE id=? AND user_id=?
            """, (game_id, user_id)).fetchone()

            if not row:
                return jsonify({
                    "error": "اللعبة غير موجودة."
                }), 404

            con.execute("""
                UPDATE games
                SET title=?, description=?, html=?, updated_at=?
                WHERE id=? AND user_id=?
            """, (
                title, description, html,
                current_iso(), game_id, user_id
            ))

            saved_id = game_id

        else:
            cur = con.execute("""
                INSERT INTO games
                (user_id, title, description, html,
                 created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                user_id, title, description, html,
                current_iso(), current_iso()
            ))

            saved_id = cur.lastrowid

    return jsonify({"ok": True, "id": saved_id})


@app.get("/api/games/list")
def api_list():
    user_id = authenticated_user()

    with db() as con:
        rows = con.execute("""
            SELECT id, title, description, updated_at
            FROM games
            WHERE user_id=?
            ORDER BY updated_at DESC
            LIMIT 50
        """, (user_id,)).fetchall()

    return jsonify({
        "games": [dict(row) for row in rows]
    })


@app.get("/api/games/<int:game_id>")
def api_get_game(game_id):
    user_id = authenticated_user()

    with db() as con:
        row = con.execute("""
            SELECT id, title, description, html
            FROM games
            WHERE id=? AND user_id=?
        """, (game_id, user_id)).fetchone()

    if not row:
        return jsonify({
            "error": "اللعبة غير موجودة."
        }), 404

    return jsonify(dict(row))


@app.post("/api/games/delete")
def api_delete():
    user_id = authenticated_user()
    body = request.get_json(silent=True) or {}

    try:
        game_id = int(body.get("id"))
    except Exception:
        return jsonify({"error": "رقم اللعبة غير صحيح."}), 400

    with db() as con:
        cur = con.execute("""
            DELETE FROM games
            WHERE id=? AND user_id=?
        """, (game_id, user_id))

    if cur.rowcount == 0:
        return jsonify({
            "error": "اللعبة غير موجودة."
        }), 404

    return jsonify({"ok": True})


# ==========================================
# START SERVER AND BOT
# ==========================================

def run_flask():
    app.run(
        host="0.0.0.0",
        port=PORT,
        use_reloader=False,
        threaded=True
    )


def run_telegram():
    while True:
        try:
            bot.infinity_polling(
                timeout=30,
                long_polling_timeout=30,
                skip_pending=True
            )
        except Exception:
            app.logger.exception("Telegram polling stopped")
            time.sleep(5)


if __name__ == "__main__":
    init_db()

    threading.Thread(
        target=run_flask,
        daemon=True
    ).start()

    print("ODAI AI GAME STUDIO is starting")

    run_telegram()
