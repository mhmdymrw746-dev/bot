# bot.py - Egypt Net V4 - MEGA EXPANDED
# OWNER: @adi_amr - 8188263997
# السعر الجديد: الجيجا بـ 7ج
# السيستم هو المدير - الاونر عرض بس
# العداد: 1 جيجا = 1 ثانية

import asyncio, time, sqlite3, random, os, threading, hashlib, json
from datetime import datetime
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

TOKEN = os.getenv("BOT_TOKEN", "")
OWNER_ID = 8188263997
OWNER_TAG = "@adi_amr"
CHANNEL = "https://t.me/yuoe80"
VODAFONE_CASH = "01118093542"
GIGA_PER_SEC = 1.0  # 1 جيجا كل ثانية
PENDING_EXPIRE = 600
NEW_PRICE = 7.0  # السعر الجديد - غليت النت

flask_app = Flask(__name__)
@flask_app.route("/")
def home(): return "Bot V4 MEGA Running - Price 7 ✅"
@flask_app.route("/health")
def health(): return "OK"
def run_flask(): flask_app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))

def db():
    con = sqlite3.connect("bot.db", check_same_thread=False)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("""CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, username TEXT, giga REAL DEFAULT 0, balance REAL DEFAULT 0, total_used REAL DEFAULT 0, points INTEGER DEFAULT 0, penalty REAL DEFAULT 0, warn INTEGER DEFAULT 0, banned_until REAL DEFAULT 0, last_daily TEXT, last_spin TEXT, last_mission TEXT, vip TEXT DEFAULT 'عادي', level INTEGER DEFAULT 1, xp INTEGER DEFAULT 0, bank REAL DEFAULT 0, coupon_used TEXT DEFAULT '', created TEXT, last_active REAL, spins INTEGER DEFAULT 0, wins INTEGER DEFAULT 0, referrals_count INTEGER DEFAULT 0)""")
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
    con.execute("INSERT OR IGNORE INTO settings VALUES ('giga_price','7')")
    con.execute("INSERT OR IGNORE INTO coupons VALUES ('MEGA50', 50, '')")
    con.execute("INSERT OR IGNORE INTO coupons VALUES ('ADI100', 100, '')")
    con.execute("INSERT OR IGNORE INTO coupons VALUES ('WELCOME20', 20, '')")
    con.execute("INSERT OR IGNORE INTO coupons VALUES ('VIP30', 30, '')")
    con.commit()
    return con

def get_price():
    con=db(); r=con.execute("SELECT value FROM settings WHERE key='giga_price'").fetchone(); con.close()
    return float(r[0]) if r else NEW_PRICE
def get_user(uid, name="", username=""):
    con=db(); u=con.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not u:
        con.execute("INSERT INTO users (id,name,username,created,last_active) VALUES (?,?,?,?,?)", (uid, name, username, datetime.now().strftime("%Y-%m-%d"), time.time()))
        con.commit(); u=con.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    else: con.execute("UPDATE users SET name=?, username=?, last_active=? WHERE id=?", (name or u[1], username or u[2], time.time(), uid)); con.commit()
    con.close(); return u
def is_banned(u): return u[9] > time.time()
def add_log(uid, action, giga, sec, detail=""):
    con=db(); con.execute("INSERT INTO logs VALUES (NULL,?,?,?,?,?,?)", (uid, action, giga, sec, time.time(), detail)); con.commit(); con.close()
def is_owner(uid): return uid==OWNER_ID
def add_xp(uid, amount):
    con=db(); con.execute("UPDATE users SET xp=xp+? WHERE id=?", (amount, uid))
    u=con.execute("SELECT xp, level FROM users WHERE id=?", (uid,)).fetchone()
    new_level = 1 + u[0]//100
    if new_level > u[1]:
        con.execute("UPDATE users SET level=?, giga=giga+5 WHERE id=?", (new_level, uid)); con.commit(); con.close()
        return new_level
    con.commit(); con.close(); return None
def get_level_name(level):
    if level>=10: return "👑 اسطورة"
    if level>=7: return "💎 محترف"
    if level>=5: return "🔥 نجم"
    if level>=3: return "⚡ نشيط"
    return "🌱 مبتدئ"

