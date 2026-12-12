# bot.py - Egypt Net Bot - النهائي
# OWNER: @adi_amr - 8188263997
# CHANNEL: https://t.me/yuoe80

import asyncio, time, sqlite3, random, os, threading
from datetime import datetime
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

TOKEN = os.getenv("BOT_TOKEN", "")
OWNER_ID = 8188263997
OWNER_TAG = "@adi_amr"
CHANNEL = "https://t.me/yuoe80"
ADMIN_NUMBER = "01118093542"

# ============ Flask ============
flask_app = Flask(__name__)

@flask_app.route("/")
def home():
    return "Bot is Running - @adi_amr - Egypt Net ✅"

@flask_app.route("/health")
def health():
    return "OK"

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    flask_app.run(host="0.0.0.0", port=port)

# ============ DB ============
def db():
    con = sqlite3.connect("bot.db", check_same_thread=False)
    con.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY, name TEXT, username TEXT, phone TEXT,
        giga REAL DEFAULT 0, balance REAL DEFAULT 0,
        total_used REAL DEFAULT 0, points INTEGER DEFAULT 0,
        penalty REAL DEFAULT 0, warn INTEGER DEFAULT 0, banned INTEGER DEFAULT 0,
        last_daily TEXT, created TEXT, last_active REAL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS managers (user_id INTEGER PRIMARY KEY, section TEXT, name TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS sessions (user_id INTEGER PRIMARY KEY, type TEXT, name TEXT, start REAL, last_tick REAL, giga_start REAL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS logs (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, action TEXT, giga REAL, seconds INTEGER, time REAL, detail TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS fraud (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, reason TEXT, time REAL, amount REAL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS charges (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, amount REAL, giga REAL, status TEXT, time REAL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS line_orders (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, text TEXT, status TEXT, time REAL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS referrals (id INTEGER PRIMARY KEY AUTOINCREMENT, from_id INTEGER, to_id INTEGER, time REAL)""")
    con.execute("INSERT OR IGNORE INTO settings VALUES ('giga_price','3')")
    con.execute("INSERT OR IGNORE INTO settings VALUES ('movie_per_sec','0.00028')")
    con.execute("INSERT OR IGNORE INTO settings VALUES ('game_per_sec','0.00015')")
    con.execute("INSERT OR IGNORE INTO settings VALUES ('browse_per_sec','0.00005')")
    con.commit()
    return con

def get_setting(k, default):
    con=db(); r=con.execute("SELECT value FROM settings WHERE key=?", (k,)).fetchone(); con.close()
    return float(r[0]) if r else default

def get_price(): return get_setting('giga_price', 3.0)
def get_rate(kind):
    if kind=='movie': return get_setting('movie_per_sec', 0.00028)
    if kind=='game': return get_setting('game_per_sec', 0.00015)
    return get_setting('browse_per_sec', 0.00005)

def get_user(uid, name="", username=""):
    con=db()
    u=con.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not u:
        con.execute("INSERT INTO users (id,name,username,created,last_active) VALUES (?,?,?,?,?)", (uid, name, username, datetime.now().strftime("%Y-%m-%d"), time.time()))
        con.commit()
        u=con.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    else:
        con.execute("UPDATE users SET name=?, username=?, last_active=? WHERE id=?", (name or u[1], username or u[2], time.time(), uid)); con.commit()
    con.close(); return u

def add_log(uid, action, giga, sec, detail=""):
    con=db(); con.execute("INSERT INTO logs VALUES (NULL,?,?,?,?,?,?)", (uid, action, giga, sec, time.time(), detail)); con.commit(); con.close()

def is_manager(uid):
    con=db(); r=con.execute("SELECT section FROM managers WHERE user_id=?", (uid,)).fetchone(); con.close()
    return r[0] if r else None

def is_owner(uid): return uid==OWNER_ID

# ============ افلام yuoe80 ============
MOVIES = [
    ("ولاد رزق 3 - القاضية", "اكشن", 2.0, "https://t.me/yuoe80/1"),
    ("الحشاشين", "تاريخي", 2.5, "https://t.me/yuoe80/2"),
    ("عصابة الماكس", "كوميدي", 2.0, "https://t.me/yuoe80/3"),
    ("البعبع", "اكشن", 2.0, "https://t.me/yuoe80/4"),
    ("مستر اكس", "كوميدي", 2.0, "https://t.me/yuoe80/5"),
    ("جعفر العمدة", "دراما", 2.5, "https://t.me/yuoe80/6"),
    ("كيرة والجن", "تاريخي", 3.0, "https://t.me/yuoe80/7"),
    ("الفيل الازرق 2", "رعب", 3.0, "https://t.me/yuoe80/8"),
    ("بيت الروبي", "كوميدي", 2.0, "https://t.me/yuoe80/9"),
    ("122", "رعب", 2.0, "https://t.me/yuoe80/10"),
    ("الممر", "حربي", 3.0, "https://t.me/yuoe80/11"),
    ("ليلة هنا وسرور", "كوميدي", 2.0, "https://t.me/yuoe80/12"),
    ("اولاد حريم كريم", "كوميدي", 2.0, "https://t.me/yuoe80/13"),
    ("الاختيار 3", "دراما", 2.5, "https://t.me/yuoe80/14"),
    ("الحريفة", "كوميدي", 2.0, "https://t.me/yuoe80/15"),
    ("شماريخ", "اكشن", 2.0, "https://t.me/yuoe80/16"),
    ("ابو نسب", "كوميدي", 2.0, "https://t.me/yuoe80/17"),
    ("الملك", "تاريخي", 3.0, "https://t.me/yuoe80/18"),
    ("ابليس", "رعب", 2.0, "https://t.me/yuoe80/19"),
    ("موسى", "اكشن", 2.5, "https://t.me/yuoe80/20"),
    ("شقو", "اكشن", 2.1, "https://t.me/yuoe80/21"),
    ("فاصل من اللحظات اللذيذة", "كوميدي", 1.9, "https://t.me/yuoe80/22"),
    ("رحلة 404", "دراما", 2.3, "https://t.me/yuoe80/23"),
    ("انا وابن خالتي", "كوميدي", 1.7, "https://t.me/yuoe80/24"),
    ("ع الماشي", "كوميدي", 1.6, "https://t.me/yuoe80/25"),
    ("السرب", "حربي", 2.7, "https://t.me/yuoe80/26"),
    ("ليه تعيشها لوحدك", "دراما", 2.0, "https://t.me/yuoe80/27"),
    ("اكس مراتي", "كوميدي", 2.4, "https://t.me/yuoe80/28"),
    ("اللعب مع العيال", "كوميدي", 2.2, "https://t.me/yuoe80/29"),
    ("جوازة توكسيك", "كوميدي", 1.8, "https://t.me/yuoe80/30"),
    ("اهل الكهف", "تاريخي", 3.2, "https://t.me/yuoe80/31"),
    ("عصابة عظيمة", "كوميدي", 1.9, "https://t.me/yuoe80/32"),
    ("الملكة", "كوميدي", 2.0, "https://t.me/yuoe80/33"),
    ("العتاولة", "اكشن", 2.5, "https://t.me/yuoe80/34"),
    ("المعلم", "دراما", 2.0, "https://t.me/yuoe80/35"),
    ("امبراطورية ميم", "دراما", 1.8, "https://t.me/yuoe80/36"),
    ("جودر", "تاريخي", 2.2, "https://t.me/yuoe80/37"),
    ("بابا المجال", "دراما", 2.0, "https://t.me/yuoe80/38"),
    ("1000 حمدلله ع السلامة", "كوميدي", 1.8, "https://t.me/yuoe80/39"),
    ("تحت الوصاية", "دراما", 2.0, "https://t.me/yuoe80/40"),
]

GAMES = [
    ("ببجي موبايل", "1 جيجا / ساعة"),
    ("فري فاير", "0.7 جيجا / ساعة"),
    ("فيفا موبايل", "0.8 جيجا / ساعة"),
    ("ماين كرافت", "0.5 جيجا / ساعة"),
    ("اسفلت 9", "1 جيجا / ساعة"),
    ("شطرنج", "0.2 جيجا / ساعة"),
    ("كاندي كراش", "0.2 جيجا / ساعة"),
    ("كلاش رويال", "0.4 جيجا / ساعة"),
    ("روبلوكس", "0.7 جيجا / ساعة"),
    ("كول اوف ديوتي", "1.2 جيجا / ساعة"),
]

# ============ القوايم ============
def main_kb(uid):
    price=get_price(); u=get_user(uid)
    top = f"💰 رصيد: {u[5]:.0f} ج | 🌐 جيجا: {u[4]:.2f} | الجيجا: {price} ج"
    if u[8]>0: top += f"\n⚠️ عليك عقوبة: {u[8]:.0f} جيجا هتتخصم من اول شحنة"
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(top, callback_data="none")],
        [InlineKeyboardButton("🌐 شحن نت", callback_data="net"), InlineKeyboardButton("📞 خطوط", callback_data="lines")],
        [InlineKeyboardButton("🎬 افلام - 40 فيلم", callback_data="movies_0"), InlineKeyboardButton("🎮 العاب", callback_data="games")],
        [InlineKeyboardButton("⚡ شحن رصيد", callback_data="charge"), InlineKeyboardButton("📊 استهلاكي بالثانية", callback_data="myuse")],
        [InlineKeyboardButton("🎁 هدية يومية", callback_data="daily"), InlineKeyboardButton("👥 دعوة صاحبك +2 جيجا", callback_data="invite")],
        [InlineKeyboardButton("🎁 عروضي", callback_data="offers"), InlineKeyboardButton("🆘 دعم", callback_data="support")],
        [InlineKeyboardButton("📢 قناتنا", url=CHANNEL), InlineKeyboardButton("👑 لوحة المدير", callback_data="manager_panel")],
    ])

def movies_kb(page):
    per=10; start=page*per; end=start+per
    kb=[]
    for i,m in enumerate(MOVIES[start:end]):
        kb.append([InlineKeyboardButton(f"🎬 {m[0]} | {m[1]} | ~{m[2]} جيجا", callback_data=f"watch_{start+i}")])
    nav=[]
    if page>0: nav.append(InlineKeyboardButton("⬅️", callback_data=f"movies_{page-1}"))
    if end < len(MOVIES): nav.append(InlineKeyboardButton("➡️", callback_data=f"movies_{page+1}"))
    if nav: kb.append(nav)
    kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="back")])
    return InlineKeyboardMarkup(kb)

# ============ استهلاك بالثانية ============
async def consumption_loop(app):
    while True:
        await asyncio.sleep(1)
        con=db(); sess=con.execute("SELECT * FROM sessions").fetchall(); con.close()
        for s in sess:
            uid, typ, name, start, last, g_start = s
            now=time.time(); sec=now-last
            if sec<=0: continue
            rate=get_rate(typ); used=sec*rate
            con=db(); u=con.execute("SELECT giga, total_used, points FROM users WHERE id=?", (uid,)).fetchone()
            if not u:
                con.execute("DELETE FROM sessions WHERE user_id=?", (uid,)); con.commit(); con.close(); continue
            new_giga=max(0, u[0]-used)
            new_total=u[1]+used; new_points=u[2]; bonus=0
            if int(new_total//10) > int(u[1]//10):
                bonus=1; new_giga+=1; new_points+=10
            con.execute("UPDATE users SET giga=?, total_used=?, points=? WHERE id=?", (new_giga, new_total, new_points, uid))
            con.execute("UPDATE sessions SET last_tick=? WHERE user_id=?", (now, uid))
            con.commit(); con.close()
            if bonus>0:
                try: await app.bot.send_message(uid, "🎁 مبروك! استهلكت 10 جيجا وخدت 1 جيجا هدية")
                except: pass
            if new_giga<=0:
                con=db(); con.execute("DELETE FROM sessions WHERE user_id=?", (uid,)); con.commit(); con.close()
                try: await app.bot.send_message(uid, "⛔ الجيجا خلصت! الجلسة وقفت.\nاشحن عشان تكمل 👇", reply_markup=main_kb(uid))
                except: pass
            elif new_giga<=1 and int(now-start)%300==0:
                try: await app.bot.send_message(uid, f"⚠️ فاضل {new_giga:.2f} جيجا بس! الحق اشحن عشان الفيلم ميقطعش")
                except: pass

# ============ مكافحة الغش ============
def check_fraud(uid, action):
    con=db(); now=time.time()
    c=con.execute("SELECT COUNT(*) FROM logs WHERE user_id=? AND time>? AND action=?", (uid, now-60, action)).fetchone()[0]
    sess=con.execute("SELECT COUNT(*) FROM sessions WHERE user_id=?", (uid,)).fetchone()[0]
    u=con.execute("SELECT giga FROM users WHERE id=?", (uid,)).fetchone()
    con.close()
    reasons=[]
    if c>10: reasons.append(f"طلبات كتير: {c} طلب في دقيقة")
    if sess>1: reasons.append("فاتح جلستين مع بعض")
    if u and u[0]<=0 and action.startswith("watch"): reasons.append("محاولة تشغيل بدون جيجا")
    if action=="free_try": reasons.append("محاولة نت مجاني")
    return reasons

async def punish(uid, reasons, context):
    con=db()
    con.execute("UPDATE users SET warn=warn+1, penalty=penalty+5 WHERE id=?", (uid,))
    for r in reasons: con.execute("INSERT INTO fraud VALUES (NULL,?,?,?,?)", (uid, r, time.time(), 5))
    con.execute("DELETE FROM sessions WHERE user_id=?", (uid,))
    con.commit()
    u=con.execute("SELECT warn, penalty FROM users WHERE id=?", (uid,)).fetchone(); con.close()
    if u[0]>=3:
        con=db(); con.execute("UPDATE users SET banned=1 WHERE id=?", (uid,)); con.commit(); con.close()
        try: await context.bot.send_message(uid, "🚫 اتحظرت 24 ساعة بسبب محاولات غش متكررة\nكلم الدعم لو شايف ده غلط")
        except: pass
        async def unban():
            await asyncio.sleep(86400)
            con=db(); con.execute("UPDATE users SET banned=0, warn=0 WHERE id=?", (uid,)); con.commit(); con.close()
        asyncio.create_task(unban())
        return
    try: await context.bot.send_message(uid, f"⚠️ تم رصد محاولة تلاعب!\nالسبب: {', '.join(reasons)}\n\n📌 العقوبة:\n- انذار {u[0]}/3\n- هيتخصم 5 جيجا من اول شحنة جاية ليك\n- العقوبة متسجلة ومش هتتشال")
    except: pass
    try: await context.bot.send_message(OWNER_ID, f"🚨 غشاش اتمسك!\nID: {uid}\nالسبب: {reasons}\nالعقوبة: خصم 5 جيجا من الشحن الجاي")
    except: pass

async def apply_charge(uid, giga_want, money):
    con=db(); u=con.execute("SELECT penalty FROM users WHERE id=?", (uid,)).fetchone()
    penalty=u[0] if u else 0
    real_add=max(0, giga_want-penalty); taken=giga_want-real_add
    con.execute("UPDATE users SET giga=giga+?, balance=balance+?, penalty=penalty-? WHERE id=?", (real_add, money, taken, uid))
    con.commit(); con.close()
    return real_add, taken

# ============ ستارت ============
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid=update.effective_user.id
    if context.args:
        try:
            refer_by=int(context.args[0])
            if refer_by!=uid:
                con=db()
                if not con.execute("SELECT id FROM referrals WHERE from_id=? AND to_id=?", (refer_by, uid)).fetchone():
                    con.execute("INSERT INTO referrals VALUES (NULL,?,?,?)", (refer_by, uid, time.time()))
                    con.execute("UPDATE users SET giga=giga+2 WHERE id=?", (refer_by,))
                    con.execute("UPDATE users SET giga=giga+2 WHERE id=?", (uid,))
                    con.commit()
                con.close()
        except: pass
    u=get_user(uid, update.effective_user.first_name, update.effective_user.username or "")
    if u[10]==1:
        await update.message.reply_text("🚫 انت محظور مؤقتا، كلم الدعم"); return
    price=get_price()
    await update.message.reply_text(
        f"👋 اهلا بيك يا {update.effective_user.first_name}\n\n"
        f"🌐 Egypt Net - اسرع نت\n"
        f"💰 الجيجا بـ {price} ج\n"
        f"🎬 40 فيلم | 🎮 10 العاب | 📞 خطوط\n"
        f"⏱️ كل حاجة محسوبة بالثانية وقدامك\n"
        f"🎁 ليك 2 جيجا لو جبت صاحبك\n"
        f"👑 الاونر: {OWNER_TAG}\n"
        f"📢 قناتنا: {CHANNEL}\n\nاختار من تحت 👇",
        reply_markup=main_kb(uid))

# ============ كول باك ============
async def handle_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q=update.callback_query; await q.answer(); uid=q.from_user.id; data=q.data
    u=get_user(uid)
    if u[10]==1:
        await q.edit_message_text("🚫 انت محظور مؤقتا"); return
    if data.startswith("watch_") or data.startswith("play_") or data.startswith("buy_net_"):
        reasons=check_fraud(uid, data)
        if reasons:
            await punish(uid, reasons, context); return

    if data=="none": return
    if data=="back":
        await q.edit_message_text("👋 القايمة الرئيسية", reply_markup=main_kb(uid)); return
    if data=="manager_panel":
        sec=is_manager(uid)
        if is_owner(uid):
            await q.edit_message_text("👑 لوحة الاونر @adi_amr\n\nاوامرك:\nغلي 4 - تغيير السعر\nمدير خطوط [ايدي]\nمدير شحن [ايدي]\nمدير افلام [ايدي]\nمدير دعم [ايدي]\nاشحن [ايدي] [جيجا]\nفك [ايدي]\nحظر [ايدي]\nتقرير\n\nكل الطلبات بتروح للمديرين لوحدهم", reply_markup=main_kb(uid))
        elif sec:
            await q.edit_message_text(f"👑 انت مدير قسم {sec}\nالطلبات بتوصلك لوحدك، اقبلها بـ قبول / رفض", reply_markup=main_kb(uid))
        else:
            await q.edit_message_text("❌ انت مش مدير", reply_markup=main_kb(uid))
        return
    if data=="net":
        price=get_price()
        kb=InlineKeyboardMarkup([
            [InlineKeyboardButton(f"🔥 33 جيجا - {int(33*price)} ج", callback_data="buy_net_100_33")],
            [InlineKeyboardButton(f"⚡ 66 جيجا - {int(66*price)} ج", callback_data="buy_net_200_66")],
            [InlineKeyboardButton(f"👑 100 جيجا - {int(100*price)} ج", callback_data="buy_net_300_100")],
            [InlineKeyboardButton(f"💎 220 جيجا - {int(200*price)} ج + 20 هدية", callback_data="buy_net_600_220")],
            [InlineKeyboardButton(f"🌙 50 جيجا - {int(50*price)} ج عرض الليل", callback_data="buy_net_150_50")],
            [InlineKeyboardButton(f"🎁 110 جيجا - {int(100*price)} ج + 10 لصاحبك", callback_data="buy_net_300_110")],
            [InlineKeyboardButton(f"📞 خط + 100 جيجا - {int(100*price)} ج", callback_data="buy_net_300_100_line")],
            [InlineKeyboardButton(f"⚡ 10 جيجا - {int(10*price)} ج تجربة", callback_data="buy_net_30_10")],
            [InlineKeyboardButton("🔙 رجوع", callback_data="back")],
        ])
        await q.edit_message_text(f"🌐 شحن نت\nسعر الجيجا: {price} ج\nرصيدك: {u[4]:.2f} جيجا | عقوبة عليك: {u[8]:.0f} جيجا هتتخصم من اول شحنة", reply_markup=kb); return
    if data.startswith("buy_net_"):
        parts=data.split("_")
        try: money=float(parts[2]); giga=float(parts[3])
        except: money=100; giga=33
        real_add, taken = await apply_charge(uid, giga, money)
        add_log(uid, f"buy_net_{int(money)}", real_add, 0, f"طلب {giga} وصل {real_add} خصم {taken}")
        msg=f"✅ تم الشحن!\nطلبت: {giga:.0f} جيجا\n"
        if taken>0: msg+=f"⚠️ اتخصم {taken:.0f} جيجا عقوبة غش قديمة\nوصلك فعلا: {real_add:.0f} جيجا\n"
        else: msg+=f"وصلك: {real_add:.0f} جيجا\n"
        msg+=f"رصيدك دلوقتي: {get_user(uid)[4]:.2f} جيجا"
        await q.edit_message_text(msg, reply_markup=main_kb(uid)); return
    if data.startswith("movies_"):
        page=int(data.split("_")[1]); await q.edit_message_text("🎬 اختار فيلم - الاستهلاك مكتوب ومحسوب بالثانية:\nلو وقفت الفيلم، الاستهلاك بيقف", reply_markup=movies_kb(page)); return
    if data.startswith("watch_"):
        idx=int(data.split("_")[1]); m=MOVIES[idx]
        if u[4]<0.5:
            await q.edit_message_text("⛔ جيجتك اقل من 0.5، اشحن الاول", reply_markup=main_kb(uid)); return
        con=db(); con.execute("INSERT OR REPLACE INTO sessions VALUES (?,?,?,?,?,?)", (uid, "movie", m[0], time.time(), time.time(), u[4])); con.commit(); con.close()
        add_log(uid, f"watch_{m[0]}", 0, 0)
        await q.edit_message_text(f"▶️ شغلت:\n🎬 {m[0]}\n📂 {m[1]} | ~{m[2]} جيجا للفيلم كامل\n⏱️ العداد شغال بالثانية...\nكل ثانية = 0.00028 جيجا\nدوس ايقاف لما تخلص عشان توفر", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⏹️ ايقاف وحفظ الجيجا", callback_data="stop")],[InlineKeyboardButton("📺 افتح الفيلم", url=m[3])]])); return
    if data=="games":
        kb=[[InlineKeyboardButton(f"{n} - {r}", callback_data=f"play_{i}")] for i,(n,r) in enumerate(GAMES)]
        kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="back")])
        await q.edit_message_text("🎮 اختار اللعبة - الاستهلاك بالثانية:", reply_markup=InlineKeyboardMarkup(kb)); return
    if data.startswith("play_"):
        idx=int(data.split("_")[1]); name=GAMES[idx][0]
        con=db(); con.execute("INSERT OR REPLACE INTO sessions VALUES (?,?,?,?,?,?)", (uid, "game", name, time.time(), time.time(), u[4])); con.commit(); con.close()
        await q.edit_message_text(f"🎮 بتلعب: {name}\n⏱️ العداد شغال بالثانية...", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⏹️ ايقاف", callback_data="stop")]])); return
    if data=="stop":
        con=db(); s=con.execute("SELECT * FROM sessions WHERE user_id=?", (uid,)).fetchone()
        if s:
            used=s[5]-get_user(uid)[4]
            con.execute("DELETE FROM sessions WHERE user_id=?", (uid,)); con.commit()
            add_log(uid, f"stop_{s[2]}", max(0,used), int(time.time()-s[3]))
            await q.edit_message_text(f"⏹️ وقفت!\nشغلت: {int((time.time()-s[3])//60)} دقيقة\nاستهلكت: {max(0,used):.3f} جيجا\nفاضل: {get_user(uid)[4]:.2f} جيجا", reply_markup=main_kb(uid))
        else: await q.edit_message_text("مفيش حاجة شغالة", reply_markup=main_kb(uid))
        con.close(); return
    if data=="myuse":
        con=db(); rows=con.execute("SELECT action, giga, seconds FROM logs WHERE user_id=? ORDER BY id DESC LIMIT 15", (uid,)).fetchall(); con.close()
        txt="📊 استهلاكك بالتفصيل:\n\n"
        for a,g,s in rows: txt+=f"• {a} - {g:.3f} جيجا - {s} ث\n"
        txt+=f"\nاجمالي: {u[6]:.2f} جيجا\nنقاط: {u[7]}\nعقوبات: {u[8]:.0f} جيجا\nانذارات: {u[9]}/3"
        await q.edit_message_text(txt, reply_markup=main_kb(uid)); return
    if data=="daily":
        today=datetime.now().strftime("%Y-%m-%d")
        con=db(); last=con.execute("SELECT last_daily FROM users WHERE id=?", (uid,)).fetchone()[0]
        if last==today: con.close(); await q.edit_message_text("❌ خدت هديتك النهاردة، تعالى بكرة", reply_markup=main_kb(uid)); return
        gift=round(random.uniform(0.5,2),2)
        con.execute("UPDATE users SET giga=giga+?, last_daily=? WHERE id=?", (gift, today, uid)); con.commit(); con.close()
        await q.edit_message_text(f"🎁 مبروك! خدت {gift} جيجا هدية يومية", reply_markup=main_kb(uid)); return
    if data=="invite":
        me=await context.bot.get_me()
        await q.edit_message_text(f"👥 ابعت اللينك ده لصحابك:\nhttps://t.me/{me.username}?start={uid}\nكل صاحب يدخل تاخد 2 جيجا وهو 2 جيجا!", reply_markup=main_kb(uid)); return
    if data=="lines":
        await q.edit_message_text("📞 طلب خط جديد\nابعت كده:\nالاسم: احمد\nالتليفون: 01000000000\nالعنوان: اكتوبر - الحي الاول\n\nالطلب هيروح لمدير الخطوط على طول، مش لازم الاونر يوافق. لو مفيش مدير هيتقبل تلقائي", reply_markup=main_kb(uid)); return
    if data=="offers":
        await q.edit_message_text("🎁 عروضك:\n• اشحن 300 ج خد 10 جيجا لصاحبك\n• اشحن 600 ج خد 20 جيجا هدية\n• كل 10 جيجا استهلاك = 1 جيجا هدية\n• كل 5 شحنات، السادسة 10 جيجا هدية", reply_markup=main_kb(uid)); return
    if data=="support":
        await q.edit_message_text(f"🆘 الدعم: ابعت مشكلتك هنا، مدير الدعم هيرد عليك\nاو كلم الاونر: {OWNER_TAG}", reply_markup=main_kb(uid)); return
    if data=="charge":
        await q.edit_message_text(f"⚡ شحن رصيد:\nابعت صورة التحويل على فودافون كاش: {ADMIN_NUMBER}\nوبعدين ابعت سكرين شوت هنا، مدير الشحن هيأكدها لوحده", reply_markup=main_kb(uid)); return

# ============ نصوص ============
async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt=(update.message.text or "").strip(); uid=update.effective_user.id
    u=get_user(uid, update.effective_user.first_name, update.effective_user.username or "")
    if u[10]==1:
        await update.message.reply_text("🚫 انت محظور مؤقتا"); return

    if is_owner(uid) and txt.startswith("غلي"):
        try:
            np=float(txt.split()[1]); con=db(); con.execute("UPDATE settings SET value=? WHERE key='giga_price'", (str(np),)); con.commit(); con.close()
            await update.message.reply_text(f"✅ السعر الجديد: الجيجا بـ {np} ج - اتطبق على كل الباقات")
            con=db(); users=con.execute("SELECT id FROM users").fetchall(); con.close()
            for (uu,) in users:
                try: await context.bot.send_message(uu, f"📢 تحديث: الجيجا بقت بـ {np} ج")
                except: pass
            return
        except: pass
    if is_owner(uid) and txt.startswith("مدير"):
        try:
            p=txt.split(); mp={"خطوط":"lines","شحن":"charge","افلام":"movies","دعم":"support","العاب":"games"}
            sec=mp.get(p[1],"lines"); target=int(p[2])
            con=db(); con.execute("INSERT OR REPLACE INTO managers VALUES (?,?,?)", (target, sec, p[1])); con.commit(); con.close()
            await update.message.reply_text(f"✅ مدير {p[1]}: {target} - هو اللي بيقبل لوحده")
            try: await context.bot.send_message(target, f"👑 بقيت مدير {p[1]} - الطلبات هتوصلك انت")
            except: pass
            return
        except: pass
    if is_owner(uid) and txt.startswith("فك"):
        try:
            target=int(txt.split()[1]); con=db(); con.execute("UPDATE users SET banned=0, warn=0, penalty=0 WHERE id=?", (target,)); con.commit(); con.close()
            await update.message.reply_text(f"✅ فكيت الحظر والعقوبة عن {target}"); return
        except: pass
    if is_owner(uid) and txt.startswith("حظر"):
        try:
            target=int(txt.split()[1]); con=db(); con.execute("UPDATE users SET banned=1 WHERE id=?", (target,)); con.commit(); con.close()
            await update.message.reply_text(f"🚫 حظرت {target}"); return
        except: pass
    if is_owner(uid) and txt.startswith("اشحن"):
        try:
            _,target,amount=txt.split(); target=int(target); amount=float(amount)
            real_add, taken = await apply_charge(target, amount, amount*get_price())
            await update.message.reply_text(f"✅ شحنت {target}\nطلب: {amount} جيجا\nخصم عقوبة: {taken:.0f}\nوصله: {real_add:.0f}")
            try: await context.bot.send_message(target, f"💰 اتشحنلك {real_add:.0f} جيجا\nاتخصم عقوبة {taken:.0f} جيجا بسبب تحايل سابق")
            except: pass
            return
        except: await update.message.reply_text("اكتب صح: اشحن [ايدي] [جيجا]"); return
    if is_owner(uid) and txt.startswith("تقرير"):
        con=db(); total=con.execute("SELECT SUM(giga) FROM logs WHERE action LIKE 'buy%'").fetchone()[0] or 0
        frauds=con.execute("SELECT COUNT(*) FROM fraud WHERE time>?", (time.time()-86400,)).fetchone()[0]
        users_c=con.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        con.close()
        await update.message.reply_text(f"📊 تقرير:\nجيجا اتباعت: {total:.0f}\nمحاولات غش النهاردة: {frauds}\nعدد المستخدمين: {users_c}\nالسعر: {get_price()} ج"); return

    if txt.startswith("قبول") or txt.startswith("رفض"):
        sec=is_manager(uid)
        if sec:
            try:
                target=int(txt.split()[1]); action="accepted" if txt.startswith("قبول") else "rejected"
                con=db(); con.execute("UPDATE line_orders SET status=? WHERE user_id=?", (action, target)); con.commit(); con.close()
                await update.message.reply_text(f"✅ عملت {action} لـ {target} كمدير {sec}")
                try: await context.bot.send_message(target, f"{'✅ طلب خطك اتقبل!' if action=='accepted' else '❌ طلب خطك اترفض'}")
                except: pass
                return
            except: pass
    if txt.startswith("تأكيد"):
        sec=is_manager(uid)
        if sec=="charge":
            try:
                _,target,giga=txt.split(); target=int(target); giga=float(giga)
                real_add, taken = await apply_charge(target, giga, giga*get_price())
                await update.message.reply_text(f"✅ أكدت شحن {target}: {giga} جيجا - خصم عقوبة {taken:.0f} - وصله {real_add:.0f}")
                try: await context.bot.send_message(target, f"✅ شحنك اتأكد! وصلك {real_add:.0f} جيجا")
                except: pass
                return
            except: pass

    if txt.startswith("الاسم:"):
        con=db(); con.execute("INSERT INTO line_orders VALUES (NULL,?,?,?,?)", (uid, txt[:500], "pending", time.time())); con.commit()
        mgrs=con.execute("SELECT user_id FROM managers WHERE section='lines'").fetchall(); con.close()
        if mgrs:
            for (m,) in mgrs:
                try: await context.bot.send_message(m, f"📝 طلب خط جديد من {uid}\n{txt}\n\nللقبول: قبول {uid}\nللرفض: رفض {uid}")
                except: pass
            await update.message.reply_text("✅ طلبك راح لمدير الخطوط، هيرد عليك قريب", reply_markup=main_kb(uid))
        else:
            await update.message.reply_text("✅ طلبك اتقبل تلقائي! هنكلمك للتفعيل خلال 24 ساعة", reply_markup=main_kb(uid))
        return

    if txt.lower() in ["نت مجاني","مجاني","free","free net"]:
        reasons=check_fraud(uid, "free_try")
        if not reasons: reasons=["محاولة نت مجاني"]
        await punish(uid, reasons, context); return

    await update.message.reply_text("تمام، رسالتك وصلت لمدير القسم 👌", reply_markup=main_kb(uid))

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid=update.effective_user.id
    await update.message.reply_text("📸 وصلت الصورة! مدير الشحن هيراجعها ويأكد الشحنة.\nلو الصورة مزورة او قديمة هيتخصم منك 5 جيجا عقوبة.")
    con=db(); mgrs=con.execute("SELECT user_id FROM managers WHERE section='charge'").fetchall(); con.close()
    for (m,) in mgrs:
        try: await context.bot.send_message(m, f"📸 صورة شحن من {uid} - راجعها\nللتأكيد اكتب: تأكيد {uid} 33")
        except: pass

async def daily_report(app):
    while True:
        await asyncio.sleep(86400)
        con=db(); total=con.execute("SELECT SUM(giga) FROM logs WHERE action LIKE 'buy%'").fetchone()[0] or 0
        frauds=con.execute("SELECT COUNT(*) FROM fraud WHERE time>?", (time.time()-86400,)).fetchone()[0]
        con.close()
        try: await app.bot.send_message(OWNER_ID, f"📊 تقرير اليوم:\nجيجا اتباعت: {total:.0f}\nمحاولات غش: {frauds}\nالسعر: {get_price()} ج")
        except: pass

async def post_init(app):
    asyncio.create_task(consumption_loop(app))
    asyncio.create_task(daily_report(app))

def main():
    if not TOKEN:
        print("❌ حط BOT_TOKEN في Environment Variables")
        return
    threading.Thread(target=run_flask, daemon=True).start()
    db()
    app=Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(handle_cb))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.post_init=post_init
    print(f"Bot شغال - OWNER {OWNER_TAG} {OWNER_ID} - Channel {CHANNEL}")
    app.run_polling()

if __name__=="__main__":
    main()
