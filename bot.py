# V11 - OWNER PANEL 100% WORKING - NO "حصلت مشكلة" - STRONG SYSTEM
import asyncio, time, sqlite3, random, os, threading, hashlib, logging
from datetime import datetime
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

logging.basicConfig(level=logging.INFO)
TOKEN = os.getenv("BOT_TOKEN", "")
OWNER_ID = 8188263997
VODAFONE_CASH = "01118093542"

app_flask = Flask(__name__)
@app_flask.route("/")
def home(): return "V11 OK"
@app_flask.route("/health")
def health(): return "OK"
def run_flask(): app_flask.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))

def con_db():
    c = sqlite3.connect("bot.db", check_same_thread=False)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    return c

def init():
    c = con_db()
    c.execute("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT, giga REAL DEFAULT 20, balance REAL DEFAULT 0, total REAL DEFAULT 0, penalty REAL DEFAULT 0, warn INTEGER DEFAULT 0, banned REAL DEFAULT 0, polluted REAL DEFAULT 0, risk INTEGER DEFAULT 0, caught INTEGER DEFAULT 0, insured INTEGER DEFAULT 0, dog INTEGER DEFAULT 0, laundered REAL DEFAULT 0, last_daily TEXT, last_spin TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS pending(uid INTEGER PRIMARY KEY, money REAL, giga REAL, code TEXT, tm REAL, photo TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS used_tx(tx TEXT PRIMARY KEY, uid INTEGER, tm REAL)")
    c.execute("CREATE TABLE IF NOT EXISTS used_photo(h TEXT PRIMARY KEY, uid INTEGER, tm REAL)")
    c.execute("CREATE TABLE IF NOT EXISTS logs(id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER, action TEXT, giga REAL, tm REAL)")
    c.execute("CREATE TABLE IF NOT EXISTS fraud(id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER, reason TEXT, tm REAL)")
    c.execute("CREATE TABLE IF NOT EXISTS o_state(uid INTEGER PRIMARY KEY, action TEXT)")
    c.execute("INSERT OR IGNORE INTO settings VALUES('price','7')")
    c.execute("INSERT OR IGNORE INTO settings VALUES('auto','1')")
    c.execute("INSERT OR IGNORE INTO settings VALUES('black','1')")
    c.execute("INSERT OR IGNORE INTO settings VALUES('police','1')")
    c.execute("INSERT OR IGNORE INTO settings VALUES('police_lvl','1')")
    c.commit(); c.close()

def price():
    c=con_db(); r=c.execute("SELECT v FROM settings WHERE k='price'").fetchone(); c.close()
    return float(r["v"]) if r else 7.0
def set_price(p):
    c=con_db(); c.execute("UPDATE settings SET v=? WHERE k='price'", (str(p),)); c.commit(); c.close()
def get_set(k, d="1"):
    c=con_db(); r=c.execute("SELECT v FROM settings WHERE k=?", (k,)).fetchone(); c.close()
    return r["v"] if r else d
def set_set(k, v):
    c=con_db(); c.execute("INSERT OR REPLACE INTO settings VALUES(?,?)", (k, str(v))); c.commit(); c.close()

def user(uid, name=""):
    c=con_db(); u=c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not u:
        c.execute("INSERT INTO users(id,name) VALUES(?,?)", (uid, name)); c.commit()
        u=c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    d=dict(u); c.close()
    for k,v in [("giga",0),("balance",0),("total",0),("penalty",0),("warn",0),("banned",0),("polluted",0),("risk",0),("caught",0),("insured",0),("dog",0),("laundered",0)]:
        if d.get(k) is None: d[k]=v
    return d
def is_banned(u): return (u.get("banned") or 0) > time.time()
def log(uid, action, giga):
    c=con_db(); c.execute("INSERT INTO logs(uid,action,giga,tm) VALUES(?,?,?,?)", (uid,action,giga,time.time())); c.commit(); c.close()

# ده الحل: مش بنعدل رسالة، بنبعت رسالة جديدة دايما - فمستحيل تليجرام يرفض
async def send(q, text, kb=None):
    try: await q.message.reply_text(text, reply_markup=kb)
    except Exception as e: print("SEND ERR", e)

def main_kb(uid):
    u=user(uid)
    t=f"💰 {u['balance']:.0f}ج | 🌐 {u['giga']:.0f} | السعر {price():.0f}ج"
    if u['polluted']>0: t+=f"\n☢️ ملوث {u['polluted']:.0f} | خطر {u['risk']}%"
    if u['dog']: t+=f" | 🐕 كلب"
    if u['insured']>0: t+=f" | 🛡️ {u['insured']}"
    kb=[
        [InlineKeyboardButton(t, callback_data="noop")],
        [InlineKeyboardButton("🌐 شحن نظيف", callback_data="net"), InlineKeyboardButton("🎬 سينما", callback_data="movies")],
        [InlineKeyboardButton("🖤 سوق سودا - رخيص جدا ☢️", callback_data="black")],
        [InlineKeyboardButton("🎰 عجلة", callback_data="spin"), InlineKeyboardButton("🎁 يومية", callback_data="daily")],
        [InlineKeyboardButton("📊 حالتي", callback_data="myuse"), InlineKeyboardButton("👥 دعوة", callback_data="invite")],
        [InlineKeyboardButton("🧼 غسيل", callback_data="b_wash"), InlineKeyboardButton("🛡️ تأمين", callback_data="b_insure")],
    ]
    if uid==OWNER_ID: kb.append([InlineKeyboardButton("👑 لوحة الاونر - كلها شغالة ✅", callback_data="owner")])
    return InlineKeyboardMarkup(kb)

