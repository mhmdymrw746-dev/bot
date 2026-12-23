
import os
import time
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from contextlib import contextmanager

import requests
import telebot
from telebot import types
from flask import Flask

# ==========================================
# ODAI AI V2.1
# ==========================================

TOKEN = os.getenv("TOKEN", "").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
OWNER_ID = int(os.getenv("OWNER_ID", "8188263997"))

PAYMENT_NUMBER = "01118093542"
PLUS_PRICE = 50
PLUS_DAYS = 30

CURRENT_VERSION = "2.1"

# عدد الرسائل لكل إصدار
FREE_LIMITS = {
    "2.0": 5,
    "2.1": 7,
    "2.2": 10,
    "2.3": 12,
    "3.0": 15
}

PLUS_LIMITS = {
    "2.0": 100,
    "2.1": 100,
    "2.2": 120,
    "2.3": 150,
    "3.0": 200
}

FREE_DAILY_LIMIT = FREE_LIMITS[CURRENT_VERSION]
PLUS_DAILY_LIMIT = PLUS_LIMITS[CURRENT_VERSION]

DB_PATH = os.getenv("DB_PATH", "odai_ai.db")
PORT = int(os.getenv("PORT", "10000"))

if not TOKEN:
    raise RuntimeError("TOKEN is missing")

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

# ==========================================
# DATABASE
# ==========================================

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


def now():
    return datetime.now(timezone.utc)


def stamp():
    return now().isoformat()


def init_db():
    with db() as con:
        con.execute("""
        CREATE TABLE IF NOT EXISTS users(
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            premium_until TEXT,
            banned INTEGER DEFAULT 0,
            created_at TEXT
        )
        """)

        con.execute("""
        CREATE TABLE IF NOT EXISTS usage(
            user_id INTEGER,
            usage_date TEXT,
            count INTEGER DEFAULT 0,
            PRIMARY KEY(user_id, usage_date)
        )
        """)

        con.execute("""
        CREATE TABLE IF NOT EXISTS messages(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            role TEXT,
            content TEXT,
            created_at TEXT
        )
        """)

        con.execute("""
        CREATE TABLE IF NOT EXISTS payments(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            file_id TEXT,
            status TEXT DEFAULT 'pending',
            created_at TEXT,
            reviewed_at TEXT
        )
        """)

        con.execute("""
        CREATE TABLE IF NOT EXISTS states(
            user_id INTEGER PRIMARY KEY,
            state TEXT
        )
        """)

        con.execute("""
        CREATE TABLE IF NOT EXISTS settings(
            key TEXT PRIMARY KEY,
            value TEXT
        )
        """)

        # ترقية قواعد البيانات القديمة
        columns = [
            r["name"] for r in
            con.execute("PRAGMA table_info(users)").fetchall()
        ]

        if "banned" not in columns:
            con.execute(
                "ALTER TABLE users ADD COLUMN banned INTEGER DEFAULT 0"
            )

        con.execute("""
        INSERT OR IGNORE INTO settings(key, value)
        VALUES('free_limit', ?)
        """, (str(FREE_DAILY_LIMIT),))


def register(user):
    with db() as con:
        con.execute("""
        INSERT INTO users(user_id, username, first_name, created_at)
        VALUES(?, ?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
        username=excluded.username,
        first_name=excluded.first_name
        """, (
            user.id,
            user.username or "",
            user.first_name or "",
            stamp()
        ))


def get_user(user_id):
    with db() as con:
        return con.execute(
            "SELECT * FROM users WHERE user_id=?",
            (user_id,)
        ).fetchone()


def is_banned(user_id):
    row = get_user(user_id)
    return bool(row and row["banned"])


def is_plus(user_id):
    row = get_user(user_id)

    if not row or not row["premium_until"]:
        return False

    try:
        return datetime.fromisoformat(
            row["premium_until"]
        ) > now()
    except Exception:
        return False


def get_limit(user_id):
    if is_plus(user_id):
        return PLUS_DAILY_LIMIT
    return FREE_DAILY_LIMIT


def get_usage(user_id):
    today = now().date().isoformat()

    with db() as con:
        row = con.execute("""
        SELECT count FROM usage
        WHERE user_id=? AND usage_date=?
        """, (user_id, today)).fetchone()

    return row["count"] if row else 0


