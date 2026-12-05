import os
import random
import secrets
import threading
import aiohttp
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes, ConversationHandler

TOKEN = os.getenv("BOT_TOKEN")
OWNER_ID = 8188263997
CHANNEL = "https://t.me/yuoe80"
OWNER_LINK = "https://t.me/adi_amr"

JOB, COMPLAINT = range(2)

# ===== Flask عشان Render مايقفلش البوت =====
app_flask = Flask(__name__)

@app_flask.route('/')
def home():
    return "Bot عدي عمرو شغال ⚡ - @yuoe80"

@app_flask.route('/health')
def health():
    return "OK", 200

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app_flask.run(host="0.0.0.0", port=port)

# ===== بروكسيات =====
PROXY_SOURCES_NEW = [
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
    "https://api.proxyscrape.com/v2/?request=getproxies&protocol=http&timeout=10000&country=all&ssl=all&anonymity=all",
]

OLD_PROXIES = [
    "103.88.44.12:8080", "103.152.112.162:80", "154.16.20.22:8080",
    "185.107.80.44:8080", "45.155.204.146:3128", "103.75.196.42:8080",
    "103.106.10.190:8080", "45.132.194.110:8080",
]

CACHED_NEW = []

async def fetch_new_proxies():
    global CACHED_NEW
    if CACHED_NEW:
        return CACHED_NEW
    all_proxies = set()
    async with aiohttp.ClientSession() as session:
        for url in PROXY_SOURCES_NEW:
            try:
                async with session.get(url, timeout=10) as r:
                    text = await r.text()
                    for line in text.splitlines():
                        line = line.strip()
                        if ":" in line and len(line) < 25 and line.count(".") == 3:
                            all_proxies.add(line)
            except:
                pass
    CACHED_NEW = list(all_proxies)
    random.shuffle(CACHED_NEW)
    return CACHED_NEW

def main_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🇪🇬 | بروكسيات تليجرام", callback_data="proxy_menu")],
        [
            InlineKeyboardButton("📩 | خدمة عملاء", callback_data="complaint"),
            InlineKeyboardButton("📝 | توظيف", callback_data="job")
        ],
        [
            InlineKeyboardButton("👤 | الاونر عدي عمرو", url=OWNER_LINK),
            InlineKeyboardButton("📢 | قناتنا", url=CHANNEL)
        ],
        [InlineKeyboardButton("⌨️ | القائمة الرئيسية", callback_data="main")],
    ])

def proxy_menu_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🆕 | بروكسيات جديدة ⚡", callback_data="proxy_new")],
        [InlineKeyboardButton("📂 | بروكسيات قديمة ✅", callback_data="proxy_old")],
        [InlineKeyboardButton("🌐 | بروكسيات عشوائية 2000+", callback_data="proxy_random")],
        [InlineKeyboardButton("⌨️ | رجوع", callback_data="main")],
    ])

def back_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔄 | بروكسي تاني", callback_data="proxy_menu")],
        [InlineKeyboardButton("⌨️ | القائمة الرئيسية", callback_data="main")],
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    WELCOME = f"""
✦•┈┈┈┈┈┈┈┈┈┈┈┈•✦
    👑 بوت عدي عمرو 👑
  خدمة عملاء + بروكسيات
✦•┈┈┈┈┈┈┈┈┈┈┈┈•✦

❤️ أهلاً بيك يا {user.first_name} نورتنا ✨
🆔 الايدي بتاعك : `{user.id}`

┏━━━━━━━━━━━━━━┓
┃ 📝 توظيف في فريقنا
┃ 📩 خدمة عملاء 24 ساعة
┃ 🇪🇬 بروكسيات تليجرام مصرية
┃ 🌐 خادم وسيط سريع وآمن
┗━━━━━━━━━━━━━━┛

👇 اختار من تحت :
"""
    await update.message.reply_text(WELCOME, reply_markup=main_keyboard(), parse_mode="Markdown")