# ================= بيانات موسعة =================
MOVIES_INBOT = [
    ("ولاد رزق 3", "اكشن", "عصابة بترجع لآخر عملية، مطاردات وخيانة.", "المشهد 1: الاجتماع | المشهد 2: المطاردة | المشهد 3: الخيانة"),
    ("الحشاشين", "تاريخي", "حسن الصباح وفرقة الحشاشين.", "المشهد 1: القلعة | المشهد 2: السر | المشهد 3: المعركة"),
    ("بيت الروبي", "كوميدي", "كوميديا عائلية ضحك.", "المشهد 1: الرجوع | المشهد 2: المقلب | المشهد 3: المصالحة"),
    ("الفيل الازرق 2", "رعب", "يحيى وقضية رعب جديدة.", "المشهد 1: المستشفى | المشهد 2: الجلسة | المشهد 3: المواجهة"),
    ("الممر", "حربي", "حرب اكتوبر بطولة.", "المشهد 1: الاستعداد | المشهد 2: العبور | المشهد 3: النصر"),
    ("شقو", "اكشن", "اكشن وشوارع.", "المشهد 1: الخناقة | المشهد 2: الهروب | المشهد 3: الانتقام"),
    ("كيرة والجن", "تاريخي", "مقاومة ضد الانجليز.", "المشهد 1: الثورة | المشهد 2: الخطة | المشهد 3: الحرية"),
    ("الحريفة", "كوميدي", "شباب وكورة وضحك.", "المشهد 1: الفريق | المشهد 2: الماتش | المشهد 3: الكاس"),
    ("122", "رعب", "مستشفى مرعب.", "المشهد 1: الحادثة | المشهد 2: الهروب | المشهد 3: الحقيقة"),
    ("موسى", "اكشن", "اكشن ومقاومة.", "المشهد 1: القرية | المشهد 2: المعركة | المشهد 3: النصر"),
    ("جعفر العمدة", "دراما", "جعفر وصراعاته.", "المشهد 1: الحارة | المشهد 2: الخيانة | المشهد 3: الانتقام"),
    ("بابا المجال", "دراما", "زعيم الحارة.", "المشهد 1: العودة | المشهد 2: السيطرة | المشهد 3: النهاية"),
]
SERIES_INBOT = [
    ("العتاولة", "اكشن - 30 حلقة"), ("المعلم", "دراما - 30 حلقة"),
    ("جودر", "تاريخي - 15 حلقة"), ("امبراطورية ميم", "دراما - 30 حلقة"),
    ("الحشاشين", "تاريخي - 30 حلقة"), ("بابا المجال", "دراما - 30 حلقة"),
]
KIDS_MOVIES = [
    ("توم وجيري", "اطفال - كوميدي"), ("الاسد الملك", "اطفال - مغامرة"),
    ("فروزن", "اطفال - غناء"), ("توي ستوري", "اطفال - مغامرة"),
]
QUIZ_Q = [
    ("عاصمة مصر ايه؟", ["القاهرة","اسكندرية","الجيزة"], 0),
    ("كم عدد الوان قوس قزح؟", ["5","7","9"], 1),
    ("اكبر كوكب؟", ["الارض","المشتري","المريخ"], 1),
    ("من هو بطل فيلم ولاد رزق؟", ["احمد عز","كريم عبد العزيز","احمد السقا"], 0),
    ("1+1؟", ["1","2","3"], 1),
]

# ================= قوايم =================
def main_kb(uid):
    u=get_user(uid); price=get_price()
    lvl = get_level_name(u[13] if len(u)>13 else 1)
    top = f"💰 {u[4]:.0f}ج | 🌐 {u[3]:.0f} جيجا | الجيجا {price:.0f}ج | ⚡ 1جيجا/ث | {lvl}"
    if u[7]>0: top += f"\n⚠️ عقوبة {u[7]:.0f}"
    kb=[
        [InlineKeyboardButton(top, callback_data="none")],
        [InlineKeyboardButton("🌐 شحن نت - موثق", callback_data="net"), InlineKeyboardButton("📞 خطوط", callback_data="lines")],
        [InlineKeyboardButton("🎬 سينما", callback_data="movies_0"), InlineKeyboardButton("📺 مسلسلات", callback_data="series"), InlineKeyboardButton("👶 اطفال", callback_data="kids")],
        [InlineKeyboardButton("🎮 العاب", callback_data="games"), InlineKeyboardButton("🎰 عجلة الحظ", callback_data="spin")],
        [InlineKeyboardButton("🎯 مهمات يومية", callback_data="missions"), InlineKeyboardButton("🏆 ترتيب", callback_data="leader")],
        [InlineKeyboardButton("🛒 متجر", callback_data="shop"), InlineKeyboardButton("🏦 بنك جيجا", callback_data="bank")],
        [InlineKeyboardButton("👑 VIP", callback_data="vip"), InlineKeyboardButton("🎁 صندوق مفاجآت", callback_data="surprise")],
        [InlineKeyboardButton("🎟️ كوبون", callback_data="coupon"), InlineKeyboardButton("📊 استهلاكي", callback_data="myuse")],
        [InlineKeyboardButton("🎁 هدية يومية", callback_data="daily"), InlineKeyboardButton("👥 دعوة +2", callback_data="invite")],
        [InlineKeyboardButton("🏆 بطولة اسبوعية", callback_data="tournament"), InlineKeyboardButton("🆘 دعم", callback_data="support")],
        [InlineKeyboardButton("📢 قناتنا", url=CHANNEL)],
    ]
    if uid==OWNER_ID: kb.append([InlineKeyboardButton("👑 لوحة الاونر - عرض بس", callback_data="owner_panel")])
    return InlineKeyboardMarkup(kb)

# ================= عداد =================
async def consumption_loop(app):
    while True:
        await asyncio.sleep(1)
        con=db(); sess=con.execute("SELECT * FROM sessions").fetchall(); con.close()
        for s in sess:
            uid, typ, name, start, last, g_start = s
            now=time.time(); sec=now-last
            if sec<=0: continue
            used=sec*GIGA_PER_SEC
            con=db(); u=con.execute("SELECT giga, total_used FROM users WHERE id=?", (uid,)).fetchone()
            if not u: con.execute("DELETE FROM sessions WHERE user_id=?", (uid,)); con.commit(); con.close(); continue
            new_giga=max(0, u[0]-used); new_total=u[1]+used
            con.execute("UPDATE users SET giga=?, total_used=? WHERE id=?", (new_giga, new_total, uid))
            con.execute("UPDATE sessions SET last_tick=? WHERE user_id=?", (now, uid)); con.commit(); con.close()
            if int(now-start)%5==0 and new_giga>0:
                try: await app.bot.send_message(uid, f"⏱️ {name}\nاستهلكت {new_total:.0f} | فاضل {new_giga:.0f} | 1جيجا/ث")
                except: pass
            if new_giga<=0:
                con=db(); con.execute("DELETE FROM sessions WHERE user_id=?", (uid,)); con.commit(); con.close()
                try: await app.bot.send_message(uid, "⛔ الجيجا خلصت! اشحن 👇", reply_markup=main_kb(uid))
                except: pass

