import os, re, time, sqlite3, threading
from datetime import datetime, timedelta
from flask import Flask
import telebot
from telebot.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

# ============ الاعدادات ============
TOKEN = os.getenv("TOKEN", "حط_التوكن_هنا")
OWNER_ID = 8188263997
ETISALAT_CASH = "01118093542"

# كل الجروبات لمدة شهر واحد
GROUPS = {
    "week": {"name": "اسبوع 25", "price": 25, "days": 1, "link": "https://t.me/+YphhKkXKawsyNDI0"},
    "month": {"name": "شهر 75", "price": 75, "days": 3
              60, "link": "https://t.me/+LPllMrbzbGVjMWFk"},
    "3months": {"name": "شهر 180", "price": 180, "days": 30, "link": "https://t.me/+VyzpLQcUMSY1YmVk"},
    "year": {"name": "شهر 600", "price": 600, "days": 30, "link": "https://t.me/+GK-WqcUmKREwYmY0"},
    "vip1020": {"name": "شهر 1020 VIP", "price": 1020, "days": 30, "link": "https://t.me/+GK-WqcUmKREwYmY0"},
}

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

# ============ قاعدة البيانات ============
db = sqlite3.connect("bot.db", check_same_thread=False)
cur = db.cursor()
cur.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, username TEXT, plan TEXT, start TEXT, end TEXT, status TEXT)")
cur.execute("CREATE TABLE IF NOT EXISTS payments (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, amount INTEGER, tx_id TEXT UNIQUE, status TEXT, date TEXT)")
cur.execute("CREATE TABLE IF NOT EXISTS banned (user_id INTEGER PRIMARY KEY, reason TEXT)")
db.commit()

def is_admin(uid): return uid == OWNER_ID
def is_banned(uid):
    cur.execute("SELECT * FROM banned WHERE user_id=?", (uid,)); return cur.fetchone() is not None

# ============ الكيبورد - ازرار جنب بعض ============
def main_keyboard(is_admin_user=False):
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(KeyboardButton("💎 الباقات"), KeyboardButton("💳 طريقة الدفع"))
    kb.add(KeyboardButton("📸 ابعت صورة"), KeyboardButton("👤 حسابي"))
    kb.add(KeyboardButton("🎁 احالة"), KeyboardButton("📞 الدعم"))
    if is_admin_user:
        kb.add(KeyboardButton("➕ اضافة"), KeyboardButton("➖ طرد"))
        kb.add(KeyboardButton("⚡ شحن"), KeyboardButton("📣 برودكاست"))
        kb.add(KeyboardButton("📊 احصائيات"), KeyboardButton("⚙️ اعدادات"))
    return kb

def plans_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("📅 شهر 25ج", callback_data="plan_week"),
        InlineKeyboardButton("📅 شهر 75ج", callback_data="plan_month"),
    )
    kb.add(
        InlineKeyboardButton("📅 شهر 180ج", callback_data="plan_3months"),
        InlineKeyboardButton("📅 شهر 600ج", callback_data="plan_year"),
    )
    kb.add(
        InlineKeyboardButton("👑 شهر 1020ج VIP", callback_data="plan_vip1020"),
    )
    return kb

def broadcast_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("📣 برود للكل", callback_data="bc_all"),
        InlineKeyboardButton("📣 برود 25", callback_data="bc_week"),
    )
    kb.add(
        InlineKeyboardButton("📣 برود 75", callback_data="bc_month"),
        InlineKeyboardButton("📣 برود 180", callback_data="bc_3months"),
    )
    kb.add(
        InlineKeyboardButton("📣 برود 600", callback_data="bc_year"),
        InlineKeyboardButton("📣 برود 1020", callback_data="bc_vip1020"),
    )
    kb.add(
        InlineKeyboardButton("✅ تأكيد الارسال", callback_data="bc_confirm"),
        InlineKeyboardButton("❌ الغاء", callback_data="bc_cancel"),
    )
    return kb

# ============ OCR - كل اللغات ============
def verify_payment_image(file_path, expected_amount):
    try:
        import pytesseract
        from PIL import Image
        text = pytesseract.image_to_string(Image.open(file_path), lang="ara+eng+fra+deu+spa+tur")
        has_number = ETISALAT_CASH in text or "1118093542" in text
        numbers = re.findall(r"\d+", text)
        has_amount = str(expected_amount) in numbers
        tx_match = re.search(r"\d{10,}", text)
        tx_id = tx_match.group(0) if tx_match else f"MANUAL_{int(time.time())}"
        cur.execute("SELECT * FROM payments WHERE tx_id=?", (tx_id,))
        if cur.fetchone():
            return False, "متكررة", None
        return (has_number and has_amount), text, tx_id
    except Exception as e:
        return False, str(e), None

