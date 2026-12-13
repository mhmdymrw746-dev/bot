# ==========================================
# 🏪 سوق مصر - BOT نهائي 3D
# اونر: 8188263997 - قناة: @yuoe80
# ==========================================
import telebot, json, os, random, time
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

import os
TOKEN = os.environ.get("TOKEN")
OWNER_ID = 8188263997
CHANNEL = "yuoe80"
COMMISSION = 0.10
DB_FILE = "souq_db.json"

bot = telebot.TeleBot(TOKEN)
def load():
    if os.path.exists(DB_FILE):
        return json.load(open(DB_FILE, encoding="utf-8"))
    return {"users": {}, "items": [], "orders": []}

def save():
    json.dump(db, open(DB_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

db = load()

def get_user(uid, name=""):
    uid = str(uid)
    if uid not in db["users"]:
        db["users"][uid] = {"name": name, "balance": 0, "rating": 5.0, "rates": 0, "sales": 0, "warns": 0, "banned": False, "last_daily": ""}
    return db["users"][uid]

def is_owner(uid): return int(uid) == OWNER_ID
def balance_text(uid):
    if is_owner(uid): return "♾️ لا نهائي"
    return f"{get_user(uid)['balance']} ج"

def check_sub(uid):
    if is_owner(uid): return True
    try:
        m = bot.get_chat_member(f"@{CHANNEL}", uid)
        return m.status in ["member", "administrator", "creator"]
    except: return False

def header(t): return f"╔══════════════╗\n  {t}\n╚══════════════╝\n"

def main_kb(uid):
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("🛒 🛍️ السوق 🛍️ 🛒", callback_data="market"),
        InlineKeyboardButton("🖤 سوق سودا 🖤", callback_data="black"),
    )
    kb.add(
        InlineKeyboardButton("💰 محفظتي 💰", callback_data="wallet"),
        InlineKeyboardButton("💸 تحويل فلوس 💸", callback_data="transfer"),
    )
    kb.add(
        InlineKeyboardButton("➕ اعرض حاجتي ➕", callback_data="sell"),
        InlineKeyboardButton("📦 طلباتي 📦", callback_data="my_orders"),
    )
    kb.add(
        InlineKeyboardButton("🎁 مكافأة يومية 🎁", callback_data="daily"),
        InlineKeyboardButton("🏆 افضل البايعين 🏆", callback_data="top"),
    )
    if is_owner(uid):
        kb.add(InlineKeyboardButton("👑 لوحة الاونر 👑", callback_data="owner"))
    return kb

def sub_kb():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("📢 اشترك في القناة 📢", url=f"https://t.me/{CHANNEL}"))
    kb.add(InlineKeyboardButton("✅ اتأكد اني اشتركت", callback_data="check_sub"))
    return kb

@bot.message_handler(commands=["start"])
def start(m):
    get_user(m.from_user.id, m.from_user.first_name); save()
    if get_user(m.from_user.id)["banned"]:
        bot.send_message(m.chat.id, "🚫 انت محظور اوتوماتيك من السيستم"); return
    if not check_sub(m.from_user.id):
        bot.send_message(m.chat.id, f"{header('🔒 اشتراك اجباري 🔒')}\nلازم تشترك الاول 👇", reply_markup=sub_kb()); return
    bot.send_message(m.chat.id, f"{header('🏪 سوق مصر 🏪')}\nاهلا {m.from_user.first_name} 👋\n\n💰 رصيدك: {balance_text(m.from_user.id)}\n⭐ تقييمك: {get_user(m.from_user.id)['rating']}\n\nاختار 👇", reply_markup=main_kb(m.from_user.id))

@bot.callback_query_handler(func=lambda c: c.data == "check_sub")
def check_sub_cb(c):
    if check_sub(c.from_user.id):
        bot.edit_message_text(f"{header('✅ تمام ✅')}\nنورت السوق!", c.message.chat.id, c.message.message_id, reply_markup=main_kb(c.from_user.id))
    else: bot.answer_callback_query(c.id, "لسه مشتركتش!", show_alert=True)

@bot.callback_query_handler(func=lambda c: c.data == "home")
def home(c):
    bot.edit_message_text(f"{header('🏪 سوق مصر 🏪')}\n💰 رصيدك: {balance_text(c.from_user.id)}", c.message.chat.id, c.message.message_id, reply_markup=main_kb(c.from_user.id))