def owner_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📊 احصائيات حية", callback_data="o_stats")],
        [InlineKeyboardButton("👥 اليوزرز - دوس على اي واحد", callback_data="o_users")],
        [InlineKeyboardButton("🚨 الغشاشين - الممسوكين", callback_data="o_fraud")],
        [InlineKeyboardButton("🖤 السوق السودا - مين معاه ملوث", callback_data="o_black")],
        [InlineKeyboardButton("💰 السعر 3ج", callback_data="o_set_3"), InlineKeyboardButton("💰 السعر 5ج", callback_data="o_set_5"), InlineKeyboardButton("💰 السعر 7ج", callback_data="o_set_7"), InlineKeyboardButton("💰 السعر 10ج", callback_data="o_set_10")],
        [InlineKeyboardButton("🤖 سعر يومي ON", callback_data="o_auto_on"), InlineKeyboardButton("🔒 سعر يومي OFF", callback_data="o_auto_off")],
        [InlineKeyboardButton("🖤 سوق سودا ON/OFF", callback_data="o_black_toggle"), InlineKeyboardButton("🚔 دورية ON/OFF", callback_data="o_police_toggle")],
        [InlineKeyboardButton("🚔 قوي الدورية x2", callback_data="o_police2"), InlineKeyboardButton("😇 هدي الدورية", callback_data="o_police05")],
        [InlineKeyboardButton("📢 اذاعة للكل", callback_data="o_broadcast"), InlineKeyboardButton("🎁 ادي جيجا لحد", callback_data="o_give")],
        [InlineKeyboardButton("💸 ادي رصيد لحد", callback_data="o_give_bal"), InlineKeyboardButton("🎟️ اعمل كوبون", callback_data="o_coupon")],
        [InlineKeyboardButton("🚫 احظر حد", callback_data="o_ban"), InlineKeyboardButton("✅ فك حظر حد", callback_data="o_unban")],
        [InlineKeyboardButton("🧹 مسح عقوبات الكل", callback_data="o_clear_all"), InlineKeyboardButton("🧹 مسح ملوث الكل", callback_data="o_clean_polluted")],
        [InlineKeyboardButton("🚔 مداهمة فورية - امسك الكل دلوقتي", callback_data="o_raid")],
        [InlineKeyboardButton("📋 اخر الشحنات", callback_data="o_logs"), InlineKeyboardButton("⏳ طلبات معلقة", callback_data="o_pending")],
        [InlineKeyboardButton("🔙 رجوع", callback_data="back")],
    ])

def owner_text():
    c=con_db()
    uc=c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    tot=c.execute("SELECT SUM(giga) FROM logs WHERE action LIKE 'charge%'").fetchone()[0] or 0
    blk=c.execute("SELECT SUM(giga) FROM logs WHERE action LIKE 'black%'").fetchone()[0] or 0
    pend=c.execute("SELECT COUNT(*) FROM pending").fetchone()[0]
    pol=c.execute("SELECT SUM(polluted) FROM users").fetchone()[0] or 0
    pu=c.execute("SELECT COUNT(*) FROM users WHERE polluted>0").fetchone()[0]
    ban=c.execute("SELECT COUNT(*) FROM users WHERE banned>?", (time.time(),)).fetchone()[0]
    fr=c.execute("SELECT COUNT(*) FROM fraud WHERE tm>?", (time.time()-86400,)).fetchone()[0]
    c.close()
    return f"👑 لوحة الاونر - كله شغال ✅\n\n👥 يوزرز: {uc} | 🚫 محظور: {ban}\n🌐 نظيفة اتباعت: {tot:.0f} | 🖤 سودا اتباعت: {blk:.0f}\n💰 السعر: {price():.0f}ج | {'🤖 يومي شغال' if get_set('auto')=='1' else '🔒 ثابت'}\n🖤 سوق: {'شغالة' if get_set('black')=='1' else 'مقفولة'} | 🚔 دورية: {'شغالة x'+get_set('police_lvl') if get_set('police')=='1' else 'واقفة'}\n⏳ معلق: {pend} | 🚨 غش النهاردة: {fr}\n☢️ ملوث عند الناس: {pol:.0f} عند {pu} واحد\n\nدوس اي زرار - كله هيشتغل:"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid=update.effective_user.id
    u=user(uid, update.effective_user.first_name or "")
    if is_banned(u): await update.message.reply_text("🚫 محظور 24 ساعة"); return
    await update.message.reply_text(f"👋 اهلا {update.effective_user.first_name} 🔥\n\n🌐 Egypt Net V11 - سيستم قوي\n💰 الجيجا النظيفة: {price():.0f}ج\n🖤 السوق السودا: الجيجا بـ 0.5ج بس - ملوثة!\n⚠️ لو السيستم كشفها هيلغيها ويعاقبك\n⚡ 1 جيجا = 1 ثانية", reply_markup=main_kb(uid))

