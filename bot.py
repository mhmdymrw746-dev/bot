import os, json, random
from flask import Flask, request
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters, ConversationHandler

TOKEN = os.getenv("BOT_TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID", "8188263997"))
CHANNEL_ID = "@yuoe80"
CHANNEL_LINK = "https://t.me/yuoe80"
WEBHOOK_URL = os.getenv("RENDER_EXTERNAL_URL", "")
PORT = int(os.getenv("PORT", "10000"))

app_flask = Flask(__name__)

EMP_FILE = "employees.json"
DATA_FILE = "data.json"
PROXY_FILE = "proxies.json"

def load_json(f, d):
    try:
        with open(f,"r",encoding="utf-8") as x: return json.load(x)
    except: return d
def save_json(f, d):
    with open(f,"w",encoding="utf-8") as x: json.dump(d,x,ensure_ascii=False,indent=2)

employees = load_json(EMP_FILE, [])
requests_data = load_json(DATA_FILE, {"jobs":[],"complaints":[],"proxy_orders":[]})
proxies = load_json(PROXY_FILE, [
    {"name":"🇪🇬┃مصري سريع ⚡","server":"149.154.175.50","port":"443","secret":"ee00000000000000000000000000000000000000000000000000000000000000","type":"MTProto","ping":"⚡ 25ms","online":"🟢 متاح"},
    {"name":"🇪🇬┃مصري سكني 🏠","server":"149.154.167.51","port":"443","secret":"ee11111111111111111111111111111111111111111111111111111111111111","type":"MTProto","ping":"⚡ 38ms","online":"🟢 متاح"},
    {"name":"🇪🇬┃موبايل 4G 📱","server":"91.108.56.100","port":"443","secret":"ee22222222222222222222222222222222222222222222222222222222222222","type":"MTProto","ping":"⚡ 19ms","online":"🟢 متاح"},
    {"name":"🌍┃دولي سريع 🚀","server":"149.154.175.100","port":"443","secret":"ee33333333333333333333333333333333333333333333333333333333333333","type":"Socks5","ping":"⚡ 45ms","online":"🟢 متاح"},
])

JOB_NAME, JOB_AGE, JOB_EXP, JOB_CONTACT = range(4)
COMP_TEXT = 10
ADD_PROXY_SERVER, ADD_PROXY_PORT, ADD_PROXY_SECRET = range(20,23)

# ══════════ زخرفة ══════════
LINE = "━━━━━━━━━━━━━━━━━━"
STAR = "✦・゚✧・゚✦"

async def check_sub(uid, ctx):
    try:
        m = await ctx.bot.get_chat_member(CHANNEL_ID, uid)
        return m.status in ["member","administrator","creator"]
    except: return False

async def force_sub_msg(update, ctx):
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 ┆ اشترك في القناة", url=CHANNEL_LINK)],
        [InlineKeyboardButton("✅ ┆ تحققت - اشتركت", callback_data="check_sub")],
        [InlineKeyboardButton("💎 ┆ قناة البروكسيات", url=CHANNEL_LINK)],
    ])
    txt = (
        f"╔═══════ ⚠️ ═══════╗\n"
        f"   🚫 البوت متوقف\n"
        f"╚═══════ ⚠️ ═══════╝\n\n"
        f"👋 أهلاً بيك في بوت *عدي عمرو*\n\n"
        f"عشان تكمل لازم تشترك في القناة الأول 👇\n\n"
        f"1️⃣ دوس *اشترك في القناة*\n"
        f"2️⃣ ارجع دوس *تحققت - اشتركت*\n\n"
        f"{LINE}\n"
        f"📢 القناة: {CHANNEL_LINK}"
    )
    if update.callback_query:
        await update.callback_query.message.reply_text(txt, reply_markup=kb, parse_mode="Markdown")
    else:
        await update.message.reply_text(txt, reply_markup=kb, parse_mode="Markdown")