def use_message(user_id):
    today = now().date().isoformat()
    limit = get_limit(user_id)

    with db() as con:
        row = con.execute("""
        SELECT count FROM usage
        WHERE user_id=? AND usage_date=?
        """, (user_id, today)).fetchone()

        used = row["count"] if row else 0

        if used >= limit:
            return False, 0

        con.execute("""
        INSERT INTO usage(user_id, usage_date, count)
        VALUES(?, ?, 1)
        ON CONFLICT(user_id, usage_date)
        DO UPDATE SET count=count+1
        """, (user_id, today))

    return True, limit - used - 1


def refund_message(user_id):
    today = now().date().isoformat()

    with db() as con:
        con.execute("""
        UPDATE usage
        SET count=CASE WHEN count>0 THEN count-1 ELSE 0 END
        WHERE user_id=? AND usage_date=?
        """, (user_id, today))


def save_message(user_id, role, content):
    with db() as con:
        con.execute("""
        INSERT INTO messages(user_id, role, content, created_at)
        VALUES(?, ?, ?, ?)
        """, (user_id, role, content[:6000], stamp()))


def history(user_id, limit=12):
    with db() as con:
        rows = con.execute("""
        SELECT role, content FROM messages
        WHERE user_id=?
        ORDER BY id DESC LIMIT ?
        """, (user_id, limit)).fetchall()

    result = [
        {"role": r["role"], "content": r["content"]}
        for r in reversed(rows)
    ]

    return result


def clear_history(user_id):
    with db() as con:
        con.execute(
            "DELETE FROM messages WHERE user_id=?",
            (user_id,)
        )


def set_state(user_id, value):
    with db() as con:
        if value:
            con.execute("""
            INSERT INTO states(user_id, state)
            VALUES(?, ?)
            ON CONFLICT(user_id)
            DO UPDATE SET state=excluded.state
            """, (user_id, value))
        else:
            con.execute(
                "DELETE FROM states WHERE user_id=?",
                (user_id,)
            )


def get_state(user_id):
    with db() as con:
        row = con.execute(
            "SELECT state FROM states WHERE user_id=?",
            (user_id,)
        ).fetchone()

    return row["state"] if row else None


# ==========================================
# GROQ AI
# ==========================================

SYSTEM_PROMPT = """
أنت ODAI AI، مساعد ذكي يتحدث باللهجة المصرية.
كن واضحًا ومنظمًا ومباشرًا.
افهم العربية والإنجليزية.
ساعد في مراجعة النصوص وتصحيح الأخطاء.
ساعد في شرح الأكواد واكتشاف أخطائها.
لخص النصوص التي يرسلها المستخدم.
لا تدّع أنك نفذت شيئًا لم تنفذه.
لا تخترع معلومات.
"""

def ask_ai(user_id, prompt):
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY غير مضبوط")

    old_history = history(user_id)

    # إزالة السؤال الحالي من التاريخ حتى لا يتكرر
    if (
        old_history
        and old_history[-1]["role"] == "user"
        and old_history[-1]["content"] == prompt
    ):
        old_history = old_history[:-1]

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ]

    messages.extend(old_history)
    messages.append({"role": "user", "content": prompt})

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
            "max_tokens": 1500
        },
        timeout=50
    )

    if response.status_code >= 400:
        raise RuntimeError(
            f"Groq error {response.status_code}: "
            f"{response.text[:300]}"
        )

    data = response.json()

    return data["choices"][0]["message"]["content"].strip()


# ==========================================
# KEYBOARDS
# ==========================================

def main_keyboard(user_id):
    kb = types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        row_width=2
    )

    kb.add(
        "💬 محادثة جديدة",
        "💎 اشتراك Plus"
    )

    kb.add(
        "👤 اشتراكي",
        "📊 استهلاكي"
    )

    kb.add(
        "📚 محادثاتي",
        "🧹 مسح المحادثة"
    )

    kb.add(
        "🆕 التحديثات",
        "ℹ️ المساعدة"
    )

    if user_id == OWNER_ID:
        kb.add("👑 لوحة المالك")

    return kb


