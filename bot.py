import os, re, requests, asyncio, yt_dlp, random, math
from datetime import date, datetime
from flask import Flask, request
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters
from PIL import Image, ImageDraw, ImageFont
import io

# ============ بياناتك المحفوظة ============
TOKEN_BOT = os.getenv("TOKEN_BOT")
OWNER_ID = 8188263997
OWNER_USERNAME = "adi_amr"
CHANNEL_USERNAME = "yuoe80"
CHANNEL_LINK = "https://t.me/yuoe80"
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

app_flask = Flask(__name__)

# ============ الداتا ============
users_db = set()
user_points = {}
user_last_daily = {}
user_referrals = {}
user_names = {}
user_state = {}  # create_video / support / broadcast / reply
support_tickets = {}  # ticket_id -> {user_id, text, status}
last_video_url = {}
broadcast_mode = set()
reply_to_user = {}  # owner_id -> user_id to reply

# ============ ادوات ============
def expand_url(url):
    try:
        r = requests.head(url, allow_redirects=True, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        return r.url
    except:
        try:
            r = requests.get(url, allow_redirects=True, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
            return r.url
        except:
            return url

def is_owner_user(user):
    if user.id == OWNER_ID: return True
    if user.username and user.username.lower() == OWNER_USERNAME.lower(): return True
    return False

def get_rank(points):
    if points >= 200: return "👑 اسطورة NIDA"
    if points >= 100: return "💎 VIP ELITE"
    if points >= 50: return "🔥 محترف"
    if points >= 20: return "⭐ نشيط"
    if points >= 10: return "🌱 صاعد"
    return "🆕 جديد"

async def is_subscribed(context, user_id):
    try:
        m = await context.bot.get_chat_member(f"@{CHANNEL_USERNAME}", user_id)
        return m.status in ["member", "administrator", "creator"]
    except:
        return True

# ============ الكيبوردات - كله ازرار ============
def subscribe_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 اشترك في القناة | @yuoe80", url=CHANNEL_LINK)],
        [InlineKeyboardButton("✅ انا اشتركت - تحقق", callback_data="check_sub")],
    ])

def main_kb(is_owner=False, uid=0):
    pts = user_points.get(uid, 0)
    kb = [
        [InlineKeyboardButton(f"👤 {user_names.get(uid,'مستخدم')} | 🪙 {pts} | {get_rank(pts)}", callback_data="profile")],
        [InlineKeyboardButton("📥 تنزيل فيديوهات", callback_data="section_download")],
        [InlineKeyboardButton("🎬 انشاء فيديو من كلامك", callback_data="section_create")],
        [InlineKeyboardButton("🆘 الدعم والتواصل", callback_data="section_support")],
        [InlineKeyboardButton("🎁 هديتي اليومية", callback_data="daily"), InlineKeyboardButton("👥 دعوة واكسب", callback_data="invite")],
        [InlineKeyboardButton("🏆 المتصدرين", callback_data="leaderboard"), InlineKeyboardButton("📊 احصائياتي", callback_data="stats")],
        [InlineKeyboardButton("ℹ️ عن البوت", callback_data="about")],
    ]
    if is_owner:
        kb.append([InlineKeyboardButton("👑 لوحة الاونر - ازرار فقط", callback_data="owner_panel")])
    return InlineKeyboardMarkup(kb)

def download_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🎵 تيك توك - بدون علامة", callback_data="site_tiktok"), InlineKeyboardButton("📸 انستا ريلز", callback_data="site_insta")],
        [InlineKeyboardButton("▶️ يوتيوب / شورتس", callback_data="site_youtube"), InlineKeyboardButton("📘 فيسبوك", callback_data="site_facebook")],
        [InlineKeyboardButton("🐦 تويتر / X", callback_data="site_twitter"), InlineKeyboardButton("👻 سناب شات", callback_data="site_snap")],
        [InlineKeyboardButton("📌 بينترست", callback_data="site_pinterest"), InlineKeyboardButton("🎵 كواي", callback_data="site_kwai")],
        [InlineKeyboardButton("🖼️ صور الفيديو - الغلاف", callback_data="images_info")],
        [InlineKeyboardButton("🎵 تحويل لصوت MP3", callback_data="audio_info")],
        [InlineKeyboardButton("📥 ابعت لينك دلوقتي", callback_data="how_download")],
        [InlineKeyboardButton("⬅️ القائمة الرئيسية", callback_data="back")],
    ])

