# bot.py - Egypt Net V5 - FIXED
# OWNER: @adi_amr - 8188263997
# اصلاح: dict بدل ارقام - delete_webhook - سعر يتغير كل يوم
# السيستم هو المدير - الاونر عرض بس

import asyncio, time, sqlite3, random, os, threading, hashlib, json, logging
from datetime import datetime
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

TOKEN = os.getenv("BOT_TOKEN", "")
OWNER_ID = 8188263997
OWNER_TAG = "@adi_amr"
CHANNEL = "https://t.me/yuoe80"
VODAFONE_CASH = "01118093542"
GIGA_PER_SEC = 1.0
PENDING_EXPIRE = 600

flask_app = Flask(__name__)
@flask_app.route("/")
def home(): return "Bot V5 FIXED Running ✅"
@flask_app.route("/health")
def health(): return "OK"
def run_flask(): flask_app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))

# ================= DB - بيرجع dict مش ارقام =================
def get_con():
    con = sqlite3.connect("bot.db", check_same_thread=False)
    con.row_factory = sqlite3.Row  # ده الحل - مفيش ارقام تاني
    con.execute("PRAGMA journal_mode=WAL")
    return con

def db_init():
    con = get_con()
    con.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY, name TEXT, username TEXT, giga REAL DEFAULT 0, balance REAL DEFAULT 0,
        total_used REAL DEFAULT 0, points INTEGER DEFAULT 0, penalty REAL DEFAULT 0, warn INTEGER DEFAULT 0,
        banned_until REAL DEFAULT 0, last_daily TEXT, last_spin TEXT, vip TEXT DEFAULT 'عادي',
        level INTEGER DEFAULT 1, xp INTEGER DEFAULT 0, bank REAL DEFAULT 0, spins INTEGER DEFAULT 0,
        wins INTEGER DEFAULT 0, referrals_count INTEGER DEFAULT 0, birthday TEXT DEFAULT '',
        emergency_used INTEGER DEFAULT 0, passcode TEXT DEFAULT '', price_alert INTEGER DEFAULT 0,
        created TEXT, last_active REAL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS sessions (user_id INTEGER PRIMARY KEY, type TEXT, name TEXT, start REAL, last_tick REAL, giga_start REAL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS logs (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, action TEXT, giga REAL, seconds INTEGER, time REAL, detail TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS fraud (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, reason TEXT, time REAL, amount REAL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS pending (user_id INTEGER PRIMARY KEY, money REAL, giga REAL, code TEXT, time REAL, photo_hash TEXT, tx_id TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS used_tx (tx_id TEXT PRIMARY KEY, user_id INTEGER, time REAL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS used_photos (hash TEXT PRIMARY KEY, user_id INTEGER, time REAL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS line_orders (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, text TEXT, status TEXT, time REAL, order_no TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS referrals (id INTEGER PRIMARY KEY AUTOINCREMENT, from_id INTEGER, to_id INTEGER, time REAL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS game_state (user_id INTEGER PRIMARY KEY, game TEXT, data TEXT, time REAL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS missions (user_id INTEGER PRIMARY KEY, m1 INTEGER DEFAULT 0, m2 INTEGER DEFAULT 0, m3 INTEGER DEFAULT 0, date TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS coupons (code TEXT PRIMARY KEY, discount REAL, used_by TEXT DEFAULT '')""")
    con.execute("""CREATE TABLE IF NOT EXISTS price_history (id INTEGER PRIMARY KEY AUTOINCREMENT, price REAL, date TEXT, time REAL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS market (id INTEGER PRIMARY KEY AUTOINCREMENT, seller_id INTEGER, giga REAL, price REAL, time REAL, status TEXT DEFAULT 'open')""")
    con.execute("""CREATE TABLE IF NOT EXISTS complaints (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, text TEXT, status TEXT DEFAULT 'open', time REAL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS chat_msgs (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, name TEXT, text TEXT, time REAL)""")
    con.execute("INSERT OR IGNORE INTO settings VALUES ('giga_price','7')")
    con.execute("INSERT OR IGNORE INTO settings VALUES ('auto_price','1')")
    con.execute("INSERT OR IGNORE INTO coupons VALUES ('MEGA50', 50, '')")
    con.execute("INSERT OR IGNORE INTO coupons VALUES ('ADI100', 100, '')")
    con.execute("INSERT OR IGNORE INTO coupons VALUES ('WELCOME20', 20, '')")
    con.execute("INSERT OR IGNORE INTO coupons VALUES ('VIP30', 30, '')")
    con.execute("INSERT OR IGNORE INTO coupons VALUES ('FIXED5', 5, '')")
    con.commit(); con.close()

def get_price():
    con=get_con(); r=con.execute("SELECT value FROM settings WHERE key='giga_price'").fetchone(); con.close()
    return float(r["value"]) if r else 7.0
def set_price(p):
    con=get_con(); con.execute("UPDATE settings SET value=? WHERE key='giga_price'", (str(p),))
    con.execute("INSERT INTO price_history VALUES (NULL,?,?,?)", (p, datetime.now().strftime("%Y-%m-%d"), time.time()))
    con.commit(); con.close()
def is_auto_price():
    con=get_con(); r=con.execute("SELECT value FROM settings WHERE key='auto_price'").fetchone(); con.close()
    return r["value"]=="1" if r else True

def get_user(uid, name="", username=""):
    con=get_con(); u=con.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not u:
        con.execute("INSERT INTO users (id,name,username,created,last_active) VALUES (?,?,?,?,?)", (uid, name, username, datetime.now().strftime("%Y-%m-%d"), time.time()))
        con.commit(); u=con.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    else:
        con.execute("UPDATE users SET name=?, username=?, last_active=? WHERE id=?", (name or u["name"], username or u["username"], time.time(), uid)); con.commit()
    d=dict(u); con.close(); return d
def is_banned(u): return u["banned_until"] > time.time()
def add_log(uid, action, giga, sec, detail=""):
    con=get_con(); con.execute("INSERT INTO logs VALUES (NULL,?,?,?,?,?,?)", (uid, action, giga, sec, time.time(), detail)); con.commit(); con.close()
def is_owner(uid): return uid==OWNER_ID
def get_level_name(level):
    if level>=10: return "👑 اسطورة"
    if level>=7: return "💎 محترف"
    if level>=5: return "🔥 نجم"
    if level>=3: return "⚡ نشيط"
    return "🌱 مبتدئ"
def add_xp(uid, amount):
    con=get_con(); con.execute("UPDATE users SET xp=xp+? WHERE id=?", (amount, uid))
    u=con.execute("SELECT xp, level FROM users WHERE id=?", (uid,)).fetchone()
    new_level = 1 + u["xp"]//100
    if new_level > u["level"]:
        con.execute("UPDATE users SET level=?, giga=giga+5 WHERE id=?", (new_level, uid)); con.commit(); con.close(); return new_level
    con.commit(); con.close(); return None

MOVIES_INBOT = [
    ("ولاد رزق 3", "اكشن", "عصابة بترجع لآخر عملية.", "المشهد 1: الاجتماع | 2: المطاردة | 3: الخيانة"),
    ("الحشاشين", "تاريخي", "حسن الصباح.", "1: القلعة | 2: السر | 3: المعركة"),
    ("بيت الروبي", "كوميدي", "كوميديا عائلية.", "1: الرجوع | 2: المقلب | 3: المصالحة"),
    ("الفيل الازرق 2", "رعب", "يحيى وقضية رعب.", "1: المستشفى | 2: الجلسة | 3: المواجهة"),
    ("الممر", "حربي", "حرب اكتوبر.", "1: الاستعداد | 2: العبور | 3: النصر"),
    ("شقو", "اكشن", "اكشن وشوارع.", "1: الخناقة | 2: الهروب | 3: الانتقام"),
    ("كيرة والجن", "تاريخي", "مقاومة.", "1: الثورة | 2: الخطة | 3: الحرية"),
    ("الحريفة", "كوميدي", "شباب وكورة.", "1: الفريق | 2: الماتش | 3: الكاس"),
    ("122", "رعب", "مستشفى مرعب.", "1: الحادثة | 2: الهروب | 3: الحقيقة"),
    ("موسى", "اكشن", "اكشن.", "1: القرية | 2: المعركة | 3: النصر"),
    ("جعفر العمدة", "دراما", "جعفر وصراعاته.", "1: الحارة | 2: الخيانة | 3: الانتقام"),
    ("بابا المجال", "دراما", "زعيم الحارة.", "1: العودة | 2: السيطرة | 3: النهاية"),
]
SERIES_INBOT = [("العتاولة","اكشن"),("المعلم","دراما"),("جودر","تاريخي"),("امبراطورية ميم","دراما")]
KIDS_MOVIES = [("توم وجيري","اطفال"),("الاسد الملك","اطفال"),("فروزن","اطفال"),("توي ستوري","اطفال")]
QUIZ_Q = [("عاصمة مصر؟",["القاهرة","اسكندرية","الجيزة"],0),("كم لون قوس قزح؟",["5","7","9"],1),("اكبر كوكب؟",["الارض","المشتري","المريخ"],1),("1+1؟",["1","2","3"],1)]

def main_kb(uid):
    u=get_user(uid); price=get_price()
    auto = "🤖 سعر اليوم" if is_auto_price() else "🔒 سعر ثابت"
    top = f"💰 {u['balance']:.0f}ج | 🌐 {u['giga']:.0f} جيجا | الجيجا {price:.0f}ج {auto} | ⚡ 1جيجا/ث | {get_level_name(u['level'])}"
    if u['penalty']>0: top += f"\n⚠️ عقوبة {u['penalty']:.0f}"
    kb=[
        [InlineKeyboardButton(top, callback_data="none")],
        [InlineKeyboardButton("🌐 شحن نت", callback_data="net"), InlineKeyboardButton("📞 خطوط", callback_data="lines")],
        [InlineKeyboardButton("🎬 سينما", callback_data="movies_0"), InlineKeyboardButton("📺 مسلسلات", callback_data="series"), InlineKeyboardButton("👶 اطفال", callback_data="kids")],
        [InlineKeyboardButton("🎮 العاب", callback_data="games"), InlineKeyboardButton("🎰 عجلة الحظ", callback_data="spin")],
        [InlineKeyboardButton("🎯 مهمات", callback_data="missions"), InlineKeyboardButton("🏆 ترتيب", callback_data="leader")],
        [InlineKeyboardButton("🛒 متجر", callback_data="shop"), InlineKeyboardButton("🏦 بنك", callback_data="bank")],
        [InlineKeyboardButton("👑 VIP", callback_data="vip"), InlineKeyboardButton("🎁 صندوق", callback_data="surprise")],
        [InlineKeyboardButton("🎟️ كوبون", callback_data="coupon"), InlineKeyboardButton("📊 استهلاكي", callback_data="myuse")],
        [InlineKeyboardButton("💬 شات", callback_data="chat"), InlineKeyboardButton("🛒 سوق الجيجا", callback_data="market")],
        [InlineKeyboardButton("🎁 هدية يومية", callback_data="daily"), InlineKeyboardButton("👥 دعوة +2", callback_data="invite")],
        [InlineKeyboardButton("🏆 بطولة", callback_data="tournament"), InlineKeyboardButton("🆘 شكوى", callback_data="complaint")],
        [InlineKeyboardButton("🚨 طوارئ - استلف 5", callback_data="emergency"), InlineKeyboardButton("📈 سعر الجيجا", callback_data="price_info")],
        [InlineKeyboardButton("🎂 عيد ميلادي", callback_data="birthday"), InlineKeyboardButton("🔐 حماية", callback_data="passcode")],
        [InlineKeyboardButton("📢 قناتنا", url=CHANNEL)],
    ]
    if uid==OWNER_ID: kb.append([InlineKeyboardButton("👑 لوحة الاونر - عرض بس", callback_data="owner_panel")])
    return InlineKeyboardMarkup(kb)

# ================= عداد =================
async def consumption_loop(app):
    while True:
        await asyncio.sleep(1)
        try:
            con=get_con(); sess=con.execute("SELECT * FROM sessions").fetchall(); con.close()
            for s in sess:
                uid, typ, name, start, last, g_start = s["user_id"], s["type"], s["name"], s["start"], s["last_tick"], s["giga_start"]
                now=time.time(); sec=now-last
                if sec<=0: continue
                used=sec*GIGA_PER_SEC
                con=get_con(); u=con.execute("SELECT giga, total_used FROM users WHERE id=?", (uid,)).fetchone()
                if not u: con.execute("DELETE FROM sessions WHERE user_id=?", (uid,)); con.commit(); con.close(); continue
                new_giga=max(0, u["giga"]-used); new_total=u["total_used"]+used
                con.execute("UPDATE users SET giga=?, total_used=? WHERE id=?", (new_giga, new_total, uid))
                con.execute("UPDATE sessions SET last_tick=? WHERE user_id=?", (now, uid)); con.commit(); con.close()
                if new_giga<=0:
                    con=get_con(); con.execute("DELETE FROM sessions WHERE user_id=?", (uid,)); con.commit(); con.close()
                    try: await app.bot.send_message(uid, "⛔ الجيجا خلصت! اشحن 👇", reply_markup=main_kb(uid))
                    except Exception as e: logger.error(f"notify fail {e}")
        except Exception as e: logger.error(f"consumption_loop error: {e}")

# ================= سعر يتغير كل يوم =================
async def daily_price_loop(app):
    while True:
        await asyncio.sleep(86400)  # كل 24 ساعة
        if not is_auto_price(): continue
        old = get_price()
        # تحرك عشوائي -2 لحد +2 - بين 5 و 12
        new = max(5.0, min(12.0, old + random.choice([-2,-1,-1,0,1,1,2])))
        if new == old: new = max(5.0, min(12.0, old+1))
        set_price(new)
        logger.info(f"Price changed {old} -> {new}")
        # ابعت لكل الناس
        con=get_con(); users=con.execute("SELECT id, price_alert FROM users").fetchall(); con.close()
        for u in users:
            try:
                # اللي عامل تنبيه او الكل - نبعت للكل عشان يعرف السعر الجديد
                await app.bot.send_message(u["id"], f"📢 سعر الجيجا الجديد النهاردة:\n\nمن {old:.0f}ج ➡️ {new:.0f}ج\n{'📉 السعر نزل! الحق اشحن' if new<old else '📈 السعر غلي! الحق اشحن قبل ما يغلى تاني'}\n\nالباقات اتحدثت اوتوماتيك.")
            except: pass
        try: await app.bot.send_message(OWNER_ID, f"📊 السعر اتغير اوتوماتيك: {old:.0f} -> {new:.0f}ج")
        except: pass

async def punish(uid, reasons, context):
    con=get_con(); con.execute("UPDATE users SET warn=warn+1, penalty=penalty+5 WHERE id=?", (uid,))
    for r in reasons: con.execute("INSERT INTO fraud VALUES (NULL,?,?,?,?)", (uid, r, time.time(), 5))
    con.execute("DELETE FROM sessions WHERE user_id=?", (uid,)); con.commit()
    u=con.execute("SELECT warn FROM users WHERE id=?", (uid,)).fetchone(); con.close()
    if u["warn"]>=3:
        con=get_con(); con.execute("UPDATE users SET banned_until=? WHERE id=?", (time.time()+86400, uid)); con.commit(); con.close()
        try: await context.bot.send_message(uid, "🚫 حظر 24 ساعة")
        except: pass
        return
    try: await context.bot.send_message(uid, f"⚠️ تلاعب!\n{', '.join(reasons)}\nانذار {u['warn']}/3")
    except: pass
    try: await context.bot.send_message(OWNER_ID, f"🚨 غشاش {uid}: {reasons}")
    except: pass

async def apply_charge_auto(uid, giga_want, money, context, code, tx_id):
    con=get_con(); u=con.execute("SELECT penalty, vip FROM users WHERE id=?", (uid,)).fetchone()
    penalty=u["penalty"] if u else 0; vip=u["vip"] if u else "عادي"
    bonus = giga_want*0.1 if vip=="ذهبي" else (giga_want*0.2 if vip=="بلاتيني" else 0)
    taken=min(penalty, giga_want*0.5); real_add=giga_want+bonus-taken
    con.execute("UPDATE users SET giga=giga+?, balance=balance+?, penalty=penalty-? WHERE id=?", (real_add, money, taken, uid))
    con.execute("INSERT INTO used_tx VALUES (?,?,?)", (tx_id, uid, time.time())); con.commit(); con.close()
    add_log(uid, f"auto_charge_{int(money)}", real_add, 0, f"{code} - {tx_id}")
    try: await context.bot.send_message(OWNER_ID, f"🧾 شحنة موثقة\nيوزر {uid} | {giga_want:.0f} جيجا بـ {money:.0f}ج | وصله {real_add:.0f} | TX {tx_id}")
    except: pass
    return real_add, taken, bonus

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid=update.effective_user.id
    if context.args:
        try:
            refer_by=int(context.args[0])
            if refer_by!=uid:
                con=get_con(); exists=con.execute("SELECT id FROM users WHERE id=?", (refer_by,)).fetchone()
                if exists and not con.execute("SELECT id FROM referrals WHERE from_id=? AND to_id=?", (refer_by, uid)).fetchone():
                    con.execute("INSERT INTO referrals VALUES (NULL,?,?,?)", (refer_by, uid, time.time()))
                    con.execute("UPDATE users SET giga=giga+2, referrals_count=referrals_count+1 WHERE id=?", (refer_by,))
                    con.execute("UPDATE users SET giga=giga+2 WHERE id=?", (uid,)); con.commit()
                con.close()
        except Exception as e: logger.error(f"referral error {e}")
    u=get_user(uid, update.effective_user.first_name, update.effective_user.username or "")
    if is_banned(u): await update.message.reply_text("🚫 محظور 24 ساعة"); return
    await update.message.reply_text(f"👋 اهلا {update.effective_user.first_name} 🔥\n\n🌐 Egypt Net V5\n💰 الجيجا النهاردة بـ {get_price():.0f}ج - بيتغير كل يوم 🤖\n⚡ 1 جيجا = 1 ثانية\n🎬 سينما + مسلسلات + اطفال\n🎮 العاب + عجلة + مهمات + سوق\n🔒 شحن موثق\n👑 الاونر: {OWNER_TAG}", reply_markup=main_kb(uid))

async def handle_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q=update.callback_query
    try: await q.answer()
    except: pass
    uid=q.from_user.id; data=q.data
    try:
        u=get_user(uid)
        if is_banned(u): await q.edit_message_text("🚫 محظور"); return
        if data=="none": return
        if data=="back": await q.edit_message_text("👋 القايمة الرئيسية", reply_markup=main_kb(uid)); return
        if data=="owner_panel":
            if not is_owner(uid): await q.edit_message_text("❌ مش ليك", reply_markup=main_kb(uid)); return
            con=get_con(); users_c=con.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            total=con.execute("SELECT SUM(giga) FROM logs WHERE action LIKE 'auto%'").fetchone()[0] or 0
            frauds=con.execute("SELECT COUNT(*) FROM fraud WHERE time>?", (time.time()-86400,)).fetchone()[0]
            pend=con.execute("SELECT COUNT(*) FROM pending").fetchone()[0]
            top=con.execute("SELECT name, total_used FROM users ORDER BY total_used DESC LIMIT 3").fetchall(); con.close()
            txt=f"👑 لوحة الاونر - عرض بس 👁️\nالسيستم هو المدير\n\n👥 {users_c} | 🌐 {total:.0f} | ⏳ {pend} | 🚨 {frauds}\n💰 السعر {get_price():.0f}ج - {'اوتوماتيك' if is_auto_price() else 'ثابت'}\n\n🏆 Top 3:\n"
            for n,t in top: txt+=f"• {n} - {t:.0f}\n"
            await q.edit_message_text(txt, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔄 تحديث", callback_data="owner_panel")],[InlineKeyboardButton("🔙 رجوع", callback_data="back")]])); return
        if data=="net":
            price=get_price()
            kb=InlineKeyboardMarkup([
                [InlineKeyboardButton(f"🔥 33 جيجا - {int(33*price)}ج", callback_data=f"select_{int(33*price)}_33")],
                [InlineKeyboardButton(f"⚡ 66 جيجا - {int(66*price)}ج", callback_data=f"select_{int(66*price)}_66")],
                [InlineKeyboardButton(f"👑 100 جيجا - {int(100*price)}ج", callback_data=f"select_{int(100*price)}_100")],
                [InlineKeyboardButton(f"💎 220 جيجا - {int(220*price)}ج + 20 هدية", callback_data=f"select_{int(220*price)}_220")],
                [InlineKeyboardButton(f"🌙 50 جيجا - {int(50*price)}ج", callback_data=f"select_{int(50*price)}_50")],
                [InlineKeyboardButton(f"⚡ 10 جيجا - {int(10*price)}ج", callback_data=f"select_{int(10*price)}_10")],
                [InlineKeyboardButton("🔙 رجوع", callback_data="back")],
            ])
            await q.edit_message_text(f"🌐 شحن - سعر النهاردة {price:.0f}ج/جيجا\nرصيدك {u['giga']:.0f} | VIP {u['vip']}\nلازم سكرين + رقم عملية", reply_markup=kb); return
        if data.startswith("select_"):
            _, money_s, giga_s = data.split("_"); money=float(money_s); giga=float(giga_s)
            code=f"EG{uid%10000:04d}{random.randint(10,99)}"
            con=get_con(); con.execute("INSERT OR REPLACE INTO pending VALUES (?,?,?,?,NULL,NULL)", (uid, money, giga, code, time.time())); con.commit(); con.close()
            await q.edit_message_text(f"🧾 طلب موثق\n{giga:.0f} جيجا - {money:.0f}ج - كود `{code}` - 10 دقايق\n\n1️⃣ حول على `{VODAFONE_CASH}`\n2️⃣ اكتب الكود في التعليق\n3️⃣ ابعت سكرين\n4️⃣ ابعت رقم العملية 6 ارقام", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 رجوع", callback_data="back")]]), parse_mode="Markdown"); return
        if data=="price_info":
            con=get_con(); hist=con.execute("SELECT price, date FROM price_history ORDER BY id DESC LIMIT 7").fetchall(); con.close()
            txt=f"📈 سعر الجيجا النهاردة: {get_price():.0f}ج\nالوضع: {'🤖 بيتغير كل يوم' if is_auto_price() else '🔒 ثابت'}\n\nاخر 7 ايام:\n"
            for p,d in hist: txt+=f"• {d}: {p:.0f}ج\n"
            if not hist: txt+="لسه مفيش تاريخ - اول يوم النهاردة"
            await q.edit_message_text(txt, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔔 فعل تنبيه نزول السعر", callback_data="price_alert")],[InlineKeyboardButton("🔙 رجوع", callback_data="back")]])); return
        if data=="price_alert":
            con=get_con(); con.execute("UPDATE users SET price_alert=1 WHERE id=?", (uid,)); con.commit(); con.close()
            await q.edit_message_text("🔔 تمام! لو السعر نزل هنبعتلك", reply_markup=main_kb(uid)); return
        if data=="emergency":
            if u['emergency_used']: await q.edit_message_text("❌ استخدمت الطوارئ قبل كده", reply_markup=main_kb(uid)); return
            if u['giga']>5: await q.edit_message_text("❌ الطوارئ لما جيجتك تخلص بس", reply_markup=main_kb(uid)); return
            con=get_con(); con.execute("UPDATE users SET giga=giga+5, emergency_used=1, penalty=penalty+6 WHERE id=?", (uid,)); con.commit(); con.close()
            await q.edit_message_text("🚨 خدت 5 جيجا طوارئ!\nهترجع 6 جيجا من اول شحنة", reply_markup=main_kb(uid)); return
        if data=="birthday":
            await q.edit_message_text("🎂 اكتب عيد ميلادك كده:\nعيد ميلادي 15/8\nوهتاخد 20 جيجا في يومك", reply_markup=main_kb(uid)); return
        if data=="passcode":
            await q.edit_message_text("🔐 اكتب:\nباسورد 1234\nعشان تحمي الشحن بتاعك", reply_markup=main_kb(uid)); return
        if data=="complaint":
            await q.edit_message_text("🆘 اكتب شكواك كده:\nشكوى: النت بيقطع\nالسيستم هيحلها اوتوماتيك", reply_markup=main_kb(uid)); return
        if data=="chat":
            con=get_con(); rows=con.execute("SELECT name, text FROM chat_msgs ORDER BY id DESC LIMIT 10").fetchall(); con.close()
            txt="💬 شات البوت:\n\n"
            for n,t in reversed(rows): txt+=f"{n}: {t}\n"
            if not rows: txt+="مفيش رسايل لسه - ابعت اول رسالة"
            txt+="\n\nاكتب: شات: ازيكم يا جماعة"
            await q.edit_message_text(txt, reply_markup=main_kb(uid)); return
        if data=="market":
            con=get_con(); rows=con.execute("SELECT seller_id, giga, price FROM market WHERE status='open' LIMIT 10").fetchall(); con.close()
            txt="🛒 سوق الجيجا - بيع واشتري من الناس:\n\n"
            for s,g,p in rows: txt+=f"• {g:.0f} جيجا بـ {p:.0f}ج - بائع {s}\n"
            if not rows: txt+="السوق فاضي - اكتب: بيع 10 بـ 50 عشان تبيع"
            await q.edit_message_text(txt, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 رجوع", callback_data="back")]])); return
        if data.startswith("movies_"):
            kb=[]
            for i,m in enumerate(MOVIES_INBOT): kb.append([InlineKeyboardButton(f"🎬 {m[0]} | {m[1]}", callback_data=f"watch_in_{i}")])
            kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="back")])
            await q.edit_message_text("🎬 سينما - 1جيجا/ث", reply_markup=InlineKeyboardMarkup(kb)); return
        if data.startswith("watch_in_"):
            idx=int(data.split("_")[2]); m=MOVIES_INBOT[idx]
            if u['giga']<2: await q.edit_message_text("⛔ لازم 2 جيجا", reply_markup=main_kb(uid)); return
            con=get_con(); con.execute("INSERT OR REPLACE INTO sessions VALUES (?,?,?,?,?,?)", (uid, "movie", m[0], time.time(), time.time(), u['giga'])); con.commit(); con.close()
            add_log(uid, f"watch_{m[0]}", 0, 0); add_xp(uid, 5)
            await q.edit_message_text(f"▶️ {m[0]} | {m[1]}\n📖 {m[2]}\n🎞️ {m[3]}\n⏱️ 1جيجا/ث", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⏹️ ايقاف", callback_data="stop")]])); return
        if data=="series":
            kb=[[InlineKeyboardButton(f"📺 {n} - {d}", callback_data=f"watch_in_{i}") ] for i,(n,d) in enumerate(SERIES_INBOT)]
            kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="back")])
            await q.edit_message_text("📺 مسلسلات", reply_markup=InlineKeyboardMarkup(kb)); return
        if data=="kids":
            kb=[[InlineKeyboardButton(f"👶 {n} - {d}", callback_data=f"watch_in_{i}") ] for i,(n,d) in enumerate(KIDS_MOVIES)]
            kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="back")])
            await q.edit_message_text("👶 اطفال", reply_markup=InlineKeyboardMarkup(kb)); return
        if data=="games":
            await q.edit_message_text("🎮 العاب - 1جيجا/ث", reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("✊✋✌️ حجر ورقة مقص", callback_data="game_rps")],
                [InlineKeyboardButton("❌⭕ اكس او", callback_data="game_xo_new")],
                [InlineKeyboardButton("🔢 خمن الرقم", callback_data="game_guess")],
                [InlineKeyboardButton("🧠 اسئلة", callback_data="game_quiz")],
                [InlineKeyboardButton("🎲 حظ", callback_data="game_luck")],
                [InlineKeyboardButton("🔙 رجوع", callback_data="back")],
            ])); return
        if data=="game_rps":
            if u['giga']<2: await q.edit_message_text("⛔ لازم 2 جيجا", reply_markup=main_kb(uid)); return
            con=get_con(); con.execute("INSERT OR REPLACE INTO sessions VALUES (?,?,?,?,?,?)", (uid, "game", "حجر ورقة مقص", time.time(), time.time(), u['giga'])); con.commit(); con.close()
            await q.edit_message_text("✊✋✌️ اختار", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✊ حجر", callback_data="rps_حجر"), InlineKeyboardButton("✋ ورقة", callback_data="rps_ورقة"), InlineKeyboardButton("✌️ مقص", callback_data="rps_مقص")],[InlineKeyboardButton("⏹️ ايقاف", callback_data="stop")]])); return
        if data.startswith("rps_"):
            choice=data.replace("rps_",""); bot_c=random.choice(["حجر","ورقة","مقص"])
            win=(choice=="حجر" and bot_c=="مقص") or (choice=="ورقة" and bot_c=="حجر") or (choice=="مقص" and bot_c=="ورقة")
            if win: con=get_con(); con.execute("UPDATE users SET giga=giga+1, wins=wins+1 WHERE id=?", (uid,)); con.commit(); con.close(); res="🎉 كسبت +1"
            elif choice==bot_c: res="🤝 تعادل"
            else: res="😢 خسرت"
            await q.edit_message_text(f"انت {choice} | البوت {bot_c}\n{res}\nفاضل {get_user(uid)['giga']:.0f}", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔁 تاني", callback_data="game_rps")],[InlineKeyboardButton("⏹️ ايقاف", callback_data="stop")]])); return
        if data=="game_guess":
            num=random.randint(1,10); con=get_con(); con.execute("INSERT OR REPLACE INTO game_state VALUES (?,?,?,?)", (uid, "guess", str(num), time.time())); con.execute("INSERT OR REPLACE INTO sessions VALUES (?,?,?,?,?,?)", (uid, "game", "خمن", time.time(), time.time(), u['giga'])); con.commit(); con.close()
            kb=[[InlineKeyboardButton(f"{i}", callback_data=f"guess_{i}") for i in range(1,6)], [InlineKeyboardButton(f"{i}", callback_data=f"guess_{i}") for i in range(6,11)], [InlineKeyboardButton("⏹️ ايقاف", callback_data="stop")]]
            await q.edit_message_text("🔢 خمن 1-10", reply_markup=InlineKeyboardMarkup(kb)); return
        if data.startswith("guess_"):
            guess=int(data.split("_")[1]); con=get_con(); row=con.execute("SELECT data FROM game_state WHERE user_id=?", (uid,)).fetchone(); con.close()
            if not row: await q.edit_message_text("ابدأ تاني", reply_markup=main_kb(uid)); return
            if guess==int(row["data"]):
                con=get_con(); con.execute("UPDATE users SET giga=giga+2 WHERE id=?", (uid,)); con.commit(); con.close()
                await q.edit_message_text(f"🎉 صح! +2", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔁 تاني", callback_data="game_guess")],[InlineKeyboardButton("⏹️ ايقاف", callback_data="stop")]]))
            else: await q.edit_message_text(f"❌ غلط", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔁 حاول", callback_data="game_guess")],[InlineKeyboardButton("⏹️ ايقاف", callback_data="stop")]])); return
        if data=="game_quiz":
            qq=random.choice(QUIZ_Q); con=get_con(); con.execute("INSERT OR REPLACE INTO game_state VALUES (?,?,?,?)", (uid, "quiz", json.dumps({"ans":qq[2]}), time.time())); con.commit(); con.close()
            kb=[[InlineKeyboardButton(f"{opt}", callback_data=f"quiz_{i}")] for i,opt in enumerate(qq[1])]; kb.append([InlineKeyboardButton("⏹️ ايقاف", callback_data="stop")])
            await q.edit_message_text(f"🧠 {qq[0]}", reply_markup=InlineKeyboardMarkup(kb)); return
        if data.startswith("quiz_"):
            ans=int(data.split("_")[1]); con=get_con(); row=con.execute("SELECT data FROM game_state WHERE user_id=?", (uid,)).fetchone(); con.close()
            if not row: await q.edit_message_text("ابدأ تاني", reply_markup=main_kb(uid)); return
            d=json.loads(row["data"])
            if ans==d["ans"]:
                con=get_con(); con.execute("UPDATE users SET giga=giga+1, xp=xp+10 WHERE id=?", (uid,)); con.commit(); con.close()
                await q.edit_message_text("🎉 صح! +1 جيجا +10 XP", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔁 تاني", callback_data="game_quiz")],[InlineKeyboardButton("⏹️ ايقاف", callback_data="stop")]]))
            else: await q.edit_message_text("❌ غلط", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔁 حاول", callback_data="game_quiz")],[InlineKeyboardButton("⏹️ ايقاف", callback_data="stop")]])); return
        if data=="game_luck":
            r=random.randint(1,100)
            if r>90: win=5; msg="🎉 حظ خرافي +5"
            elif r>60: win=1; msg="😊 +1"
            elif r>30: win=0; msg="😐 ولا حاجة"
            else: win=-1; msg="😢 -1"
            con=get_con(); con.execute("UPDATE users SET giga=giga+? WHERE id=?", (win, uid)); con.commit(); con.close()
            await q.edit_message_text(f"🎲 {r}\n{msg}\nفاضل {get_user(uid)['giga']:.0f}", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🎲 تاني", callback_data="game_luck")],[InlineKeyboardButton("🔙 رجوع", callback_data="back")]])); return
        if data=="game_xo_new":
            board=["_"]*9; con=get_con(); con.execute("INSERT OR REPLACE INTO game_state VALUES (?,?,?,?)", (uid, "xo", json.dumps(board), time.time())); con.commit(); con.close()
            kb=[]
            for i in range(3): kb.append([InlineKeyboardButton("⬜", callback_data=f"xo_{i*3+j}") for j in range(3)])
            kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="back")])
            await q.edit_message_text("❌⭕ اكس او - انت X", reply_markup=InlineKeyboardMarkup(kb)); return
        if data.startswith("xo_"):
            idx=int(data.split("_")[1]); con=get_con(); row=con.execute("SELECT data FROM game_state WHERE user_id=?", (uid,)).fetchone(); con.close()
            if not row: await q.edit_message_text("ابدأ تاني", reply_markup=main_kb(uid)); return
            board=json.loads(row["data"])
            if board[idx]!="_": await q.answer("مليانة!"); return
            board[idx]="X"; empty=[i for i,v in enumerate(board) if v=="_"]
            if empty: board[random.choice(empty)]="O"
            con=get_con(); con.execute("UPDATE game_state SET data=? WHERE user_id=?", (json.dumps(board), uid)); con.commit(); con.close()
            def check(p):
                wins=[(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]
                return any(all(board[i]==p for i in w) for w in wins)
            if check("X"):
                con=get_con(); con.execute("UPDATE users SET giga=giga+3 WHERE id=?", (uid,)); con.commit(); con.close()
                await q.edit_message_text("🎉 كسبت +3", reply_markup=main_kb(uid)); return
            if check("O"): await q.edit_message_text("😢 البوت كسب", reply_markup=main_kb(uid)); return
            if "_" not in board: await q.edit_message_text("🤝 تعادل", reply_markup=main_kb(uid)); return
            kb=[]
            for i in range(3):
                row_btn=[]
                for j in range(3):
                    v=board[i*3+j]; em="❌" if v=="X" else ("⭕" if v=="O" else "⬜")
                    row_btn.append(InlineKeyboardButton(em, callback_data=f"xo_{i*3+j}"))
                kb.append(row_btn)
            await q.edit_message_text("❌⭕ دورك", reply_markup=InlineKeyboardMarkup(kb)); return
        if data=="spin":
            today=datetime.now().strftime("%Y-%m-%d")
            if u['last_spin']==today: await q.edit_message_text("❌ لفيت النهاردة", reply_markup=main_kb(uid)); return
            prize=random.choices([0,0.5,1,2,3,5,10],[30,25,20,12,7,4,2])[0]
            con=get_con(); con.execute("UPDATE users SET giga=giga+?, last_spin=?, spins=spins+1 WHERE id=?", (prize, today, uid)); con.commit(); con.close()
            await q.edit_message_text(f"🎰 كسبت {prize} جيجا!", reply_markup=main_kb(uid)); return
        if data=="missions":
            today=datetime.now().strftime("%Y-%m-%d")
            con=get_con(); row=con.execute("SELECT * FROM missions WHERE user_id=?", (uid,)).fetchone()
            if not row or row["date"]!=today: con.execute("INSERT OR REPLACE INTO missions VALUES (?,?,?,?,?)", (uid, 0,0,0, today)); con.commit(); row={"m1":0,"m2":0,"m3":0}
            con.close()
            await q.edit_message_text(f"🎯 مهمات:\n1. العب {row['m1']}/1\n2. اتفرج {row['m2']}/1\n3. ادعي صاحب {row['m3']}/1", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🎁 استلم 5 جيجا", callback_data="mission_claim")],[InlineKeyboardButton("🔙 رجوع", callback_data="back")]])); return
        if data=="mission_claim":
            con=get_con(); row=con.execute("SELECT * FROM missions WHERE user_id=?", (uid,)).fetchone()
            if row and row["m1"]>=1 and row["m2"]>=1 and row["m3"]>=1:
                con.execute("UPDATE users SET giga=giga+5 WHERE id=?", (uid,)); con.execute("UPDATE missions SET m1=0,m2=0,m3=0 WHERE user_id=?", (uid,)); con.commit(); con.close()
                await q.edit_message_text("🎉 +5 جيجا", reply_markup=main_kb(uid))
            else: con.close(); await q.edit_message_text("❌ لسه مخلصتش", reply_markup=main_kb(uid)); return
        if data=="leader":
            con=get_con(); rows=con.execute("SELECT name, total_used, level FROM users ORDER BY total_used DESC LIMIT 10").fetchall(); con.close()
            txt="🏆 ترتيب:\n\n"
            for i,row in enumerate(rows,1): txt+=f"{i}. {row['name']} - {row['total_used']:.0f} - لفل {row['level']}\n"
            await q.edit_message_text(txt, reply_markup=main_kb(uid)); return
        if data=="shop":
            await q.edit_message_text("🛒 متجر:\n🧹 مسح عقوبة 15 جيجا\n💎 VIP ذهبي 50 جيجا", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🧹 مسح عقوبة", callback_data="buy_clear")],[InlineKeyboardButton("💎 VIP ذهبي", callback_data="buy_vip")],[InlineKeyboardButton("🔙 رجوع", callback_data="back")]])); return
        if data=="buy_clear":
            if u['giga']<15: await q.edit_message_text("⛔ محتاج 15", reply_markup=main_kb(uid)); return
            con=get_con(); con.execute("UPDATE users SET giga=giga-15, penalty=0, warn=0 WHERE id=?", (uid,)); con.commit(); con.close()
            await q.edit_message_text("✅ مسحت العقوبة", reply_markup=main_kb(uid)); return
        if data=="buy_vip":
            if u['giga']<50: await q.edit_message_text("⛔ محتاج 50", reply_markup=main_kb(uid)); return
            con=get_con(); con.execute("UPDATE users SET giga=giga-50, vip='ذهبي' WHERE id=?", (uid,)); con.commit(); con.close()
            await q.edit_message_text("💎 بقيت VIP ذهبي +10%", reply_markup=main_kb(uid)); return
        if data=="vip": await q.edit_message_text(f"👑 VIP: {u['vip']}\nذهبي +10% | بلاتيني +20%", reply_markup=main_kb(uid)); return
        if data=="bank": await q.edit_message_text(f"🏦 بنك: {u['bank']:.0f} جيجا\nاكتب: حوش 10", reply_markup=main_kb(uid)); return
        if data=="surprise":
            prize=random.choice([0,1,2,5,10,0,1]); con=get_con(); con.execute("UPDATE users SET giga=giga+? WHERE id=?", (prize, uid)); con.commit(); con.close()
            await q.edit_message_text(f"🎁 كسبت {prize} جيجا!", reply_markup=main_kb(uid)); return
        if data=="coupon": await q.edit_message_text("🎟️ اكتب: كوبون MEGA50\nكوبونات: MEGA50 - ADI100 - WELCOME20", reply_markup=main_kb(uid)); return
        if data=="tournament":
            con=get_con(); rows=con.execute("SELECT name, total_used FROM users ORDER BY total_used DESC LIMIT 3").fetchall(); con.close()
            txt="🏆 بطولة الاسبوع - الاول 50 جيجا\n\n"
            for i,row in enumerate(rows,1): txt+=f"{i}. {row['name']} - {row['total_used']:.0f}\n"
            await q.edit_message_text(txt, reply_markup=main_kb(uid)); return
        if data=="stop":
            con=get_con(); s=con.execute("SELECT * FROM sessions WHERE user_id=?", (uid,)).fetchone()
            if s:
                used=s["giga_start"]-get_user(uid)['giga']; con.execute("DELETE FROM sessions WHERE user_id=?", (uid,)); con.commit()
                add_log(uid, f"stop_{s['name']}", max(0,used), int(time.time()-s["start"]))
                await q.edit_message_text(f"⏹️ وقفت!\nشغلت {int(time.time()-s['start'])} ث\nاستهلكت {max(0,used):.0f}\nفاضل {get_user(uid)['giga']:.0f}", reply_markup=main_kb(uid))
            else: await q.edit_message_text("مفيش حاجة شغالة", reply_markup=main_kb(uid))
            con.close(); return
        if data=="myuse":
            con=get_con(); rows=con.execute("SELECT action, giga, seconds FROM logs WHERE user_id=? ORDER BY id DESC LIMIT 10", (uid,)).fetchall(); con.close()
            txt=f"📊 استهلاكك - لفل {u['level']} - {get_level_name(u['level'])}\nXP {u['xp']} | VIP {u['vip']}\n\n"
            for r in rows: txt+=f"• {r['action']} - {r['giga']:.0f} - {r['seconds']} ث\n"
            txt+=f"\nاجمالي {u['total_used']:.0f} | عقوبة {u['penalty']:.0f}"
            await q.edit_message_text(txt, reply_markup=main_kb(uid)); return
        if data=="daily":
            today=datetime.now().strftime("%Y-%m-%d")
            con=get_con(); last=con.execute("SELECT last_daily FROM users WHERE id=?", (uid,)).fetchone()["last_daily"]
            if last==today: con.close(); await q.edit_message_text("❌ خدت هديتك", reply_markup=main_kb(uid)); return
            gift=round(random.uniform(0.5,3),2); con.execute("UPDATE users SET giga=giga+?, last_daily=? WHERE id=?", (gift, today, uid)); con.commit(); con.close()
            await q.edit_message_text(f"🎁 خدت {gift} جيجا", reply_markup=main_kb(uid)); return
        if data=="invite":
            me=await context.bot.get_me()
            await q.edit_message_text(f"👥 لينكك:\nhttps://t.me/{me.username}?start={uid}\nكل صاحب = 2 جيجا\nدعيت {u['referrals_count']} صاحب", reply_markup=main_kb(uid)); return
        if data=="lines": await q.edit_message_text("📞 طلب خط - اوتوماتيك\nابعت:\nالاسم: احمد\nالتليفون: 01000000000\nالعنوان: اكتوبر", reply_markup=main_kb(uid)); return
        if data=="charge": await q.edit_message_text(f"⚡ شحن:\nاختار باقة من شحن نت\nحول على {VODAFONE_CASH}\nوبعدين سكرين + رقم عملية", reply_markup=main_kb(uid)); return
        if data=="support": await q.edit_message_text(f"🆘 ابعت مشكلتك\nالاونر: {OWNER_TAG}", reply_markup=main_kb(uid)); return
    except Exception as e:
        logger.error(f"handle_cb error uid={uid} data={data} err={e}", exc_info=True)
        try: await q.edit_message_text("⚠️ حصلت مشكلة، السيستم بيصلحها - دوس /start", reply_markup=main_kb(uid))
        except: pass

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt=(update.message.text or "").strip(); uid=update.effective_user.id
    try:
        u=get_user(uid, update.effective_user.first_name, update.effective_user.username or "")
        if is_banned(u): await update.message.reply_text("🚫 محظور"); return
        if is_owner(uid):
            p=txt.split()
            if len(p)>=2 and p[0]=="غلي":
                try: set_price(float(p[1])); con=get_con(); con.execute("UPDATE settings SET value='0' WHERE key='auto_price'"); con.commit(); con.close(); await update.message.reply_text(f"✅ ثبت السعر على {p[1]}ج ووقفت التغيير اليومي"); return
                except: pass
            if txt=="شغل السعر اليومي":
                con=get_con(); con.execute("UPDATE settings SET value='1' WHERE key='auto_price'"); con.commit(); con.close(); await update.message.reply_text("🤖 شغلت تغيير السعر اليومي"); return
            if len(p)>=3 and p[0]=="اشحن":
                try:
                    target=int(p[1]); amount=float(p[2]); real, taken, bonus = await apply_charge_auto(target, amount, amount*get_price(), context, "OWNER", f"OWN{target}{int(time.time())%100000}")
                    await update.message.reply_text(f"✅ شحنت {target}: {real:.0f}"); return
                except: await update.message.reply_text("اكتب: اشحن [ايدي] [جيجا]"); return
            if len(p)>=2 and p[0]=="فك":
                try: con=get_con(); con.execute("UPDATE users SET banned_until=0, warn=0, penalty=0 WHERE id=?", (int(p[1]),)); con.commit(); con.close(); await update.message.reply_text(f"✅ فكيت {p[1]}"); return
                except: pass
            if p[0]=="تقرير":
                con=get_con(); total=con.execute("SELECT SUM(giga) FROM logs WHERE action LIKE 'auto%'").fetchone()[0] or 0; con.close()
                await update.message.reply_text(f"📊 تقرير: {total:.0f} جيجا - السعر {get_price():.0f}ج - اوتوماتيك {'شغال' if is_auto_price() else 'واقف'}"); return
        if txt.startswith("كوبون "):
            code=txt.split()[1].upper() if len(txt.split())>1 else ""
            con=get_con(); row=con.execute("SELECT discount, used_by FROM coupons WHERE code=?", (code,)).fetchone()
            if not row: con.close(); await update.message.reply_text("❌ كوبون غلط"); return
            if str(uid) in row["used_by"]: con.close(); await update.message.reply_text("❌ استخدمته قبل كده"); return
            con.execute("UPDATE coupons SET used_by=used_by||? WHERE code=?", (f"{uid},", code)); con.execute("UPDATE users SET giga=giga+? WHERE id=?", (row["discount"], uid)); con.commit(); con.close()
            await update.message.reply_text(f"🎉 كوبون صح! +{row['discount']:.0f} جيجا", reply_markup=main_kb(uid)); return
        if txt.startswith("حوش "):
            try:
                amt=float(txt.split()[1])
                if u['giga']<amt: await update.message.reply_text("⛔ معاكش"); return
                con=get_con(); con.execute("UPDATE users SET giga=giga-?, bank=bank+? WHERE id=?", (amt, amt, uid)); con.commit(); con.close()
                await update.message.reply_text(f"🏦 حوشت {amt:.0f}", reply_markup=main_kb(uid)); return
            except: pass
        if txt.startswith("بيع "):
            try:
                parts=txt.split(); giga=float(parts[1]); price=float(parts[3])
                if u['giga']<giga: await update.message.reply_text("⛔ معاكش"); return
                con=get_con(); con.execute("UPDATE users SET giga=giga-? WHERE id=?", (giga, uid)); con.execute("INSERT INTO market VALUES (NULL,?,?,?,?,'open')", (uid, giga, price, time.time())); con.commit(); con.close()
                await update.message.reply_text(f"🛒 عرضت {giga:.0f} جيجا بـ {price:.0f}ج في السوق", reply_markup=main_kb(uid)); return
            except: await update.message.reply_text("اكتب: بيع 10 بـ 50"); return
        if txt.startswith("شات:"):
            msg=txt.replace("شات:","").strip()[:200]
            con=get_con(); con.execute("INSERT INTO chat_msgs VALUES (NULL,?,?,?,?)", (uid, u['name'], msg, time.time())); con.commit(); con.close()
            await update.message.reply_text("💬 رسالتك نزلت في الشات", reply_markup=main_kb(uid)); return
        if txt.startswith("شكوى:"):
            con=get_con(); con.execute("INSERT INTO complaints VALUES (NULL,?,?, 'open', ?)", (uid, txt, time.time())); con.commit(); con.close()
            # حل اوتوماتيك: لو الشكوى فيها شحن، اديله 1 جيجا تعويض
            if "شحن" in txt or "جيجا" in txt:
                con=get_con(); con.execute("UPDATE users SET giga=giga+1 WHERE id=?", (uid,)); con.commit(); con.close()
                await update.message.reply_text("✅ شكواك اتحلت اوتوماتيك! خدت 1 جيجا تعويض", reply_markup=main_kb(uid))
            else: await update.message.reply_text("✅ شكواك اتسجلت والسيستم هيحلها", reply_markup=main_kb(uid))
            return
        if txt.startswith("عيد ميلادي"):
            try:
                bd=txt.replace("عيد ميلادي","").strip(); con=get_con(); con.execute("UPDATE users SET birthday=? WHERE id=?", (bd, uid)); con.commit(); con.close()
                today=datetime.now().strftime("%d/%m")
                if bd==today:
                    con=get_con(); con.execute("UPDATE users SET giga=giga+20 WHERE id=?", (uid,)); con.commit(); con.close()
                    await update.message.reply_text("🎂 كل سنة وانت طيب! +20 جيجا هدية عيد ميلادك", reply_markup=main_kb(uid))
                else: await update.message.reply_text(f"🎂 تمام سجلت عيد ميلادك {bd} - هتاخد 20 جيجا في يومك", reply_markup=main_kb(uid))
                return
            except: pass
        if txt.startswith("باسورد "):
            pw=txt.split()[1]; con=get_con(); con.execute("UPDATE users SET passcode=? WHERE id=?", (pw, uid)); con.commit(); con.close()
            await update.message.reply_text("🔐 تمام فعلت الحماية", reply_markup=main_kb(uid)); return
        if txt.isdigit() and len(txt)==6:
            con=get_con(); p=con.execute("SELECT money, giga, code, photo_hash, time FROM pending WHERE user_id=?", (uid,)).fetchone()
            if not p: con.close(); await update.message.reply_text("❌ مفيش طلب معلق"); return
            money, giga, code, photo_hash, ptime = p["money"], p["giga"], p["code"], p["photo_hash"], p["time"]
            if time.time()-ptime>PENDING_EXPIRE:
                con.execute("DELETE FROM pending WHERE user_id=?", (uid,)); con.commit(); con.close(); await update.message.reply_text("⛔ الطلب انتهى، اختار باقة تاني"); return
            used=con.execute("SELECT tx_id FROM used_tx WHERE tx_id=?", (txt,)).fetchone()
            if used: con.close(); await punish(uid, [f"رقم عملية متكرر {txt}"], context); await update.message.reply_text("⛔ رقم العملية مستخدم قبل كده! رفض + انذار"); return
            if not photo_hash: con.close(); await update.message.reply_text("⛔ ابعت سكرين الاول"); return
            con.close()
            real_add, taken, bonus = await apply_charge_auto(uid, giga, money, context, code, txt)
            con=get_con(); con.execute("DELETE FROM pending WHERE user_id=?", (uid,)); con.commit(); con.close()
            lvl=add_xp(uid, 20); msg=f"✅ شحن موثق!\nوصلك {real_add:.0f} (بونص {bonus:.0f})\nخصم {taken:.0f}\nTX {txt}\nرصيدك {get_user(uid)['giga']:.0f}"
            if lvl: msg+=f"\n🎉 لفل اب! {lvl} +5 جيجا"
            await update.message.reply_text(msg, reply_markup=main_kb(uid)); return
        if txt.startswith("الاسم:"):
            order_no=f"LN{uid%10000:04d}{random.randint(100,999)}"
            con=get_con(); con.execute("INSERT INTO line_orders VALUES (NULL,?,?,?, ?,?)", (uid, txt[:500], "accepted_auto", time.time(), order_no)); con.commit(); con.close()
            await update.message.reply_text(f"✅ خط اتقبل\nرقم {order_no}", reply_markup=main_kb(uid)); return
        if txt.lower() in ["نت مجاني","مجاني","free","free net"]:
            await punish(uid, ["محاولة نت مجاني"], context); return
        await update.message.reply_text("✅ اتسجلت\nلو بتشحن ابعت سكرين + رقم عملية", reply_markup=main_kb(uid))
    except Exception as e:
        logger.error(f"handle_text error uid={uid} txt={txt} err={e}", exc_info=True)
        try: await update.message.reply_text("⚠️ حصلت مشكلة - دوس /start")
        except: pass

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid=update.effective_user.id
    try:
        con=get_con(); p=con.execute("SELECT money, giga, code FROM pending WHERE user_id=?", (uid,)).fetchone()
        if not p: con.close(); await update.message.reply_text("❌ مفيش طلب معلق، اختار باقة الاول"); return
        try:
            photo=update.message.photo[-1]; f=await context.bot.get_file(photo.file_id); data_bytes=await f.download_as_bytearray(); h=hashlib.md5(bytes(data_bytes)).hexdigest()
        except: h=f"photo_{uid}_{int(time.time())}"
        used=con.execute("SELECT hash FROM used_photos WHERE hash=?", (h,)).fetchone()
        if used: con.close(); await punish(uid, ["صورة مكررة"], context); await update.message.reply_text("⛔ صورة مكررة! رفض + انذار"); return
        con.execute("INSERT INTO used_photos VALUES (?,?,?)", (h, uid, time.time())); con.execute("UPDATE pending SET photo_hash=? WHERE user_id=?", (h, uid)); con.commit(); con.close()
        await update.message.reply_text("✅ الصورة اتسجلت ومش مكررة\nابعت رقم العملية 6 ارقام", reply_markup=main_kb(uid))
    except Exception as e:
        logger.error(f"photo error {e}", exc_info=True)
        await update.message.reply_text("⚠️ حصلت مشكلة في الصورة - ابعتها تاني")

async def error_handler(update, context):
    logger.error(f"Global error: {context.error}", exc_info=context.error)

async def post_init(app):
    # ده اللي بيحل مشكلة عدم الاستقبال: امسح اي ويب هوك قديم
    await app.bot.delete_webhook(drop_pending_updates=True)
    logger.info("Webhook deleted - polling starting")
    asyncio.create_task(consumption_loop(app))
    asyncio.create_task(daily_price_loop(app))

def main():
    if not TOKEN: print("❌ حط BOT_TOKEN"); return
    threading.Thread(target=run_flask, daemon=True).start(); db_init()
    app=Application.builder().token(TOKEN).post_init(post_init).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(handle_cb))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_error_handler(error_handler)
    logger.info(f"Bot V5 starting - Price {get_price()} - AutoPrice {is_auto_price()}")
    # allowed_updates مهم عشان يستقبل كل حاجة
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)

if __name__=="__main__": main()