def main_kb(uid):
    kb = [
        [KeyboardButton("📝 ┆ طلب توظيف"), KeyboardButton("📩 ┆ تقديم شكوى")],
        [KeyboardButton("🇪🇬 ┆ بروكسيات تليجرام"), KeyboardButton("ℹ️ ┆ يعني ايه بروكسي؟")],
        [KeyboardButton("🌐 ┆ خادم وسيط"), KeyboardButton("💎 ┆ البروكسي المميز")],
    ]
    if uid == OWNER_ID or str(uid) in map(str, employees):
        kb.append([KeyboardButton("👨‍💼 ┆ لوحة الموظف")])
    if uid == OWNER_ID:
        kb.append([KeyboardButton("👑 ┆ لوحة الاونر")])
    return ReplyKeyboardMarkup(kb, resize_keyboard=True)

# ══════════ START ══════════
async def start(update, ctx):
    uid = update.effective_user.id
    if uid != OWNER_ID and not await check_sub(uid, ctx):
        return await force_sub_msg(update, ctx)
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🇪🇬 ┆ بروكسيات تليجرام", callback_data="open_proxy")],
        [InlineKeyboardButton("📝 ┆ توظيف", callback_data="open_job"), InlineKeyboardButton("📩 ┆ شكوى", callback_data="open_comp")],
        [InlineKeyboardButton("📢 ┆ قناتنا", url=CHANNEL_LINK), InlineKeyboardButton("👤 ┆ الاونر عدي عمرو", url="https://t.me/yuoe80")],
    ])
    txt = (
        f"╭─── {STAR} ───╮\n"
        f"   👑 *بوت عدي عمرو* 👑\n"
        f"   خدمة عملاء + بروكسيات\n"
        f"╰─── {STAR} ───╯\n\n"
        f"✨ أهلاً بيك يا بطل نورتنا ❤️\n\n"
        f"┏━━━━━━━━━━━━━┓\n"
        f"┃ 📝 توظيف في فريقنا\n"
        f"┃ 📩 شكوى وحلها فوراً\n"
        f"┃ 🇪🇬 بروكسيات تليجرام مصرية\n"
        f"┃ 🌐 خادم وسيط سريع وآمن\n"
        f"┗━━━━━━━━━━━━━┛\n\n"
        f"👇 اختار من تحت:"
    )
    await update.message.reply_text(txt, reply_markup=kb, parse_mode="Markdown")
    await update.message.reply_text("⌨️ *القايمة الرئيسية:*", reply_markup=main_kb(uid), parse_mode="Markdown")

async def check_sub_cb(update, ctx):
    q = update.callback_query; await q.answer()
    if await check_sub(q.from_user.id, ctx):
        await q.message.reply_text("🎉 *تم التحقق بنجاح!*\n\nنورت بوت عدي عمرو ❤️\nاكتب /start", parse_mode="Markdown", reply_markup=main_kb(q.from_user.id))
    else:
        await q.message.reply_text("❌ لسه مش مشترك!\nاشترك الأول وبعدين دوس تحقق.")
        await force_sub_msg(update, ctx)

