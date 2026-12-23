import os
import time
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

import requests
import telebot
from telebot import types
from flask import Flask

# =====================================
# ODAI AI V2.2 - CONFIGURATION
# =====================================

TOKEN = os.getenv("TOKEN", "").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b").strip()

OWNER_ID = int(os.getenv("OWNER_ID", "8188263997"))

PAYMENT_NUMBER = "01118093542"
PLUS_PRICE = 50
PLUS_DAYS = 30

FREE_DAILY_LIMIT = 5
PORT = int(os.getenv("PORT", "10000"))

# =====================================
# VERSION SYSTEM
# =====================================

RENDER_COMMIT = os.getenv("RENDER_GIT_COMMIT", "").strip()

APP_VERSION = os.getenv("APP_VERSION", "").strip() or (
    f"build-{RENDER_COMMIT[:7]}"
    if RENDER_COMMIT else "v2.2"
)

# =====================================
# DATABASE PATH FIX
# =====================================

def choose_database_path():

    configured = os.getenv("DB_PATH", "").strip()

    candidates = (
        ([configured] if configured else [])
        + [
            "/var/data/odai_ai.db",
            "/tmp/odai_ai.db"
        ]
    )

    for candidate in candidates:

        if not candidate:
            continue

        try:

            folder = os.path.dirname(
                os.path.abspath(candidate)
            )

            os.makedirs(
                folder,
                exist_ok=True
            )

            probe = os.path.join(
                folder,
                ".odai_write_test"
            )

            with open(probe, "w", encoding="utf-8") as f:
                f.write("ok")

            os.remove(probe)

            if candidate.startswith("/tmp/"):
                print(
                    "WARNING: Database is using /tmp. "
                    "Data may disappear after restart."
                )

            return candidate

        except OSError as exc:

            print(
                f"Database path unavailable: "
                f"{candidate} - {exc}"
            )

    raise RuntimeError(
        "No writable database path. "
        "Configure Render Persistent Disk at /var/data."
    )


DB_PATH = choose_database_path()

print("Database:", DB_PATH)
print("Version:", APP_VERSION)

if not TOKEN:
    raise RuntimeError("Missing TOKEN environment variable")


bot = telebot.TeleBot(
    TOKEN,
    parse_mode=None
)

app = Flask(__name__)


# =====================================
# DATABASE
# =====================================

@contextmanager
def db():

    conn = sqlite3.connect(
        DB_PATH,
        timeout=30
    )

    conn.row_factory = sqlite3.Row

    try:

        yield conn
        conn.commit()

    except Exception:

        conn.rollback()
        raise

    finally:

        conn.close()