# ============ سيستمات تتحكم في نفسها ============
def auto_check_expiry():
    while True:
        try:
            now = datetime.now()
            cur.execute("SELECT * FROM users WHERE status='active'")
            for u in cur.fetchall():
                uid, username, plan, start, end, status = u
                end_dt = datetime.fromisoformat(end)
                left = (end_dt - now).days
                if left <= 0:
                    cur.execute("UPDATE users SET status='expired' WHERE user_id=?", (uid,)); db.commit()
                    try: bot.send_message(uid, "❌ باقتك خلصت، جدد عشان ترجع الجروب.")
                    except: pass
                elif left in [3, 1]:
                    try: bot.send_message(uid, f"⏰ فاضل {left} يوم وباقتك تخلص، جدد دلوقتي.")
                    except: pass
            time.sleep(3600)
        except: time.sleep(60)

def auto_backup():
    while True:
        time.sleep(43200)
        try:
            import shutil; shutil.copy("bot.db", f"backup_{int(time.time())}.db")
            bot.send_message(OWNER_ID, "✅ تم عمل نسخة احتياطية لوحدها")
        except: pass

# ============ اوامر البوت ============
@bot.message_handler(commands=["start"])
def start(m):
    if is_banned(m.from_user.id):
        bot.send_message(m.chat.id, "🚫 انت محظور"); return
    bot.send_message(m.chat.id, f"👋 اهلا {m.from_user.first_name}\n💎 كل الباقات لمدة شهر واحد\n⚡ البوت بيضيفك لوحده بعد الدفع", reply_markup=main_keyboard(is_admin(m.from_user.id)))

@bot.message_handler(func=lambda m: m.text == "💎 الباقات")
def show_plans(m):
    bot.send_message(m.chat.id, "💎 اختار باقتك - كلها لمدة شهر:", reply_markup=plans_keyboard())

@bot.message_handler(func=lambda m: m.text == "💳 طريقة الدفع")
def pay_info(m):
    bot.send_message(m.chat.id, f"💳 ادفع على اتصالات كاش:\n`{ETISALAT_CASH}`\n\nبعد الدفع دوس 📸 ابعت صورة", parse_mode="Markdown")

@bot.message_handler(func=lambda m: m.text == "👤 حسابي")
def my_acc(m):
    cur.execute("SELECT * FROM users WHERE user_id=?", (m.from_user.id,))
    u = cur.fetchone()
    if not u: bot.send_message(m.chat.id, "❌ معندكش اشتراك"); return
    bot.send_message(m.chat.id, f"👤 حسابك:\nالباقة: {u[2]}\nينتهي: {u[4]}\nالحالة: {u[5]}")

@bot.message_handler(func=lambda m: m.text == "📣 برودكاست" and is_admin(m.from_user.id))
def bc_menu(m):
    bot.send_message(m.chat.id, "📣 اختار هتبعت لمين:", reply_markup=broadcast_keyboard())

@bot.message_handler(func=lambda m: m.text == "📊 احصائيات" and is_admin(m.from_user.id))
def stats(m):
    cur.execute("SELECT COUNT(*) FROM users WHERE status='active'"); active = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM payments WHERE status='approved'"); total_pay = cur.fetchone()[0]
    bot.send_message(m.chat.id, f"📊 الاحصائيات:\n👥 نشط: {active}\n💰 عمليات ناجحة: {total_pay}")

@bot.message_handler(func=lambda m: m.text and m.text.startswith("اضف ") and is_admin(m.from_user.id))
def do_add(m):
    try:
        _, uid, plan = m.text.split(); uid = int(uid)
        g = GROUPS[plan]; now = datetime.now(); end = now + timedelta(days=g["days"])
        cur.execute("INSERT OR REPLACE INTO users VALUES (?,?,?,?,?,?)", (uid, "", plan, now.isoformat(), end.isoformat(), "active")); db.commit()
        bot.send_message(m.chat.id, f"✅ تمت اضافة {uid} - {g['name']} - شهر\n🔗 {g['link']}")
        bot.send_message(uid, f"✅ تمت اضافتك لجروب {g['name']}\n🔗 {g['link']}")
    except: bot.send_message(m.chat.id, "❌ الصيغة غلط - اضف [ID] [week/month/3months/year/vip1020]")