def create_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✨ فيديو نص متحرك", callback_data="create_text")],
        [InlineKeyboardButton("🌅 فيديو اقتباس", callback_data="create_quote")],
        [InlineKeyboardButton("🎂 فيديو عيد ميلاد", callback_data="create_birthday")],
        [InlineKeyboardButton("❤️ فيديو حب / رومانسي", callback_data="create_love")],
        [InlineKeyboardButton("🕌 فيديو ديني", callback_data="create_islamic")],
        [InlineKeyboardButton("⚽ فيديو رياضي", callback_data="create_sport")],
        [InlineKeyboardButton("✍️ اكتب فكرتك بنفسك", callback_data="create_custom")],
        [InlineKeyboardButton("⬅️ القائمة الرئيسية", callback_data="back")],
    ])

def support_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🐛 بلاغ مشكلة", callback_data="support_bug")],
        [InlineKeyboardButton("💡 اقتراح للبوت", callback_data="support_idea")],
        [InlineKeyboardButton("❓ سؤال", callback_data="support_question")],
        [InlineKeyboardButton("🗣️ كلم الاونر مباشرة", callback_data="support_talk")],
        [InlineKeyboardButton("📋 تذاكري", callback_data="my_tickets")],
        [InlineKeyboardButton("⬅️ القائمة الرئيسية", callback_data="back")],
    ])

def owner_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 اذاعة للكل", callback_data="owner_broadcast")],
        [InlineKeyboardButton("👥 المستخدمين", callback_data="owner_users")],
        [InlineKeyboardButton("🎁 ادي نقاط للكل +10", callback_data="owner_give_all")],
        [InlineKeyboardButton("🆘 تذاكر الدعم", callback_data="owner_tickets")],
        [InlineKeyboardButton("📊 احصائيات البوت", callback_data="owner_stats")],
        [InlineKeyboardButton("📥 اخر الفيديوهات", callback_data="owner_logs")],
        [InlineKeyboardButton("🔄 تصفير النقاط", callback_data="owner_reset_confirm")],
        [InlineKeyboardButton("⬅️ القائمة الرئيسية", callback_data="back")],
    ])

def owner_tickets_kb():
    kb = []
    for tid, t in list(support_tickets.items())[-8:]:
        status = "🟢 جديد" if t['status'] == "new" else "🟡 تم الرد"
        kb.append([InlineKeyboardButton(f"{status} | #{tid} | {t['user_name']}", callback_data=f"ticket_{tid}")])
    kb.append([InlineKeyboardButton("⬅️ لوحة الاونر", callback_data="owner_panel")])
    return InlineKeyboardMarkup(kb)

def back_kb(cb="back"):
    return InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ رجوع", callback_data=cb)]])

# ============ نصوص ============
WELCOME = """
╔══════════════════════╗
   ✨ **NIDA ULTRA BOT** ✨
╚══════════════════════╝

👋 اهلا بيك يا **{name}**

┏━━━━━━━━━━━━━━━━━━┓
┃ 🏆 رتبتك: {rank}
┃ 🪙 نقاطك: {pts}
┃ 📢 قناتنا: @yuoe80
┃ 👑 الاونر: @adi_amr
┗━━━━━━━━━━━━━━━━━━┛

**اختار قسم من تحت 👇**

📥 **تنزيل** - اي فيديو من اي منصة
🎬 **انشاء** - اكتب فكرتك وانا اعمل فيديو
🆘 **الدعم** - كلم الاونر مباشرة

{owner_tag}
"""

ABOUT_TEXT = """
✨ **NIDA ULTRA - بوتك الشامل**

📥 **تنزيل فيديوهات**
من تيك توك - انستا - يوتيوب - فيس - تويتر - سناب
حتى لو اللينك مختصر bit.ly / vt.tiktok.com
بدون علامة مائية + تحويل MP3 + صور الفيديو

🎬 **انشاء فيديوهات**
اكتب اي فكرة - اقتباس - عيد ميلاد - حب - ديني
وانا اعملك فيديو جاهز للنشر

🆘 **الدعم**
اكتب مشكلتك والاونر هيرد عليك كانه بيكلمك

📢 **قناتنا:** https://t.me/yuoe80
👑 **الاونر:** @adi_amr
🆔 **ايدي الاونر:** 8188263997
"""