@bot.callback_query_handler(func=lambda c: c.data in ["market", "black"])
def show_market(c):
    is_black = c.data == "black"
    items = [it for it in db["items"] if it.get("black", False) == is_black and it.get("active", True)]
    title = "🖤 سوق سودا 🖤" if is_black else "🛒 السوق 🛒"
    if not items:
        kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="home"))
        bot.edit_message_text(f"{header(title)}\nمفيش حاجة دلوقتي.", c.message.chat.id, c.message.message_id, reply_markup=kb); return
    kb = InlineKeyboardMarkup()
    for it in items[-15:]:
        s = get_user(it["seller"])
        kb.add(InlineKeyboardButton(f"📦 {it['name']} - {it['price']}ج ⭐{s['rating']}", callback_data=f"view_{it['id']}"))
    kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="home"))
    bot.edit_message_text(f"{header(title)}\n━━━ ✦ ━━━\nاختار حاجة 👇", c.message.chat.id, c.message.message_id, reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data.startswith("view_"))
def view_item(c):
    it = next((x for x in db["items"] if str(x["id"]) == c.data.split("_")[1]), None)
    if not it: return
    s = get_user(it["seller"])
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton(f"✅ اشتري بـ {it['price']}ج - ضمان 🛡️", callback_data=f"buy_{it['id']}"))
    kb.add(InlineKeyboardButton("💬 كلم البايع 💬", callback_data=f"chat_{it['seller']}"))
    kb.add(InlineKeyboardButton("🚩 بلاغ نصب", callback_data=f"report_{it['seller']}"))
    kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="home"))
    warn = "\n⚠️ سوق سودا - السيستم ممكن يكشفها!" if it.get("black") else ""
    bot.edit_message_text(f"{header('📦 '+it['name'])}\n💰 السعر: {it['price']}ج\n👤 البايع: {s['name']}\n⭐ تقييمه: {s['rating']} ({s['rates']} تقييم)\n📝 {it.get('desc','')}{warn}", c.message.chat.id, c.message.message_id, reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data == "sell")
def sell_ask(c):
    msg = bot.send_message(c.message.chat.id, "ابعت كده:\n`اسم | سعر | وصف | عادي ولا سودا`\nمثال: `ايفون 13 | 5000 | ممتاز | عادي`")
    bot.register_next_step_handler(msg, do_sell)

def do_sell(m):
    try:
        p = m.text.split("|")
        name, price, desc = p[0].strip(), int(p[1].strip()), p[2].strip()
        is_black = "سودا" in p[3] if len(p) > 3 else False
        if price > 1000000:
            bot.send_message(m.chat.id, "❌ السيستم رفض - السعر مبالغ فيه"); return
        db["items"].append({"id": int(time.time()*1000), "seller": str(m.from_user.id), "name": name, "price": price, "desc": desc, "black": is_black, "active": True}); save()
        bot.send_message(m.chat.id, f"✅ اتعرضت في {'السوق السودا 🖤' if is_black else 'السوق 🛒'}", reply_markup=main_kb(m.from_user.id))
    except: bot.send_message(m.chat.id, "❌ غلط في الصيغة")

@bot.callback_query_handler(func=lambda c: c.data.startswith("buy_"))
def buy(c):
    it = next((x for x in db["items"] if str(x["id"]) == c.data.split("_")[1]), None)
    buyer = get_user(c.from_user.id)
    if it.get("black") and random.random() < 0.20:
        it["active"] = False
        s = get_user(it["seller"]); s["warns"] += 1
        if s["warns"] >= 3: s["banned"] = True
        save()
        bot.edit_message_text("🚨 السيستم كشف البيعة! اتلغت والبايع خد انذار.", c.message.chat.id, c.message.message_id); return
    if not is_owner(c.from_user.id) and buyer["balance"] < it["price"]:
        bot.answer_callback_query(c.id, "فلوسك مش كفاية!", show_alert=True); return
    if not is_owner(c.from_user.id): buyer["balance"] -= it["price"]
    it["active"] = False
    o = {"id": int(time.time()*1000), "item": it["name"], "price": it["price"], "buyer": str(c.from_user.id), "seller": it["seller"], "status": "waiting", "time": time.time()}
    db["orders"].append(o); save()
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("✅ استلمت", callback_data=f"got_{o['id']}"))
    kb.add(InlineKeyboardButton("❌ موصلنيش", callback_data=f"notgot_{o['id']}"))
    bot.edit_message_text(f"{header('🛡️ ضمان اوتوماتيك 🛡️')}\nاشتريت {it['name']} بـ {it['price']}ج\nالفلوس محجوزة عند السيستم.\nلما تستلم دوس استلمت.", c.message.chat.id, c.message.message_id, reply_markup=kb)
    try: bot.send_message(int(it["seller"]), f"🔥 حد اشترى {it['name']} منك! ابعتله الحاجة.")
    except: pass