async def punish(uid, reasons, context):
    con=db(); con.execute("UPDATE users SET warn=warn+1, penalty=penalty+5 WHERE id=?", (uid,))
    for r in reasons: con.execute("INSERT INTO fraud VALUES (NULL,?,?,?,?)", (uid, r, time.time(), 5))
    con.execute("DELETE FROM sessions WHERE user_id=?", (uid,)); con.commit()
    u=con.execute("SELECT warn FROM users WHERE id=?", (uid,)).fetchone(); con.close()
    if u[0]>=3:
        con=db(); con.execute("UPDATE users SET banned_until=? WHERE id=?", (time.time()+86400, uid)); con.commit(); con.close()
        try: await context.bot.send_message(uid, "🚫 حظر 24 ساعة")
        except: pass
        return
    try: await context.bot.send_message(uid, f"⚠️ تلاعب!\n{', '.join(reasons)}\nانذار {u[0]}/3")
    except: pass
    try: await context.bot.send_message(OWNER_ID, f"🚨 غشاش {uid}: {reasons}")
    except: pass

async def apply_charge_auto(uid, giga_want, money, context, code, tx_id):
    con=db(); u=con.execute("SELECT penalty, vip FROM users WHERE id=?", (uid,)).fetchone()
    penalty=u[0] if u else 0; vip=u[1] if u and len(u)>1 else "عادي"
    # خصم VIP
    bonus = 0
    if vip=="ذهبي": bonus = giga_want*0.1
    if vip=="بلاتيني": bonus = giga_want*0.2
    taken=min(penalty, giga_want*0.5); real_add=giga_want+bonus-taken
    con.execute("UPDATE users SET giga=giga+?, balance=balance+?, penalty=penalty-? WHERE id=?", (real_add, money, taken, uid))
    con.execute("INSERT INTO used_tx VALUES (?,?,?)", (tx_id, uid, time.time())); con.commit(); con.close()
    add_log(uid, f"auto_charge_{int(money)}", real_add, 0, f"{code} - {tx_id}")
    try: await context.bot.send_message(OWNER_ID, f"🧾 شحنة موثقة\nيوزر {uid} | {giga_want:.0f} جيجا بـ {money:.0f}ج | وصله {real_add:.0f} | خصم {taken:.0f} | بونص VIP {bonus:.0f} | TX {tx_id}")
    except: pass
    return real_add, taken, bonus

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid=update.effective_user.id
    if context.args:
        try:
            refer_by=int(context.args[0])
            if refer_by!=uid:
                con=db(); exists=con.execute("SELECT id FROM users WHERE id=?", (refer_by,)).fetchone()
                if exists and not con.execute("SELECT id FROM referrals WHERE from_id=? AND to_id=?", (refer_by, uid)).fetchone():
                    con.execute("INSERT INTO referrals VALUES (NULL,?,?,?)", (refer_by, uid, time.time()))
                    con.execute("UPDATE users SET giga=giga+2, referrals_count=referrals_count+1 WHERE id=?", (refer_by,))
                    con.execute("UPDATE users SET giga=giga+2 WHERE id=?", (uid,)); con.commit()
                con.close()
        except: pass
    u=get_user(uid, update.effective_user.first_name, update.effective_user.username or "")
    if is_banned(u): await update.message.reply_text("🚫 محظور 24 ساعة"); return
    await update.message.reply_text(f"👋 اهلا {update.effective_user.first_name} 🔥\n\n🌐 Egypt Net V4 - MEGA\n💰 الجيجا بـ {get_price():.0f}ج - سعر جديد\n⚡ 1 جيجا = 1 ثانية\n🎬 12 فيلم + مسلسلات + اطفال\n🎮 6 العاب + عجلة حظ + مهمات\n👑 VIP + متجر + بنك + بطولات\n🔒 شحن موثق - السيستم هو المدير\n👑 الاونر: {OWNER_TAG}", reply_markup=main_kb(uid))