def init_db():

    with db() as con:

        con.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                premium_until TEXT,
                created_at TEXT NOT NULL
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS daily_usage (
                user_id INTEGER NOT NULL,
                usage_date TEXT NOT NULL,
                count INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (user_id, usage_date)
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS payment_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT,
                file_id TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL,
                reviewed_at TEXT
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS user_states (
                user_id INTEGER PRIMARY KEY,
                state TEXT NOT NULL
            )
        """)


def now_utc():
    return datetime.now(timezone.utc)


def iso_now():
    return now_utc().isoformat()


# =====================================
# USER MANAGEMENT
# =====================================

def register_user(user):

    with db() as con:

        con.execute("""
            INSERT INTO users(
                user_id,
                username,
                first_name,
                created_at
            )
            VALUES (?, ?, ?, ?)

            ON CONFLICT(user_id)
            DO UPDATE SET
                username=excluded.username,
                first_name=excluded.first_name

        """, (
            user.id,
            user.username or "",
            user.first_name or "",
            iso_now()
        ))


def get_user(user_id):

    with db() as con:

        return con.execute(
            "SELECT * FROM users WHERE user_id=?",
            (user_id,)
        ).fetchone()


def premium_active(user_id):

    row = get_user(user_id)

    if not row or not row["premium_until"]:
        return False

    try:

        expiry = datetime.fromisoformat(
            row["premium_until"]
        )

        return expiry > now_utc()

    except ValueError:

        return False


def premium_expiry(user_id):

    row = get_user(user_id)

    return row["premium_until"] if row else None


# =====================================
# USER STATES
# =====================================

def set_state(user_id, state):

    with db() as con:

        if state:

            con.execute("""
                INSERT INTO user_states(
                    user_id,
                    state
                )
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


# =====================================
# CHAT HISTORY
# =====================================

def save_message(user_id, role, content):

    with db() as con:

        con.execute("""
            INSERT INTO messages(
                user_id,
                role,
                content,
                created_at
            )
            VALUES (?, ?, ?, ?)
        """, (
            user_id,
            role,
            content[:6000],
            iso_now()
        ))


def get_history(user_id, limit=12):

    with db() as con:

        rows = con.execute("""
            SELECT role, content
            FROM messages
            WHERE user_id=?
            ORDER BY id DESC
            LIMIT ?
        """, (user_id, limit)).fetchall()

    return [
        {
            "role": row["role"],
            "content": row["content"]
        }
        for row in reversed(rows)
    ]


def clear_history(user_id):

    with db() as con:

        con.execute(
            "DELETE FROM messages WHERE user_id=?",
            (user_id,)
        )


# =====================================
# DAILY LIMIT
# =====================================

def consume_free_message(user_id):

    today = now_utc().date().isoformat()

    with db() as con:

        row = con.execute("""
            SELECT count
            FROM daily_usage
            WHERE user_id=? AND usage_date=?
        """, (user_id, today)).fetchone()

        used = row["count"] if row else 0

        if used >= FREE_DAILY_LIMIT:
            return False, 0

        con.execute("""
            INSERT INTO daily_usage(
                user_id,
                usage_date,
                count
            )
            VALUES (?, ?, 1)

            ON CONFLICT(user_id, usage_date)
            DO UPDATE SET count=count+1

        """, (user_id, today))

        return True, FREE_DAILY_LIMIT - used - 1


def refund_free_message(user_id):

    today = now_utc().date().isoformat()

    with db() as con:

        con.execute("""
            UPDATE daily_usage

            SET count = CASE
                WHEN count > 0 THEN count - 1
                ELSE 0
            END

            WHERE user_id=?
            AND usage_date=?

        """, (user_id, today))


# =====================================
# STATISTICS
# =====================================

def stats():

    with db() as con:

        users = con.execute(
            "SELECT COUNT(*) n FROM users"
        ).fetchone()["n"]

        pending = con.execute("""
            SELECT COUNT(*) n
            FROM payment_requests
            WHERE status='pending'
        """).fetchone()["n"]

        active = con.execute("""
            SELECT COUNT(*) n
            FROM users
            WHERE premium_until IS NOT NULL
            AND premium_until > ?
        """, (iso_now(),)).fetchone()["n"]

    return users, active, pending


# =====================================
# KEYBOARDS
# =====================================

def main_keyboard(user_id):

    kb = types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        row_width=2
    )

    kb.add(
        "💬 ابدأ محادثة",
        "💎 اشتراك Plus"
    )

    kb.add(
        "👤 اشتراكي",
        "📚 محادثاتي"
    )

    kb.add(
        "🧹 مسح المحادثة",
        "ℹ️ المساعدة"
    )

    if user_id == OWNER_ID:
        kb.add("👑 لوحة المالك")

    return kb


def owner_keyboard():

    kb = types.InlineKeyboardMarkup(
        row_width=2
    )

    kb.add(
        types.InlineKeyboardButton(
            "📊 الإحصائيات",
            callback_data="owner:stats"
        ),

        types.InlineKeyboardButton(
            "💳 الطلبات المعلقة",
            callback_data="owner:pending"
        )
    )

    kb.add(
        types.InlineKeyboardButton(
            "👥 المستخدمون",
            callback_data="owner:users"
        )
    )

    return kb


def payment_review_keyboard(request_id):

    kb = types.InlineKeyboardMarkup()

    kb.row(
        types.InlineKeyboardButton(
            "✅ قبول بعد التأكد من الدفع",
            callback_data=f"pay:approve:{request_id}"
        ),

        types.InlineKeyboardButton(
            "❌ رفض",
            callback_data=f"pay:reject:{request_id}"
        )
    )

    return kb


# =====================================
# WELCOME
# =====================================

def welcome_text(user):

    return (
        "╔══════ ✦ ODAI AI ✦ ══════╗\n"
        "أهلاً بيك في مساعدك الذكي 🤖\n"
        f"الإصدار: {APP_VERSION}\n"
        "اسأل، اكتب، راجع، واتعلم بسهولة.\n\n"
        "🆓 FREE: 5 رسائل يوميًا\n"
        "👑 PLUS: 50 جنيه / 30 يومًا\n"
        "╚══════════════════════╝"
    )


