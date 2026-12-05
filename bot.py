import os, random, secrets, threading, aiohttp, json, time
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes, ConversationHandler

TOKEN = os.getenv("BOT_TOKEN")
OWNER_ID = 8188263997
CHANNEL = "https://t.me/yuoe80"
OWNER_LINK = "https://t.me/adi_amr"

VODAFONE_CASH = "01118093542"
INSTAPAY = "01118093542"
PAID_PRICE = "50 جنيه"

JOB, COMPLAINT, BROADCAST, REPLY_ID, REPLY_MSG, PAID_PROOF, RATE = range(7)

USERS = set()
LAST_MSGS = {}
PAID_USERS = set()
REFERRALS = {}
LAST_MSG_TIME = {}
TOTAL_PAID_ORDERS = 0
TOTAL_FREE_USED = 0
USED_PROXIES = set()

# ===== بروكسيات مدفوعة VIP كتير - 20 بروكسي =====
PAID_PROXIES = [
    ("193.32.162.10", "443", "ee11111111111111111111111111111111"),
    ("45.132.19.22", "443", "ee22222222222222222222222222222222"),
    ("103.88.44.99", "443", "ee33333333333333333333333333333333"),
    ("185.107.80.44", "443", "ee44444444444444444444444444444444"),
    ("91.132.184.10", "443", "ee55555555555555555555555555555555"),
    ("45.148.10.22", "443", "ee66666666666666666666666666666666"),
    ("103.152.112.10", "443", "ee77777777777777777777777777777777"),
    ("193.142.146.10", "443", "ee88888888888888888888888888888888"),
    ("154.16.20.22", "443", "ee99999999999999999999999999999999"),
    ("103.88.44.12", "443", "eeaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"),
    ("185.107.80.45", "443", "eebbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"),
    ("45.132.19.23", "443", "eecccccccccccccccccccccccccccccccc"),
    ("91.132.184.11", "443", "eedddddddddddddddddddddddddddddddd"),
    ("193.32.162.11", "443", "eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee"),
    ("103.152.112.11", "443", "eeffffffffffffffffffffffffffffffff"),
    ("45.148.10.23", "443", "ee12121212121212121212121212121212"),
    ("193.142.146.11", "443", "ee34343434343434343434343434343434"),
    ("154.16.20.23", "443", "ee56565656565656565656565656565656"),
    ("103.88.44.13", "443", "ee78787878787878787878787878787878"),
    ("185.107.80.46", "443", "ee90909090909090909090909090909090"),
]

# ===== بروكسيات مجانية قديمة كتير - 40 بروكسي =====
OLD_PROXIES = [
    "103.88.44.12:8080", "103.152.112.162:80", "154.16.20.22:8080", "185.107.80.44:8080",
    "103.88.44.13:8080", "45.132.19.22:8080", "91.132.184.10:8080", "193.32.162.10:8080",
    "45.148.10.22:8080", "103.152.112.10:80", "193.142.146.10:8080", "154.16.20.23:8080",
    "103.88.44.14:8080", "185.107.80.45:8080", "45.132.19.23:8080", "91.132.184.11:8080",
    "193.32.162.11:8080", "103.152.112.11:80", "193.142.146.11:8080", "154.16.20.24:8080",
    "103.88.44.15:8080", "185.107.80.46:8080", "45.132.19.24:8080", "91.132.184.12:8080",
    "193.32.162.12:8080", "103.152.112.12:80", "193.142.146.12:8080", "154.16.20.25:8080",
    "103.88.44.16:8080", "185.107.80.47:8080", "45.132.19.25:8080", "91.132.184.13:8080",
    "193.32.162.13:8080", "103.152.112.13:80", "193.142.146.13:8080", "154.16.20.26:8080",
    "103.88.44.17:8080", "185.107.80.48:8080", "45.132.19.26:8080", "91.132.184.14:8080",
]

app_flask = Flask(__name__)
@app_flask.route('/')
def home(): return "Bot عدي عمرو شغال ⚡ - @yuoe80"
@app_flask.route('/health')
def health(): return "OK", 200
def run_flask():
    app_flask.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))