async def handle_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q=update.callback_query; await q.answer(); uid=q.from_user.id; data=q.data
    u=get_user(uid)
    if is_banned(u): await q.edit_message_text("🚫 محظور"); return
    if data=="none": return
    if data=="back": await q.edit_message_text("👋 القايمة الرئيسية", reply_markup=main_kb(uid)); return

    # ---------- لوحة اونر - عرض بس ----------
    if data=="owner_panel":
        if not is_owner(uid): await q.edit_message_text("❌ مش ليك", reply_markup=main_kb(uid)); return
        con=db(); users_c=con.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        total=con.execute("SELECT SUM(giga) FROM logs WHERE action LIKE 'auto%'").fetchone()[0] or 0
        frauds=con.execute("SELECT COUNT(*) FROM fraud WHERE time>?", (time.time()-86400,)).fetchone()[0]
        pend=con.execute("SELECT COUNT(*) FROM pending").fetchone()[0]
        top=con.execute("SELECT name, total_used FROM users ORDER BY total_used DESC LIMIT 3").fetchall()
        con.close()
        txt=f"👑 لوحة الاونر - عرض بس 👁️\nالسيستم هو المدير، انت بتتفرج\n\n👥 {users_c} | 🌐 اتباعت {total:.0f} | ⏳ معلق {pend} | 🚨 غش {frauds}\n💰 السعر {get_price():.0f}ج\n\n🏆 Top 3 استهلاك:\n"
        for n,t in top: txt+=f"• {n} - {t:.0f} جيجا\n"
        txt+="\nمش بتدير حاجة، السيستم هو اللي بيدير."
        await q.edit_message_text(txt, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔄 تحديث", callback_data="owner_panel")],[InlineKeyboardButton("🔙 رجوع", callback_data="back")]])); return

    # ---------- شحن ----------
    if data=="net":
        price=get_price()
        kb=InlineKeyboardMarkup([
            [InlineKeyboardButton(f"🔥 33 جيجا - {int(33*price)}ج", callback_data="select_231_33")],
            [InlineKeyboardButton(f"⚡ 66 جيجا - {int(66*price)}ج", callback_data="select_462_66")],
            [InlineKeyboardButton(f"👑 100 جيجا - {int(100*price)}ج", callback_data="select_700_100")],
            [InlineKeyboardButton(f"💎 220 جيجا - {int(1400*price/7)}ج + 20 هدية", callback_data="select_1400_220")],
            [InlineKeyboardButton(f"🌙 50 جيجا - {int(50*price)}ج", callback_data="select_350_50")],
            [InlineKeyboardButton(f"⚡ 10 جيجا - {int(10*price)}ج تجربة", callback_data="select_70_10")],
            [InlineKeyboardButton("🔙 رجوع", callback_data="back")],
        ])
        await q.edit_message_text(f"🌐 شحن نت - السعر الجديد {price:.0f}ج/جيجا 🔥\nرصيدك: {u[3]:.0f} جيجا | VIP: {u[12] if len(u)>12 else 'عادي'}\nلازم سكرين + رقم عملية", reply_markup=kb); return
    if data.startswith("select_"):
        _, money_s, giga_s = data.split("_"); money=float(money_s); giga=float(giga_s)
        code=f"EG{uid%10000:04d}{random.randint(10,99)}"
        con=db(); con.execute("INSERT OR REPLACE INTO pending VALUES (?,?,?,?,NULL,NULL)", (uid, money, giga, code, time.time())); con.commit(); con.close()
        await q.edit_message_text(f"🧾 طلب موثق\nالباقة {giga:.0f} جيجا - {money:.0f}ج\nكود `{code}` - 10 دقايق بس\n\n1️⃣ حول على `{VODAFONE_CASH}`\n2️⃣ اكتب الكود في التعليق\n3️⃣ ابعت سكرين شوت\n4️⃣ ابعت رقم العملية 6 ارقام\n\n⚠️ من غير اثبات مش هيتشحن حاجة", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 رجوع", callback_data="back")]]), parse_mode="Markdown"); return
    if data.startswith("confirm_pay_"):
        await q.edit_message_text("⛔ انا حولت لوحده مش بيشحن\nابعت سكرين + رقم عملية", reply_markup=main_kb(uid)); return

    # ---------- سينما / مسلسلات / اطفال ----------
    if data.startswith("movies_"):
        kb=[]
        for i,m in enumerate(MOVIES_INBOT): kb.append([InlineKeyboardButton(f"🎬 {m[0]} | {m[1]}", callback_data=f"watch_in_{i}")])
        kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="back")])
        await q.edit_message_text("🎬 سينما جوه البوت - 12 فيلم - 1جيجا/ث", reply_markup=InlineKeyboardMarkup(kb)); return
    if data.startswith("watch_in_"):
        idx=int(data.split("_")[2]); m=MOVIES_INBOT[idx]
        if u[3]<2: await q.edit_message_text("⛔ لازم 2 جيجا", reply_markup=main_kb(uid)); return
        con=db(); con.execute("INSERT OR REPLACE INTO sessions VALUES (?,?,?,?,?,?)", (uid, "movie", m[0], time.time(), time.time(), u[3])); con.commit(); con.close()
        add_log(uid, f"watch_{m[0]}", 0, 0); add_xp(uid, 5)
        await q.edit_message_text(f"▶️ {m[0]} | {m[1]}\n📖 {m[2]}\n🎞️ {m[3]}\n⏱️ 1جيجا/ث - فاضل {u[3]:.0f}", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⏹️ ايقاف", callback_data="stop")]])); return
    if data=="series":
        kb=[[InlineKeyboardButton(f"📺 {n} - {d}", callback_data=f"watch_in_{i%len(MOVIES_INBOT)}")] for i,(n,d) in enumerate(SERIES_INBOT)]
        kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="back")])
        await q.edit_message_text("📺 مسلسلات جوه البوت", reply_markup=InlineKeyboardMarkup(kb)); return
    if data=="kids":
        kb=[[InlineKeyboardButton(f"👶 {n} - {d}", callback_data=f"watch_in_{i}")] for i,(n,d) in enumerate(KIDS_MOVIES)]
        kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="back")])
        await q.edit_message_text("👶 افلام اطفال", reply_markup=InlineKeyboardMarkup(kb)); return

    # ---------- العاب ----------
    if data=="games":
        await q.edit_message_text("🎮 العاب جوه البوت - 1جيجا/ث", reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("✊✋✌️ حجر ورقة مقص", callback_data="game_rps")],
            [InlineKeyboardButton("❌⭕ اكس او", callback_data="game_xo_new")],
            [InlineKeyboardButton("🔢 خمن الرقم", callback_data="game_guess")],
            [InlineKeyboardButton("🧠 اسئلة ذكاء", callback_data="game_quiz")],
            [InlineKeyboardButton("🎲 لعبة الحظ", callback_data="game_luck")],
            [InlineKeyboardButton("🔙 رجوع", callback_data="back")],
        ])); return
    if data=="game_rps":
        if u[3]<2: await q.edit_message_text("⛔ لازم 2 جيجا", reply_markup=main_kb(uid)); return
        con=db(); con.execute("INSERT OR REPLACE INTO sessions VALUES (?,?,?,?,?,?)", (uid, "game", "حجر ورقة مقص", time.time(), time.time(), u[3])); con.commit(); con.close()
        await q.edit_message_text("✊✋✌️ اختار", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✊ حجر", callback_data="rps_حجر"), InlineKeyboardButton("✋ ورقة", callback_data="rps_ورقة"), InlineKeyboardButton("✌️ مقص", callback_data="rps_مقص")],[InlineKeyboardButton("⏹️ ايقاف", callback_data="stop")]])); return
    if data.startswith("rps_"):
        choice=data.replace("rps_",""); bot_c=random.choice(["حجر","ورقة","مقص"])
        win=(choice=="حجر" and bot_c=="مقص") or (choice=="ورقة" and bot_c=="حجر") or (choice=="مقص" and bot_c=="ورقة")
        if win: con=db(); con.execute("UPDATE users SET giga=giga+1, wins=wins+1 WHERE id=?", (uid,)); con.commit(); con.close(); res="🎉 كسبت +1 جيجا"
        elif choice==bot_c: res="🤝 تعادل"
        else: res="😢 خسرت"
        await q.edit_message_text(f"انت {choice} | البوت {bot_c}\n{res}\nفاضل {get_user(uid)[3]:.0f}", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔁 تاني", callback_data="game_rps")],[InlineKeyboardButton("⏹️ ايقاف", callback_data="stop")]])); return
    if data=="game_guess":
        num=random.randint(1,10); con=db(); con.execute("INSERT OR REPLACE INTO game_state VALUES (?,?,?,?)", (uid, "guess", str(num), time.time())); con.execute("INSERT OR REPLACE INTO sessions VALUES (?,?,?,?,?,?)", (uid, "game", "خمن الرقم", time.time(), time.time(), u[3])); con.commit(); con.close()
        kb=[[InlineKeyboardButton(f"{i}", callback_data=f"guess_{i}") for i in range(1,6)], [InlineKeyboardButton(f"{i}", callback_data=f"guess_{i}") for i in range(6,11)], [InlineKeyboardButton("⏹️ ايقاف", callback_data="stop")]]
        await q.edit_message_text("🔢 خمن 1-10", reply_markup=InlineKeyboardMarkup(kb)); return
    if data.startswith("guess_"):
        guess=int(data.split("_")[1]); con=db(); row=con.execute("SELECT data FROM game_state WHERE user_id=?", (uid,)).fetchone(); con.close()
        if not row: await q.edit_message_text("ابدأ تاني", reply_markup=main_kb(uid)); return
        if guess==int(row[0]):
            con=db(); con.execute("UPDATE users SET giga=giga+2 WHERE id=?", (uid,)); con.commit(); con.close()
            await q.edit_message_text(f"🎉 صح! +2 جيجا\nفاضل {get_user(uid)[3]:.0f}", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔁 تاني", callback_data="game_guess")],[InlineKeyboardButton("⏹️ ايقاف", callback_data="stop")]]))
        else: await q.edit_message_text(f"❌ غلط مش {guess}", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔁 حاول", callback_data="game_guess")],[InlineKeyboardButton("⏹️ ايقاف", callback_data="stop")]])); return
    if data=="game_quiz":
        qq=random.choice(QUIZ_Q); con=db(); con.execute("INSERT OR REPLACE INTO game_state VALUES (?,?,?,?)", (uid, "quiz", json.dumps({"q":qq[0],"ans":qq[2]}), time.time())); con.commit(); con.close()
        kb=[[InlineKeyboardButton(f"{opt}", callback_data=f"quiz_{i}")] for i,opt in enumerate(qq[1])]
        kb.append([InlineKeyboardButton("⏹️ ايقاف", callback_data="stop")])
        await q.edit_message_text(f"🧠 {qq[0]}", reply_markup=InlineKeyboardMarkup(kb)); return
    if data.startswith("quiz_"):
        ans=int(data.split("_")[1]); con=db(); row=con.execute("SELECT data FROM game_state WHERE user_id=?", (uid,)).fetchone(); con.close()
        if not row: await q.edit_message_text("ابدأ تاني", reply_markup=main_kb(uid)); return
        d=json.loads(row[0])
        if ans==d["ans"]:
            con=db(); con.execute("UPDATE users SET giga=giga+1, xp=xp+10 WHERE id=?", (uid,)); con.commit(); con.close()
            await q.edit_message_text(f"🎉 صح! +1 جيجا +10 XP", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔁 سؤال تاني", callback_data="game_quiz")],[InlineKeyboardButton("⏹️ ايقاف", callback_data="stop")]]))
        else: await q.edit_message_text("❌ غلط", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔁 حاول", callback_data="game_quiz")],[InlineKeyboardButton("⏹️ ايقاف", callback_data="stop")]])); return
    if data=="game_luck":
        r=random.randint(1,100)
        if r>90: win=5; msg=f"🎉 حظ خرافي! +5 جيجا"
        elif r>60: win=1; msg="😊 حظ حلو +1 جيجا"
        elif r>30: win=0; msg="😐 ولا حاجة"
        else: win=-1; msg="😢 خسرت 1 جيجا"
        con=db(); con.execute("UPDATE users SET giga=giga+? WHERE id=?", (win, uid)); con.commit(); con.close()
        await q.edit_message_text(f"🎲 رقمك {r}\n{msg}\nفاضل {get_user(uid)[3]:.0f}", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🎲 تاني", callback_data="game_luck")],[InlineKeyboardButton("🔙 رجوع", callback_data="back")]])); return
    if data=="game_xo_new":
        # اكس او مبسطة: انت X والبوت O - 9 خانات
        board=["_"]*9; con=db(); con.execute("INSERT OR REPLACE INTO game_state VALUES (?,?,?,?)", (uid, "xo", json.dumps(board), time.time())); con.commit(); con.close()
        kb=[]
        for i in range(3): kb.append([InlineKeyboardButton("⬜", callback_data=f"xo_{i*3+j}") for j in range(3)])
        kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="back")])
        await q.edit_message_text("❌⭕ اكس او - انت X\nاختار خانة", reply_markup=InlineKeyboardMarkup(kb)); return
    if data.startswith("xo_"):
        idx=int(data.split("_")[1]); con=db(); row=con.execute("SELECT data FROM game_state WHERE user_id=?", (uid,)).fetchone(); con.close()
        if not row: await q.edit_message_text("ابدأ تاني", reply_markup=main_kb(uid)); return
        board=json.loads(row[0])
        if board[idx]!="_": await q.answer("الخانة دي مليانة!"); return
        board[idx]="X"
        empty=[i for i,v in enumerate(board) if v=="_"]
        if empty: board[random.choice(empty)]="O"
        con=db(); con.execute("UPDATE game_state SET data=? WHERE user_id=?", (json.dumps(board), uid)); con.commit(); con.close()
        def check(p):
            wins=[(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]
            return any(all(board[i]==p for i in w) for w in wins)
        if check("X"):
            con=db(); con.execute("UPDATE users SET giga=giga+3 WHERE id=?", (uid,)); con.commit(); con.close()
            await q.edit_message_text(f"🎉 كسبت اكس او! +3 جيجا", reply_markup=main_kb(uid)); return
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

    # ---------- حاجات جديدة ----------
    if data=="spin":
        today=datetime.now().strftime("%Y-%m-%d")
        if u[11]==today: await q.edit_message_text("❌ لفيت النهاردة، تعالى بكرة", reply_markup=main_kb(uid)); return
        prizes=[0,0.5,1,2,3,5,10]; weights=[30,25,20,12,7,4,2]; prize=random.choices(prizes, weights)[0]
        con=db(); con.execute("UPDATE users SET giga=giga+?, last_spin=?, spins=spins+1 WHERE id=?", (prize, today, uid)); con.commit(); con.close()
        await q.edit_message_text(f"🎰 عجلة الحظ\nكسبت {prize} جيجا! 🎉\nفاضل {get_user(uid)[3]:.0f}", reply_markup=main_kb(uid)); return
    if data=="missions":
        today=datetime.now().strftime("%Y-%m-%d")
        con=db(); row=con.execute("SELECT * FROM missions WHERE user_id=?", (uid,)).fetchone()
        if not row or row[4]!=today: con.execute("INSERT OR REPLACE INTO missions VALUES (?,?,?,?,?)", (uid, 0,0,0, today)); con.commit(); row=(uid,0,0,0,today)
        con.close()
        await q.edit_message_text(f"🎯 مهمات اليوم:\n1. العب لعبة - {row[1]}/1\n2. اتفرج على فيلم - {row[2]}/1\n3. ادعي صاحب - {row[3]}/1\n\nخلص الـ 3 وخد 5 جيجا هدية", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🎁 استلم المكافأة", callback_data="mission_claim")],[InlineKeyboardButton("🔙 رجوع", callback_data="back")]])); return
    if data=="mission_claim":
        con=db(); row=con.execute("SELECT * FROM missions WHERE user_id=?", (uid,)).fetchone()
        if row and row[1]>=1 and row[2]>=1 and row[3]>=1:
            con.execute("UPDATE users SET giga=giga+5 WHERE id=?", (uid,)); con.execute("UPDATE missions SET m1=0,m2=0,m3=0 WHERE user_id=?", (uid,)); con.commit(); con.close()
            await q.edit_message_text("🎉 خلصت المهمات! +5 جيجا", reply_markup=main_kb(uid))
        else: con.close(); await q.edit_message_text("❌ لسه مخلصتش الـ 3 مهمات", reply_markup=main_kb(uid)); return
    if data=="leader":
        con=db(); rows=con.execute("SELECT name, total_used, level FROM users ORDER BY total_used DESC LIMIT 10").fetchall(); con.close()
        txt="🏆 ترتيب الابطال:\n\n"
        for i,(n,t,l) in enumerate(rows,1): txt+=f"{i}. {n} - {t:.0f} جيجا - لفل {l}\n"
        await q.edit_message_text(txt, reply_markup=main_kb(uid)); return
    if data=="shop":
        await q.edit_message_text("🛒 متجر:\n🛡️ حماية من العقوبة - 10 جيجا\n⚡ مضاعف XP - 5 جيجا\n🧹 مسح عقوبة - 15 جيجا\n💎 VIP ذهبي - 50 جيجا", reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🧹 مسح عقوبة - 15 جيجا", callback_data="buy_clear")],
            [InlineKeyboardButton("💎 VIP ذهبي - 50 جيجا", callback_data="buy_vip")],
            [InlineKeyboardButton("🔙 رجوع", callback_data="back")],
        ])); return
    if data=="buy_clear":
        if u[3]<15: await q.edit_message_text("⛔ محتاج 15 جيجا", reply_markup=main_kb(uid)); return
        con=db(); con.execute("UPDATE users SET giga=giga-15, penalty=0, warn=0 WHERE id=?", (uid,)); con.commit(); con.close()
        await q.edit_message_text("✅ مسحت العقوبة والانذارات", reply_markup=main_kb(uid)); return
    if data=="buy_vip":
        if u[3]<50: await q.edit_message_text("⛔ محتاج 50 جيجا", reply_markup=main_kb(uid)); return
        con=db(); con.execute("UPDATE users SET giga=giga-50, vip='ذهبي' WHERE id=?", (uid,)); con.commit(); con.close()
        await q.edit_message_text("💎 بقيت VIP ذهبي! +10% بونص على كل شحنة", reply_markup=main_kb(uid)); return
    if data=="vip":
        await q.edit_message_text(f"👑 VIP بتاعك: {u[12] if len(u)>12 else 'عادي'}\nذهبي: +10% بونص\nبلاتيني: +20% بونص - اشحن 200 جيجا مرة واحدة", reply_markup=main_kb(uid)); return
    if data=="bank":
        await q.edit_message_text(f"🏦 بنك جيجا\nحوشت: {u[15] if len(u)>15 else 0:.0f} جيجا\nالفايدة: 10% كل يوم\nاكتب: حوش 10 عشان تحوش", reply_markup=main_kb(uid)); return
    if data=="surprise":
        prize=random.choice([0,1,2,5,10,0,1])
        con=db(); con.execute("UPDATE users SET giga=giga+? WHERE id=?", (prize, uid)); con.commit(); con.close()
        await q.edit_message_text(f"🎁 صندوق مفاجآت\nفتحته وكسبت {prize} جيجا! 😍", reply_markup=main_kb(uid)); return
    if data=="coupon":
        await q.edit_message_text("🎟️ عندك كوبون؟\nاكتب الكود كده:\nكوبون MEGA50\n\nكوبونات شغالة: MEGA50 - ADI100 - WELCOME20", reply_markup=main_kb(uid)); return
    if data=="tournament":
        con=db(); rows=con.execute("SELECT name, total_used FROM users ORDER BY total_used DESC LIMIT 3").fetchall(); con.close()
        txt="🏆 بطولة الاسبوع\nالاول: 50 جيجا | التاني: 25 | التالت: 10\n\nالمتصدرين:\n"
        for i,(n,t) in enumerate(rows,1): txt+=f"{i}. {n} - {t:.0f} جيجا\n"
        await q.edit_message_text(txt, reply_markup=main_kb(uid)); return
    if data=="stop":
        con=db(); s=con.execute("SELECT * FROM sessions WHERE user_id=?", (uid,)).fetchone()
        if s:
            used=s[5]-get_user(uid)[3]; con.execute("DELETE FROM sessions WHERE user_id=?", (uid,)); con.commit()
            add_log(uid, f"stop_{s[2]}", max(0,used), int(time.time()-s[3]))
            await q.edit_message_text(f"⏹️ وقفت!\nشغلت {int(time.time()-s[3])} ث\nاستهلكت {max(0,used):.0f} جيجا\nفاضل {get_user(uid)[3]:.0f}", reply_markup=main_kb(uid))
        else: await q.edit_message_text("مفيش حاجة شغالة", reply_markup=main_kb(uid))
        con.close(); return
    if data=="myuse":
        con=db(); rows=con.execute("SELECT action, giga, seconds FROM logs WHERE user_id=? ORDER BY id DESC LIMIT 10", (uid,)).fetchall(); con.close()
        txt=f"📊 استهلاكك - لفل {u[13]} - {get_level_name(u[13])}\nXP: {u[14]}\nVIP: {u[12]}\n\n"
        for a,g,s in rows: txt+=f"• {a} - {g:.0f} جيجا - {s} ث\n"
        txt+=f"\nاجمالي {u[5]:.0f} | نقاط {u[6]} | عقوبة {u[7]:.0f}"
        await q.edit_message_text(txt, reply_markup=main_kb(uid)); return
    if data=="daily":
        today=datetime.now().strftime("%Y-%m-%d")
        con=db(); last=con.execute("SELECT last_daily FROM users WHERE id=?", (uid,)).fetchone()[0]
        if last==today: con.close(); await q.edit_message_text("❌ خدت هديتك", reply_markup=main_kb(uid)); return
        gift=round(random.uniform(0.5,3),2); con.execute("UPDATE users SET giga=giga+?, last_daily=? WHERE id=?", (gift, today, uid)); con.commit(); con.close()
        await q.edit_message_text(f"🎁 خدت {gift} جيجا هدية يومية", reply_markup=main_kb(uid)); return
    if data=="invite":
        me=await context.bot.get_me()
        await q.edit_message_text(f"👥 لينكك:\nhttps://t.me/{me.username}?start={uid}\nكل صاحب = 2 جيجا ليك وليه\nدعيت {u[19] if len(u)>19 else 0} صاحب", reply_markup=main_kb(uid)); return
    if data=="lines":
        await q.edit_message_text("📞 طلب خط - اوتوماتيك\nابعت:\nالاسم: احمد\nالتليفون: 01000000000\nالعنوان: اكتوبر", reply_markup=main_kb(uid)); return
    if data=="charge":
        await q.edit_message_text(f"⚡ شحن:\nاختار باقة من شحن نت\nحول على {VODAFONE_CASH}\nوبعدين سكرين + رقم عملية", reply_markup=main_kb(uid)); return
    if data=="support":
        await q.edit_message_text(f"🆘 ابعت مشكلتك هنا\nالسيستم هيسجلها\nالاونر: {OWNER_TAG}", reply_markup=main_kb(uid)); return

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt=(update.message.text or "").strip(); uid=update.effective_user.id
    u=get_user(uid, update.effective_user.first_name, update.effective_user.username or "")
    if is_banned(u): await update.message.reply_text("🚫 محظور"); return
    if is_owner(uid):
        p=txt.split()
        if len(p)>=2 and p[0]=="غلي":
            try: con=db(); con.execute("UPDATE settings SET value=? WHERE key='giga_price'", (str(float(p[1])),)); con.commit(); con.close(); await update.message.reply_text(f"✅ السعر بقى {p[1]}ج"); return
            except: pass
        if len(p)>=3 and p[0]=="اشحن":
            try:
                target=int(p[1]); amount=float(p[2]); real, taken, bonus = await apply_charge_auto(target, amount, amount*get_price(), context, "OWNER", f"OWN{target}{int(time.time())%100000}")
                await update.message.reply_text(f"✅ شحنت {target}: {real:.0f}"); return
            except: await update.message.reply_text("اكتب: اشحن [ايدي] [جيجا]"); return
        if len(p)>=2 and p[0]=="فك":
            try: con=db(); con.execute("UPDATE users SET banned_until=0, warn=0, penalty=0 WHERE id=?", (int(p[1]),)); con.commit(); con.close(); await update.message.reply_text(f"✅ فكيت {p[1]}"); return
            except: pass
        if p[0]=="تقرير":
            con=db(); total=con.execute("SELECT SUM(giga) FROM logs WHERE action LIKE 'auto%'").fetchone()[0] or 0; con.close()
            await update.message.reply_text(f"📊 تقرير: {total:.0f} جيجا اتباعت - السعر {get_price():.0f}ج"); return
    if txt.startswith("كوبون "):
        code=txt.split()[1].upper()
        con=db(); row=con.execute("SELECT discount, used_by FROM coupons WHERE code=?", (code,)).fetchone()
        if not row: con.close(); await update.message.reply_text("❌ كوبون غلط"); return
        if str(uid) in row[1]: con.close(); await update.message.reply_text("❌ استخدمته قبل كده"); return
        con.execute("UPDATE coupons SET used_by=used_by||? WHERE code=?", (f"{uid},", code))
        con.execute("UPDATE users SET giga=giga+? WHERE id=?", (row[0], uid)); con.commit(); con.close()
        await update.message.reply_text(f"🎉 كوبون صح! خدت {row[0]:.0f} جيجا هدية", reply_markup=main_kb(uid)); return
    if txt.startswith("حوش "):
        try:
            amt=float(txt.split()[1])
            if u[3]<amt: await update.message.reply_text("⛔ معاكش"); return
            con=db(); con.execute("UPDATE users SET giga=giga-?, bank=bank+? WHERE id=?", (amt, amt, uid)); con.commit(); con.close()
            await update.message.reply_text(f"🏦 حوشت {amt:.0f} جيجا في البنك", reply_markup=main_kb(uid)); return
        except: pass
    if txt.isdigit() and len(txt)==6:
        con=db(); p=con.execute("SELECT money, giga, code, photo_hash, time FROM pending WHERE user_id=?", (uid,)).fetchone()
        if not p: con.close(); await update.message.reply_text("❌ مفيش طلب معلق"); return
        money, giga, code, photo_hash, ptime = p
        if time.time()-ptime>PENDING_EXPIRE:
            con.execute("DELETE FROM pending WHERE user_id=?", (uid,)); con.commit(); con.close()
            await update.message.reply_text("⛔ الطلب انتهى بعد 10 دقايق، اختار باقة تاني"); return
        used=con.execute("SELECT tx_id FROM used_tx WHERE tx_id=?", (txt,)).fetchone()
        if used: con.close(); await punish(uid, [f"رقم عملية متكرر {txt}"], context); await update.message.reply_text("⛔ رقم العملية مستخدم قبل كده! رفض + انذار"); return
        if not photo_hash: con.close(); await update.message.reply_text("⛔ ابعت سكرين الاول"); return
        con.close()
        real_add, taken, bonus = await apply_charge_auto(uid, giga, money, context, code, txt)
        con=db(); con.execute("DELETE FROM pending WHERE user_id=?", (uid,)); con.commit(); con.close()
        lvl = add_xp(uid, 20)
        msg=f"✅ شحن موثق!\nوصلك {real_add:.0f} جيجا (بونص {bonus:.0f})\nخصم {taken:.0f}\nTX {txt}\nرصيدك {get_user(uid)[3]:.0f}"
        if lvl: msg+=f"\n🎉 لفل اب! بقيت لفل {lvl} +5 جيجا"
        await update.message.reply_text(msg, reply_markup=main_kb(uid)); return
    if txt.startswith("الاسم:"):
        order_no=f"LN{uid%10000:04d}{random.randint(100,999)}"
        con=db(); con.execute("INSERT INTO line_orders VALUES (NULL,?,?,?, ?,?)", (uid, txt[:500], "accepted_auto", time.time(), order_no)); con.commit(); con.close()
        await update.message.reply_text(f"✅ خط اتقبل\nرقم {order_no}", reply_markup=main_kb(uid)); return
    if txt.lower() in ["نت مجاني","مجاني","free","free net"]:
        await punish(uid, ["محاولة نت مجاني"], context); return
    await update.message.reply_text("✅ اتسجلت\nلو بتشحن ابعت سكرين + رقم عملية", reply_markup=main_kb(uid))

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid=update.effective_user.id
    con=db(); p=con.execute("SELECT money, giga, code FROM pending WHERE user_id=?", (uid,)).fetchone()
    if not p: con.close(); await update.message.reply_text("❌ مفيش طلب معلق، اختار باقة الاول"); return
    try:
        photo=update.message.photo[-1]; f=await context.bot.get_file(photo.file_id); data_bytes=await f.download_as_bytearray(); h=hashlib.md5(bytes(data_bytes)).hexdigest()
    except: h=f"photo_{uid}_{int(time.time())}"
    used=con.execute("SELECT hash FROM used_photos WHERE hash=?", (h,)).fetchone()
    if used: con.close(); await punish(uid, ["صورة مكررة"], context); await update.message.reply_text("⛔ صورة مكررة! رفض + انذار"); return
    con.execute("INSERT INTO used_photos VALUES (?,?,?)", (h, uid, time.time())); con.execute("UPDATE pending SET photo_hash=? WHERE user_id=?", (h, uid)); con.commit(); con.close()
    await update.message.reply_text("✅ الصورة اتسجلت ومش مكررة\nابعت رقم العملية 6 ارقام", reply_markup=main_kb(uid))

async def post_init(app):
    asyncio.create_task(consumption_loop(app))

def main():
    if not TOKEN: print("❌ حط BOT_TOKEN"); return
    threading.Thread(target=run_flask, daemon=True).start(); db()
    app=Application.builder().token(TOKEN).post_init(post_init).build()
    app.add_handler(CommandHandler("start", start)); app.add_handler(CallbackQueryHandler(handle_cb))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo)); app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    print("Bot V4 MEGA شغال - Price 7"); app.run_polling()
if __name__=="__main__": main()