# ============ انشاء فيديو - توليد صورة / فيديو ============
def create_video_image(text, style="general"):
    # الوان حسب الستايل
    styles = {
        "general": [(30,30,60), (80,20,120)],
        "love": [(120,20,60), (200,50,100)],
        "islamic": [(10,80,60), (20,120,80)],
        "birthday": [(120,60,10), (220,140,30)],
        "sport": [(10,60,120), (20,150,200)],
        "quote": [(20,20,20), (80,80,80)],
    }
    c1, c2 = styles.get(style, styles["general"])
    W, H = 1080, 1080
    img = Image.new("RGB", (W, H))
    draw = ImageDraw.Draw(img)
    for y in range(H):
        r = int(c1[0] + (c2[0]-c1[0]) * y / H)
        g = int(c1[1] + (c2[1]-c1[1]) * y / H)
        b = int(c1[2] + (c2[2]-c1[2]) * y / H)
        draw.line([(0, y), (W, y)], fill=(r, g, b))
    # زخرفة
    for i in range(5):
        draw.ellipse([random.randint(0,W)-100, random.randint(0,H)-100, random.randint(0,W)+100, random.randint(0,H)+100], outline=(255,255,255,30), width=3)
    # النص
    try:
        font_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 70)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 35)
    except:
        font_big = ImageFont.load_default()
        font_small = ImageFont.load_default()
    # تقسيم النص
    words = text.split()
    lines = []
    cur = ""
    for w in words:
        if len(cur + " " + w) > 22:
            lines.append(cur); cur = w
        else:
            cur = cur + " " + w if cur else w
    if cur: lines.append(cur)
    lines = lines[:6]
    total_h = len(lines) * 90
    y0 = (H - total_h) // 2 - 50
    draw.text((W//2, 120), "✨ NIDA ✨", font=font_big, fill=(255,255,255), anchor="mm")
    for i, line in enumerate(lines):
        draw.text((W//2, y0 + i*90), line, font=font_big, fill=(255,255,255), anchor="mm", stroke_width=2, stroke_fill=(0,0,0))
    draw.text((W//2, H-120), "📢 @yuoe80  |  👑 @adi_amr", font=font_small, fill=(255,255,255), anchor="mm")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=95)
    buf.seek(0)
    return buf

# ============ تحميل ============
def download_video(url):
    url = expand_url(url)
    opts = {'format': 'best[ext=mp4]/best', 'outtmpl': '/tmp/%(id)s.%(ext)s', 'quiet': True, 'noplaylist': True, 'max_filesize': 50*1024*1024}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)
        return filename, info

def download_audio_only(url):
    url = expand_url(url)
    opts = {'format': 'bestaudio/best', 'outtmpl': '/tmp/%(id)s.%(ext)s', 'quiet': True, 'noplaylist': True, 'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3', 'preferredquality': '192'}]}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info).rsplit('.',1)[0] + '.mp3'
        return filename, info

# ============ START ============
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.message.from_user.id
    users_db.add(uid)
    user_points.setdefault(uid, 0)
    user_names[uid] = update.message.from_user.first_name
    args = context.args
    if args and args[0].isdigit():
        inviter = int(args[0])
        if inviter != uid and inviter in users_db:
            user_points[inviter] = user_points.get(inviter, 0) + 5
            user_referrals[inviter] = user_referrals.get(inviter, 0) + 1
            try: await context.bot.send_message(inviter, "🎉 حد دخل من لينكك!\n+5 نقاط 🪙")
            except: pass
    is_owner = is_owner_user(update.message.from_user)
    if not await is_subscribed(context, uid) and not is_owner:
        await update.message.reply_text("🔒 **اشترك الاول عشان تستخدم البوت**\n\n📢 قناتنا: https://t.me/yuoe80", reply_markup=subscribe_kb())
        return
    owner_tag = "\n👑 **انت الاونر يا عدي - لوحتك كلها ازرار**" if is_owner else ""
    await update.message.reply_text(WELCOME.format(name=update.message.from_user.first_name, rank=get_rank(user_points.get(uid,0)), pts=user_points.get(uid,0), owner_tag=owner_tag), reply_markup=main_kb(is_owner, uid), parse_mode="Markdown")

# ============ الازرار ============
async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    uid = q.from_user.id
    data = q.data
    is_owner = is_owner_user(q.from_user)
    users_db.add(uid)
    user_points.setdefault(uid, 0)
    user_names[uid] = q.from_user.first_name

    if data == "check_sub":
        if await is_subscribed(context, uid) or is_owner:
            await q.edit_message_text(WELCOME.format(name=q.from_user.first_name, rank=get_rank(user_points.get(uid,0)), pts=user_points.get(uid,0), owner_tag=""), reply_markup=main_kb(is_owner, uid), parse_mode="Markdown")
        else:
            await q.answer("لسه مشتركتش ❌ اشترك الاول", show_alert=True)
        return

    if not await is_subscribed(context, uid) and not is_owner:
        await q.edit_message_text("🔒 اشترك الاول\n\n📢 https://t.me/yuoe80", reply_markup=subscribe_kb())
        return

    # ===== القائمة الرئيسية =====
    if data == "back":
        user_state.pop(uid, None)
        await q.edit_message_text(WELCOME.format(name=q.from_user.first_name, rank=get_rank(user_points.get(uid,0)), pts=user_points.get(uid,0), owner_tag="👑 **انت الاونر**" if is_owner else ""), reply_markup=main_kb(is_owner, uid), parse_mode="Markdown")
        return

    if data == "profile":
        await q.edit_message_text(f"👤 **بروفايلك**\n\n👤 الاسم: {q.from_user.first_name}\n🆔 ايديك: `{uid}`\n🪙 نقاطك: `{user_points.get(uid,0)}`\n🏆 رتبتك: {get_rank(user_points.get(uid,0))}\n👥 دعيت: `{user_referrals.get(uid,0)}`\n📢 @yuoe80", reply_markup=back_kb(), parse_mode="Markdown")
        return

    # ===== القسم الاول - تنزيل =====
    if data == "section_download":
        await q.edit_message_text("📥 **قسم التنزيل - كل المنصات**\n\n✅ **بيشتغل مع اي لينك مختصر**\nbit.ly - cutt.ly - vt.tiktok.com - t.co - s.id\nانا هفكه واجيب الاصلي\n\n**اختار المنصة او ابعت اللينك على طول 👇**\n\n💡 لو عايز صوت اكتب بعد اللينك `صوت`\n💡 لو عايز صور اكتب بعد اللينك `صور`", reply_markup=download_kb(), parse_mode="Markdown")
        return

    if data.startswith("site_"):
        names = {"site_tiktok":"🎵 تيك توك","site_insta":"📸 انستا","site_youtube":"▶️ يوتيوب","site_facebook":"📘 فيسبوك","site_twitter":"🐦 تويتر","site_snap":"👻 سناب","site_pinterest":"📌 بينترست","site_kwai":"🎵 كواي"}
        await q.edit_message_text(f"{names.get(data,'')} \n\nابعت لينك الفيديو من {names.get(data,'')} وانا هنزلهولك بدون علامة مائية ✅\n\nلو اللينك مختصر عادي خالص، هفكه انا 👌\n\nمثال:\n`https://vt.tiktok.com/xxx`", reply_markup=back_kb("section_download"), parse_mode="Markdown")
        return

    if data == "how_download":
        await q.edit_message_text("📥 **ابعت اللينك دلوقتي**\n\nانسخ لينك اي فيديو وابعته هنا\n\n**امثلة:**\n`https://vt.tiktok.com/xxx`\n`https://bit.ly/xxx` - مختصر عادي\n`https://youtube.com/shorts/xxx صوت`\n`https://instagram.com/reel/xxx صور`", reply_markup=back_kb("section_download"), parse_mode="Markdown")
        return

    if data == "images_info":
        await q.edit_message_text("🖼️ **صور الفيديو**\n\nابعت اللينك واكتب بعده `صور`\n\nهجيبلك:\n1. صورة الغلاف جودة عالية\n2. كل الصور المصغرة\n\nمثال:\n`https://vt.tiktok.com/xxx صور`", reply_markup=back_kb("section_download"), parse_mode="Markdown")
        return

    if data == "audio_info":
        await q.edit_message_text("🎵 **تحويل لصوت MP3**\n\nابعت اللينك واكتب بعده `صوت`\n\nمثال:\n`https://youtube.com/xxx صوت`", reply_markup=back_kb("section_download"), parse_mode="Markdown")
        return

    # ===== القسم الثاني - انشاء فيديو =====
    if data == "section_create":
        await q.edit_message_text("🎬 **قسم انشاء الفيديوهات**\n\nاكتب اللي عايزه وانا اعملهولك فيديو جاهز للنشر ✨\n\n**اختار نوع الفيديو:**", reply_markup=create_kb(), parse_mode="Markdown")
        return

    if data.startswith("create_"):
        styles_map = {"create_text": ("general", "✍️ فيديو نص متحرك"), "create_quote": ("quote", "🌅 فيديو اقتباس"), "create_birthday": ("birthday", "🎂 فيديو عيد ميلاد"), "create_love": ("love", "❤️ فيديو حب"), "create_islamic": ("islamic", "🕌 فيديو ديني"), "create_sport": ("sport", "⚽ فيديو رياضي"), "create_custom": ("general", "✍️ فكرتك الخاصة")}
        style, title = styles_map.get(data, ("general", "🎬 فيديو"))
        user_state[uid] = {"action": "create_video", "style": style}
        await q.edit_message_text(f"{title}\n\n✍️ **اكتب النص اللي عايز الفيديو بيه دلوقتي**\n\nمثال:\n`بحبك يا امي`\n`النجاح مش صدفة`\n`عيد ميلاد سعيد يا احمد`\n\nهعملهولك صورة / فيديو جاهز بجودة عالية ✨", reply_markup=back_kb("section_create"), parse_mode="Markdown")
        return

    # ===== القسم الثالث - الدعم =====
    if data == "section_support":
        await q.edit_message_text("🆘 **قسم الدعم والتواصل**\n\nاكتب مشكلتك والاونر @adi_amr هيرد عليك كانه بيكلمك مباشرة 💬\n\n**اختار نوع المشكلة:**", reply_markup=support_kb(), parse_mode="Markdown")
        return

    if data.startswith("support_"):
        types = {"support_bug": "🐛 بلاغ مشكلة", "support_idea": "💡 اقتراح", "support_question": "❓ سؤال", "support_talk": "🗣️ كلام مع الاونر"}
        user_state[uid] = {"action": "support", "type": types.get(data, "🆘 دعم")}
        await q.edit_message_text(f"{types.get(data,'🆘 دعم')}\n\n✍️ **اكتب رسالتك دلوقتي**\n\nالاونر هيشوفها ويرد عليك هنا في البوت\nمتقلقش، رسالتك بتوصل فورا 👌", reply_markup=back_kb("section_support"), parse_mode="Markdown")
        return

    if data == "my_tickets":
        my = [f"#{tid} - {t['type']} - {'🟢 جديد' if t['status']=='new' else '🟡 تم الرد'}" for tid, t in support_tickets.items() if t['user_id']==uid]
        txt = "📋 **تذاكرك:**\n\n" + ("\n".join(my) if my else "لسه معندكش تذاكر")
        await q.edit_message_text(txt, reply_markup=back_kb("section_support"), parse_mode="Markdown")
        return

    # ===== عام =====
    if data == "daily":
        today = str(date.today())
        if user_last_daily.get(uid) == today:
            await q.answer("خدت هديتك النهاردة 🎁 تعالى بكرا", show_alert=True)
            return
        user_last_daily[uid] = today
        user_points[uid] += 10
        await q.edit_message_text(f"🎁 **هديتك اليومية!**\n\n🪙 +10 نقاط\n🏆 رتبتك: {get_rank(user_points[uid])}\n\nاستمتع بالبوت 🔥", reply_markup=main_kb(is_owner, uid), parse_mode="Markdown")
        return

    if data == "invite":
        bot_username = (await context.bot.get_me()).username
        link = f"https://t.me/{bot_username}?start={uid}"
        await q.edit_message_text(f"👥 **دعوة واكسب**\n\n🔗 لينكك:\n`{link}`\n\nكل واحد يدخل تاخد **+5 نقاط**\n👥 دعيت: `{user_referrals.get(uid,0)}`\n🪙 نقاطك: `{user_points.get(uid,0)}`", reply_markup=back_kb(), parse_mode="Markdown")
        return

    if data == "leaderboard":
        top = sorted(user_points.items(), key=lambda x: x[1], reverse=True)[:10]
        txt = "🏆 **المتصدرين:**\n\n"
        medals = ["🥇","🥈","🥉","4️⃣","5️⃣","6️⃣","7️⃣","8️⃣","9️⃣","🔟"]
        for i,(u,pts) in enumerate(top):
            txt += f"{medals[i]} `{user_names.get(u,u)}` - {pts} 🪙 - {get_rank(pts)}\n"
        if not top: txt += "لسه مفيش حد"
        await q.edit_message_text(txt, reply_markup=back_kb(), parse_mode="Markdown")
        return

    if data == "stats":
        await q.edit_message_text(f"📊 **احصائياتك**\n\n🪙 نقاطك: `{user_points.get(uid,0)}`\n🏆 رتبتك: {get_rank(user_points.get(uid,0))}\n👥 دعيت: `{user_referrals.get(uid,0)}`\n📢 @yuoe80", reply_markup=back_kb(), parse_mode="Markdown")
        return

    if data == "about":
        await q.edit_message_text(ABOUT_TEXT, reply_markup=back_kb(), parse_mode="Markdown")
        return

    # ===== الاونر - كله ازرار =====
    if data == "owner_panel":
        if not is_owner:
            await q.answer("للاونر بس 👑", show_alert=True); return
        await q.edit_message_text(f"👑 **لوحة الاونر - @adi_amr**\n\n🆔 `{OWNER_ID}`\n👥 المستخدمين: `{len(users_db)}`\n🪙 اجمالي النقاط: `{sum(user_points.values())}`\n🆘 تذاكر جديدة: `{sum(1 for t in support_tickets.values() if t['status']=='new')}`\n📢 القناة: https://t.me/yuoe80\n\n**اختار من الازرار - مفيش كتابة خالص 👇**", reply_markup=owner_kb(), parse_mode="Markdown")
        return

    if data == "owner_broadcast":
        if not is_owner: return
        user_state[uid] = {"action": "broadcast"}
        await q.edit_message_text("📢 **الاذاعة**\n\nابعت الرسالة اللي عايزها توصل لكل المستخدمين\nممكن تكون نص / صورة / فيديو", reply_markup=back_kb("owner_panel"))
        return

    if data == "owner_users":
        if not is_owner: return
        txt = f"👥 **المستخدمين: {len(users_db)}**\n\n"
        for u in list(users_db)[:20]:
            txt += f"• {user_names.get(u,u)} - `{u}` - {user_points.get(u,0)} 🪙\n"
        await q.edit_message_text(txt, reply_markup=back_kb("owner_panel"), parse_mode="Markdown")
        return

    if data == "owner_give_all":
        if not is_owner: return
        for u in users_db: user_points[u] = user_points.get(u,0)+10
        await q.answer("اديت 10 للكل 🎁")
        await q.edit_message_text("✅ اديت 10 نقاط لكل المستخدمين", reply_markup=owner_kb())
        return

    if data == "owner_tickets":
        if not is_owner: return
        if not support_tickets:
            await q.edit_message_text("🆘 مفيش تذاكر دلوقتي", reply_markup=back_kb("owner_panel")); return
        await q.edit_message_text("🆘 **تذاكر الدعم - دوس على التذكرة للرد:**", reply_markup=owner_tickets_kb())
        return

    if data.startswith("ticket_"):
        if not is_owner: return
        tid = data.replace("ticket_", "")
        t = support_tickets.get(tid)
        if not t: return
        reply_to_user[uid] = t['user_id']
        user_state[uid] = {"action": "reply_ticket", "ticket_id": tid}
        await q.edit_message_text(f"🆘 **تذكرة #{tid}**\n\n👤 من: {t['user_name']} - `{t['user_id']}`\n📌 النوع: {t['type']}\n💬 الرسالة:\n{t['text']}\n\n✍️ **اكتب ردك دلوقتي وهيوصل للمستخدم**", reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ قفل التذكرة", callback_data=f"close_{tid}")],
            [InlineKeyboardButton("⬅️ تذاكر", callback_data="owner_tickets")]
        ]), parse_mode="Markdown")
        return

    if data.startswith("close_"):
        if not is_owner: return
        tid = data.replace("close_", "")
        if tid in support_tickets:
            support_tickets[tid]['status'] = "closed"
            try: await context.bot.send_message(support_tickets[tid]['user_id'], f"✅ **تم حل مشكلتك**\n\nتذكرتك #{tid} اتقفلت\nشكرا لتواصلك مع NIDA ❤️\n\n📢 @yuoe80")
            except: pass
        await q.edit_message_text("✅ التذكرة اتقفلت", reply_markup=owner_kb())
        return

    if data == "owner_stats":
        if not is_owner: return
        await q.edit_message_text(f"📊 **احصائيات البوت**\n\n👥 المستخدمين: `{len(users_db)}`\n🪙 اجمالي النقاط: `{sum(user_points.values())}`\n🆘 التذاكر: `{len(support_tickets)}`\n📥 التنزيلات: شغالة ✅\n🎬 الانشاء: شغال ✅\n\n📢 https://t.me/yuoe80", reply_markup=back_kb("owner_panel"), parse_mode="Markdown")
        return

    if data == "owner_logs":
        if not is_owner: return
        await q.edit_message_text(f"📥 **اخر النشاطات**\n\n👥 اخر 10 مستخدمين دخلوا:\n" + "\n".join([f"• {user_names.get(u,u)}" for u in list(users_db)[-10:]]), reply_markup=back_kb("owner_panel"))
        return

    if data == "owner_reset_confirm":
        if not is_owner: return
        await q.edit_message_text("⚠️ **متأكد تصفر كل النقاط؟**", reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ ايوه صفر", callback_data="owner_reset_do")],
            [InlineKeyboardButton("❌ الغاء", callback_data="owner_panel")]
        ]))
        return

    if data == "owner_reset_do":
        if not is_owner: return
        for u in user_points: user_points[u] = 0
        await q.edit_message_text("✅ تم تصفير كل النقاط", reply_markup=owner_kb())
        return