# =====================================
# GROQ AI
# =====================================

SYSTEM_PROMPT = (
    "أنت ODAI AI، مساعد ذكي يتحدث بالعربية المصرية "
    "بشكل طبيعي وواضح. أجب مباشرة وبأسلوب منظم، "
    "وقدم شرحًا عند طلبه. إذا كتب المستخدم بالإنجليزية "
    "فأجب باللغة المناسبة. لا تدّع تنفيذ شيء لم تنفذه، "
    "ولا تخترع معلومات."
)


def ask_groq(user_id, prompt):

    if not GROQ_API_KEY:

        raise RuntimeError(
            "المفتاح GROQ_API_KEY غير مضبوط في Render."
        )

    history = get_history(user_id)

    if (
        history
        and history[-1]["role"] == "user"
        and history[-1]["content"] == prompt
    ):
        history = history[:-1]

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]

    messages.extend(history)

    messages.append({
        "role": "user",
        "content": prompt
    })

    response = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",

        headers={
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json"
        },

        json={
            "model": GROQ_MODEL,
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 1200
        },

        timeout=50
    )

    if response.status_code >= 400:

        raise RuntimeError(
            f"Groq API ({response.status_code}): "
            f"{response.text[:500]}"
        )

    data = response.json()

    return data["choices"][0]["message"]["content"].strip()


# =====================================
# START COMMAND
# =====================================

@bot.message_handler(commands=["start", "help"])
def start(message):

    register_user(message.from_user)

    bot.send_message(
        message.chat.id,
        welcome_text(message.from_user),
        reply_markup=main_keyboard(message.from_user.id)
    )


# =====================================
# VERSION COMMAND
# =====================================

@bot.message_handler(commands=["version"])
def version_command(message):

    bot.send_message(
        message.chat.id,

        f"🤖 ODAI AI\n"
        f"الإصدار الحالي: {APP_VERSION}\n"
        "رقم الإصدار يتغير تلقائيًا مع كل نشر جديد على Render."
    )


# =====================================
# OWNER COMMAND
# =====================================

@bot.message_handler(commands=["owner"])
def owner_command(message):

    if message.from_user.id != OWNER_ID:
        return

    bot.send_message(
        message.chat.id,
        "👑 لوحة تحكم ODAI AI\nاختر القسم:",
        reply_markup=owner_keyboard()
    )


# =====================================
# CANCEL
# =====================================

@bot.message_handler(commands=["cancel"])
def cancel(message):

    set_state(
        message.from_user.id,
        None
    )

    bot.send_message(
        message.chat.id,
        "تم إلغاء العملية.",
        reply_markup=main_keyboard(message.from_user.id)
    )


# =====================================
# PAYMENT RECEIPT
# =====================================

@bot.message_handler(content_types=["photo"])
def receive_photo(message):

    user_id = message.from_user.id

    register_user(message.from_user)

    if get_state(user_id) != "waiting_receipt":

        bot.reply_to(
            message,
            "📷 لو دي صورة إثبات تحويل، افتح «اشتراك Plus» الأول ثم أرسل الصورة."
        )

        return

    set_state(user_id, None)

    file_id = message.photo[-1].file_id

    username = (
        f"@{message.from_user.username}"
        if message.from_user.username
        else "بدون username"
    )

    with db() as con:

        cur = con.execute("""
            INSERT INTO payment_requests(
                user_id,
                username,
                file_id,
                status,
                created_at
            )
            VALUES (?, ?, ?, 'pending', ?)
        """, (
            user_id,
            username,
            file_id,
            iso_now()
        ))

        request_id = cur.lastrowid

    bot.send_message(
        message.chat.id,

        "✅ استلمنا الصورة.\n"
        "🔎 طلبك دخل قائمة مراجعة الدفع.\n"
        "مش هيتفعل Plus إلا بعد التأكد من وصول التحويل.\n"
        "تقدر تتابع حالة طلبك من «اشتراكي»."
    )

    caption = (
        f"💳 طلب Plus جديد #{request_id}\n"
        f"👤 الاسم: {message.from_user.first_name or 'غير محدد'}\n"
        f"🆔 User ID: {user_id}\n"
        f"🔗 الحساب: {username}\n"
        f"💰 المطلوب: {PLUS_PRICE} جنيه\n"
        f"📅 المدة: {PLUS_DAYS} يومًا\n\n"
        "راجع سجل التحويل قبل القبول. "
        "الصورة وحدها لا تثبت وصول الأموال."
    )

    try:

        bot.send_photo(
            OWNER_ID,
            file_id,
            caption=caption,
            reply_markup=payment_review_keyboard(request_id)
        )

    except Exception as exc:

        print("Payment notification error:", exc)

        bot.send_message(
            OWNER_ID,
            caption + "\nتعذر إرسال الصورة تلقائيًا."
        )