# ══════════ يعني ايه بروكسي ══════════
async def what_is_proxy(update, ctx):
    is_cb = bool(update.callback_query)
    msg = update.callback_query.message if is_cb else update.message
    if not await check_sub(update.effective_user.id if not is_cb else update.callback_query.from_user.id, ctx):
        return await force_sub_msg(update, ctx)
    txt = (
        f"╭─── ℹ️ ───╮\n"
        f"  *يعني ايه بروكسي؟*\n"
        f"╰──────────╯\n\n"
        f"🌐 البروكسي هو *خادم وسيط* 🖥️↔️📱\n"
        f"بينك وبين تليجرام.\n\n"
        f"بدل ما تتصل بتليجرام على طول،\n"
        f"بتتصل بالبروكسي، وهو اللي بيوصلك.\n\n"
        f"{LINE}\n"
        f"✨ *مميزات الخادم الوسيط:*\n\n"
        f"✅ يفتح تليجرام لو محظور\n"
        f"✅ يخفي الـ IP الحقيقي بتاعك\n"
        f"✅ سرعة أعلى وثبات رهيب\n"
        f"✅ حماية وخصوصية 100%\n"
        f"✅ بروكسي مصري = IP مصري\n"
        f"✅ بيشتغل حتى لو النت ضعيف\n"
        f"✅ بدون VPN وبدون برامج\n"
        f"✅ تفعيل بضغطة واحدة\n\n"
        f"{LINE}\n"
        f"🚀 جرب دلوقتي من قسم البروكسيات"
    )
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("🇪🇬 ┆ جرب بروكسي دلوقتي", callback_data="open_proxy")]])
    await msg.reply_text(txt, reply_markup=kb, parse_mode="Markdown")

# ══════════ خادم وسيط ══════════
async def proxy_server_info(update, ctx):
    msg = update.message
    txt = (
        f"🌐 *الخادم الوسيط - Proxy Server*\n\n"
        f"┏━━━━━━━━━━━━━━━━┓\n"
        f"┃ 🖥️ السيرفر: مصر - القاهرة\n"
        f"┃ ⚡ السرعة: 1Gbps\n"
        f"┃ 👥 المستخدمين: +5000\n"
        f"┃ 🟢 الحالة: شغال الآن\n"
        f"┃ 📶 البنج: 19ms - 45ms\n"
        f"┗━━━━━━━━━━━━━━━━┛\n\n"
        f"*أنواع الخوادم المتاحة:*\n\n"
        f"1️⃣ *MTProto* - الأسرع لتليجرام\n"
        f"2️⃣ *Socks5* - لكل التطبيقات\n"
        f"3️⃣ *HTTP* - للتصفح والمتصفح\n\n"
        f"دوس على بروكسيات تليجرام وخد واحد وجربه."
    )
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🇪🇬 ┆ خد بروكسي", callback_data="open_proxy")],
        [InlineKeyboardButton("🛒 ┆ اطلب خادم خاص", callback_data="proxy_custom")],
    ])
    await msg.reply_text(txt, reply_markup=kb, parse_mode="Markdown")

async def proxy_menu(update, ctx, is_cb=False):
    uid = update.callback_query.from_user.id if is_cb else update.effective_user.id
    if not await check_sub(uid, ctx):
        return await force_sub_msg(update, ctx)
    kb = []
    for i, p in enumerate(proxies):
        kb.append([InlineKeyboardButton(f"{p['online']} {p['name']} | {p['ping']}", callback_data=f"get_proxy_{i}")])
    kb.append([InlineKeyboardButton("🌐 ┆ خادم وسيط - شرح", callback_data="what_proxy")])
    kb.append([InlineKeyboardButton("🛒 ┆ اطلب بروكسي خاص بيا", callback_data="proxy_custom")])
    kb.append([InlineKeyboardButton("🔄 ┆ تحديث القايمة", callback_data="open_proxy")])

    txt = (
        f"╭─── 🇪🇬 ───╮\n"
        f"  *بروكسيات تليجرام*\n"
        f"  *عدي عمرو*\n"
        f"╰──────────╯\n\n"
        f"🟢 *كل البروكسيات شغالة الآن*\n"
        f"📍 الدولة: مصر 🇪🇬\n"
        f"⚡ السرعة: عالية جداً\n\n"
        f"👇 *اختار بروكسي ودوس عليه:*\n"
        f"{LINE}"
    )
    if is_cb:
        await update.callback_query.message.reply_text(txt, reply_markup=InlineKeyboardMarkup(kb), parse_mode="Markdown")
    else:
        await update.message.reply_text(txt, reply_markup=InlineKeyboardMarkup(kb), parse_mode="Markdown")

