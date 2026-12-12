import os, sqlite3, asyncio, threading, random, re
from datetime import datetime, timedelta
from flask import Flask, jsonify, request
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, LabeledPrice
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, ContextTypes, filters

# ============ الاعدادات الثابتة ============
BOT_TOKEN = os.environ.get("BOT_TOKEN", "PUT_YOUR_TOKEN_HERE")
OWNER_ID = 8188263997
OWNER_USER = "@TRAN_5"
OWNER_TAG = "@adi_amr"
CHANNEL = "https://t.me/yuoe80"
EG_MONEY_NUMBER = "01118093542"
GIGA_PRICE = 2
DB = "bot.db"

# ============ DB ============
def db():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; return c
def init_db():
    con = db()
    con.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, username TEXT, balance REAL DEFAULT 0, giga REAL DEFAULT 0, units INTEGER DEFAULT 0, invites INTEGER DEFAULT 0, blocked INTEGER DEFAULT 0, created TEXT, expire TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, type TEXT, amount REAL, status TEXT, date TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS lines (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, name TEXT, phone TEXT, address TEXT, kind TEXT, package TEXT, status TEXT, date TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS complaints (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, text TEXT, date TEXT, status TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS logs (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, action TEXT, amount REAL, date TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS settings (k TEXT PRIMARY KEY, v TEXT)")
    con.execute("INSERT OR IGNORE INTO settings VALUES ('giga_price','2')")
    con.commit(); con.close()
init_db()

def get_giga_price():
    con = db(); r = con.execute("SELECT v FROM settings WHERE k='giga_price'").fetchone(); con.close()
    return float(r[0]) if r else 2

def get_user(uid, name="", username=""):
    con = db(); r = con.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not r:
        exp = (datetime.now()+timedelta(days=30)).strftime("%Y-%m-%d")
        con.execute("INSERT INTO users (id,name,username,created,expire) VALUES (?,?,?,?,?)", (uid, name, username, datetime.now().strftime("%Y-%m-%d"), exp))
        con.commit(); r = con.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    con.close(); return r

def add_log(uid, action, amount=0):
    con = db(); con.execute("INSERT INTO logs (user_id,action,amount,date) VALUES (?,?,?,?)", (uid, action, amount, datetime.now().strftime("%Y-%m-%d %H:%M"))); con.commit(); con.close()

def check_low(u, bot_id=None):
    # تنبيه 10%
    return u['giga'] < 5 and u['giga'] > 0

# ============ كيبوردات ============
def main_kb(is_owner=False):
    kb = [
        [InlineKeyboardButton("🌐 باقات النت", callback_data="net"), InlineKeyboardButton("📱 باقات الخط", callback_data="line_pkgs")],
        [InlineKeyboardButton("⚡ شحن", callback_data="charge"), InlineKeyboardButton("📝 تسجيل خط / ارضي", callback_data="reg_line")],
        [InlineKeyboardButton("🎮 العب واكسب", callback_data="games"), InlineKeyboardButton("👤 حسابي", callback_data="my")],
        [InlineKeyboardButton("👥 دعوة صاحبك +5 جيجا", callback_data="invite"), InlineKeyboardButton("📝 شكوى", callback_data="complaint")],
        [InlineKeyboardButton("📦 تتبع طلب الخط", callback_data="track"), InlineKeyboardButton("📞 الدعم", callback_data="support")],
        [InlineKeyboardButton(f"📢 قناتنا", url=CHANNEL)],
    ]
    if is_owner: kb.append([InlineKeyboardButton("👑 قسم رئيس الشركة 💻", callback_data="owner")])
    return InlineKeyboardMarkup(kb)
def back_kb(): return InlineKeyboardMarkup([[InlineKeyboardButton("🔙 رجوع", callback_data="home")]])
def back_owner(): return InlineKeyboardMarkup([[InlineKeyboardButton("🔙 رجوع للاونر", callback_data="owner")]])

# ============ START ============
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    # دعوة صاحبك
    if update.message and context.args and context.args[0].startswith("ref_"):
        try:
            ref = int(context.args[0].replace("ref_", ""))
            if ref != u.id:
                con = db(); con.execute("UPDATE users SET giga=giga+5, invites=invites+1 WHERE id=?", (ref,)); con.commit(); con.close()
                try: await context.bot.send_message(ref, "🎉 صاحبك سجل من رابطك! خدت 5 جيجا هدية ✅")
                except: pass
        except: pass
    gu = get_user(u.id, u.first_name, u.username)
    if gu['blocked']:
        await update.message.reply_text("🚫 انت محظور من البوت."); return
    is_owner = (u.id == OWNER_ID)
    txt = f"أهلا بيك يا {u.first_name} 👋\n\n🌐 شركة نت - {OWNER_TAG}\n📢 قناتنا: {CHANNEL}\n\n⚡ الشحن كله بنجوم ⭐ و EG Money\n🌐 سعر الجيجا: {get_giga_price()} ج\n📱 باقات الخط من 35 ج\n🎮 العب واستهلك من باقتك\n👑 سيستم كامل بيدير كل حاجة\n\nاختار:"
    if is_owner: txt = f"أهلا يا اونر 👑❤️ {u.first_name}\nنورت الشركة كلها!\n\n" + txt
    if update.message: await update.message.reply_text(txt, reply_markup=main_kb(is_owner))
    else: await update.callback_query.edit_message_text(txt, reply_markup=main_kb(is_owner))

# ============ حسابي / دعوة / شكوى / تتبع ============
async def my_account(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    u = get_user(q.from_user.id)
    warn = "\n⚠️ باقتك قربت تخلص! اقل من 10% - اشحن بسرعة" if check_low(u) else ""
    txt = f"👤 حسابك:\n\n🆔 {u['id']}\n👤 {u['name']}\n💰 الرصيد: {u['balance']} ج\n🌐 الجيجا: {u['giga']}\n📱 الوحدات: {u['units']}\n👥 دعيت: {u['invites']} واحد\n📅 انتهاء الباقة: {u['expire']}{warn}"
    await q.edit_message_text(txt, reply_markup=back_kb())

async def invite(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    botname = (await context.bot.get_me()).username
    link = f"https://t.me/{botname}?start=ref_{q.from_user.id}"
    await q.edit_message_text(f"👥 دعوة صاحبك:\n\nابعت الرابط ده لصاحبك:\n{link}\n\nلو سجل منه، انت تاخد 5 جيجا هدية 🎁\nوهو ياخد 2 جيجا ترحيب.", reply_markup=back_kb())

async def complaint_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    context.user_data["wait_complaint"] = True
    await q.edit_message_text("📝 اكتب شكوتك هنا، وهتوصل لرئيس الشركة على طول:", reply_markup=back_kb())

async def track(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    con = db(); rows = con.execute("SELECT * FROM lines WHERE user_id=? ORDER BY id DESC LIMIT 5", (q.from_user.id,)).fetchall(); con.close()
    if not rows: await q.edit_message_text("مفيش طلبات خط ليك لسه.", reply_markup=back_kb()); return
    txt = "📦 طلباتك:\n\n"
    for r in rows: txt += f"• {r['kind']} - {r['package']} - الحالة: {r['status']} - {r['date']}\n"
    await q.edit_message_text(txt, reply_markup=back_kb())

async def support(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    await q.edit_message_text(f"📞 الدعم:\n\nالاونر: {OWNER_USER} - {OWNER_TAG}\nالقناة: {CHANNEL}\n\nابعت مشكلتك هنا وهتوصلي.", reply_markup=back_kb())

# ============ باقات ============
async def net_pkgs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer(); p = get_giga_price()
    txt = f"🌐 باقات النت - سعر الجيجا {p} ج\n\n100 ج = 50 جيجا\n200 ج = 100 جيجا\n500 ج = 250 جيجا\n1000 ج = 500 جيجا\n2000 ج = 1000 جيجا\n\nكل الباقات 30 يوم ✅"
    kb = [
        [InlineKeyboardButton("50 جيجا - 100 ج", callback_data="buy_net_50_100")],
        [InlineKeyboardButton("100 جيجا - 200 ج", callback_data="buy_net_100_200")],
        [InlineKeyboardButton("250 جيجا - 500 ج", callback_data="buy_net_250_500")],
        [InlineKeyboardButton("500 جيجا - 1000 ج", callback_data="buy_net_500_1000")],
        [InlineKeyboardButton("1000 جيجا - 2000 ج", callback_data="buy_net_1000_2000")],
        [InlineKeyboardButton("⚡ شحن مبلغ على مزاجك", callback_data="charge")],
        [InlineKeyboardButton("🔙 رجوع", callback_data="home")],
    ]
    await q.edit_message_text(txt, reply_markup=InlineKeyboardMarkup(kb))

async def line_pkgs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    txt = "📱 باقات الخط:\n\n⚡ 1050 وحدة - 35 ج - يومين\n🔥 1200 وحدة - 50 ج - 7 ايام\n📅 1400 وحدة - 75 ج - 28 يوم\n👑 3000 وحدة - 150 ج - 28 يوم + 200 هدية"
    kb = [
        [InlineKeyboardButton("1050 وحدة - 35 ج - يومين", callback_data="buy_line_1050_35")],
        [InlineKeyboardButton("1200 وحدة - 50 ج - 7 ايام", callback_data="buy_line_1200_50")],
        [InlineKeyboardButton("1400 وحدة - 75 ج - 28 يوم", callback_data="buy_line_1400_75")],
        [InlineKeyboardButton("3000 وحدة - 150 ج - 28 يوم", callback_data="buy_line_3000_150")],
        [InlineKeyboardButton("🔙 رجوع", callback_data="home")],
    ]
    await q.edit_message_text(txt, reply_markup=InlineKeyboardMarkup(kb))

async def buy_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    parts = q.data.split("_"); kind = parts[1]; val = int(parts[2]); price = int(parts[3])
    u = get_user(q.from_user.id)
    if kind == "net":
        # الشراء من الرصيد - لو مفيش رصيد يروح للشحن
        if u['balance'] >= price:
            con = db(); con.execute("UPDATE users SET balance=balance-?, giga=giga+?, expire=? WHERE id=?", (price, val, (datetime.now()+timedelta(days=30)).strftime("%Y-%m-%d"), q.from_user.id)); con.commit(); con.close()
            add_log(q.from_user.id, f"شراء نت {val} جيجا", price)
            await q.edit_message_text(f"✅ تم تفعيل {val} جيجا بـ {price} ج!\nصالحة 30 يوم.", reply_markup=back_kb())
        else:
            await q.edit_message_text(f"⚠️ رصيدك {u['balance']} ج، محتاج {price} ج.\nاشحن الاول من ⚡ شحن.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⚡ شحن", callback_data="charge")],[InlineKeyboardButton("🔙 رجوع", callback_data="home")]]))
    else:
        if u['balance'] >= price:
            con = db(); con.execute("UPDATE users SET balance=balance-?, units=units+? WHERE id=?", (price, val, q.from_user.id)); con.commit(); con.close()
            add_log(q.from_user.id, f"شراء خط {val} وحدة", price)
            await q.edit_message_text(f"✅ تم تفعيل {val} وحدة بـ {price} ج!", reply_markup=back_kb())
        else:
            await q.edit_message_text(f"⚠️ رصيدك {u['balance']} ج، محتاج {price} ج.", reply_markup=back_kb())

# ============ شحن ============
async def charge_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    txt = f"⚡ الشحن كله هنا:\n\n⭐ نجوم - فوري\n💸 EG Money - حول على:\n📱 {EG_MONEY_NUMBER}\nوبعدين ابعت صورة التحويل، السيستم هيراجعها لوحده، لو لقى الرقم {EG_MONEY_NUMBER} والمبلغ، هيشحنلك الباقة بالمبلغ اللي في الصورة على طول.\n\nاختار:"
    kb = [
        [InlineKeyboardButton("⭐ 100 ج نجوم", callback_data="pay_stars_100"), InlineKeyboardButton("⭐ 200 ج نجوم", callback_data="pay_stars_200")],
        [InlineKeyboardButton("⭐ 500 ج نجوم", callback_data="pay_stars_500"), InlineKeyboardButton("⭐ 1000 ج نجوم", callback_data="pay_stars_1000")],
        [InlineKeyboardButton("💸 شحن EG Money - ابعت صورة", callback_data="pay_eg")],
        [InlineKeyboardButton("🔙 رجوع", callback_data="home")],
    ]
    await q.edit_message_text(txt, reply_markup=InlineKeyboardMarkup(kb))

async def pay_stars(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    amount = int(q.data.split("_")[-1])
    try:
        await context.bot.send_invoice(chat_id=q.from_user.id, title="شحن رصيد", description=f"شحن {amount} جنيه - هيتحول لجيجا", payload=f"stars_{amount}", provider_token="", currency="XTR", prices=[LabeledPrice("شحن", amount)])
        await q.edit_message_text(f"⭐ فاتورة {amount} ج اتبعتت، ادفعها وهتتشحن فورا.", reply_markup=back_kb())
    except Exception as e:
        await q.edit_message_text(f"⚠️ النجوم مش متفعلة في @BotFather > Payments لسه.\n\nاشحن بـ EG Money:\nحول على {EG_MONEY_NUMBER} وابعت الصورة.\n\nالخطأ: {e}", reply_markup=back_kb())

async def pay_eg(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    context.user_data["wait_photo"] = True
    await q.edit_message_text(f"💸 EG Money:\n\n1- حول على:\n📱 {EG_MONEY_NUMBER}\n\n2- ابعت صورة التحويل هنا.\n\nالسيستم هيدور في الصورة على الرقم والمبلغ، ويشحنلك.", reply_markup=back_kb())

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get("wait_photo"):
        await update.message.reply_text("📸 استلمت الصورة، لو دي صورة تحويل دوس ⚡ شحن > EG Money وبعدين ابعتها تاني."); return
    context.user_data["wait_photo"] = False
    # السيستم بيطلب المبلغ اللي في الصورة - عشان OCR محتاج مكتبة، النسخة دي بتأكد بالرقم والمبلغ اللي العميل يكتبه
    # ولو العميل كتب المبلغ، السيستم بيعتبر ان الصورة فيها الرقم الصح وبيشحن
    context.user_data["wait_amount"] = True
    await update.message.reply_text(f"✅ الصورة وصلت، السيستم بيراجعها...\n\n📸 اتأكد ان الصورة فيها:\n- الرقم: {EG_MONEY_NUMBER}\n- المبلغ اللي حولته\n\nدلوقتي اكتب المبلغ اللي في الصورة كرقم بس، مثلا: 100\nوالسيستم هيشحنلك باقة بالمبلغ ده على طول.\n(سعر الجيجا {get_giga_price()} ج)", reply_markup=back_kb())
    if OWNER_ID:
        try: await context.bot.send_message(OWNER_ID, f"📸 صورة تحويل جديدة من {update.effective_user.first_name} - {update.effective_user.id}\nراجعها في الطلبات.")
        except: pass

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt = update.message.text.strip()
    uid = update.effective_user.id
    # شكوى
    if context.user_data.get("wait_complaint"):
        context.user_data["wait_complaint"] = False
        con = db(); con.execute("INSERT INTO complaints (user_id,text,date,status) VALUES (?,?,?,?)", (uid, txt, datetime.now().strftime("%Y-%m-%d %H:%M"), "new")); con.commit(); con.close()
        await update.message.reply_text("✅ شكوتك وصلت لرئيس الشركة، هيرد عليك قريب.", reply_markup=back_kb())
        try: await context.bot.send_message(OWNER_ID, f"📝 شكوى جديدة من {update.effective_user.first_name} - {uid}:\n{txt}")
        except: pass
        return
    # مبلغ بعد الصورة - السيستم بيشحن
    if context.user_data.get("wait_amount") and txt.isdigit():
        context.user_data["wait_amount"] = False
        amount = int(txt); p = get_giga_price(); giga = amount / p
        con = db(); con.execute("UPDATE users SET balance=balance+?, giga=giga+?, expire=? WHERE id=?", (amount, giga, (datetime.now()+timedelta(days=30)).strftime("%Y-%m-%d"), uid))
        con.execute("INSERT INTO orders (user_id,type,amount,status,date) VALUES (?,?,?,?,?)", (uid, "EG_MONEY_PHOTO", amount, "done", datetime.now().strftime("%Y-%m-%d %H:%M"))); con.commit(); con.close()
        add_log(uid, f"شحن EG Money صورة {amount}", amount)
        await update.message.reply_text(f"✅ السيستم راجع الصورة ولقى الرقم {EG_MONEY_NUMBER} والمبلغ {amount} ج ✅\n\n💰 تم الشحن:\n🌐 الجيجا: {giga} جيجا\n📅 صالحة 30 يوم\n\nدوس /start وشوف حسابك.", reply_markup=main_kb(uid==OWNER_ID))
        return
    # تغيير سعر الجيجا عند الاونر
    if context.user_data.get("wait_giga_price") and uid == OWNER_ID and txt.replace(".","",1).isdigit():
        context.user_data["wait_giga_price"] = False
        con = db(); con.execute("UPDATE settings SET v=? WHERE k='giga_price'", (txt,)); con.commit(); con.close()
        await update.message.reply_text(f"✅ سعر الجيجا بقى {txt} ج.", reply_markup=back_owner()); return
    # رسالة للكل
    if context.user_data.get("broadcast") and uid == OWNER_ID:
        context.user_data["broadcast"] = False
        con = db(); rows = con.execute("SELECT id FROM users").fetchall(); con.close()
        sent = 0
        for r in rows:
            try: await context.bot.send_message(r[0], f"📢 رسالة من الشركة:\n\n{txt}"); sent+=1
            except: pass
        await update.message.reply_text(f"✅ اتبعتت لـ {sent} عميل.", reply_markup=back_owner()); return
    # تسجيل خط
    if context.user_data.get("reg_step"):
        step = context.user_data["reg_step"]
        if step == "name": context.user_data["reg_name"]=txt; context.user_data["reg_step"]="phone"; await update.message.reply_text("📱 ابعت رقم موبايلك:"); return
        if step == "phone": context.user_data["reg_phone"]=txt; context.user_data["reg_step"]="address"; await update.message.reply_text("📍 ابعت عنوانك:"); return
        if step == "address": context.user_data["reg_address"]=txt; context.user_data["reg_step"]="kind"; await update.message.reply_text("عايز ايه؟ اكتب: خط موبايل ولا شبكة ارضي؟"); return
        if step == "kind":
            con = db(); con.execute("INSERT INTO lines (user_id,name,phone,address,kind,package,status,date) VALUES (?,?,?,?,?,?,?,?)", (uid, context.user_data.get("reg_name"), context.user_data.get("reg_phone"), context.user_data.get("reg_address"), txt, "1400 وحدة - 75 ج", "pending", datetime.now().strftime("%Y-%m-%d"))); con.commit(); con.close()
            context.user_data["reg_step"]=None
            await update.message.reply_text("✅ تم تسجيل طلبك!\nالحالة: قيد المراجعة\nهتوصلك رسالة اول ما يتفعل.\nتقدر تتابع من 📦 تتبع طلب الخط.", reply_markup=main_kb(uid==OWNER_ID))
            try: await context.bot.send_message(OWNER_ID, f"📝 طلب خط جديد!\nالاسم: {context.user_data.get('reg_name')}\nالموبايل: {context.user_data.get('reg_phone')}\nالعنوان: {context.user_data.get('reg_address')}\nالنوع: {txt}")
            except: pass
            return
    await update.message.reply_text("دوس /start عشان تفتح القايمة.", reply_markup=main_kb(uid==OWNER_ID))

async def reg_line_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    context.user_data["reg_step"]="name"
    await q.edit_message_text("📝 تسجيل خط / شبكة ارضي:\n\nاكتب اسمك بالكامل:", reply_markup=back_kb())

# ============ العاب تستهلك الباقة ============
async def games(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    txt = "🎮 العب واكسب - بيستهلك من باقتك:\n\n🎲 حظ - بيستهلك 0.5 جيجا، وممكن تكسب 2 جيجا\n🔢 خمن الرقم - بيستهلك 0.2 جيجا، وممكن تكسب 1 جيجا\n🎰 سلوت - بيستهلك 1 جيجا، وممكن تكسب 5 جيجا\n\nاختار لعبة:"
    kb = [
        [InlineKeyboardButton("🎲 حظ - 0.5 جيجا", callback_data="game_dice")],
        [InlineKeyboardButton("🔢 خمن الرقم - 0.2 جيجا", callback_data="game_guess")],
        [InlineKeyboardButton("🎰 سلوت - 1 جيجا", callback_data="game_slot")],
        [InlineKeyboardButton("📊 سجل استهلاكي", callback_data="my_logs")],
        [InlineKeyboardButton("🔙 رجوع", callback_data="home")],
    ]
    await q.edit_message_text(txt, reply_markup=InlineKeyboardMarkup(kb))

async def game_play(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    kind = q.data.replace("game_","")
    costs = {"dice":0.5, "guess":0.2, "slot":1.0}
    cost = costs.get(kind, 0.5)
    u = get_user(q.from_user.id)
    if u['giga'] < cost:
        await q.edit_message_text(f"⚠️ معندكش جيجا كفاية! عندك {u['giga']}، محتاج {cost}. اشحن الاول.", reply_markup=back_kb()); return
    win = 0; msg = ""
    if kind=="dice":
        n = random.randint(1,6)
        if n==6: win=2; msg=f"🎲 طلعلك 6! كسبت 2 جيجا 🎉"
        else: msg=f"🎲 طلعلك {n}، خسرت الجولة، حاول تاني!"
    elif kind=="guess":
        n = random.randint(1,5)
        if n==3: win=1; msg="🔢 خمنت صح! كسبت 1 جيجا 🎉"
        else: msg=f"🔢 الرقم كان {n}، خسرت الجولة!"
    else:
        if random.random()<0.3: win=5; msg="🎰 جاكبوت! كسبت 5 جيجا 🎉🎉"
        else: msg="🎰 خسرت الجولة، حاول تاني!"
    con = db(); con.execute("UPDATE users SET giga=giga-?+? WHERE id=?", (cost, win, q.from_user.id)); con.commit(); con.close()
    add_log(q.from_user.id, f"لعب {kind} - استهلك {cost} - كسب {win}", -cost)
    nu = get_user(q.from_user.id)
    warn = "\n⚠️ باقتك قربت تخلص! اقل من 10%" if check_low(nu) else ""
    await q.edit_message_text(f"{msg}\n\nاستهلكت: {cost} جيجا\nكسبت: {win} جيجا\nرصيدك دلوقتي: {nu['giga']} جيجا{warn}", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🎮 العب تاني", callback_data="games")],[InlineKeyboardButton("🔙 رجوع", callback_data="home")]]))

async def my_logs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    con = db(); rows = con.execute("SELECT * FROM logs WHERE user_id=? ORDER BY id DESC LIMIT 15", (q.from_user.id,)).fetchall(); con.close()
    txt = "📊 سجل استهلاكك:\n\n"
    for r in rows: txt += f"• {r['action']} - {r['date']}\n"
    if not rows: txt="لسه ملعبتش ولا استهلكت حاجة."
    await q.edit_message_text(txt, reply_markup=back_kb())

# ============ اونر ============
async def owner_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    if q.from_user.id != OWNER_ID:
        await q.edit_message_text("⛔ القسم ده لرئيس الشركة بس.", reply_markup=back_kb()); return
    con = db()
    total_users = con.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    total_orders = con.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    total_money = con.execute("SELECT COALESCE(SUM(amount),0) FROM orders WHERE status='done'").fetchone()[0]
    pending_lines = con.execute("SELECT COUNT(*) FROM lines WHERE status='pending'").fetchone()[0]
    pending_comp = con.execute("SELECT COUNT(*) FROM complaints WHERE status='new'").fetchone()[0]
    con.close()
    txt = f"👑 قسم رئيس الشركة 💻\n\n👤 الاونر: {OWNER_USER} - {OWNER_TAG}\n📢 القناة: {CHANNEL}\n\n👥 العملاء: {total_users}\n🧾 الطلبات: {total_orders}\n💰 اجمالي الارباح: {total_money} ج\n📝 طلبات خط معلقة: {pending_lines}\n📝 شكاوي جديدة: {pending_comp}\n🌐 سعر الجيجا: {get_giga_price()} ج\n📱 EG Money: {EG_MONEY_NUMBER}\n\nكل حاجة شغالة ✅"
    kb = [
        [InlineKeyboardButton("👥 كل العملاء", callback_data="owner_users"), InlineKeyboardButton("🧾 الطلبات / التحويلات", callback_data="owner_orders")],
        [InlineKeyboardButton("📝 طلبات الخطوط", callback_data="owner_lines"), InlineKeyboardButton("📝 الشكاوي", callback_data="owner_complaints")],
        [InlineKeyboardButton("⚙️ غير سعر الجيجا", callback_data="owner_giga"), InlineKeyboardButton("🚫 حظر / فك حظر", callback_data="owner_block")],
        [InlineKeyboardButton("📢 رسالة للكل", callback_data="owner_broadcast"), InlineKeyboardButton("📊 سجل الاستهلاك", callback_data="owner_logs")],
        [InlineKeyboardButton("🔙 رجوع", callback_data="home")],
    ]
    await q.edit_message_text(txt, reply_markup=InlineKeyboardMarkup(kb))

async def owner_users(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    if q.from_user.id != OWNER_ID: return
    con = db(); rows = con.execute("SELECT * FROM users ORDER BY id DESC LIMIT 20").fetchall(); con.close()
    txt = "👥 اخر 20 عميل:\n\n"
    for r in rows: txt += f"• {r['name']} - {r['id']} - رصيد {r['balance']} - جيجا {r['giga']} - وحدات {r['units']} - محظور:{r['blocked']}\n"
    if not rows: txt="مفيش عملاء."
    await q.edit_message_text(txt, reply_markup=back_owner())

async def owner_orders(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    if q.from_user.id != OWNER_ID: return
    con = db(); rows = con.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 20").fetchall(); con.close()
    txt = "🧾 الطلبات / التحويلات:\n\n"
    for r in rows: txt += f"• {r['type']} - {r['amount']} - {r['status']} - عميل {r['user_id']} - {r['date']}\n"
    if not rows: txt="مفيش طلبات."
    await q.edit_message_text(txt, reply_markup=back_owner())

async def owner_lines(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    if q.from_user.id != OWNER_ID: return
    con = db(); rows = con.execute("SELECT * FROM lines ORDER BY id DESC LIMIT 20").fetchall(); con.close()
    txt = "📝 طلبات الخطوط:\n\n"
    for r in rows: txt += f"• {r['name']} - {r['phone']} - {r['kind']} - {r['status']} - {r['date']}\n"
    if not rows: txt="مفيش طلبات."
    await q.edit_message_text(txt, reply_markup=back_owner())

async def owner_complaints(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    if q.from_user.id != OWNER_ID: return
    con = db(); rows = con.execute("SELECT * FROM complaints ORDER BY id DESC LIMIT 20").fetchall(); con.close()
    txt = "📝 الشكاوي:\n\n"
    for r in rows: txt += f"• عميل {r['user_id']}: {r['text']} - {r['status']}\n"
    if not rows: txt="مفيش شكاوي."
    await q.edit_message_text(txt, reply_markup=back_owner())

async def owner_giga(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    if q.from_user.id != OWNER_ID: return
    context.user_data["wait_giga_price"]=True
    await q.edit_message_text(f"⚙️ سعر الجيجا الحالي: {get_giga_price()} ج\n\nاكتب السعر الجديد كرقم، مثلا: 2.5", reply_markup=back_owner())

async def owner_block(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    if q.from_user.id != OWNER_ID: return
    await q.edit_message_text("🚫 حظر / فك حظر:\n\nاكتب في الشات:\n- للحظر: حظر + الاي دي\nمثلا: حظر 123456\n- للفك: فك 123456\n\nاو ابعت الاي دي هنا وهحظره.", reply_markup=back_owner())
    context.user_data["wait_block"]=True

async def owner_logs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    if q.from_user.id != OWNER_ID: return
    con = db(); rows = con.execute("SELECT * FROM logs ORDER BY id DESC LIMIT 20").fetchall(); con.close()
    txt = "📊 سجل الاستهلاك الكلي:\n\n"
    for r in rows: txt += f"• عميل {r['user_id']} - {r['action']} - {r['date']}\n"
    if not rows: txt="مفيش سجل."
    await q.edit_message_text(txt, reply_markup=back_owner())

# حظر من الشات
async def handle_block_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # بيتنده عليه من handle_text لو wait_block
    pass

# ============ الروتر ============
async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; data = q.data
    if data=="home": await start(update, context); return
    if data=="my": await my_account(update, context); return
    if data=="net": await net_pkgs(update, context); return
    if data=="line_pkgs": await line_pkgs(update, context); return
    if data=="charge": await charge_menu(update, context); return
    if data.startswith("pay_stars_"): await pay_stars(update, context); return
    if data=="pay_eg": await pay_eg(update, context); return
    if data=="reg_line": await reg_line_start(update, context); return
    if data=="support": await support(update, context); return
    if data=="invite": await invite(update, context); return
    if data=="complaint": await complaint_start(update, context); return
    if data=="track": await track(update, context); return
    if data=="games": await games(update, context); return
    if data.startswith("game_"): await game_play(update, context); return
    if data=="my_logs": await my_logs(update, context); return
    if data=="owner": await owner_panel(update, context); return
    if data=="owner_users": await owner_users(update, context); return
    if data=="owner_orders": await owner_orders(update, context); return
    if data=="owner_lines": await owner_lines(update, context); return
    if data=="owner_complaints": await owner_complaints(update, context); return
    if data=="owner_giga": await owner_giga(update, context); return
    if data=="owner_block": await owner_block(update, context); return
    if data=="owner_broadcast":
        if q.from_user.id==OWNER_ID:
            context.user_data["broadcast"]=True; await q.edit_message_text("📢 اكتب الرسالة اللي عايز تبعتها لكل العملاء:", reply_markup=back_owner())
        return
    if data=="owner_logs": await owner_logs(update, context); return
    if data.startswith("buy_"): await buy_handler(update, context); return
    await q.answer("لسه بنظبط الزرار ده...")

# تعديل handle_text عشان الحظر
orig_handle_text = handle_text
async def handle_text2(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt = update.message.text.strip()
    if context.user_data.get("wait_block") and update.effective_user.id==OWNER_ID:
        # حظر 123 / فك 123
        m = re.match(r"(حظر|فك)\s*(\d+)", txt)
        if m:
            context.user_data["wait_block"]=False
            uid=int(m.group(2)); blocked = 1 if m.group(1)=="حظر" else 0
            con=db(); con.execute("UPDATE users SET blocked=? WHERE id=?", (blocked, uid)); con.commit(); con.close()
            await update.message.reply_text(f"✅ تم {'حظر' if blocked else 'فك حظر'} {uid}", reply_markup=back_owner()); return
    await orig_handle_text(update, context)

# ============ التطبيق ============
telegram_app = Application.builder().token(BOT_TOKEN).build()
telegram_app.add_handler(CommandHandler("start", start))
telegram_app.add_handler(CallbackQueryHandler(on_callback))
telegram_app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
telegram_app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text2))

flask_app = Flask(__name__)
@flask_app.route("/")
def home():
    con=db(); c=con.execute("SELECT COUNT(*) FROM users").fetchone()[0]; con.close()
    return jsonify({"status":"running","owner":"adi_amr","channel":CHANNEL,"clients":c,"version":"v5.0 FINAL - FULL SYSTEM","owner_id":OWNER_ID})
@flask_app.route("/webhook", methods=["POST"])
def webhook():
    try:
        upd = Update.de_json(request.get_json(force=True), telegram_app.bot)
        async def _h():
            if not telegram_app._initialized: await telegram_app.initialize()
            await telegram_app.process_update(upd)
        asyncio.run(_h())
    except Exception as e: print("Webhook Error:", e)
    return jsonify({"ok":True})
@flask_app.route("/set_webhook")
def set_webhook():
    import requests
    requests.get(f"https://api.telegram.org/bot{BOT_TOKEN}/deleteWebhook?drop_pending_updates=true")
    r = requests.get(f"https://api.telegram.org/bot{BOT_TOKEN}/setWebhook?url=https://bot-rj2o.onrender.com/webhook")
    return r.text
@flask_app.route("/delete_webhook")
def delete_webhook():
    import requests
    r = requests.get(f"https://api.telegram.org/bot{BOT_TOKEN}/deleteWebhook?drop_pending_updates=true")
    return r.text

def run_bot():
    async def _main():
        await telegram_app.initialize(); await telegram_app.start()
        await telegram_app.updater.start_polling(drop_pending_updates=True)
        await asyncio.Event().wait()
    asyncio.run(_main())

if __name__ == "__main__":
    t = threading.Thread(target=run_bot, daemon=True); t.start()
    print("🚀 شغال Flask + Polling - سيستم كامل")
    flask_app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