# ============ الرسائل ============
async def handle_msg(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.message.from_user.id
    users_db.add(uid)
    user_names[uid] = update.message.from_user.first_name
    is_owner = is_owner_user(update.message.from_user)
    text = update.message.text.strip() if update.message.text else ""

    # الاونر - اذاعة
    state = user_state.get(uid, {})
    if is_owner and state.get("action") == "broadcast":
        user_state.pop(uid, None)
        sent = 0
        for user_id in list(users_db):
            try:
                await context.bot.copy_message(chat_id=user_id, from_chat_id=uid, message_id=update.message.message_id)
                sent += 1
            except: pass
        await update.message.reply_text(f"✅ **اذاعة تمت** - وصلت لـ `{sent}`", parse_mode="Markdown", reply_markup=main_kb(True, uid))
        return

    # الاونر - رد على تذكرة
    if is_owner and state.get("action") == "reply_ticket":
        tid = state.get("ticket_id")
        target = reply_to_user.get(uid)
        user_state.pop(uid, None)
        if tid in support_tickets:
            support_tickets[tid]['status'] = "replied"
            if target:
                try:
                    await context.bot.send_message(target, f"💬 **رد من الاونر @adi_amr**\n\n{text}\n\n🆘 تذكرتك #{tid}\n📢 @yuoe80")
                    await update.message.reply_text(f"✅ ردك وصل لـ {support_tickets[tid]['user_name']}", reply_markup=owner_kb())
                except:
                    await update.message.reply_text("❌ المستخدم قافل البوت", reply_markup=owner_kb())
        return

    # تحقق اشتراك
    if not await is_subscribed(context, uid) and not is_owner:
        await update.message.reply_text("🔒 اشترك الاول\n\n📢 https://t.me/yuoe80", reply_markup=subscribe_kb())
        return

    # انشاء فيديو
    if state.get("action") == "create_video":
        style = state.get("style", "general")
        user_state.pop(uid, None)
        wait = await update.message.reply_text("🎬 **بعملك الفيديو...**\n\nجودة عالية ✨ استنى ثواني")
        try:
            buf = create_video_image(text, style)
            await context.bot.send_photo(chat_id=uid, photo=buf, caption=f"🎬 **فيديوك جاهز!**\n\n✍️ النص: {text}\n\n📢 @yuoe80\n👑 @adi_amr\n\nعايز واحد تاني؟ دوس 🎬 انشاء فيديو", parse_mode="Markdown", reply_markup=main_kb(is_owner, uid))
            user_points[uid] = user_points.get(uid,0) + 3
            await wait.delete()
        except Exception as e:
            print(e)
            await wait.edit_text("❌ حصل مشكلة، جرب نص اقصر", reply_markup=main_kb(is_owner, uid))
        return

    # دعم
    if state.get("action") == "support":
        stype = state.get("type", "🆘 دعم")
        user_state.pop(uid, None)
        tid = str(len(support_tickets)+1).zfill(3)
        support_tickets[tid] = {"user_id": uid, "user_name": update.message.from_user.first_name, "type": stype, "text": text, "status": "new", "time": str(datetime.now())}
        # ابعت للاونر
        try:
            await context.bot.send_message(OWNER_ID, f"🆘 **تذكرة جديدة #{tid}**\n\n👤 من: {update.message.from_user.first_name} - `{uid}`\n📌 النوع: {stype}\n💬 الرسالة:\n{text}\n\nدوس على التذكرة للرد", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(f"💬 رد على #{tid}", callback_data=f"ticket_{tid}")]]), parse_mode="Markdown")
        except: pass
        await update.message.reply_text(f"✅ **تم استلام رسالتك!**\n\n🎫 رقم التذكرة: `#{tid}`\n📌 النوع: {stype}\n\nالاونر @adi_amr هيرد عليك هنا في البوت قريب جدا 💬\n\n📢 @yuoe80", parse_mode="Markdown", reply_markup=main_kb(is_owner, uid))
        return

    # تنزيل - لو لينك
    if "http" in text:
        match = re.search(r'https?://\S+', text)
        if not match: return
        url = match.group(0)
        is_images = "صور" in text or "صورة" in text
        is_audio = "صوت" in text or "mp3" in text.lower()
        wait = await update.message.reply_text("⏳ **بفك اللينك المختصر وبنزل...**\n\nلو مختصر هفكه الاول 👌")
        try:
            real_url = expand_url(url)
            last_video_url[uid] = real_url

            if is_images:
                opts = {'quiet': True, 'noplaylist': True, 'skip_download': True}
                with yt_dlp.YoutubeDL(opts) as ydl:
                    info = ydl.extract_info(real_url, download=False)
                    thumb = info.get('thumbnail'); title = info.get('title','فيديو'); thumbs = info.get('thumbnails', [])
                    await wait.delete()
                    if thumb:
                        await context.bot.send_photo(chat_id=uid, photo=thumb, caption=f"🖼️ **غلاف الفيديو**\n\n📌 {title}\n\n📢 https://t.me/yuoe80\n👑 @adi_amr", parse_mode="Markdown")
                    for t in thumbs[-3:]:
                        try: await context.bot.send_photo(chat_id=uid, photo=t['url'], caption=f"🖼️ صورة من الفيديو\n📌 {title}")
                        except: pass
                    user_points[uid] = user_points.get(uid,0)+2
                    await update.message.reply_text("✅ **خلصت!** 🪙 +2 نقطة", reply_markup=main_kb(is_owner, uid))
                    return

            if is_audio:
                await wait.edit_text("🎵 **بحول لصوت MP3... جودة عالية**")
                filename, info = await asyncio.to_thread(download_audio_only, real_url)
                await context.bot.send_audio(chat_id=uid, audio=open(filename,'rb'), title=info.get('title',''), caption=f"🎵 {info.get('title','')}\n\n📢 @yuoe80", reply_markup=main_kb(is_owner, uid))
                os.remove(filename)
                user_points[uid] = user_points.get(uid,0)+1
                await wait.delete()
                return

            filename, info = await asyncio.to_thread(download_video, real_url)
            await wait.edit_text("📤 **ببعت الفيديو بجودة عالية...**")
            title = info.get('title','فيديو'); uploader = info.get('uploader','')
            await context.bot.send_video(chat_id=uid, video=open(filename,'rb'), caption=f"✅ **تم بدون علامة مائية - جودة عالية**\n\n📌 {title}\n👤 {uploader}\n\n📢 https://t.me/yuoe80\n👑 @adi_amr", reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🖼️ هات صور الفيديو", callback_data="images_info")],
                [InlineKeyboardButton("🎵 حوله لصوت", callback_data="audio_info")],
                [InlineKeyboardButton("⬅️ القائمة", callback_data="back")]
            ]))
            os.remove(filename)
            user_points[uid] = user_points.get(uid,0)+1
            await wait.delete()
        except Exception as e:
            print(f"Download error: {e}")
            await wait.edit_text("❌ **مش قادر انزل اللينك ده**\n\nجرب:\n- اتأكد ان الفيديو مش خاص\n- جرب لينك تاني\n- لو مختصر ابعت الاصلي\n\n🆘 لو فضل يعلق دوس الدعم وكلم @adi_amr", reply_markup=main_kb(is_owner, uid))
        return

    # لو مش لينك ولا حالة
    await update.message.reply_text("👇 **اختار من الازرار**\n\n📥 تنزيل - ابعت لينك\n🎬 انشاء - اكتب فكرتك\n🆘 دعم - اكتب مشكلتك", reply_markup=main_kb(is_owner, uid))

application = Application.builder().token(TOKEN_BOT).build()
application.add_handler(CommandHandler("start", start))
application.add_handler(CallbackQueryHandler(button))
application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_msg))

@app_flask.route('/')
def home():
    return "NIDA ULTRA شغال ✅ @yuoe80 Owner: @adi_amr"

@app_flask.route('/webhook', methods=['POST'])
async def webhook():
    try:
        update = Update.de_json(request.get_json(force=True), application.bot)
        await application.process_update(update)
    except Exception as e:
        print(e)
    return "ok"

@app_flask.route('/setwebhook')
def setwebhook():
    async def _set():
        await application.initialize()
        await application.bot.set_webhook(url=WEBHOOK_URL)
        return f"تم ✅ Webhook: {WEBHOOK_URL}"
    return asyncio.run(_set())

if __name__ == '__main__':
    app_flask.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