def owner_keyboard():
    kb = types.InlineKeyboardMarkup(row_width=2)

    kb.add(
        types.InlineKeyboardButton(
            "📊 الإحصائيات",
            callback_data="owner:stats"
        ),
        types.InlineKeyboardButton(
            "💳 طلبات الدفع",
            callback_data="owner:payments"
        )
    )

    kb.add(
        types.InlineKeyboardButton(
            "👥 المستخدمون",
            callback_data="owner:users"
        ),
        types.InlineKeyboardButton(
            "⚙️ حدود الرسائل",
            callback_data="owner:limits"
        )
    )

    kb.add(
        types.InlineKeyboardButton(
            "📢 إرسال إعلان",
            callback_data="owner:broadcast"
        )
    )

    return kb


def payment_buttons(payment_id):
    kb = types.InlineKeyboardMarkup()

    kb.row(
        types.InlineKeyboardButton(
            "✅ قبول بعد التأكد",
            callback_data=f"pay:yes:{payment_id}"
        ),
        types.InlineKeyboardButton(
            "❌ رفض",
            callback_data=f"pay:no:{payment_id}"
        )
    )

    return kb


# ==========================================
# START AND COMMANDS
# ==========================================

@bot.message_handler(commands=["start"])
def start(message):
    register(message.from_user)

    bot.send_message(
        message.chat.id,
        "╔══════ ✦ ODAI AI ✦ ══════╗\n"
        "أهلاً بيك في مساعدك الذكي 🤖\n\n"
        "💬 اسألني أي سؤال.\n"
        "📝 راجع نصوصك.\n"
        "💻 ساعدك في البرمجة.\n"
        "🌍 أفهم العربي والإنجليزي.\n\n"
        f"🆓 المجاني: {FREE_DAILY_LIMIT} رسائل يوميًا\n"
        f"👑 Plus: {PLUS_PRICE} جنيه / 30 يومًا\n"
        "╚══════════════════════╝",
        reply_markup=main_keyboard(message.from_user.id)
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
def cancel(message):
    set_state(message.from_user.id, None)

    bot.send_message(
        message.chat.id,
        "تم إلغاء العملية.",
        reply_markup=main_keyboard(message.from_user.id)
    )


@bot.message_handler(commands=["ban"])
def ban_command(message):
    if message.from_user.id != OWNER_ID:
        return

    parts = message.text.split()

    if len(parts) != 2 or not parts[1].isdigit():
        bot.reply_to(message, "استخدم: /ban USER_ID")
        return

    target = int(parts[1])

    with db() as con:
        con.execute(
            "UPDATE users SET banned=1 WHERE user_id=?",
            (target,)
        )

    bot.reply_to(message, f"🚫 تم حظر المستخدم {target}")


@bot.message_handler(commands=["unban"])
def unban_command(message):
    if message.from_user.id != OWNER_ID:
        return

    parts = message.text.split()

    if len(parts) != 2 or not parts[1].isdigit():
        bot.reply_to(message, "استخدم: /unban USER_ID")
        return

    target = int(parts[1])

    with db() as con:
        con.execute(
            "UPDATE users SET banned=0 WHERE user_id=?",
            (target,)
        )

    bot.reply_to(message, f"✅ تم رفع الحظر عن {target}")


# ==========================================
# PLUS SUBSCRIPTION
# ==========================================

@bot.message_handler(content_types=["photo"])
def receive_photo(message):
    user_id = message.from_user.id
    register(message.from_user)

    if get_state(user_id) != "receipt":
        bot.reply_to(
            message,
            "📷 افتح اشتراك Plus الأول ثم أرسل صورة التحويل."
        )
        return

    set_state(user_id, None)

    file_id = message.photo[-1].file_id

    with db() as con:
        cur = con.execute("""
        INSERT INTO payments(user_id, file_id, status, created_at)
        VALUES(?, ?, 'pending', ?)
        """, (user_id, file_id, stamp()))

        payment_id = cur.lastrowid

    bot.send_message(
        user_id,
        "✅ استلمنا صورة الإيصال.\n"
        "طلبك بقى قيد المراجعة.\n"
        "مش هيتفعل الاشتراك إلا بعد تأكيد وصول التحويل."
    )

    caption = (
        f"💳 طلب اشتراك جديد #{payment_id}\n\n"
        f"👤 المستخدم: {message.from_user.first_name}\n"
        f"🆔 ID: {user_id}\n"
        f"💰 المبلغ المطلوب: {PLUS_PRICE} جنيه\n"
        f"📅 المدة: {PLUS_DAYS} يوم\n\n"
        "راجع سجل التحويل بنفسك قبل القبول. "
        "الصورة وحدها لا تثبت وصول المبلغ."
    )

    bot.send_photo(
        OWNER_ID,
        file_id,
        caption=caption,
        reply_markup=payment_buttons(payment_id)
    )


def plus_menu(message):
    set_state(message.from_user.id, "receipt")

    bot.send_message(
        message.chat.id,
        "╔════ 💎 ODAI AI PLUS ════╗\n\n"
        f"السعر: {PLUS_PRICE} جنيه\n"
        f"المدة: {PLUS_DAYS} يومًا\n\n"
        f"رقم التحويل:\n{PAYMENT_NUMBER}\n\n"
        "بعد التحويل ابعت صورة الإيصال هنا.\n"
        "⚠️ التفعيل بعد التحقق من وصول المبلغ.\n"
        "⚠️ لا ترسل كلمات مرور أو بيانات حساباتك.\n\n"
        "للإلغاء اكتب /cancel\n"
        "╚══════════════════════╝"
    )


# ==========================================
# OWNER CALLBACKS
# ==========================================

@bot.callback_query_handler(
    func=lambda c: c.data.startswith("owner:")
)
def owner_actions(call):
    if call.from_user.id != OWNER_ID:
        bot.answer_callback_query(
            call.id,
            "القائمة للمالك فقط",
            show_alert=True
        )
        return

    action = call.data.split(":")[1]

    with db() as con:
        users = con.execute(
            "SELECT COUNT(*) n FROM users"
        ).fetchone()["n"]

        pending = con.execute(
            "SELECT COUNT(*) n FROM payments WHERE status='pending'"
        ).fetchone()["n"]

        active = con.execute("""
        SELECT COUNT(*) n FROM users
        WHERE premium_until IS NOT NULL AND premium_until>?
        """, (stamp(),)).fetchone()["n"]

    if action == "stats":
        text = (
            "📊 إحصائيات ODAI AI\n\n"
            f"👥 المستخدمون: {users}\n"
            f"👑 Plus الفعال: {active}\n"
            f"⏳ طلبات معلقة: {pending}\n"
            f"🆓 حد المجاني: {FREE_DAILY_LIMIT}\n"
            f"💎 حد Plus: {PLUS_DAILY_LIMIT}"
        )

    elif action == "payments":
        text = (
            f"💳 الطلبات المعلقة: {pending}\n"
            "طلبات الدفع الجديدة هتوصلك بصورة الإيصال."
        )

    elif action == "users":
        text = f"👥 عدد المستخدمين المسجلين: {users}"

    elif action == "limits":
        text = (
            "⚙️ حدود الرسائل الحالية\n\n"
            f"FREE: {FREE_DAILY_LIMIT} يوميًا\n"
            f"PLUS: {PLUS_DAILY_LIMIT} يوميًا\n\n"
            "تغيير الإصدار يتم من CURRENT_VERSION داخل الكود."
        )

    elif action == "broadcast":
        set_state(OWNER_ID, "broadcast")
        text = "📢 ابعت نص الإعلان الآن.\nللإلغاء اكتب /cancel"

    else:
        text = "قسم غير معروف."

    bot.answer_callback_query(call.id)
    bot.send_message(
        call.message.chat.id,
        text,
        reply_markup=owner_keyboard()
    )


@bot.callback_query_handler(
    func=lambda c: c.data.startswith("pay:")
)
def payment_action(call):
    if call.from_user.id != OWNER_ID:
        bot.answer_callback_query(
            call.id,
            "المالك فقط",
            show_alert=True
        )
        return

    try:
        _, action, payment_id = call.data.split(":")
        payment_id = int(payment_id)
    except Exception:
        bot.answer_callback_query(call.id, "طلب غير صحيح")
        return

    with db() as con:
        request = con.execute(
            "SELECT * FROM payments WHERE id=?",
            (payment_id,)
        ).fetchone()

        if not request or request["status"] != "pending":
            bot.answer_callback_query(
                call.id,
                "تمت مراجعة الطلب بالفعل",
                show_alert=True
            )
            return

        user_id = request["user_id"]

        if action == "yes":
            row = con.execute(
                "SELECT premium_until FROM users WHERE user_id=?",
                (user_id,)
            ).fetchone()

            expiry = None

            if row and row["premium_until"]:
                try:
                    expiry = datetime.fromisoformat(
                        row["premium_until"]
                    )
                except Exception:
                    expiry = None

            start_date = (
                expiry if expiry and expiry > now()
                else now()
            )

            new_expiry = (
                start_date + timedelta(days=PLUS_DAYS)
            ).isoformat()

            con.execute("""
            UPDATE users SET premium_until=?
            WHERE user_id=?
            """, (new_expiry, user_id))

            con.execute("""
            UPDATE payments
            SET status='approved', reviewed_at=?
            WHERE id=?
            """, (stamp(), payment_id))

        elif action == "no":
            con.execute("""
            UPDATE payments
            SET status='rejected', reviewed_at=?
            WHERE id=?
            """, (stamp(), payment_id))

        else:
            bot.answer_callback_query(call.id, "إجراء غير معروف")
            return

    bot.answer_callback_query(call.id, "تم تنفيذ العملية")

    if action == "yes":
        bot.send_message(
            user_id,
            "🎉 تم تفعيل ODAI AI PLUS!\n"
            f"اشتراكك لمدة {PLUS_DAYS} يومًا."
        )
        result = "تم تفعيل Plus للمستخدم"

    else:
        bot.send_message(
            user_id,
            "❌ طلب الاشتراك مرفوض.\n"
            "لو شايف إن فيه خطأ تواصل مع المالك."
        )
        result = "تم رفض طلب المستخدم"

    bot.send_message(OWNER_ID, f"{result}: {user_id}")


# ==========================================
# MAIN TEXT HANDLER
# ==========================================

@bot.message_handler(content_types=["text"])
def handle_text(message):
    user = message.from_user
    user_id = user.id
    text = (message.text or "").strip()

    register(user)

    if is_banned(user_id):
        bot.send_message(user_id, "🚫 حسابك غير متاح حاليًا.")
        return

    state = get_state(user_id)

    # Owner broadcast
    if user_id == OWNER_ID and state == "broadcast":
        set_state(user_id, None)

        with db() as con:
            ids = [
                r["user_id"]
                for r in con.execute(
                    "SELECT user_id FROM users WHERE banned=0"
                ).fetchall()
            ]

        sent = 0

        for target in ids:
            try:
                bot.send_message(
                    target,
                    "📢 رسالة من إدارة ODAI AI\n\n" + text
                )
                sent += 1
            except Exception:
                pass

        bot.send_message(
            user_id,
            f"✅ تم إرسال الإعلان إلى {sent} مستخدم."
        )
        return

    if text == "👑 لوحة المالك":
        if user_id == OWNER_ID:
            bot.send_message(
                user_id,
                "👑 لوحة المالك",
                reply_markup=owner_keyboard()
            )
        return

    if text == "💎 اشتراك Plus":
        plus_menu(message)
        return

    if text == "👤 اشتراكي":
        row = get_user(user_id)

        if is_plus(user_id):
            bot.send_message(
                user_id,
                "👑 اشتراك Plus فعال\n"
                f"ينتهي: {row['premium_until']}"
            )
        else:
            bot.send_message(
                user_id,
                "🆓 باقتك الحالية FREE\n"
                "تقدر ترقي إلى Plus من زر الاشتراك."
            )
        return

    if text == "📊 استهلاكي":
        used = get_usage(user_id)
        limit = get_limit(user_id)

        bot.send_message(
            user_id,
            "📊 استهلاكك اليوم\n\n"
            f"استخدمت: {used}\n"
            f"المتاح: {max(0, limit-used)}\n"
            f"الإجمالي: {limit}"
        )
        return

    if text == "📚 محادثاتي":
        items = history(user_id, 6)

        if not items:
            bot.send_message(user_id, "لا توجد محادثات محفوظة.")
        else:
            output = ["📚 آخر المحادثات:"]
            for item in items[-6:]:
                name = "أنت" if item["role"] == "user" else "ODAI"
                output.append(
                    f"{name}: {item['content'][:250]}"
                )

            bot.send_message(
                user_id,
                "\n\n".join(output)[:3900]
            )
        return

    if text == "🧹 مسح المحادثة":
        clear_history(user_id)
        bot.send_message(user_id, "🧹 تم مسح سجل المحادثة.")
        return

    if text == "🆕 التحديثات":
        bot.send_message(
            user_id,
            "🚀 تحديثات ODAI AI\n\n"
            "V2.1:\n"
            "• رفع المجاني إلى 7 رسائل يوميًا.\n"
            "• تحسين ذاكرة المحادثة.\n"
            "• مراجعة النصوص العربية والإنجليزية.\n"
            "• تحسين لوحة المالك.\n"
            "• إضافة نظام الإعلانات.\n\n"
            "التحديثات القادمة:\n"
            "V2.2: 10 رسائل مجانية يوميًا.\n"
            "V2.3: 12 رسالة مجانية يوميًا.\n"
            "V3.0: 15 رسالة مجانية يوميًا."
        )
        return

    if text == "ℹ️ المساعدة":
        bot.send_message(
            user_id,
            "🤖 ODAI AI Help\n\n"
            "ابعت سؤالك في رسالة عادية.\n"
            "🆓 المجاني: 7 رسائل يوميًا.\n"
            "💎 Plus: 100 رسالة يوميًا.\n"
            "👑 المالك: /owner"
        )
        return

    if text == "💬 محادثة جديدة":
        clear_history(user_id)
        bot.send_message(user_id, "✨ بدأت محادثة جديدة. اسألني!")
        return

    if text.startswith("/"):
        bot.send_message(user_id, "الأمر غير معروف.")
        return

    if state == "receipt":
        bot.send_message(
            user_id,
            "📷 ابعت صورة الإيصال أو اكتب /cancel."
        )
        return

    # Daily message limit
    allowed, remaining = use_message(user_id)

    if not allowed:
        bot.send_message(
            user_id,
            "⛔ وصلت للحد اليومي.\n\n"
            f"حدك الحالي: {get_limit(user_id)} رسائل.\n"
            "💎 تقدر تشترك في Plus من الزر."
        )
        return

    save_message(user_id, "user", text)

    wait = bot.send_message(user_id, "⏳ ODAI AI بيفكر...")

    try:
        answer = ask_ai(user_id, text)

        save_message(user_id, "assistant", answer)

        plan = "👑 PLUS" if is_plus(user_id) else "🆓 FREE"

        footer = (
            f"\n\n{plan} | المتبقي اليوم: {remaining}"
        )

        bot.edit_message_text(
            (answer[:3800] + footer),
            user_id,
            wait.message_id
        )

    except Exception as error:
        refund_message(user_id)

        with db() as con:
            con.execute("""
            DELETE FROM messages WHERE id=(
                SELECT id FROM messages
                WHERE user_id=? AND role='user'
                ORDER BY id DESC LIMIT 1
            )
            """, (user_id,))

        error_text = "⚠️ حصل خطأ مؤقت في الرد. حاول بعد قليل."

        if user_id == OWNER_ID:
            error_text += f"\n\nتفاصيل: {str(error)[:500]}"

        bot.edit_message_text(
            error_text,
            user_id,
            wait.message_id
        )


# ==========================================
# FLASK / RENDER
# ==========================================

@app.get("/")
def home():
    return "ODAI AI V2.1 is running", 200


@app.get("/health")
def health():
    return {
        "status": "ok",
        "version": CURRENT_VERSION
    }, 200


def run_flask():
    app.run(
        host="0.0.0.0",
        port=PORT,
        use_reloader=False
    )


def run_bot():
    while True:
        try:
            bot.infinity_polling(
                timeout=30,
                long_polling_timeout=30,
                skip_pending=True
            )
        except Exception as error:
            print("Telegram error:", error)
            time.sleep(5)


if __name__ == "__main__":
    init_db()

    threading.Thread(
        target=run_flask,
        daemon=True
    ).start()

    print("ODAI AI V2.1 started")

    run_bot()