@bot.callback_query_handler(func=lambda c: c.data.startswith("got_"))
def got(c):
    o = next((x for x in db["orders"] if str(x["id"]) == c.data.split("_")[1]), None)
    if not o or o["status"] != "waiting": return
    o["status"] = "done"
    s = get_user(o["seller"]); comm = int(o["price"] * COMMISSION)
    s["balance"] += (o["price"] - comm); s["sales"] += 1; save()
    kb = InlineKeyboardMarkup()
    for i in [1,2,3,4,5]: kb.add(InlineKeyboardButton(f"{'⭐'*i}", callback_data=f"rate_{o['seller']}_{i}"))
    bot.edit_message_text(f"✅ تم! السيستم حول {o['price']-comm}ج للبايع واخد عمولة {comm}ج.\nقيم البايع 👇", c.message.chat.id, c.message.message_id, reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data.startswith("notgot_"))
def notgot(c):
    o = next((x for x in db["orders"] if str(x["id"]) == c.data.split("_")[1]), None)
    if not o or o["status"] != "waiting": return
    o["status"] = "refunded"
    get_user(o["buyer"])["balance"] += o["price"]
    s = get_user(o["seller"]); s["warns"] += 1
    if s["warns"] >= 3: s["banned"] = True
    save()
    bot.edit_message_text("↩️ السيستم رجعلك فلوسك كاملة والبايع خد انذار.", c.message.chat.id, c.message.message_id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("rate_"))
def rate(c):
    _, sid, stars = c.data.split("_")
    s = get_user(sid); s["rating"] = round((s["rating"]*s["rates"] + int(stars))/(s["rates"]+1), 1); s["rates"] += 1; save()
    bot.edit_message_text(f"شكرا! قيمت البايع {stars} ⭐", c.message.chat.id, c.message.message_id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("report_"))
def report(c):
    sid = c.data.split("_")[1]
    s = get_user(sid); s["warns"] += 1
    if s["warns"] >= 3: s["banned"] = True
    save()
    bot.answer_callback_query(c.id, f"تم البلاغ! البايع عنده {s['warns']} انذار", show_alert=True)

@bot.callback_query_handler(func=lambda c: c.data == "wallet")
def wallet(c):
    bot.edit_message_text(f"{header('💰 محفظتي 💰')}\nرصيدك: {balance_text(c.from_user.id)}\n\nللشحن: فودافون كاش - كلم الاونر", c.message.chat.id, c.message.message_id, reply_markup=main_kb(c.from_user.id))

@bot.callback_query_handler(func=lambda c: c.data == "transfer")
def transfer_ask(c):
    msg = bot.send_message(c.message.chat.id, "ابعت: `ايدي اللي هتحوله | المبلغ`\nمثال: `123456789 | 100`")
    bot.register_next_step_handler(msg, do_transfer)

def do_transfer(m):
    try:
        to_id, amount = m.text.split("|"); to_id = to_id.strip(); amount = int(amount.strip())
        me = get_user(m.from_user.id)
        if not is_owner(m.from_user.id) and me["balance"] < amount:
            bot.send_message(m.chat.id, "❌ فلوسك مش كفاية"); return
        if not is_owner(m.from_user.id): me["balance"] -= amount
        get_user(to_id)["balance"] += amount; save()
        bot.send_message(m.chat.id, f"✅ حولت {amount}ج بنجاح!")
        try: bot.send_message(int(to_id), f"💸 وصلك تحويل {amount}ج من {m.from_user.first_name}")
        except: pass
    except: bot.send_message(m.chat.id, "❌ غلط في الصيغة")

@bot.callback_query_handler(func=lambda c: c.data == "daily")
def daily(c):
    u = get_user(c.from_user.id); today = time.strftime("%Y-%m-%d")
    if u["last_daily"] == today:
        bot.answer_callback_query(c.id, "خدت مكافأة النهاردة خلاص!", show_alert=True); return
    u["last_daily"] = today; u["balance"] += 20; save()
    bot.answer_callback_query(c.id, "🎁 خدت 20ج مكافأة!", show_alert=True)

@bot.callback_query_handler(func=lambda c: c.data == "top")
def top(c):
    users = sorted(db["users"].items(), key=lambda x: x[1]["rating"], reverse=True)[:5]
    txt = header("🏆 افضل البايعين 🏆") + "\n"
    for uid, u in users: txt += f"⭐ {u['rating']} - {u['name']} - {u['sales']} بيعة\n"
    bot.edit_message_text(txt, c.message.chat.id, c.message.message_id, reply_markup=main_kb(c.from_user.id))