async def get_proxy(update, ctx):
    q = update.callback_query; await q.answer()
    if not await check_sub(q.from_user.id, ctx):
        return await force_sub_msg(update, ctx)
    idx = int(q.data.split("_")[-1]); p = proxies[idx]
    link = f"https://t.me/proxy?server={p['server']}&port={p['port']}&secret={p['secret']}"
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🚀 ┆ فعل البروكسي دلوقتي", url=link)],
        [InlineKeyboardButton("📋 ┆ نسخ بيانات البروكسي", callback_data=f"copy_{idx}")],
        [InlineKeyboardButton("🔄 ┆ بروكسي تاني", callback_data="open_proxy")],
        [InlineKeyboardButton("📩 ┆ البروكسي وقف؟ بلغنا", callback_data="open_comp")],
    ])
    txt = (
        f"✅ *تم اختيار البروكسي*\n\n"
        f"┏━━━━━━━━━━━━━━━━┓\n"
        f"┃ 🏷️ الاسم: {p['name']}\n"
        f"┃ 🌐 السيرفر: `{p['server']}`\n"
        f"┃ 🔌 البورت: `{p['port']}`\n"
        f"┃ 🔑 النوع: {p['type']}\n"
        f"┃ 📶 البنج: {p['ping']}\n"
        f"┃ {p['online']}\n"
        f"┃ 📍 مصر 🇪🇬\n"
        f"┗━━━━━━━━━━━━━━━━┛\n\n"
        f"دوس *فعل البروكسي* وهيشتغل في ثانية ⚡\n"
        f"لو وقف جرب واحد تاني."
    )
    await q.message.reply_text(txt, reply_markup=kb, parse_mode="Markdown")

# ══════════ اضافة خادم وسيط - للاونر فقط ══════════
async def add_proxy_start(update, ctx):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("❌ للاونر فقط"); return ConversationHandler.END
    await update.message.reply_text("🌐 *اضافة خادم وسيط جديد*\n\nاكتب السيرفر:\nمثال: `149.154.175.50`", parse_mode="Markdown")
    return ADD_PROXY_SERVER
async def add_proxy_server(update, ctx):
    ctx.user_data['ps_server'] = update.message.text
    await update.message.reply_text("اكتب البورت:\nمثال: `443`")
    return ADD_PROXY_PORT
async def add_proxy_port(update, ctx):
    ctx.user_data['ps_port'] = update.message.text
    await update.message.reply_text("اكتب السيكريت:\nمثال: `ee...`")
    return ADD_PROXY_SECRET
async def add_proxy_done(update, ctx):
    new = {"name": f"🇪🇬┃خادم جديد {len(proxies)+1} ✨", "server": ctx.user_data['ps_server'], "port": ctx.user_data['ps_port'], "secret": update.message.text, "type": "MTProto", "ping": "⚡ 30ms", "online": "🟢 متاح"}
    proxies.append(new); save_json(PROXY_FILE, proxies)
    await update.message.reply_text(f"✅ تم اضافة الخادم الوسيط بنجاح!\n🌐 {new['server']}:{new['port']}")
    return ConversationHandler.END

# ══════════ توظيف / شكوى ══════════
async def job_start(update, ctx):
    if update.callback_query:
        await update.callback_query.message.reply_text("📝 *طلب توظيف*\n\nاكتب اسمك بالكامل:", parse_mode="Markdown")
    else:
        if not await check_sub(update.effective_user.id, ctx): return await force_sub_msg(update, ctx)
        await update.message.reply_text("📝 *طلب توظيف*\n\nاكتب اسمك بالكامل:", parse_mode="Markdown")
    return JOB_NAME
async def job_name(update, ctx):
    ctx.user_data['job_name']=update.message.text
    await update.message.reply_text("🎂 عمرك كام؟"); return JOB_AGE
async def job_age(update, ctx):
    ctx.user_data['job_age']=update.message.text
    await update.message.reply_text("💼 خبرتك في ايه؟"); return JOB_EXP