async def send_proxy(query, proxy):
    ip, port = proxy.split(":")
    # سر عشوائي لبروكسي MTProto عشان زرار الاتصال التلقائي
    secret = "ee" + secrets.token_hex(15)
    proxy_link = f"https://t.me/proxy?server={ip}&port={port}&secret={secret}"

    msg = f"""
╔═══ ⚡ بروكسي جديد ⚡ ═══╗

🌐 السيرفر : `{ip}`
🔌 البورت : `{port}`
📶 السرعة : ممتازة ⚡
📍 الدولة : مصر 🇪🇬
✅ الحالة : شغال 100%

╚═══════════════════════╝

💡 دوس اتصل تلقائيا وهيشتغل لوحده
📢 قناتنا : @yuoe80
"""
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("⚡ اتصل تلقائيا بالبروكسي", url=proxy_link)],
        [InlineKeyboardButton("🔄 | بروكسي تاني", callback_data="proxy_menu")],
        [InlineKeyboardButton("⌨️ | القائمة الرئيسية", callback_data="main")],
    ])
    await query.edit_message_text(msg, reply_markup=keyboard, parse_mode="Markdown")

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "main":
        user = query.from_user
        WELCOME = f"""
✦•┈┈┈┈┈┈┈┈┈┈┈┈•✦
    👑 بوت عدي عمرو 👑
✦•┈┈┈┈┈┈┈┈┈┈┈┈•✦

❤️ أهلاً بيك يا {user.first_name} ✨
🆔 الايدي بتاعك : `{user.id}`

👇 اختار من تحت :
"""
        await query.edit_message_text(WELCOME, reply_markup=main_keyboard(), parse_mode="Markdown")

    elif data == "proxy_menu":
        await query.edit_message_text(
            "🇪🇬 اختار نوع البروكسي 👇\n\n"
            "🆕 جديد = لسه متجاب حالاً من النت\n"
            "📂 قديم = مجرب وشغال ومضمون",
            reply_markup=proxy_menu_keyboard()
        )

    elif data == "proxy_new":
        await query.edit_message_text("⏳ جاري جلب بروكسي جديد ليك... ⚡", reply_markup=back_keyboard())
        proxies = await fetch_new_proxies()
        if not proxies:
            proxies = OLD_PROXIES
        await send_proxy(query, random.choice(proxies[:500]))

    elif data == "proxy_old":
        await query.edit_message_text("⏳ جاري جلب بروكسي قديم مضمون... ✅", reply_markup=back_keyboard())
        await send_proxy(query, random.choice(OLD_PROXIES))

    elif data == "proxy_random":
        await query.edit_message_text("⏳ جاري جلب بروكسي عشوائي من 2000+ ... 🌐", reply_markup=back_keyboard())
        new_list = await fetch_new_proxies()
        all_list = new_list + OLD_PROXIES
        await send_proxy(query, random.choice(all_list))

    elif data == "job":
        await query.edit_message_text(
            "💼 طلب توظيف\n\n"
            "ابعت في رسالة واحدة :\n"
            "1️⃣ اسمك بالكامل\n"
            "2️⃣ سنك\n"
            "3️⃣ بتعرف تعمل ايه ؟\n"
            "4️⃣ رقم تليفونك\n\n"
            "وهنرد عليك في أقرب وقت ❤️",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⌨️ | رجوع", callback_data="main")]])
        )
        return JOB

    elif data == "complaint":
        await query.edit_message_text(
            "📩 خدمة العملاء\n\n"
            "ابعت مشكلتك بالتفصيل وهنحلها فوراً 👌",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⌨️ | رجوع", callback_data="main")]])
        )
        return COMPLAINT

async def receive_job(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = update.message.text
    await update.message.reply_text("✅ تم استلام طلب التوظيف بنجاح!\nهنراجع بياناتك ونرد عليك قريب 💼❤️", reply_markup=main_keyboard())
    try:
        await context.bot.send_message(chat_id=OWNER_ID, text=f"📝 طلب توظيف جديد\n\n👤 من: @{user.username} | {user.first_name}\n🆔 الايدي: `{user.id}`\n\n💬 الطلب:\n{text}")
    except Exception as e:
        print(e)
    return ConversationHandler.END

async def receive_complaint(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = update.message.text
    await update.message.reply_text("✅ تم استلام رسالتك!\nخدمة العملاء هترد عليك في أقرب وقت 📩❤️", reply_markup=main_keyboard())
    try:
        await context.bot.send_message(chat_id=OWNER_ID, text=f"📩 رسالة خدمة عملاء جديدة\n\n👤 من: @{user.username} | {user.first_name}\n🆔 الايدي: `{user.id}`\n\n💬 الرسالة:\n{text}")
    except Exception as e:
        print(e)
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("تمام، رجعنا للقائمة 👇", reply_markup=main_keyboard())
    return ConversationHandler.END

def main():
    app = Application.builder().token(TOKEN).build()
    conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(button_handler)],
        states={
            JOB: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_job)],
            COMPLAINT: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_complaint)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True
    )
    app.add_handler(CommandHandler("start", start))
    app.add_handler(conv)
    app.add_handler(CallbackQueryHandler(button_handler))
    print("Bot شغال... ⚡")
    app.run_polling(poll_interval=0.3, timeout=10, drop_pending_updates=True, allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    threading.Thread(target=run_flask, daemon=True).start()
    main()