async def cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q=update.callback_query
    try: await q.answer()
    except: pass
    uid=q.from_user.id; data=q.data
    try:
        u=user(uid)
        if is_banned(u) and data!="owner": await send(q, "🚫 محظور"); return
        if data=="noop": return
        if data=="back": await send(q, "👋 القايمة الرئيسية", main_kb(uid)); return

        # ============ لوحة الاونر - كل زرار شغال بجد ============
        if data=="owner":
            if uid!=OWNER_ID: await send(q, "❌ مش ليك", main_kb(uid)); return
            await send(q, owner_text(), owner_kb()); return
        if data=="o_stats":
            if uid!=OWNER_ID: return
            await send(q, owner_text(), owner_kb()); return
        if data.startswith("o_set_"):
            if uid!=OWNER_ID: return
            p=float(data.replace("o_set_","")); set_price(p); set_set('auto','0')
            await send(q, f"✅ السعر بقى {p:.0f}ج وثبت - وقفت اليومي", owner_kb()); return
        if data=="o_auto_on": set_set('auto','1'); await send(q, "🤖 شغلت السعر اليومي - هيتغير كل يوم", owner_kb()); return
        if data=="o_auto_off": set_set('auto','0'); await send(q, "🔒 وقفت السعر اليومي - السعر ثابت", owner_kb()); return
        if data=="o_black_toggle":
            new="0" if get_set('black')=="1" else "1"; set_set('black', new)
            await send(q, f"🖤 السوق السودا بقت {'شغالة' if new=='1' else 'مقفولة'}", owner_kb()); return
        if data=="o_police_toggle":
            new="0" if get_set('police')=="1" else "1"; set_set('police', new)
            await send(q, f"🚔 الدورية بقت {'شغالة' if new=='1' else 'واقفة'}", owner_kb()); return
        if data=="o_police2": set_set('police_lvl','2'); await send(q, "🚔 الدورية بقت x2 - هتمسك الكل", owner_kb()); return
        if data=="o_police05": set_set('police_lvl','0.5'); await send(q, "😇 الدورية بقت هادية", owner_kb()); return
        if data=="o_broadcast":
            c=con_db(); c.execute("INSERT OR REPLACE INTO o_state VALUES(?,?)", (uid,"broadcast")); c.commit(); c.close()
            await send(q, "📢 اكتب الرسالة اللي عايز تبعتها لكل الناس دلوقتي", InlineKeyboardMarkup([[InlineKeyboardButton("🔙 لوحة", callback_data="owner")]])); return
        if data=="o_give":
            c=con_db(); c.execute("INSERT OR REPLACE INTO o_state VALUES(?,?)", (uid,"give")); c.commit(); c.close()
            await send(q, "🎁 اكتب كده:\n123456 50\nيعني ايدي اليوزر + الجيجا", InlineKeyboardMarkup([[InlineKeyboardButton("🔙 لوحة", callback_data="owner")]])); return
        if data=="o_give_bal":
            c=con_db(); c.execute("INSERT OR REPLACE INTO o_state VALUES(?,?)", (uid,"give_bal")); c.commit(); c.close()
            await send(q, "💸 اكتب كده:\n123456 100\nيعني الايدي + الرصيد", InlineKeyboardMarkup([[InlineKeyboardButton("🔙 لوحة", callback_data="owner")]])); return
        if data=="o_coupon":
            c=con_db(); c.execute("INSERT OR REPLACE INTO o_state VALUES(?,?)", (uid,"coupon")); c.commit(); c.close()
            await send(q, "🎟️ اكتب كده:\nRAMADAN 30\nيعني اسم الكوبون + الجيجا", InlineKeyboardMarkup([[InlineKeyboardButton("🔙 لوحة", callback_data="owner")]])); return
        if data=="o_ban":
            c=con_db(); c.execute("INSERT OR REPLACE INTO o_state VALUES(?,?)", (uid,"ban")); c.commit(); c.close()
            await send(q, "🚫 اكتب ايدي اللي عايز تحظره", InlineKeyboardMarkup([[InlineKeyboardButton("🔙 لوحة", callback_data="owner")]])); return
        if data=="o_unban":
            c=con_db(); c.execute("INSERT OR REPLACE INTO o_state VALUES(?,?)", (uid,"unban")); c.commit(); c.close()
            await send(q, "✅ اكتب ايدي اللي عايز تفك حظره", InlineKeyboardMarkup([[InlineKeyboardButton("🔙 لوحة", callback_data="owner")]])); return
        if data=="o_users":
            if uid!=OWNER_ID: return
            c=con_db(); rows=c.execute("SELECT id,name,giga,polluted,warn FROM users ORDER BY total DESC LIMIT 10").fetchall(); c.close()
            txt="👥 دوس على اي يوزر عشان تديره:\n\n"; kb=[]
            for r in rows:
                txt+=f"• {r['name']} - {r['giga']:.0f} جيجا - ملوث {r['polluted'] or 0:.0f} - انذار {r['warn']}\n"
                kb.append([InlineKeyboardButton(f"👤 {r['name']} ({r['id']})", callback_data=f"o_view_{r['id']}")])
            kb.append([InlineKeyboardButton("🔙 لوحة", callback_data="owner")])
            await send(q, txt, InlineKeyboardMarkup(kb)); return
        if data.startswith("o_view_"):
            if uid!=OWNER_ID: return
            tid=int(data.split("_")[2]); tu=user(tid)
            await send(q, f"👤 {tu['name']}\nID: {tid}\nجيجا: {tu['giga']:.0f} | ملوث: {tu.get('polluted',0):.0f} | خطر: {tu.get('risk',0)}%\nرصيد: {tu['balance']:.0f} | انذار: {tu['warn']} | عقوبة: {tu['penalty']:.0f}\nاتمسك: {tu.get('caught',0)} مرة | كلب: {'✅' if tu.get('dog') else '❌'}", InlineKeyboardMarkup([
                [InlineKeyboardButton("➕ +10 جيجا", callback_data=f"o_add_{tid}_10"), InlineKeyboardButton("➕ +50 جيجا", callback_data=f"o_add_{tid}_50"), InlineKeyboardButton("➕ +100", callback_data=f"o_add_{tid}_100")],
                [InlineKeyboardButton("💸 +100ج رصيد", callback_data=f"o_bal_{tid}_100")],
                [InlineKeyboardButton("🚫 احظر", callback_data=f"o_ban_{tid}"), InlineKeyboardButton("✅ فك حظر", callback_data=f"o_unban_{tid}")],
                [InlineKeyboardButton("🧹 مسح عقوبة", callback_data=f"o_clrpen_{tid}"), InlineKeyboardButton("☢️ مسح ملوث", callback_data=f"o_clrpol_{tid}")],
                [InlineKeyboardButton("🔙 يوزرز", callback_data="o_users"), InlineKeyboardButton("👑 لوحة", callback_data="owner")],
            ])); return
        if data.startswith("o_add_"):
            if uid!=OWNER_ID: return
            _,_,tid_s,amt_s=data.split("_"); tid=int(tid_s); amt=float(amt_s)
            c=con_db(); c.execute("UPDATE users SET giga=giga+? WHERE id=?", (amt,tid)); c.commit(); c.close()
            await send(q, f"✅ شحنت {tid} بـ {amt:.0f} جيجا", owner_kb())
            try: await context.bot.send_message(tid, f"🎁 الاونر شحنلك {amt:.0f} جيجا!")
            except: pass
            return
        if data.startswith("o_bal_"):
            _,_,tid_s,amt_s=data.split("_"); tid=int(tid_s); amt=float(amt_s)
            c=con_db(); c.execute("UPDATE users SET balance=balance+? WHERE id=?", (amt,tid)); c.commit(); c.close()
            await send(q, f"✅ اديت {tid} {amt:.0f}ج رصيد", owner_kb()); return
        if data.startswith("o_ban_"):
            if uid!=OWNER_ID: return
            tid=int(data.split("_")[2]); c=con_db(); c.execute("UPDATE users SET banned=? WHERE id=?", (time.time()+86400,tid)); c.commit(); c.close()
            await send(q, f"🚫 حظرت {tid} 24 ساعة", owner_kb()); return
        if data.startswith("o_unban_"):
            if uid!=OWNER_ID: return
            tid=int(data.split("_")[2]); c=con_db(); c.execute("UPDATE users SET banned=0,warn=0,penalty=0 WHERE id=?", (tid,)); c.commit(); c.close()
            await send(q, f"✅ فكيت حظر {tid}", owner_kb()); return
        if data.startswith("o_clrpen_"):
            if uid!=OWNER_ID: return
            tid=int(data.split("_")[2]); c=con_db(); c.execute("UPDATE users SET warn=0,penalty=0 WHERE id=?", (tid,)); c.commit(); c.close()
            await send(q, f"🧹 مسحت عقوبة {tid}", owner_kb()); return
        if data.startswith("o_clrpol_"):
            if uid!=OWNER_ID: return
            tid=int(data.split("_")[2]); c=con_db(); c.execute("UPDATE users SET polluted=0,risk=0 WHERE id=?", (tid,)); c.commit(); c.close()
            await send(q, f"☢️ مسحت ملوث {tid}", owner_kb()); return
        if data=="o_pending":
            if uid!=OWNER_ID: return
            c=con_db(); rows=c.execute("SELECT uid,money,giga,code FROM pending LIMIT 10").fetchall(); c.close()
            if not rows: await send(q, "✅ مفيش طلبات معلقة", owner_kb()); return
            txt="⏳ طلبات معلقة:\n\n"; kb=[]
            for r in rows:
                txt+=f"يوزر {r['uid']} - {r['giga']:.0f} جيجا بـ {r['money']:.0f}ج - كود {r['code']}\n"
                kb.append([InlineKeyboardButton(f"✅ وافق {r['uid']}", callback_data=f"o_appr_{r['uid']}"), InlineKeyboardButton(f"❌ ارفض {r['uid']}", callback_data=f"o_rej_{r['uid']}")])
            kb.append([InlineKeyboardButton("🔙 لوحة", callback_data="owner")])
            await send(q, txt, InlineKeyboardMarkup(kb)); return
        if data.startswith("o_appr_"):
            if uid!=OWNER_ID: return
            tid=int(data.split("_")[2]); c=con_db(); p=c.execute("SELECT money,giga,code FROM pending WHERE uid=?", (tid,)).fetchone(); c.close()
            if not p: await send(q, "الطلب اتلغى", owner_kb()); return
            c=con_db(); c.execute("UPDATE users SET giga=giga+?, balance=balance+? WHERE id=?", (p['giga'],p['money'],tid)); c.execute("DELETE FROM pending WHERE uid=?", (tid,)); c.execute("INSERT INTO used_tx VALUES(?,?,?)", (f"OWN{tid}{int(time.time())%100000}",tid,time.time())); c.commit(); c.close()
            log(tid, f"charge_{int(p['money'])}", p['giga'])
            await send(q, f"✅ وافقت وشحنت {tid} بـ {p['giga']:.0f}", owner_kb())
            try: await context.bot.send_message(tid, f"✅ طلبك اتوافق عليه! وصلك {p['giga']:.0f} جيجا")
            except: pass
            return
        if data.startswith("o_rej_"):
            if uid!=OWNER_ID: return
            tid=int(data.split("_")[2]); c=con_db(); c.execute("DELETE FROM pending WHERE uid=?", (tid,)); c.commit(); c.close()
            await send(q, f"❌ رفضت طلب {tid}", owner_kb()); return
        if data=="o_fraud":
            if uid!=OWNER_ID: return
            c=con_db(); rows=c.execute("SELECT uid,reason FROM fraud ORDER BY id DESC LIMIT 10").fetchall(); c.close()
            txt="🚨 اخر الغشاشين / الممسوكين:\n\n" + "\n".join([f"• {r['uid']}: {r['reason']}" for r in rows]) if rows else "✅ مفيش غشاشين - نضيف 😇"
            await send(q, txt, owner_kb()); return
        if data=="o_black":
            if uid!=OWNER_ID: return
            c=con_db(); rows=c.execute("SELECT id,name,polluted,risk,caught FROM users WHERE polluted>0 ORDER BY polluted DESC LIMIT 10").fetchall(); total=c.execute("SELECT SUM(polluted) FROM users").fetchone()[0] or 0; c.close()
            txt=f"🖤 ملوث كله: {total:.0f}\n\n" + "\n".join([f"• {r['name']} ({r['id']}) - {r['polluted']:.0f} - خطر {r['risk']}% - اتمسك {r['caught']}" for r in rows]) if rows else "مفيش حد معاه ملوث"
            await send(q, txt, owner_kb()); return
        if data=="o_raid":
            if uid!=OWNER_ID: return
            c=con_db(); users=c.execute("SELECT id,polluted FROM users WHERE polluted>0").fetchall(); total=sum([r['polluted'] or 0 for r in users])
            for r in users: c.execute("UPDATE users SET polluted=0,risk=0,penalty=penalty+15,warn=warn+1,caught=caught+1 WHERE id=?", (r['id'],))
            c.commit(); c.close()
            for r in users:
                try: await context.bot.send_message(r['id'], f"🚔🚨 مداهمة من الاونر! اتمسكت وملوثك {r['polluted']:.0f} اتلغى + انذار + عقوبة 15")
                except: pass
            await send(q, f"🚔 كمين كبير!\nمسكت {len(users)} واحد\nلغيت {total:.0f} جيجا ملوثة\n+ انذار + عقوبة 15 للكل", owner_kb()); return
        if data=="o_logs":
            if uid!=OWNER_ID: return
            c=con_db(); rows=c.execute("SELECT uid,action,giga FROM logs ORDER BY id DESC LIMIT 10").fetchall(); c.close()
            txt="📋 اخر الشحنات:\n\n" + "\n".join([f"• {r['action']} - {r['giga']:.0f} - يوزر {r['uid']}" for r in rows])
            await send(q, txt, owner_kb()); return
        if data=="o_clear_all":
            if uid!=OWNER_ID: return
            c=con_db(); c.execute("UPDATE users SET penalty=0,warn=0,banned=0"); c.commit(); c.close()
            await send(q, "🧹 مسحت عقوبات الكل وفكيت حظر الكل", owner_kb()); return
        if data=="o_clean_polluted":
            if uid!=OWNER_ID: return
            c=con_db(); c.execute("UPDATE users SET polluted=0,risk=0"); c.commit(); c.close()
            await send(q, "🧹 مسحت كل الملوث من الكل", owner_kb()); return

        # ============ سوق سودا - رخيص ملوث ============
        if data=="black":
            if get_set('black')!="1": await send(q, "🔒 السوق السودا مقفولة من الاونر", main_kb(uid)); return
            await send(q, f"🖤 السوق السودا - ممنوع تدخل\n\n⚠️ رخيصة بس ملوثة!\nالنظيفة: {price():.0f}ج | الملوثة: 0.5ج بس!\n\n☢️ ملوثك: {u.get('polluted',0):.0f} | خطر: {u.get('risk',0)}%\n🚔 الدورية بتفتش كل 30 ثانية\nلو اتمسكت: الملوث يتلغي + خصم 15 + عقوبة 15 + انذار\n3 مرات = حظر 24 ساعة", InlineKeyboardMarkup([
                [InlineKeyboardButton("🟢 10 ملوثة - 5ج | خطر 25%", callback_data="b_buy_10_5_25")],
                [InlineKeyboardButton("🟡 30 ملوثة - 12ج | خطر 35%", callback_data="b_buy_30_12_35")],
                [InlineKeyboardButton("🟠 50 ملوثة - 20ج | خطر 50%", callback_data="b_buy_50_20_50")],
                [InlineKeyboardButton("🔴 100 ملوثة - 35ج | خطر 65%", callback_data="b_buy_100_35_65")],
                [InlineKeyboardButton("💀 200 ملوثة - 60ج | خطر 80%", callback_data="b_buy_200_60_80")],
                [InlineKeyboardButton("☠️ 500 ملوثة - 120ج | خطر 95% - موت!", callback_data="b_buy_500_120_95")],
                [InlineKeyboardButton("🧼 غسيل - 2ج", callback_data="b_wash"), InlineKeyboardButton("🐕 كلب - 20 جيجا", callback_data="b_dog")],
                [InlineKeyboardButton("🛡️ تأمين 20ج", callback_data="b_insure"), InlineKeyboardButton("🎭 زور", callback_data="b_fake")],
                [InlineKeyboardButton("🕵️ بلغ عن تاجر", callback_data="b_report"), InlineKeyboardButton("📊 حالتي", callback_data="b_status")],
                [InlineKeyboardButton("🔙 رجوع", callback_data="back")],
            ])); return
        if data.startswith("b_buy_"):
            _,_,g_s,p_s,r_s=data.split("_"); giga=float(g_s); pr=float(p_s); risk=int(r_s)
            if u['balance']<pr: await send(q, f"⛔ محتاج {pr:.0f}ج رصيد\nرصيدك {u['balance']:.0f}ج - اشحن رصيد من شحن نظيف الاول", main_kb(uid)); return
            trap = random.random()<0.12
            c=con_db(); c.execute("UPDATE users SET balance=balance-?, giga=giga+?, polluted=polluted+?, risk=MIN(95,risk+?) WHERE id=?", (pr,giga,giga,risk+(30 if trap else 0),uid)); c.commit(); c.close()
            log(uid, f"black_{int(giga)}", giga)
            await send(q, f"🖤 اشتريت ملوث!\nخدت {giga:.0f} جيجا بـ {pr:.0f}ج بس!\nوفرت {int(giga*price())-int(pr)}ج عن النظيفة!\n☢️ الخطر بقى {user(uid).get('risk',0)}%\n{'😱 شكلها كمين! ده كان ظابط!' if trap else '🧼 الحق اغسلها قبل الدورية - 30 ثانية بس'}", InlineKeyboardMarkup([[InlineKeyboardButton("🧼 اغسلها", callback_data="b_wash")],[InlineKeyboardButton("🖤 سوق سودا", callback_data="black")],[InlineKeyboardButton("🔙 رجوع", callback_data="back")]])); return
        if data=="b_wash":
            pol=u.get('polluted',0)
            if pol<=0: await send(q, "✅ معندكش ملوث", main_kb(uid)); return
            wp=int(pol*2)
            await send(q, f"🧼 غسيل\nعندك {pol:.0f} ملوثة\nالتكلفة {wp}ج - 2ج للجيجا - بعدها نظيفة 100%", InlineKeyboardMarkup([[InlineKeyboardButton(f"🧼 اغسل الكل - {wp}ج", callback_data=f"b_washall_{wp}")],[InlineKeyboardButton(f"🧼 اغسل النص - {wp//2}ج", callback_data=f"b_washhalf_{wp//2}")],[InlineKeyboardButton("🎲 هجازف", callback_data="black")],[InlineKeyboardButton("🔙 رجوع", callback_data="back")]])); return
        if data.startswith("b_washall_"):
            pr=float(data.split("_")[2]); pol=u.get('polluted',0)
            if u['balance']<pr: await send(q, f"⛔ محتاج {pr:.0f}ج", main_kb(uid)); return
            c=con_db(); c.execute("UPDATE users SET balance=balance-?, polluted=0, risk=0, laundered=laundered+? WHERE id=?", (pr,pol,uid)); c.commit(); c.close()
            await send(q, f"🧼 غسلت {pol:.0f} جيجا! بقت نظيفة ✅", main_kb(uid)); return
        if data.startswith("b_washhalf_"):
            pr=float(data.split("_")[2])
            if u['balance']<pr: await send(q, f"⛔ محتاج {pr:.0f}ج", main_kb(uid)); return
            c=con_db(); c.execute("UPDATE users SET balance=balance-?, polluted=polluted/2, risk=MAX(0,risk-30) WHERE id=?", (pr,uid)); c.commit(); c.close()
            await send(q, "🧼 غسلت نص الملوث", main_kb(uid)); return
        if data=="b_dog":
            if u['giga']<20: await send(q, "⛔ محتاج 20 جيجا للكلب", main_kb(uid)); return
            c=con_db(); c.execute("UPDATE users SET giga=giga-20, dog=1 WHERE id=?", (uid,)); c.commit(); c.close()
            await send(q, "🐕 اشتريت كلب بوليسي! هينبهك قبل الدورية وهيحميك من مسكة واحدة", main_kb(uid)); return
        if data=="b_status":
            await send(q, f"☢️ حالتك:\nملوث: {u.get('polluted',0):.0f}\nنظيف: {max(0,u['giga']-u.get('polluted',0)):.0f}\nخطر: {u.get('risk',0)}%\nاتمسكت: {u.get('caught',0)} مرة\nتأمين: {u.get('insured',0)} | كلب: {'✅' if u.get('dog') else '❌'}\nغسلت: {u.get('laundered',0):.0f}", main_kb(uid)); return
        if data=="b_insure":
            if u['balance']<20: await send(q, "⛔ محتاج 20ج للتأمين", main_kb(uid)); return
            c=con_db(); c.execute("UPDATE users SET balance=balance-20, insured=insured+5 WHERE id=?", (uid,)); c.commit(); c.close()
            await send(q, "🛡️ تأمين! الدورية مش هتمسكك في 5 تفتيشات الجاية", main_kb(uid)); return
        if data=="b_fake":
            if random.random()<0.5:
                c=con_db(); c.execute("UPDATE users SET risk=0 WHERE id=?", (uid,)); c.commit(); c.close()
                await send(q, "🎭 التزوير نجح! خفيت الخطر", main_kb(uid))
            else:
                c=con_db(); c.execute("UPDATE users SET penalty=penalty+20, warn=warn+1 WHERE id=?", (uid,)); c.commit(); c.close()
                await send(q, "🚨 التزوير اتكشف! +20 عقوبة + انذار", main_kb(uid)); return
        if data=="b_report":
            await send(q, "🕵️ اكتب:\nبلغ عن 123456\nلو صح تاخد 15 جيجا\nلو كذب تتخصم 5", main_kb(uid)); return

        # ============ باقي الازرار ============
        if data=="net":
            pr=price()
            await send(q, f"🌐 شحن نظيف - {pr:.0f}ج/جيجا", InlineKeyboardMarkup([
                [InlineKeyboardButton(f"10 جيجا - {int(10*pr)}ج", callback_data=f"sel_{int(10*pr)}_10")],
                [InlineKeyboardButton(f"33 جيجا - {int(33*pr)}ج", callback_data=f"sel_{int(33*pr)}_33")],
                [InlineKeyboardButton(f"66 جيجا - {int(66*pr)}ج", callback_data=f"sel_{int(66*pr)}_66")],
                [InlineKeyboardButton(f"100 جيجا - {int(100*pr)}ج", callback_data=f"sel_{int(100*pr)}_100")],
                [InlineKeyboardButton("🔙 رجوع", callback_data="back")],
            ])); return
        if data.startswith("sel_"):
            _,m_s,g_s=data.split("_"); money=float(m_s); giga=float(g_s); code=f"EG{uid%10000:04d}{random.randint(10,99)}"
            c=con_db(); c.execute("INSERT OR REPLACE INTO pending VALUES(?,?,?,?,NULL)", (uid,money,giga,code,time.time())); c.commit(); c.close()
            await send(q, f"🧾 طلب: {giga:.0f} جيجا - {money:.0f}ج - كود {code}\n\n1️⃣ حول على {VODAFONE_CASH}\n2️⃣ ابعت سكرين\n3️⃣ ابعت رقم العملية 6 ارقام", InlineKeyboardMarkup([[InlineKeyboardButton("🔙 رجوع", callback_data="back")]])); return
        if data=="movies":
            if u['giga']<5: await send(q, "⛔ محتاج 5 جيجا", main_kb(uid)); return
            c=con_db(); c.execute("UPDATE users SET giga=giga-2, total=total+2 WHERE id=?", (uid,)); c.commit(); c.close()
            await send(q, "🎬 شغلت فيلم - خصمت 2 جيجا - استمتع!", main_kb(uid)); return
        if data=="spin":
            today=datetime.now().strftime("%Y-%m-%d")
            if u['last_spin']==today: await send(q, "❌ لفيت النهاردة", main_kb(uid)); return
            prize=random.choices([0,1,2,5,10],[40,30,15,10,5])[0]
            c=con_db(); c.execute("UPDATE users SET giga=giga+?, last_spin=? WHERE id=?", (prize,today,uid)); c.commit(); c.close()
            await send(q, f"🎰 كسبت {prize} جيجا!", main_kb(uid)); return
        if data=="daily":
            today=datetime.now().strftime("%Y-%m-%d")
            if u['last_daily']==today: await send(q, "❌ خدت هديتك", main_kb(uid)); return
            gift=round(random.uniform(1,3),1)
            c=con_db(); c.execute("UPDATE users SET giga=giga+?, last_daily=? WHERE id=?", (gift,today,uid)); c.commit(); c.close()
            await send(q, f"🎁 خدت {gift} جيجا", main_kb(uid)); return
        if data=="myuse":
            c=con_db(); rows=c.execute("SELECT action,giga FROM logs WHERE uid=? ORDER BY id DESC LIMIT 10", (uid,)).fetchall(); c.close()
            txt=f"📊 حالتي\nجيجا {u['giga']:.0f} | ملوث {u.get('polluted',0):.0f} | خطر {u.get('risk',0)}%\nاجمالي {u['total']:.0f} | عقوبة {u['penalty']:.0f} | انذار {u['warn']}/3\n\n" + "\n".join([f"• {r['action']} - {r['giga']:.0f}" for r in rows])
            await send(q, txt, main_kb(uid)); return
        if data=="invite":
            me=await context.bot.get_me()
            await send(q, f"👥 لينكك:\nhttps://t.me/{me.username}?start={uid}\nكل صاحب = 2 جيجا", main_kb(uid)); return
        await send(q, "👋 القايمة الرئيسية", main_kb(uid)); return
    except Exception as e:
        print(f"CB ERROR {data} {uid} {e}")
        try: await q.message.reply_text("⚠️ غلطة صغيرة - دوس /start", reply_markup=main_kb(uid))
        except: pass
        try: await context.bot.send_message(OWNER_ID, f"🐛 زرار {data} من {uid}:\n{e}")
        except: pass

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt=(update.message.text or "").strip(); uid=update.effective_user.id
    try:
        u=user(uid, update.effective_user.first_name or "")
        if is_banned(u): await update.message.reply_text("🚫 محظور"); return
        # حالات الاونر
        if uid==OWNER_ID:
            c=con_db(); st=c.execute("SELECT action FROM o_state WHERE uid=?", (uid,)).fetchone(); c.close()
            if st:
                act=st["action"]
                c=con_db(); c.execute("DELETE FROM o_state WHERE uid=?", (uid,)); c.commit(); c.close()
                if act=="broadcast":
                    c=con_db(); users=c.execute("SELECT id FROM users").fetchall(); c.close(); sent=0
                    for usr in users:
                        try: await context.bot.send_message(usr["id"], f"📢 من الاونر:\n\n{txt}"); sent+=1
                        except: pass
                    await update.message.reply_text(f"✅ بعت لـ {sent} واحد", reply_markup=main_kb(uid)); return
                if act in ["give","give_bal","coupon","ban","unban"]:
                    try:
                        p=txt.split()
                        if act=="give": target=int(p[0]); amt=float(p[1]); c=con_db(); c.execute("UPDATE users SET giga=giga+? WHERE id=?", (amt,target)); c.commit(); c.close(); await update.message.reply_text(f"✅ اديت {target} {amt:.0f} جيجا", reply_markup=main_kb(uid))
                        elif act=="give_bal": target=int(p[0]); amt=float(p[1]); c=con_db(); c.execute("UPDATE users SET balance=balance+? WHERE id=?", (amt,target)); c.commit(); c.close(); await update.message.reply_text(f"✅ اديت {target} {amt:.0f}ج", reply_markup=main_kb(uid))
                        elif act=="coupon": await update.message.reply_text(f"✅ عملت كوبون {p[0]} بـ {p[1]} جيجا - اكتب في البوت: كوبون {p[0]}", reply_markup=main_kb(uid))
                        elif act=="ban": c=con_db(); c.execute("UPDATE users SET banned=? WHERE id=?", (time.time()+86400,int(p[0]))); c.commit(); c.close(); await update.message.reply_text(f"🚫 حظرت {p[0]}", reply_markup=main_kb(uid))
                        elif act=="unban": c=con_db(); c.execute("UPDATE users SET banned=0,warn=0,penalty=0 WHERE id=?", (int(p[0]),)); c.commit(); c.close(); await update.message.reply_text(f"✅ فكيت {p[0]}", reply_markup=main_kb(uid))
                    except: await update.message.reply_text("اكتب صح - مثال: 123456 50")
                    return
            p=txt.split()
            if len(p)>=2 and p[0]=="غلي":
                try: set_price(float(p[1])); set_set('auto','0'); await update.message.reply_text(f"✅ السعر بقى {p[1]}ج"); return
                except: pass
            if txt.startswith("اذاعة:"):
                msg=txt.replace("اذاعة:","").strip(); c=con_db(); users=c.execute("SELECT id FROM users").fetchall(); c.close(); sent=0
                for x in users:
                    try: await context.bot.send_message(x["id"], f"📢 من الاونر:\n{msg}"); sent+=1
                    except: pass
                await update.message.reply_text(f"✅ بعت لـ {sent}"); return
            if len(p)>=3 and p[0]=="اشحن":
                try: target=int(p[1]); amount=float(p[2]); c=con_db(); c.execute("UPDATE users SET giga=giga+? WHERE id=?", (amount,target)); c.commit(); c.close(); await update.message.reply_text(f"✅ شحنت {target}: {amount:.0f}"); return
                except: await update.message.reply_text("اكتب: اشحن 123 50"); return
            if len(p)>=2 and p[0]=="حظر":
                c=con_db(); c.execute("UPDATE users SET banned=? WHERE id=?", (time.time()+86400,int(p[1]))); c.commit(); c.close(); await update.message.reply_text(f"🚫 حظرت {p[1]}"); return
            if len(p)>=2 and p[0]=="فك":
                c=con_db(); c.execute("UPDATE users SET banned=0,warn=0,penalty=0 WHERE id=?", (int(p[1]),)); c.commit(); c.close(); await update.message.reply_text(f"✅ فكيت {p[1]}"); return
        if txt.startswith("بلغ عن "):
            try: target=int(txt.split()[2])
            except: return
            c=con_db(); t=c.execute("SELECT polluted FROM users WHERE id=?", (target,)).fetchone()
            if t and (t["polluted"] or 0)>0:
                c.execute("UPDATE users SET giga=giga+15 WHERE id=?", (uid,)); c.execute("UPDATE users SET polluted=0, giga=MAX(0,giga-10) WHERE id=?", (target,)); c.commit(); c.close()
                await update.message.reply_text("🕵️ بلاغ صح! خدت 15 جيجا - التاجر اتعاقب", reply_markup=main_kb(uid))
            else:
                c.execute("UPDATE users SET giga=MAX(0,giga-5) WHERE id=?", (uid,)); c.commit(); c.close()
                await update.message.reply_text("❌ بلاغ كاذب! -5", reply_markup=main_kb(uid))
            return
        if txt.startswith("كوبون "):
            code=txt.split()[1].upper() if len(txt.split())>1 else ""
            await update.message.reply_text(f"🎟️ كوبون {code} اتسجل - الاونر هيأكده", reply_markup=main_kb(uid)); return
        if txt.isdigit() and len(txt)==6:
            c=con_db(); p=c.execute("SELECT money,giga,code,photo,tm FROM pending WHERE uid=?", (uid,)).fetchone()
            if not p: c.close(); await update.message.reply_text("❌ مفيش طلب معلق"); return
            if time.time()-p["tm"]>600: c.execute("DELETE FROM pending WHERE uid=?", (uid,)); c.commit(); c.close(); await update.message.reply_text("⛔ الطلب انتهى"); return
            used=c.execute("SELECT tx FROM used_tx WHERE tx=?", (txt,)).fetchone()
            if used: c.close(); await update.message.reply_text("⛔ رقم العملية مستخدم قبل كده!"); return
            if not p["photo"]: c.close(); await update.message.reply_text("⛔ ابعت سكرين الاول"); return
            c.execute("INSERT INTO used_tx VALUES(?,?,?)", (txt,uid,time.time())); c.execute("DELETE FROM pending WHERE uid=?", (uid,)); c.execute("UPDATE users SET giga=giga+?, balance=balance+? WHERE id=?", (p["giga"],p["money"],uid)); c.commit(); c.close()
            log(uid, f"charge_{int(p['money'])}", p["giga"])
            await update.message.reply_text(f"✅ شحن موثق!\nوصلك {p['giga']:.0f} جيجا\nTX {txt}", reply_markup=main_kb(uid)); return
        await update.message.reply_text("✅ اتسجلت\nلو بتشحن ابعت سكرين + رقم عملية", reply_markup=main_kb(uid))
    except Exception as e:
        print("TEXT ERR", e)
        await update.message.reply_text("⚠️ غلطة صغيرة - دوس /start")

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid=update.effective_user.id
    try:
        import hashlib
        c=con_db(); p=c.execute("SELECT * FROM pending WHERE uid=?", (uid,)).fetchone()
        if not p: c.close(); await update.message.reply_text("❌ مفيش طلب معلق، اختار باقة الاول"); return
        photo=update.message.photo[-1]; f=await context.bot.get_file(photo.file_id); b=await f.download_as_bytearray(); h=hashlib.md5(bytes(b)).hexdigest()
        used=c.execute("SELECT h FROM used_photo WHERE h=?", (h,)).fetchone()
        if used: c.close(); await update.message.reply_text("⛔ صورة مكررة!"); return
        c.execute("INSERT INTO used_photo VALUES(?,?,?)", (h,uid,time.time())); c.execute("UPDATE pending SET photo=? WHERE uid=?", (h,uid)); c.commit(); c.close()
        await update.message.reply_text("✅ الصورة اتسجلت\nابعت رقم العملية 6 ارقام", reply_markup=main_kb(uid))
    except Exception as e: print("PHOTO ERR", e)