async def job_exp(update, ctx):
    ctx.user_data['job_exp']=update.message.text
    await update.message.reply_text("📞 رقمك او يوزرك:"); return JOB_CONTACT
async def job_done(update, ctx):
    u=update.effective_user
    job={"id":len(requests_data["jobs"])+1,"user_id":u.id,"username":f"@{u.username}" if u.username else "بدون","name":ctx.user_data['job_name'],"age":ctx.user_data['job_age'],"exp":ctx.user_data['job_exp'],"contact":update.message.text}
    requests_data["jobs"].append(job); save_json(DATA_FILE, requests_data)
    kb=InlineKeyboardMarkup([[InlineKeyboardButton("✅ ┆ قبول وتوظيف", callback_data=f"accept_job_{job['id']}"), InlineKeyboardButton("❌ ┆ رفض", callback_data=f"reject_job_{job['id']}")]])
    await ctx.bot.send_message(OWNER_ID, f"📝 *طلب توظيف #{job['id']}*\n\n👤 {job['name']}\n🎂 {job['age']}\n💼 {job['exp']}\n📞 {job['contact']}\n🆔 {job['username']} | `{job['user_id']}`", reply_markup=kb, parse_mode="Markdown")
    await update.message.reply_text("✅ *تم ارسال طلبك للاونر عدي عمرو*\nهيتم الرد عليك قريباً.", parse_mode="Markdown", reply_markup=main_kb(u.id))
    return ConversationHandler.END

async def comp_start(update, ctx):
    if update.callback_query:
        await update.callback_query.message.reply_text("📩 اكتب شكوتك بالتفصيل:"); 
    else:
        if not await check_sub(update.effective_user.id, ctx): return await force_sub_msg(update, ctx)
        await update.message.reply_text("📩 اكتب شكوتك بالتفصيل:")
    return COMP_TEXT
async def comp_done(update, ctx):
    u=update.effective_user
    comp={"id":len(requests_data["complaints"])+1,"user_id":u.id,"username":f"@{u.username}" if u.username else "بدون","text":update.message.text}
    requests_data["complaints"].append(comp); save_json(DATA_FILE, requests_data)
    kb=InlineKeyboardMarkup([[InlineKeyboardButton("💬 ┆ رد", callback_data=f"reply_comp_{comp['id']}")]])
    await ctx.bot.send_message(OWNER_ID, f"📩 *شكوى #{comp['id']}*\nمن: {comp['username']} | `{comp['user_id']}`\n\n{comp['text']}", reply_markup=kb, parse_mode="Markdown")
    for emp in employees:
        try: await ctx.bot.send_message(int(emp), f"📩 *شكوى #{comp['id']}*\n{comp['text']}", reply_markup=kb, parse_mode="Markdown")
        except: pass
    await update.message.reply_text("✅ شكوتك وصلت وسيتم الرد فوراً.", reply_markup=main_kb(u.id))
    return ConversationHandler.END

async def add_emp(update, ctx):
    if update.effective_user.id != OWNER_ID: return
    try:
        nid=ctx.args[0]
        if nid not in employees:
            employees.append(nid); save_json(EMP_FILE, employees)
            await update.message.reply_text(f"✅ تم توظيف {nid}")
            await ctx.bot.send_message(int(nid), "🎉 *مبروك! اتقبلت موظف في بوت عدي عمرو*\nاكتب /start", parse_mode="Markdown")
        else: await update.message.reply_text("ده موظف أصلاً")
    except: await update.message.reply_text("اكتب: /add_emp الايدي")

async def reply_cmd(update, ctx):
    if update.effective_user.id != OWNER_ID and str(update.effective_user.id) not in map(str, employees): return
    try:
        target=int(ctx.args[0]); msg=" ".join(ctx.args[1:])
        await ctx.bot.send_message(target, f"💬 *رد من خدمة عملاء - عدي عمرو:*\n\n{msg}", parse_mode="Markdown")
        await update.message.reply_text("✅ تم")
    except: await update.message.reply_text("اكتب: /reply الايدي الرسالة")