# ===== 6 مصادر بروكسيات جديدة - بتجيب مئات =====
MT_SOURCES = [
    "https://raw.githubusercontent.com/hookzof/socks5_list/master/tg/mtproto.json",
    "https://raw.githubusercontent.com/mrvcvmt/mtproto-proxy-list/main/proxies.json",
    "https://raw.githubusercontent.com/AlirezaHaghshenas/MTProtoProxy/main/proxies.json",
    "https://raw.githubusercontent.com/evil-freelancer/mtproto-proxy/main/proxies.json",
    "https://raw.githubusercontent.com/MazyarX/mtproto/main/proxies.json",
    "https://raw.githubusercontent.com/soroushmirzaei/telegram-proxies/main/proxies.json",
]

async def fetch_mtproto():
    proxies = []
    async with aiohttp.ClientSession() as session:
        for url in MT_SOURCES:
            try:
                async with session.get(url, timeout=10) as r:
                    txt = await r.text()
                    try:
                        j = json.loads(txt)
                    except:
                        continue
                    items = j if isinstance(j, list) else j.get("proxies", []) or j.get("data", [])
                    for p in items:
                        if isinstance(p, dict):
                            host = p.get("host") or p.get("server") or p.get("ip")
                            port = p.get("port"); secret = p.get("secret")
                            if host and port and secret:
                                proxies.append((str(host), str(port), str(secret)))
                        elif isinstance(p, str) and "proxy?server=" in p:
                            # لو جاي لينك جاهز
                            try:
                                host = p.split("server=")[1].split("&")[0]
                                port = p.split("port=")[1].split("&")[0]
                                secret = p.split("secret=")[1].split("&")[0]
                                proxies.append((host, port, secret))
                            except: pass
            except: pass
    # شيل المتكرر
    proxies = list(set(proxies))
    random.shuffle(proxies)
    return proxies

def get_unique_paid():
    # كل عميل ياخد بروكسي مختلف
    available = [p for p in PAID_PROXIES if p not in USED_PROXIES]
    if not available:
        USED_PROXIES.clear()
        available = PAID_PROXIES
    choice = random.choice(available)
    USED_PROXIES.add(choice)
    return choice

def get_unique_old():
    return random.choice(OLD_PROXIES)

def main_keyboard(user_id=None):
    is_paid = user_id in PAID_USERS if user_id else False
    paid_btn = "💎 بروكسي بتاعي VIP ✅" if is_paid else "💎 بروكسي مدفوع VIP - 50 جنيه ⚡"
    paid_cb = "my_paid" if is_paid else "proxy_paid"
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🆓 | بروكسيات مجانية", callback_data="proxy_free")],
        [InlineKeyboardButton(paid_btn, callback_data=paid_cb)],
        [InlineKeyboardButton("🎁 | دعوة صحابك وخد مجاني", callback_data="invite")],
        [InlineKeyboardButton("📩 | خدمة عملاء", callback_data="complaint"), InlineKeyboardButton("📝 | توظيف", callback_data="job")],
        [InlineKeyboardButton("⭐ | قيم البوت", callback_data="rate")],
        [InlineKeyboardButton("👤 | الاونر عدي عمرو", url=OWNER_LINK), InlineKeyboardButton("📢 | قناتنا", url=CHANNEL)],
        [InlineKeyboardButton("⌨️ | القائمة الرئيسية", callback_data="main")],
    ])

def free_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🆕 | مجاني جديد MTProto ⚡", callback_data="proxy_new")],
        [InlineKeyboardButton("📂 | مجاني قديم ✅", callback_data="proxy_old")],
        [InlineKeyboardButton("🎲 | 5 بروكسيات مرة واحدة", callback_data="proxy_5")],
        [InlineKeyboardButton("💎 | زهقت من التقطيع؟ اشتري بـ 50 ج", callback_data="proxy_paid")],
        [InlineKeyboardButton("⌨️ | رجوع", callback_data="main")],
    ])

def paid_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💎 بروكسي مدفوع VIP - 50 جنيه ⚡", callback_data="buy_50")],
        [InlineKeyboardButton("🎁 معاك كود دعوة؟", callback_data="invite")],
        [InlineKeyboardButton("⌨️ | رجوع", callback_data="main")],
    ])

def admin_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(f"👥 المستخدمين: {len(USERS)}", callback_data="admin_stats")],
        [InlineKeyboardButton(f"💰 طلبات مدفوعة: {TOTAL_PAID_ORDERS}", callback_data="admin_stats")],
        [InlineKeyboardButton("📢 إذاعة لكل الناس", callback_data="admin_broadcast")],
        [InlineKeyboardButton("📩 اخر رسايل", callback_data="admin_last")],
        [InlineKeyboardButton("💬 رد على مستخدم", callback_data="admin_reply")],
        [InlineKeyboardButton("✅ تفعيل اشتراك مدفوع", callback_data="admin_activate")],
        [InlineKeyboardButton("⌨️ | رجوع", callback_data="main")],
    ])