@bot.callback_query_handler(func=lambda c: c.data == "my_orders")
def my_orders(c):
    my = [o for o in db["orders"] if o["buyer"] == str(c.from_user.id)]
    txt = header("📦 طلباتي 📦") + "\n" + ("\n".join([f"{o['item']} - {o['price']}ج - {o['status']}" for o in my]) or "مفيش طلبات")
    bot.edit_message_text(txt, c.message.chat.id, c.message.message_id, reply_markup=main_kb(c.from_user.id))

@bot.callback_query_handler(func=lambda c: c.data.startswith("chat_"))
def chat_start(c):
    other = c.data.split("_")[1]
    msg = bot.send_message(c.message.chat.id, "ابعت رسالتك 👇")
    bot.register_next_step_handler(msg, lambda m: do_chat(m, other))

def do_chat(m, other):
    try:
        bot.send_message(int(other), f"💬 رسالة جديدة من {m.from_user.first_name}:\n{m.text}\n\nللرد دوس /start وكلمه من السوق")
        bot.send_message(m.chat.id, "✅ اتبعتت")
    except: bot.send_message(m.chat.id, "❌ مش عارف ابعتله")

# ===== لوحة الاونر =====
@bot.callback_query_handler(func=lambda c: c.data == "owner")
def owner_panel(c):
    if not is_owner(c.from_user.id): return
    total_comm = sum([int(o["price"]*COMMISSION) for o in db["orders"] if o["status"]=="done"])
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("➕ اشحن لحد ➕", callback_data="owner_add"),
        InlineKeyboardButton("📊 احصائيات 📊", callback_data="owner_stats"),
    )
    kb.add(
        InlineKeyboardButton("💸 اذاعة 💸", callback_data="owner_broadcast"),
        InlineKeyboardButton("🔙 رجوع", callback_data="home"),
    )
    bot.edit_message_text(f"{header('👑 لوحة الاونر 👑')}\n💰 عمولتك: {total_comm}ج\n👥 اليوزرات: {len(db['users'])}\n📦 البيعات: {len(db['orders'])}", c.message.chat.id, c.message.message_id, reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data == "owner_add")
def owner_add(c):
    msg = bot.send_message(c.message.chat.id, "ابعت: `ايدي | المبلغ`\nمثال: `123456 | 500`")
    bot.register_next_step_handler(msg, do_owner_add)

def do_owner_add(m):
    try:
        uid, amt = m.text.split("|"); get_user(uid.strip())["balance"] += int(amt.strip()); save()
        bot.send_message(m.chat.id, f"✅ شحنت {amt}ج لـ {uid}")
        try: bot.send_message(int(uid.strip()), f"💰 الاونر شحنلك {amt}ج")
        except: pass
    except: bot.send_message(m.chat.id, "❌ غلط")

@bot.callback_query_handler(func=lambda c: c.data == "owner_stats")
def owner_stats(c):
    total = sum([o["price"] for o in db["orders"] if o["status"]=="done"])
    bot.answer_callback_query(c.id, f"اجمالي مبيعات: {total}ج | يوزرات: {len(db['users'])}", show_alert=True)

@bot.callback_query_handler(func=lambda c: c.data == "owner_broadcast")
def owner_bc(c):
    msg = bot.send_message(c.message.chat.id, "ابعت رسالة الاذاعة 👇")
    bot.register_next_step_handler(msg, do_bc)

def do_bc(m):
    for uid in list(db["users"].keys()):
        try: bot.send_message(int(uid), f"📢 اذاعة من سوق مصر:\n{m.text}")
        except: pass
    bot.send_message(m.chat.id, "✅ اتبعتت الاذاعة")

# ===== سيستم اوتوماتيك: تنظيف + تقرير يومي =====
def auto_system():
    while True:
        time.sleep(3600)
        # تنظيف عروض قديمة
        for it in db["items"]:
            if it.get("active"): pass
        # لو طلب متعلق اكتر من 48 ساعة رجع فلوسه
        now = time.time()
        for o in db["orders"]:
            if o["status"] == "waiting" and now - o.get("time", now) > 48*3600:
                o["status"] = "refunded"
                get_user(o["buyer"])["balance"] += o["price"]
        save()

import threading
threading.Thread(target=auto_system, daemon=True).start()

from flask import Flask
import threading

app = Flask(__name__)

@app.route('/')
def home():
    return "✅ سوق مصر شغال"

def run_bot():
    print("✅ البوت اشتغل - سوق مصر")
    bot.infinity_polling()

threading.Thread(target=run_bot, daemon=True).start()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