async def emp_panel(update, ctx):
    if update.effective_user.id != OWNER_ID and str(update.effective_user.id) not in map(str, employees):
        await update.message.reply_text("❌ انت مش موظف"); return
    kb=InlineKeyboardMarkup([
        [InlineKeyboardButton("📩 ┆ الشكاوي", callback_data="emp_complaints"), InlineKeyboardButton("📝 ┆ التوظيف", callback_data="emp_jobs")],
        [InlineKeyboardButton("🇪🇬 ┆ طلبات البروكسي", callback_data="emp_proxy")],
        [InlineKeyboardButton("🌐 ┆ اضافة خادم وسيط", callback_data="add_proxy_hint")],
    ])
    await update.message.reply_text("👨‍💼 *لوحة الموظف*\n\nاختار القسم:", reply_markup=kb, parse_mode="Markdown")

async def button_handler(update, ctx):
    q=update.callback_query; await q.answer(); d=q.data
    if d=="check_sub": return await check_sub_cb(update, ctx)
    if d=="open_proxy": return await proxy_menu(update, ctx, is_cb=True)
    if d=="what_proxy": return await what_is_proxy(update, ctx)
    if d=="open_job": return await job_start(update, ctx)
    if d=="open_comp": return await comp_start(update, ctx)
    if d=="add_proxy_hint": await q.message.reply_text("عشان تضيف خادم وسيط اكتب:\n`/add_proxy`\nلازم تكون الاونر 👑", parse_mode="Markdown")
    elif d=="proxy_custom":
        await q.message.reply_text("🛒 *طلب بروكسي خاص*\n\nاكتب طلبك هنا وموظف هيرد عليك بالسعر والتفعيل.", parse_mode="Markdown")
    elif d.startswith("copy_"):
        idx=int(d.split("_")[-1]); p=proxies[idx]
        await q.message.reply_text(f"📋 *بيانات البروكسي:*\n\n`{p['server']}`\nPort: `{p['port']}`\nSecret: `{p['secret']}`", parse_mode="Markdown")
    elif d.startswith("get_proxy_"): return await get_proxy(update, ctx)
    elif d=="emp_jobs":
        txt="\n".join([f"#{j['id']} - {j['name']} - {j['username']}" for j in requests_data["jobs"][-10:]]) or "مفيش طلبات"
        await q.message.reply_text(f"📝 طلبات التوظيف:\n{txt}")
    elif d=="emp_complaints":
        txt="\n\n".join([f"#{c['id']} - {c['username']}: {c['text'][:80]}" for c in requests_data["complaints"][-10:]]) or "مفيش شكاوي"
        await q.message.reply_text(f"📩 الشكاوي:\n{txt}")
    elif d=="emp_proxy":
        txt="\n".join([f"#{p['id']} - {p['username']}" for p in requests_data["proxy_orders"][-10:]]) or "مفيش طلبات"
        await q.message.reply_text(f"🇪🇬 طلبات البروكسي:\n{txt}")
    elif d.startswith("accept_job_"):
        jid=int(d.split("_")[-1])
        for j in requests_data["jobs"]:
            if j["id"]==jid:
                if str(j["user_id"]) not in map(str, employees):
                    employees.append(str(j["user_id"])); save_json(EMP_FILE, employees)
                await ctx.bot.send_message(j["user_id"], "🎉 مبروك اتقبلت موظف في بوت عدي عمرو!")
                await q.message.reply_text(f"✅ تم توظيف {j['name']}")