# =====================================
# TEXT HANDLER
# =====================================

@bot.message_handler(content_types=["text"])
def handle_text(message):

    user = message.from_user
    user_id = user.id
    text = (message.text or "").strip()

    register_user(user)

    # OWNER MENU

    if text == "👑 لوحة المالك":

        if user_id == OWNER_ID:

            bot.send_message(
                message.chat.id,
                "👑 لوحة تحكم ODAI AI",
                reply_markup=owner_keyboard()
            )

        return

    # PLUS SUBSCRIPTION

    if text == "💎 اشتراك Plus":

        set_state(
            user_id,
            "waiting_receipt"
        )

        bot.send_message(
            message.chat.id,

            "╔═══ 💎 ODAI AI PLUS ═══╗\n"
            f"السعر: {PLUS_PRICE} جنيه / {PLUS_DAYS} يومًا\n"
            f"التحويل على الرقم: {PAYMENT_NUMBER}\n\n"
            "بعد التحويل أرسل صورة الإيصال هنا.\n"
            "⚠️ لا ترسل كلمة السر أو بيانات الدخول لأي حساب.\n"
            "⚠️ التفعيل بعد التحقق من وصول المبلغ.\n"
            "للإلغاء اكتب /cancel\n"
            "╚══════════════════════╝"
        )

        return

    # MY SUBSCRIPTION

    if text == "👤 اشتراكي":

        if premium_active(user_id):

            bot.send_message(
                message.chat.id,

                "👑 اشتراكك PLUS فعال.\n"
                f"ينتهي في: {premium_expiry(user_id)}"
            )

        else:

            with db() as con:

                req = con.execute("""
                    SELECT id, status
                    FROM payment_requests
                    WHERE user_id=?
                    ORDER BY id DESC
                    LIMIT 1
                """, (user_id,)).fetchone()

            status = (
                "قيد المراجعة"
                if req and req["status"] == "pending"
                else "لا يوجد اشتراك PLUS فعال"
            )

            bot.send_message(
                message.chat.id,

                "🆓 باقتك الحالية: FREE\n"
                f"📨 الحالة: {status}\n"
                f"حدك اليومي: {FREE_DAILY_LIMIT} رسائل."
            )

        return

    # CHAT HISTORY

    if text == "📚 محادثاتي":

        history = get_history(
            user_id,
            6
        )

        if not history:

            bot.send_message(
                message.chat.id,
                "لسه مفيش محادثات محفوظة."
            )

        else:

            lines = ["📚 آخر رسائلك:"]

            for item in history[-6:]:

                label = (
                    "أنت"
                    if item["role"] == "user"
                    else "ODAI"
                )

                lines.append(
                    f"• {label}: {item['content'][:180]}"
                )

            bot.send_message(
                message.chat.id,
                "\n\n".join(lines)
            )

        return

    # CLEAR HISTORY

    if text == "🧹 مسح المحادثة":

        clear_history(user_id)

        bot.send_message(
            message.chat.id,
            "🧹 تم مسح سجل المحادثة."
        )

        return

    # HELP

    if text == "ℹ️ المساعدة":

        bot.send_message(
            message.chat.id,

            "🤖 ابعت رسالتك وهرد عليك.\n"
            f"🆓 المجاني: {FREE_DAILY_LIMIT} رسائل يوميًا.\n"
            f"💎 Plus: {PLUS_PRICE} جنيه لمدة {PLUS_DAYS} يومًا.\n"
            "استخدم زر «اشتراك Plus» لإرسال إثبات التحويل.\n"
            "لمعرفة الإصدار اكتب /version."
        )

        return

    # NEW CHAT

    if text == "💬 ابدأ محادثة":

        bot.send_message(
            message.chat.id,
            "اتفضل، ابعت سؤالك الجديد 👇"
        )

        return

    # UNKNOWN COMMAND

    if text.startswith("/"):

        bot.send_message(
            message.chat.id,
            "الأمر مش معروف. استخدم أزرار القائمة."
        )

        return

    # WAITING FOR RECEIPT

    if get_state(user_id) == "waiting_receipt":

        bot.send_message(
            message.chat.id,
            "📷 ابعت صورة الإيصال أو اكتب /cancel لإلغاء طلب الاشتراك."
        )

        return

    # CHECK SUBSCRIPTION

    is_plus = premium_active(user_id)

    remaining = None

    if not is_plus:

        allowed, remaining = consume_free_message(user_id)

        if not allowed:

            bot.send_message(
                message.chat.id,

                "⛔ خلصت رسائلك المجانية النهارده.\n"
                f"الحد اليومي: {FREE_DAILY_LIMIT}/{FREE_DAILY_LIMIT}\n"
                "💎 تقدر تشترك في Plus من الزر بالأسفل.",

                reply_markup=main_keyboard(user_id)
            )

            return

    # SAVE USER MESSAGE

    save_message(
        user_id,
        "user",
        text
    )

    wait_msg = bot.send_message(
        message.chat.id,
        "⏳ ODAI AI بيفكر..."
    )

    try:

        answer = ask_groq(
            user_id,
            text
        )

        save_message(
            user_id,
            "assistant",
            answer
        )

        if is_plus:

            footer = "\n\n👑 ODAI AI PLUS"

        else:

            footer = (
                f"\n\n🆓 المتبقي اليوم: "
                f"{remaining} من {FREE_DAILY_LIMIT}"
            )

        bot.edit_message_text(
            answer[:3900] + footer,
            message.chat.id,
            wait_msg.message_id
        )

    except Exception as exc:

        if not is_plus:
            refund_free_message(user_id)

        with db() as con:

            con.execute("""
                DELETE FROM messages
                WHERE id = (
                    SELECT id
                    FROM messages
                    WHERE user_id=?
                    AND role='user'
                    ORDER BY id DESC
                    LIMIT 1
                )
            """, (user_id,))

        print("AI ERROR:", exc)

        error_text = (
            "⚠️ حصلت مشكلة مؤقتة أثناء الرد.\n"
            "حاول مرة تانية بعد قليل."
        )

        if user_id == OWNER_ID:

            error_text += (
                f"\n\nتفاصيل للمطور:\n{str(exc)[:700]}"
            )

        bot.edit_message_text(
            error_text,
            message.chat.id,
            wait_msg.message_id
        )