@bot.message_handler(func=lambda m: m.text and m.text.startswith("اشحن ") and is_admin(m.from_user.id))
def do_charge(m):
    try:
        _, uid, plan = m.text.split(); uid = int(uid)
        g = GROUPS[plan]; now = datetime.now(); end = now + timedelta(days=g["days"])
        cur.execute("INSERT OR REPLACE INTO users VALUES (?,?,?,?,?,?)", (uid, "", plan, now.isoformat(), end.isoformat(), "active")); db.commit()
        bot.send_message(m.chat.id, f"⚡ تم شحن {uid} باقة {g['name']} - شهر")
    except: bot.send_message(m.chat.id, "❌ الصيغة غلط - اشحن [ID] [week/month/3months/year/vip1020]")

@bot.message_handler(func=lambda m: m.text and m.text.startswith("اطرد ") and is_admin(m.from_user.id))
def do_kick(m):
    try:
        uid = int(m.text.split()[1])
        cur.execute("UPDATE users SET status='kicked' WHERE user_id=?", (uid,)); db.commit()
        bot.send_message(m.chat.id, f"➖ تم طرد {uid}")
    except: bot.send_message(m.chat.id, "❌ الصيغة غلط")

@bot.callback_query_handler(func=lambda c: c.data.startswith("plan_"))
def choose_plan(c):
    plan = c.data.replace("plan_", "")
    g = GROUPS[plan]
    bot.answer_callback_query(c.id)
    bot.send_message(c.message.chat.id, f"💳 باقة {g['name']} - {g['price']} جنيه - لمدة شهر\n\nادفع على: `{ETISALAT_CASH}`\n\nبعد الدفع ابعت صورة التحويل هنا", parse_mode="Markdown")

@bot.message_handler(content_types=["photo"])
def handle_photo(m):
    if is_banned(m.from_user.id): return
    bot.send_message(m.chat.id, "⏳ جاري التحقق من الصورة...")
    file_info = bot.get_file(m.photo[-1].file_id)
    downloaded = bot.download_file(file_info.file_path)
    path = f"pay_{m.from_user.id}_{int(time.time())}.jpg"
    open(path, "wb").write(downloaded)
    found = None
    for plan_key, g in GROUPS.items():
        ok, text, tx_id = verify_payment_image(path, g["price"])
        if ok:
            found = (plan_key, g, tx_id); break
    if found:
        plan_key, g, tx_id = found
        now = datetime.now(); end = now + timedelta(days=g["days"])
        cur.execute("INSERT OR REPLACE INTO users VALUES (?,?,?,?,?,?)", (m.from_user.id, m.from_user.username or "", plan_key, now.isoformat(), end.isoformat(), "active"))
        cur.execute("INSERT INTO payments (user_id, amount, tx_id, status, date) VALUES (?,?,?,?,?)", (m.from_user.id, g["price"], tx_id, "approved", now.isoformat()))
        db.commit()
        bot.send_message(m.chat.id, f"✅ تم قبول الدفع!\n💎 باقتك: {g['name']}\n🔗 ادخل الجروب: {g['link']}\n⏰ تنتهي بعد شهر: {end.strftime('%Y-%m-%d')}")
        bot.send_message(OWNER_ID, f"💰 دفع جديد:\n👤 {m.from_user.first_name} (@{m.from_user.username})\n💎 {g['name']} - {g['price']}ج\n🧾 عملية: {tx_id}")
    else:
        bot.send_message(m.chat.id, "⚠️ الصورة مش واضحة او المبلغ غلط، اتبعتت للادمن للمراجعة.")
        bot.send_photo(OWNER_ID, open(path, "rb"), caption=f"⚠️ مراجعة دفع\n👤 {m.from_user.id} - @{m.from_user.username}")

# ============ Flask ============
@app.route("/")
def home():
    return "Bot is Running ✅"

@app.route("/health")
def health():
    return {"status": "ok"}

# ============ تشغيل ============
threading.Thread(target=auto_check_expiry, daemon=True).start()
threading.Thread(target=auto_backup, daemon=True).start()

if __name__ == "__main__":
    threading.Thread(target=lambda: bot.infinity_polling(), daemon=True).start()
    app.run(host="0.0.0.0", port=5000)