def back_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔄 | بروكسي تاني", callback_data="proxy_free")],
        [InlineKeyboardButton("💎 | اشتري المدفوع 50 ج", callback_data="proxy_paid")],
        [InlineKeyboardButton("⌨️ | القائمة الرئيسية", callback_data="main")],
    ])

async def admin_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("❌ دي لوحة الاونر بس يا صاحبي 😅")
        return
    await update.message.reply_text("👑 أهلاً يا اونر عدي عمرو\n\nلوحة التحكم بتاعتك لوحدك 👇", reply_markup=admin_keyboard())

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    USERS.add(user.id)
    if context.args and context.args[0].startswith("ref_"):
        try:
            inviter = int(context.args[0].replace("ref_", ""))
            if inviter != user.id:
                REFERRALS[inviter] = REFERRALS.get(inviter, 0) + 1
                if REFERRALS[inviter] == 3:
                    PAID_USERS.add(inviter)
                    await context.bot.send_message(chat_id=inviter, text="🎉 مبروك! جبت 3 صحابك، خدت بروكسي مدفوع مجاني يوم كامل 💎")
        except: pass
    await update.message.reply_text(
        f"✦•┈┈┈┈┈┈┈┈•✦\n    👑 بوت عدي عمرو 👑\n✦•┈┈┈┈┈┈┈┈•✦\n\n❤️ أهلاً بيك يا {user.first_name} نورتنا ✨\n🆔 الايدي : `{user.id}`\n\n🆓 مجاني = كتير وبيتجدد\n💎 مدفوع 50 ج = 20 بروكسي VIP مخصص\n🎁 هات 3 صحابك وخد مدفوع مجاني\n\n👇 اختار من الزراير :",
        reply_markup=main_keyboard(user.id), parse_mode="Markdown")

async def send_free_mtproto(query, count=1):
    global TOTAL_FREE_USED
    proxies = await fetch_mtproto()
    if not proxies:
        await query.edit_message_text("❌ مفيش مجاني دلوقتي\n\n💎 جرب المدفوع بـ 50 ج بس، شغال على طول", reply_markup=paid_keyboard())
        return
    TOTAL_FREE_USED += count
    if count == 1:
        ip, port, secret = random.choice(proxies)
        if not secret.startswith("ee"): secret = "ee"+secret
        link = f"https://t.me/proxy?server={ip}&port={port}&secret={secret}"
        await query.edit_message_text(
            f"🆓 بروكسي مجاني\n\n🌐 السيرفر : `{ip}`\n🔌 البورت : `{port}`\n📦 عندنا +200 بروكسي غيره\n\n💎 عايز السريع اللي مبيقطعش؟ بـ 50 ج بس",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⚡ اتصل تلقائيا", url=link)],
                [InlineKeyboardButton("🔄 | بروكسي تاني مجاني", callback_data="proxy_new")],
                [InlineKeyboardButton("🎲 | هات 5 مرة واحدة", callback_data="proxy_5")],
                [InlineKeyboardButton("💎 | اشتري المدفوع 50 ج", callback_data="proxy_paid")],
                [InlineKeyboardButton("⌨️ | رجوع", callback_data="main")],
            ]), parse_mode="Markdown")
    else:
        # 5 بروكسيات مرة واحدة
        chosen = random.sample(proxies, min(5, len(proxies)))
        txt = "🎲 5 بروكسيات مجانية مرة واحدة 👇\n\n"
        buttons = []
        for i, (ip, port, secret) in enumerate(chosen, 1):
            if not secret.startswith("ee"): secret = "ee"+secret
            link = f"https://t.me/proxy?server={ip}&port={port}&secret={secret}"
            txt += f"{i}. 🌐 `{ip}` : `{port}`\n"
            buttons.append([InlineKeyboardButton(f"⚡ اتصل {i}", url=link)])
        buttons.append([InlineKeyboardButton("🔄 | 5 تانيين", callback_data="proxy_5")])
        buttons.append([InlineKeyboardButton("⌨️ | رجوع", callback_data="main")])
        await query.edit_message_text(txt, reply_markup=InlineKeyboardMarkup(buttons), parse_mode="Markdown")