# =====================================
# OWNER CALLBACKS
# =====================================

@bot.callback_query_handler(
    func=lambda call: call.data.startswith("owner:")
)
def owner_callbacks(call):

    if call.from_user.id != OWNER_ID:

        bot.answer_callback_query(
            call.id,
            "القائمة للمالك فقط.",
            show_alert=True
        )

        return

    action = call.data.split(":", 1)[1]

    users, active, pending = stats()

    if action == "stats":

        text = (
            "📊 إحصائيات ODAI AI\n\n"
            f"👥 إجمالي المستخدمين: {users}\n"
            f"👑 اشتراكات Plus الفعالة: {active}\n"
            f"⏳ طلبات الدفع المعلقة: {pending}"
        )

    elif action == "pending":

        text = (
            f"💳 الطلبات المعلقة: {pending}\n"
            "طلبات الصور الجديدة بتوصلك هنا تلقائيًا."
        )

    else:

        text = (
            f"👥 عدد المستخدمين المسجلين: {users}"
        )

    bot.answer_callback_query(call.id)

    bot.send_message(
        call.message.chat.id,
        text,
        reply_markup=owner_keyboard()
    )


# =====================================
# PAYMENT APPROVAL / REJECTION
# =====================================

@bot.callback_query_handler(
    func=lambda call: call.data.startswith("pay:")
)
def payment_callbacks(call):

    if call.from_user.id != OWNER_ID:

        bot.answer_callback_query(
            call.id,
            "الإجراء للمالك فقط.",
            show_alert=True
        )

        return

    try:

        _, action, request_id_text = call.data.split(":")

        request_id = int(request_id_text)

    except Exception:

        bot.answer_callback_query(
            call.id,
            "طلب غير صالح.",
            show_alert=True
        )

        return

    user_id = None
    new_expiry = None

    with db() as con:

        req = con.execute(
            "SELECT * FROM payment_requests WHERE id=?",
            (request_id,)
        ).fetchone()

        if not req or req["status"] != "pending":

            bot.answer_callback_query(
                call.id,
                "الطلب تمت مراجعته بالفعل.",
                show_alert=True
            )

            return

        user_id = req["user_id"]

        if action == "approve":

            user_row = con.execute(
                "SELECT premium_until FROM users WHERE user_id=?",
                (user_id,)
            ).fetchone()

            current_expiry = None

            if user_row and user_row["premium_until"]:

                try:

                    current_expiry = datetime.fromisoformat(
                        user_row["premium_until"]
                    )

                except ValueError:

                    current_expiry = None

            start_from = (
                current_expiry
                if current_expiry and current_expiry > now_utc()
                else now_utc()
            )

            new_expiry = (
                start_from + timedelta(days=PLUS_DAYS)
            ).isoformat()

            con.execute("""
                UPDATE users
                SET premium_until=?
                WHERE user_id=?
            """, (
                new_expiry,
                user_id
            ))

            con.execute("""
                UPDATE payment_requests
                SET status='approved',
                    reviewed_at=?
                WHERE id=?
            """, (
                iso_now(),
                request_id
            ))

            result_text = (
                f"✅ تم تفعيل Plus للمستخدم {user_id}\n"
                f"ينتهي الاشتراك: {new_expiry}"
            )

        elif action == "reject":

            con.execute("""
                UPDATE payment_requests
                SET status='rejected',
                    reviewed_at=?
                WHERE id=?
            """, (
                iso_now(),
                request_id
            ))

            result_text = (
                f"❌ تم رفض طلب المستخدم {user_id}"
            )

        else:

            bot.answer_callback_query(
                call.id,
                "إجراء غير معروف."
            )

            return

    bot.answer_callback_query(
        call.id,
        "تم تنفيذ الإجراء."
    )

    try:

        if action == "approve":

            bot.send_message(
                user_id,

                "🎉 تم تفعيل ODAI AI PLUS!\n"
                f"اشتراكك فعال حتى:\n{new_expiry}"
            )

            bot.edit_message_caption(
                (call.message.caption or "")
                + "\n\n✅ تمت الموافقة بواسطة المالك.",

                call.message.chat.id,
                call.message.message_id
            )

        else:

            bot.send_message(
                user_id,
                "❌ تم رفض طلب الاشتراك. لو حصل خطأ، تواصل مع المالك."
            )

            bot.edit_message_caption(
                (call.message.caption or "")
                + "\n\n❌ تم رفض الطلب.",

                call.message.chat.id,
                call.message.message_id
            )

    except Exception as exc:

        print("Payment notification error:", exc)

    bot.send_message(
        OWNER_ID,
        result_text
    )


# =====================================
# FLASK SERVER
# =====================================

@app.get("/")
def home():

    return "ODAI AI is running", 200


@app.get("/health")
def health():

    return {
        "status": "ok",
        "bot": "ODAI AI",
        "version": APP_VERSION
    }, 200


@app.get("/version")
def version_page():

    return {
        "name": "ODAI AI",
        "version": APP_VERSION
    }, 200


def run_flask():

    app.run(
        host="0.0.0.0",
        port=PORT,
        use_reloader=False
    )


# =====================================
# TELEGRAM POLLING
# =====================================

def run_bot():

    while True:

        try:

            bot.infinity_polling(
                timeout=30,
                long_polling_timeout=30,
                skip_pending=True
            )

        except Exception as exc:

            print(
                f"Telegram polling error: {exc}"
            )

            time.sleep(5)


# =====================================
# MAIN
# =====================================

if __name__ == "__main__":

    init_db()

    threading.Thread(
        target=run_flask,
        daemon=True
    ).start()

    print("=" * 35)
    print("ODAI AI STARTED")
    print("VERSION:", APP_VERSION)
    print("DATABASE:", DB_PATH)
    print("=" * 35)

    run_bot()