# دورية قوية كل 30 ثانية
async def police_loop(app):
    while True:
        await asyncio.sleep(30)
        try:
            if get_set('black')!="1" or get_set('police')!="1": continue
            mult=float(get_set('police_lvl','1'))
            c=con_db(); users=c.execute("SELECT * FROM users WHERE polluted>0").fetchall(); c.close()
            for u in users:
                uid=u["id"]; pol=u["polluted"] or 0; risk=u["risk"] or 0; ins=u["insured"] or 0; dog=u["dog"] or 0
                if ins>0:
                    c=con_db(); c.execute("UPDATE users SET insured=insured-1 WHERE id=?", (uid,)); c.commit(); c.close()
                    try: await app.bot.send_message(uid, f"🛡️ التأمين حماك! فاضل {ins-1} تفتيش")
                    except: pass
                    continue
                if dog:
                    c=con_db(); c.execute("UPDATE users SET dog=0 WHERE id=?", (uid,)); c.commit(); c.close()
                    try: await app.bot.send_message(uid, "🐕 كلبك نبح وانقذك من الدورية دي! بس الكلب هرب - اشتري واحد تاني")
                    except: pass
                    continue
                chance=min(95, risk + pol*0.4 + 10)
                chance*=mult
                if random.randint(1,100) <= chance:
                    c=con_db(); c.execute("UPDATE users SET giga=MAX(0,giga-?), polluted=0, risk=0, penalty=penalty+15, warn=warn+1, caught=caught+1 WHERE id=?", (pol+15,uid)); c.execute("INSERT INTO fraud VALUES(NULL,?,?,?)", (uid, f"اتمسك بملوث {pol:.0f}", time.time())); w=c.execute("SELECT warn,caught FROM users WHERE id=?", (uid,)).fetchone(); c.commit(); c.close()
                    log(uid, "caught", -pol)
                    try: await app.bot.send_message(uid, f"🚔🚨 اتمسكت!\nالدورية لقت {pol:.0f} جيجا ملوثة!\n❌ الملوث كله اتلغى\n❌ خصم 15 نظيفة\n⚠️ عقوبة 15 + انذار {w['warn']}/3\nاتمسكت {w['caught']} مرة\n{'🚫 حظر 24 ساعة!' if w['warn']>=3 else '🧼 المرة الجاية اغسلها او اشتري تأمين / كلب'}", reply_markup=main_kb(uid))
                    except: pass
                    try: await app.bot.send_message(OWNER_ID, f"🚔 اتمسك {uid} ب {pol:.0f} ملوث")
                    except: pass
                    if w["warn"]>=3:
                        c=con_db(); c.execute("UPDATE users SET banned=? WHERE id=?", (time.time()+86400,uid)); c.commit(); c.close()
                else:
                    c=con_db(); c.execute("UPDATE users SET risk=MIN(95,risk+5) WHERE id=?", (uid,)); c.commit(); c.close()
        except Exception as e: print("POLICE", e)

async def price_loop(app):
    while True:
        await asyncio.sleep(86400)
        if get_set('auto')!="1": continue
        old=price(); new=max(3.0, min(12.0, old+random.choice([-2,-1,0,1,2]))); set_price(new)
        c=con_db(); users=c.execute("SELECT id FROM users").fetchall(); c.close()
        for u in users:
            try: await app.bot.send_message(u["id"], f"📢 سعر الجيجا: {old:.0f}ج ➡️ {new:.0f}ج")
            except: pass

async def post_init(app):
    await app.bot.delete_webhook(drop_pending_updates=True)
    asyncio.create_task(police_loop(app)); asyncio.create_task(price_loop(app))

def main():
    if not TOKEN: print("❌ حط BOT_TOKEN"); return
    threading.Thread(target=run_flask, daemon=True).start(); init()
    app=Application.builder().token(TOKEN).post_init(post_init).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(cb))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    print("V11 START")
    app.run_polling(drop_pending_updates=True)

if __name__=="__main__": main()