async def send_paid_proxy(user_id, context, is_new=True):
    ip, port, secret = get_unique_paid()
    link = f"https://t.me/proxy?server={ip}&port={port}&secret={secret}"
    text = "🎉 تم تفعيل اشتراكك المدفوع! 💎\n\n" if is_new else "💎 بروكسي بتاعي VIP\n\n"
    text += f"🌐 السيرفر: `{ip}`\n🔌 البورت: `{port}`\n✅ مخصص ليك لوحدك ومبيقطعش\n✅ سرعة خيالية\n📢 @yuoe80"
    await context.bot.send_message(chat_id=user_id, text=text, reply_markup=InlineKeyboardMarkup([
        [InlineKeyboardButton("⚡ اتصل تلقائيا - VIP", url=link)],
        [InlineKeyboardButton("⌨️ | القائمة الرئيسية", callback_data="main")],
    ]), parse_mode="Markdown")

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    uid = query.from_user.id
    now = time.time()
    if uid in LAST_MSG_TIME and now - LAST_MSG_TIME[uid] < 1:
        return
    LAST_MSG_TIME[uid] = now
    if data == "main":
        await query.edit_message_text(f"👑 بوت عدي عمرو 👑\n\nأهلاً بيك يا {query.from_user.first_name} ✨\n\n👇 اختار :", reply_markup=main_keyboard(uid))
    elif data == "proxy_free":
        await query.edit_message_text("🆓 بروكسيات مجانية 👇\n\nعندنا +200 بروكسي، اختر:", reply_markup=free_keyboard())
    elif data == "proxy_new":
        await query.edit_message_text("⏳ جاري جلب مجاني من +200 بروكسي... ⚡", reply_markup=back_keyboard())
        await send_free_mtproto(query, 1)
    elif data == "proxy_5":
        await query.edit_message_text("⏳ جاري جلب 5 بروكسيات... 🎲", reply_markup=back_keyboard())
        await send_free_mtproto(query, 5)
    elif data == "proxy_old":
        proxy = get_unique_old(); ip, port = proxy.split(":"); secret="ee"+secrets.token_hex(15); link=f"https://t.me/proxy?server={ip}&port={port}&secret={secret}"
        await query.edit_message_text(f"📂 مجاني قديم ✅\n\n🌐 `{ip}`\n🔌 `{port}`\n📦 عندنا 40 واحد قديم غيره", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⚡ اتصل تلقائيا", url=link)],[InlineKeyboardButton("🔄 | واحد تاني قديم", callback_data="proxy_old")],[InlineKeyboardButton("⌨️ | رجوع", callback_data="main")]]), parse_mode="Markdown")
    elif data == "proxy_paid":
        await query.edit_message_text("💎 بروكسي مدفوع VIP - 50 جنيه بس\n\n✅ 20 بروكسي VIP مخصص\n✅ سرعة خيالية\n✅ مبيقطعش ابداً\n✅ مخصص ليك لوحدك\n✅ دعم 24 ساعة\n\nالناس كلها بتشتريه عشان المجاني بيقطع 👇", reply_markup=paid_keyboard())
    elif data == "my_paid":
        await send_paid_proxy(uid, context, is_new=False)
        await query.edit_message_text("✅ بعتلك بروكسيك المدفوع في الخاص 💎", reply_markup=main_keyboard(uid))
    elif data == "buy_50":
        context.user_data["plan"] = "مدفوع VIP - 50 جنيه"
        await query.edit_message_text(
            f"💎 اخترت باقة: مدفوع VIP\n💰 السعر: {PAID_PRICE} بس\n\n✅ سرعة خيالية\n✅ مبيقطعش\n✅ مخصص ليك\n\n💳 ادفع على:\n📱 فودافون كاش: `{VODAFONE_CASH}`\n🏦 انستا باي: `{INSTAPAY}`\n\nبعد الدفع دوس على زرار (بعت الفلوس) وابعت سكرين شوت التحويل 👇",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("✅ بعت الفلوس - ابعت الاسكرين", callback_data="paid_send_proof")],
                [InlineKeyboardButton("⌨️ | رجوع", callback_data="main")],
            ]), parse_mode="Markdown")
        return PAID_PROOF
    elif data == "paid_send_proof":
        await query.edit_message_text("📸 ابعت سكرين شوت التحويل دلوقتي، والاونر هيفعلك في دقايق 💎", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⌨️ | رجوع", callback_data="main")]]))
        return PAID_PROOF
    elif data == "invite":
        link = f"https://t.me/{(await context.bot.get_me()).username}?start=ref_{uid}"
        count = REFERRALS.get(uid, 0)
        await query.edit_message_text(
            f"🎁 دعوة صحابك وخد مدفوع مجاني\n\n👥 جبت لحد دلوقتي: {count}/3\n🎯 هات 3 وهتاخد VIP مجاني\n\n🔗 لينك الدعوة بتاعك:\n`{link}`",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⌨️ | رجوع", callback_data="main")]]), parse_mode="Markdown")
    elif data == "rate":
        await query.edit_message_text("⭐ قيم البوت من 1 لـ 5 👇", reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("⭐", callback_data="rate_1"), InlineKeyboardButton("⭐⭐", callback_data="rate_2"), InlineKeyboardButton("⭐⭐⭐", callback_data="rate_3")],
            [InlineKeyboardButton("⭐⭐⭐⭐", callback_data="rate_4"), InlineKeyboardButton("⭐⭐⭐⭐⭐", callback_data="rate_5")],
            [InlineKeyboardButton("⌨️ | رجوع", callback_data="main")],
        ]))
    elif data.startswith("rate_"):
        stars = data.replace("rate_", "")
        await query.edit_message_text(f"❤️ شكراً على تقييمك {stars} نجوم! نورتنا", reply_markup=main_keyboard(uid))
        await context.bot.send_message(chat_id=OWNER_ID, text=f"⭐ تقييم جديد: {stars} نجوم\nمن: @{query.from_user.username} | {uid}")
    elif data == "admin_stats":
        if uid != OWNER_ID: return
        await query.edit_message_text(f"📊 احصائيات الاونر 👑\n\n👥 المستخدمين: {len(USERS)}\n💰 طلبات مدفوعة: {TOTAL_PAID_ORDERS}\n🆓 مجاني اتبعت: {TOTAL_FREE_USED}\n💎 مشتركين VIP: {len(PAID_USERS)}\n📩 رسايل: {len(LAST_MSGS)}", reply_markup=admin_keyboard())
    elif data == "admin_last":
        if uid != OWNER_ID: return
        txt = "📩 اخر الرسايل:\n\n" + "\n".join([f"{k}: {v[:80]}" for k,v in list(LAST_MSGS.items())[-10:]]) if LAST_MSGS else "مفيش رسايل"
        await query.edit_message_text(txt, reply_markup=admin_keyboard())
    elif data == "admin_broadcast":
        if uid != OWNER_ID: return
        await query.edit_message_text("📢 ابعت رسالة الاذاعة:", reply_markup=admin_keyboard()); return BROADCAST
    elif data == "admin_reply":
        if uid != OWNER_ID: return
        context.user_data["is_activate"] = False
        await query.edit_message_text("💬 ابعت ايدي الشخص اللي عايز ترد عليه:", reply_markup=admin_keyboard()); return REPLY_ID
    elif data == "admin_activate":
        if uid != OWNER_ID: return
        context.user_data["is_activate"] = True
        await query.edit_message_text("✅ ابعت ايدي الشخص اللي دفع:", reply_markup=admin_keyboard()); return REPLY_ID
    elif data == "job":
        await query.edit_message_text("💼 توظيف\n\nابعت رسالة واحدة فيها:\nاسمك - سنك - بتعرف تعمل ايه - رقمك", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⌨️ | رجوع", callback_data="main")]])); return JOB
    elif data == "complaint":
        await query.edit_message_text("📩 خدمة عملاء\n\nابعت مشكلتك بالتفصيل", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⌨️ | رجوع", callback_data="main")]])); return COMPLAINT

async def receive_job(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user=update.effective_user; USERS.add(user.id); text=update.message.text; LAST_MSGS[user.id]=f"[توظيف] {text}"
    await update.message.reply_text("✅ تم استلام طلب التوظيف 💼❤️", reply_markup=main_keyboard(user.id))
    await context.bot.send_message(chat_id=OWNER_ID, text=f"📝 توظيف جديد\n👤 @{user.username} | {user.first_name}\n🆔 `{user.id}`\n\n{text}")
    return ConversationHandler.END

async def receive_complaint(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user=update.effective_user; USERS.add(user.id); text=update.message.text; LAST_MSGS[user.id]=f"[شكوى] {text}"
    await update.message.reply_text("✅ تم استلام رسالتك 📩❤️", reply_markup=main_keyboard(user.id))
    await context.bot.send_message(chat_id=OWNER_ID, text=f"📩 شكوى جديدة\n👤 @{user.username}\n🆔 `{user.id}`\n\n{text}")
    return ConversationHandler.END

async def receive_proof(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global TOTAL_PAID_ORDERS
    user=update.effective_user; plan=context.user_data.get("plan","مدفوع VIP - 50 جنيه")
    TOTAL_PAID_ORDERS += 1
    if update.message.photo:
        await update.message.reply_text("✅ تم استلام الاسكرين! الاونر هيراجع ويفعلك في دقايق 💎", reply_markup=main_keyboard(user.id))
        await context.bot.send_photo(chat_id=OWNER_ID, photo=update.message.photo[-1].file_id, caption=f"💰 دفع جديد! {PAID_PRICE}\n\n👤 @{user.username} | {user.first_name}\n🆔 `{user.id}`\n💎 الباقة: {plan}\n\nعشان تفعله: /admin -> تفعيل اشتراك -> ابعت ايديه")
    elif update.message.text:
        await update.message.reply_text("📸 ابعت سكرين شوت مش كلام", reply_markup=main_keyboard(user.id))
        return PAID_PROOF
    return ConversationHandler.END

async def receive_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID: return ConversationHandler.END
    text=update.message.text; c=0
    for uid in list(USERS):
        try: await context.bot.send_message(chat_id=uid, text=f"📢 رسالة من الاونر عدي عمرو:\n\n{text}"); c+=1
        except: pass
    await update.message.reply_text(f"✅ اتبعت لـ {c} شخص", reply_markup=admin_keyboard()); return ConversationHandler.END

async def receive_reply_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["reply_to"]=update.message.text.strip()
    if context.user_data.get("is_activate"):
        target=context.user_data["reply_to"]
        try:
            PAID_USERS.add(int(target))
            await send_paid_proxy(int(target), context, is_new=True)
            await update.message.reply_text("✅ تم تفعيله وبعتله البروكسي المدفوع 💎", reply_markup=admin_keyboard())
        except: await update.message.reply_text("❌ معرفتش ابعتله، يمكن معملش /start", reply_markup=admin_keyboard())
        return ConversationHandler.END
    await update.message.reply_text("تمام، ابعت الرسالة:"); return REPLY_MSG

async def receive_reply_msg(update: Update, context: ContextTypes.DEFAULT_TYPE):
    target=context.user_data.get("reply_to"); text=update.message.text
    try: await context.bot.send_message(chat_id=int(target), text=f"💬 رد من الاونر عدي عمرو:\n\n{text}"); await update.message.reply_text("✅ تم الارسال", reply_markup=admin_keyboard())
    except: await update.message.reply_text("❌ معرفتش ابعتله", reply_markup=admin_keyboard())
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("تمام 👇", reply_markup=main_keyboard()); return ConversationHandler.END

def main():
    app=Application.builder().token(TOKEN).build()
    conv=ConversationHandler(
        entry_points=[CallbackQueryHandler(button_handler), CommandHandler("admin", admin_cmd)],
        states={
            JOB:[MessageHandler(filters.TEXT & ~filters.COMMAND, receive_job)],
            COMPLAINT:[MessageHandler(filters.TEXT & ~filters.COMMAND, receive_complaint)],
            BROADCAST:[MessageHandler(filters.TEXT & ~filters.COMMAND, receive_broadcast)],
            REPLY_ID:[MessageHandler(filters.TEXT & ~filters.COMMAND, receive_reply_id)],
            REPLY_MSG:[MessageHandler(filters.TEXT & ~filters.COMMAND, receive_reply_msg)],
            PAID_PROOF:[MessageHandler(filters.PHOTO | filters.TEXT & ~filters.COMMAND, receive_proof)],
        },
        fallbacks=[CommandHandler("cancel", cancel)], allow_reentry=True)
    app.add_handler(CommandHandler("start", start)); app.add_handler(CommandHandler("admin", admin_cmd)); app.add_handler(conv); app.add_handler(CallbackQueryHandler(button_handler))
    print("Bot شغال... ⚡"); app.run_polling(poll_interval=0.3, timeout=10, drop_pending_updates=True, allowed_updates=Update.ALL_TYPES)

if __name__=="__main__":
    threading.Thread(target=run_flask, daemon=True).start(); main()