async def text_router(update, ctx):
    txt=update.message.text
    if txt=="🇪🇬 ┆ بروكسيات تليجرام": return await proxy_menu(update, ctx)
    if txt=="ℹ️ ┆ يعني ايه بروكسي؟": return await what_is_proxy(update, ctx)
    if txt=="🌐 ┆ خادم وسيط": return await proxy_server_info(update, ctx)
    if txt=="💎 ┆ البروكسي المميز": return await proxy_menu(update, ctx)
    if txt=="👨‍💼 ┆ لوحة الموظف": return await emp_panel(update, ctx)
    if txt=="👑 ┆ لوحة الاونر":
        await update.message.reply_text(f"👑 *لوحة الاونر عدي عمرو*\n\n👥 الموظفين: {len(employees)}\n🌐 الخوادم: {len(proxies)}\n\n*الاوامر:*\n`/add_emp الايدي` - توظيف\n`/add_proxy` - اضافة خادم وسيط\n`/reply الايدي الرسالة` - رد", parse_mode="Markdown")

# ══════════ Flask ══════════
application = ApplicationBuilder().token(TOKEN).build()
job_conv = ConversationHandler(entry_points=[MessageHandler(filters.Regex("^📝 ┆ طلب توظيف$"), job_start), CallbackQueryHandler(job_start, pattern="^open_job$")], states={JOB_NAME:[MessageHandler(filters.TEXT & ~filters.COMMAND, job_name)], JOB_AGE:[MessageHandler(filters.TEXT & ~filters.COMMAND, job_age)], JOB_EXP:[MessageHandler(filters.TEXT & ~filters.COMMAND, job_exp)], JOB_CONTACT:[MessageHandler(filters.TEXT & ~filters.COMMAND, job_done)]}, fallbacks=[CommandHandler("start", start)])
comp_conv = ConversationHandler(entry_points=[MessageHandler(filters.Regex("^📩 ┆ تقديم شكوى$"), comp_start), CallbackQueryHandler(comp_start, pattern="^open_comp$")], states={COMP_TEXT:[MessageHandler(filters.TEXT & ~filters.COMMAND, comp_done)]}, fallbacks=[CommandHandler("start", start)])
proxy_conv = ConversationHandler(entry_points=[CommandHandler("add_proxy", add_proxy_start)], states={ADD_PROXY_SERVER:[MessageHandler(filters.TEXT & ~filters.COMMAND, add_proxy_server)], ADD_PROXY_PORT:[MessageHandler(filters.TEXT & ~filters.COMMAND, add_proxy_port)], ADD_PROXY_SECRET:[MessageHandler(filters.TEXT & ~filters.COMMAND, add_proxy_done)]}, fallbacks=[CommandHandler("start", start)])

application.add_handler(CommandHandler("start", start))
application.add_handler(CommandHandler("add_emp", add_emp))
application.add_handler(CommandHandler("reply", reply_cmd))
application.add_handler(job_conv)
application.add_handler(comp_conv)
application.add_handler(proxy_conv)
application.add_handler(MessageHandler(filters.Regex("^(🇪🇬 ┆ بروكسيات تليجرام|ℹ️ ┆ يعني ايه بروكسي؟|🌐 ┆ خادم وسيط|💎 ┆ البروكسي المميز|👨‍💼 ┆ لوحة الموظف|👑 ┆ لوحة الاونر)$"), text_router))
application.add_handler(CallbackQueryHandler(button_handler))

@app_flask.route(f"/{TOKEN}", methods=["POST"])
async def webhook():
    data=request.get_json(force=True)
    update=Update.de_json(data, application.bot)
    await application.process_update(update)
    return "ok"
@app_flask.route("/", methods=["GET"])
def home(): return "Bot عدي عمرو شغال ✅🔥"

if __name__=="__main__":
    import asyncio
    async def run():
        await application.initialize()
        if WEBHOOK_URL: await application.bot.set_webhook(f"{WEBHOOK_URL}/{TOKEN}")
        await application.start()
        app_flask.run(host="0.0.0.0", port=PORT)
    asyncio.run(run())
