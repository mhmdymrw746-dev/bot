import os, re, requests, time, traceback, subprocess, math, json, datetime
import telebot
from flask import Flask
from threading import Thread
import yt_dlp
from urllib.parse import unquote
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, LabeledPrice

TOKEN = os.environ.get("TOKEN_BOT", "").strip()
if not TOKEN:
    TOKEN = os.environ.get("TOKEN", "").strip()
if not TOKEN:
    raise SystemExit("حط TOKEN_BOT في Render")

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

CHANNEL = "@yuoe80"
LOG_CHANNEL = "@yuoe80"
OWNER = "TRAN_5"
BOT_OFF = False
waiting = {}
pending_ban = {}

STAR_TO_POINT = 10
MIN_STARS = 1
MAX_STARS = 100

POINTS_FILE = "points.json"
USERS_FILE = "users.json"
BANNED_FILE = "banned.txt"

def load_json(path, default):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except: return default
    return default

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

points = load_json(POINTS_FILE, {})
users = load_json(USERS_FILE, {})
banned = set()
if os.path.exists(BANNED_FILE):
    with open(BANNED_FILE, "r") as f:
        banned = set(line.strip() for line in f if line.strip())

def save_banned():
    with open(BANNED_FILE, "w") as f:
        for uid in banned:
            f.write(str(uid) + "\n")

def get_points(uid):
    uid = str(uid)
    if uid not in points:
        points[uid] = {"points": 0, "daily": 0, "weekly": 0, "total_earned": 0, "total_spent": 0}
    return points[uid]["points"]

def add_points(uid, amount):
    uid = str(uid)
    if uid not in points:
        points[uid] = {"points": 0, "daily": 0, "weekly": 0, "total_earned": 0, "total_spent": 0}
    points[uid]["points"] += amount
    if amount > 0:
        points[uid]["total_earned"] += amount
    else:
        points[uid]["total_spent"] += abs(amount)
    save_json(POINTS_FILE, points)
    return points[uid]["points"]

def save_user(m):
    uid = str(m.from_user.id)
    users[uid] = {"username": m.from_user.username or "", "name": m.from_user.first_name or "", "joined": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}
    save_json(USERS_FILE, users)

def log_to_channel(text):
    try:
        bot.send_message(LOG_CHANNEL, text, parse_mode="Markdown", disable_web_page_preview=True)
    except Exception as e:
        print(f"Log failed: {e}")

def get_size_mb(path):
    try: return os.path.getsize(path) / (1024*1024)
    except: return 0

BANNED_MSG = "🚫 **انت اتحظرت من البوت**\n\nعشان طلعت من القناة @yuoe80\nاللي يطلع = حظر للأبد\n\n🔓 فك الحظر: كلم الدعم @TRAN_5"
WARN_MSG = "⚠️ **استنى! انت طلعت من القناة**\n\nقدامك **10 ثواني** بس ترجع تشترك تاني\n\n⏰ لو مرجعتش هتتحظر **للأبد**"

@app.route('/')
def home():
    return "Bot is Live 💙"

def is_owner(m):
    return m.from_user.username == OWNER

def is_subscribed(user_id):
    try:
        member = bot.get_chat_member(CHANNEL, user_id)
        return member.status in ['member', 'administrator', 'creator']
    except:
        return False

# ================= كل الكيبوردات - أزرار =================
def sub_keyboard():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("📢 1- اشترك في القناة الأول", url="https://t.me/yuoe80"))
    kb.add(InlineKeyboardButton("✅ 2- تحقق اني اشتركت", callback_data="check_sub"))
    kb.add(InlineKeyboardButton("🆘 الدعم", url="https://t.me/TRAN_5"))
    return kb

def warn_keyboard():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("📢 الحق ارجع اشترك - 10 ثواني بس!", url="https://t.me/yuoe80"))
    return kb

def main_keyboard(is_owner_user=False):
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(InlineKeyboardButton("📥 تحميل فيديو", callback_data="open_download"))
    kb.add(InlineKeyboardButton("✨ حفر اسمك على الفيديو 💙", callback_data="open_engrave"))
    kb.add(InlineKeyboardButton("🎁 النقاط والهدايا", callback_data="open_points"), InlineKeyboardButton("⭐ شحن بالنجوم", callback_data="open_stars"))
    kb.add(InlineKeyboardButton("📊 رصيدي", callback_data="my_balance"), InlineKeyboardButton("📖 ازاي استخدم البوت؟", callback_data="how"))
    kb.add(InlineKeyboardButton("📢 قناتنا", url="https://t.me/yuoe80"), InlineKeyboardButton("🆘 الدعم", url="https://t.me/TRAN_5"))
    if is_owner_user:
        kb.add(InlineKeyboardButton("👑 لوحة الأونر", callback_data="owner_panel"))
    return kb

def download_menu_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(InlineKeyboardButton("📱 تيك توك", callback_data="dl_tiktok"), InlineKeyboardButton("📸 انستجرام", callback_data="dl_instagram"))
    kb.add(InlineKeyboardButton("▶️ يوتيوب", callback_data="dl_youtube"), InlineKeyboardButton("👍 فيسبوك", callback_data="dl_facebook"))
    kb.add(InlineKeyboardButton("🐦 تويتر / X", callback_data="dl_twitter"), InlineKeyboardButton("🌐 موقع تاني", callback_data="dl_other"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙", callback_data="back_main"))
    return kb

def points_keyboard(uid):
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(InlineKeyboardButton("🎁 هدية يومية +5 نقاط", callback_data="gift_daily"))
    kb.add(InlineKeyboardButton("🎁 هدية أسبوعية +35 نقطة", callback_data="gift_weekly"))
    kb.add(InlineKeyboardButton("⭐ شحن بالنجوم (1-100)", callback_data="open_stars"))
    kb.add(InlineKeyboardButton("✨ حفر اسمك - 100 نقطة", callback_data="open_engrave"))
    kb.add(InlineKeyboardButton("📊 رصيدي", callback_data="my_balance"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙", callback_data="back_main"))
    return kb

def stars_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(InlineKeyboardButton("⭐ 1 نجمة = 10 نقاط", callback_data="buy_1"))
    kb.add(InlineKeyboardButton("⭐ 5 نجوم = 50 نقطة", callback_data="buy_5"))
    kb.add(InlineKeyboardButton("⭐ 10 نجوم = 100 نقطة ✨", callback_data="buy_10"))
    kb.add(InlineKeyboardButton("⭐ 20 نجمة = 200 نقطة", callback_data="buy_20"))
    kb.add(InlineKeyboardButton("⭐ 25 نجمة = 250 نقطة", callback_data="buy_25"))
    kb.add(InlineKeyboardButton("⭐ 50 نجمة = 500 نقطة", callback_data="buy_50"))
    kb.add(InlineKeyboardButton("⭐ 75 نجمة = 750 نقطة", callback_data="buy_75"))
    kb.add(InlineKeyboardButton("⭐ 100 نجمة = 1000 نقطة 👑", callback_data="buy_100"))
    kb.add(InlineKeyboardButton("✍️ اكتب عدد النجوم بنفسك (1-100)", callback_data="buy_custom"))
    kb.add(InlineKeyboardButton("🎁 خد هدية مجانية بدل الشحن", callback_data="open_points"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙", callback_data="back_main"))
    return kb

def engrave_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(InlineKeyboardButton("🎨 حفر كلاسيك", callback_data="engrave_classic"), InlineKeyboardButton("🔥 حفر ناري", callback_data="engrave_fire"))
    kb.add(InlineKeyboardButton("💎 حفر ذهبي", callback_data="engrave_gold"), InlineKeyboardButton("🌈 حفر ملون", callback_data="engrave_rainbow"))
    kb.add(InlineKeyboardButton("⭐ اشحن نقاط لو رصيدك ناقص", callback_data="open_stars"))
    kb.add(InlineKeyboardButton("🎁 خد هدية مجانية", callback_data="open_points"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙", callback_data="back_main"))
    return kb

def engrave_wait_keyboard():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("❌ الغاء الحفر", callback_data="cancel_engrave"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙", callback_data="back_main"))
    return kb

def banned_keyboard():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("🔓 اطلب فك الحظر - كلم الدعم", url="https://t.me/TRAN_5"))
    kb.add(InlineKeyboardButton("📢 اشترك في القناة تاني", url="https://t.me/yuoe80"))
    return kb

def owner_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(InlineKeyboardButton("👥 كل المستخدمين", callback_data="owner_users"), InlineKeyboardButton("💰 اضافة نقاط", callback_data="owner_addpoints"))
    kb.add(InlineKeyboardButton("🚫 حظر حد", callback_data="owner_ban"), InlineKeyboardButton("✅ فك حظر", callback_data="owner_unban"))
    kb.add(InlineKeyboardButton("📋 قايمة المحظورين", callback_data="owner_list"), InlineKeyboardButton("📊 الاحصائيات", callback_data="owner_stats"))
    kb.add(InlineKeyboardButton("🎁 اضافة نقاط للكل", callback_data="owner_add_all"))
    if BOT_OFF:
        kb.add(InlineKeyboardButton("🟢 تشغيل البوت", callback_data="owner_on"))
    else:
        kb.add(InlineKeyboardButton("🔴 اطفي البوت", callback_data="owner_off"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙", callback_data="back_main"))
    return kb

def back_to_owner_keyboard():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("🔙 لوحة الأونر", callback_data="owner_panel"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙", callback_data="back_main"))
    return kb

def back_to_main_keyboard():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙", callback_data="back_main"))
    return kb

def cancel_keyboard(cancel_to="back_main"):
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("❌ الغاء", callback_data=cancel_to))
    return kb

def fix_url(text):
    m = re.search(r'https?://\S+', text)
    if not m: return text.strip()
    url = unquote(unquote(m.group(0)))
    try:
        r = requests.head(url, allow_redirects=True, timeout=10, headers={'User-Agent': 'Mozilla/5.0'})
        if r.url and r.url != url: url = r.url
    except: pass
    return url.strip()

SITES = {
    "dl_tiktok": {"name": "تيك توك 📱", "domains": ["tiktok.com", "vm.tiktok", "vt.tiktok"], "emoji": "📱"},
    "dl_instagram": {"name": "انستجرام 📸", "domains": ["instagram.com", "instagr.am"], "emoji": "📸"},
    "dl_youtube": {"name": "يوتيوب ▶️", "domains": ["youtube.com", "youtu.be"], "emoji": "▶️"},
    "dl_facebook": {"name": "فيسبوك 👍", "domains": ["facebook.com", "fb.watch", "fb.gg"], "emoji": "👍"},
    "dl_twitter": {"name": "تويتر / X 🐦", "domains": ["twitter.com", "x.com", "t.co"], "emoji": "🐦"},
    "dl_other": {"name": "موقع تاني 🌐", "domains": [], "emoji": "🌐"},
}

def engrave_video(input_path, output_path, name, style="classic"):
    styles = {
        "classic": {"fontcolor": "white", "boxcolor": "black@0.6", "shadowcolor": "black", "fontsize": 60, "borderw": 3},
        "fire": {"fontcolor": "0xFF4500", "boxcolor": "black@0.7", "shadowcolor": "0xFF0000", "fontsize": 70, "borderw": 4},
        "gold": {"fontcolor": "0xFFD700", "boxcolor": "black@0.6", "shadowcolor": "0x8B4513", "fontsize": 70, "borderw": 4},
        "rainbow": {"fontcolor": "0x00FFFF", "boxcolor": "0x800080@0.5", "shadowcolor": "black", "fontsize": 65, "borderw": 3},
    }
    s = styles.get(style, styles["classic"])
    escaped = name.replace(":", "\\:").replace("'", "")
    filter_str = (
        f"drawtext=text='{escaped}':fontcolor={s['fontcolor']}:fontsize={s['fontsize']}:"
        f"box=1:boxcolor={s['boxcolor']}:boxborderw=15:"
        f"borderw={s['borderw']}:bordercolor=black:"
        f"shadowcolor={s['shadowcolor']}:shadowx=3:shadowy=3:"
        f"x=(w-text_w)/2:y=h-text_h-80,"
        f"drawtext=text='@{OWNER} | @yuoe80':fontcolor=white@0.7:fontsize=28:"
        f"x=w-text_w-20:y=20:box=1:boxcolor=black@0.4:boxborderw=8"
    )
    cmd = ["ffmpeg", "-y", "-i", input_path, "-vf", filter_str, "-c:a", "copy", output_path]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
    return os.path.exists(output_path)

def compress_video(input_path):
    try:
        output = "compressed_" + os.path.basename(input_path)
        cmd = ["ffmpeg", "-y", "-i", input_path, "-vcodec", "libx264", "-crf", "28", "-preset", "veryfast", "-acodec", "aac", "-b:a", "128k", output]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
        if os.path.exists(output) and os.path.getsize(output) < os.path.getsize(input_path):
            os.remove(input_path)
            return output
        if os.path.exists(output): os.remove(output)
    except: pass
    return input_path

def split_video(input_path):
    try:
        cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", input_path]
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        duration = float(out.stdout.strip() or 0)
        if duration <= 0: return [input_path]
        parts = math.ceil(duration / 180)
        if parts <= 1: return [input_path]
        files = []
        for i in range(parts):
            part = f"part_{i}_{os.path.basename(input_path)}"
            start = i * 180
            cmd2 = ["ffmpeg", "-y", "-ss", str(start), "-t", "180", "-i", input_path, "-c", "copy", part]
            subprocess.run(cmd2, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
            if os.path.exists(part): files.append(part)
        if files:
            os.remove(input_path)
            return files
    except: pass
    return [input_path]

def do_download(m, url, site_name=""):
    chat_id = m.chat.id
    status_msg = bot.reply_to(m, f"⏳ بحمل فيديو {site_name}...\n\nلو الفيديو كبير استنى شوية 💙", reply_markup=back_to_main_keyboard())
    try:
        formats_to_try = ['best[height<=1080][filesize<48M]/best[height<=1080]', 'best[height<=720][filesize<48M]/best[height<=720]', 'best[height<=480]/best[height<=480]', 'best']
        filename = None
        for fmt in formats_to_try:
            try:
                opts = {'format': fmt, 'outtmpl': 'video.%(ext)s', 'quiet': True, 'noplaylist': True}
                with yt_dlp.YoutubeDL(opts) as ydl:
                    info = ydl.extract_info(url, download=True)
                    filename = ydl.prepare_filename(info)
                if os.path.exists(filename):
                    size = get_size_mb(filename)
                    if size <= 48: break
                    if fmt != formats_to_try[-1]:
                        os.remove(filename); filename = None; continue
                    else: break
            except:
                if filename and os.path.exists(filename):
                    try: os.remove(filename)
                    except: pass
                    filename = None
                continue
        if not filename or not os.path.exists(filename):
            bot.edit_message_text("❌ مش عارف أحمل اللينك ده، جرب لينك تاني", chat_id, status_msg.message_id, reply_markup=download_menu_keyboard())
            return
        size = get_size_mb(filename)
        if size > 48:
            filename = compress_video(filename)
            size = get_size_mb(filename)
        if size > 48:
            parts = split_video(filename)
            if len(parts) > 1:
                for i, part in enumerate(parts):
                    with open(part, 'rb') as f:
                        bot.send_video(chat_id, f, caption=f"تم التحميل ✅ {site_name}\nالجزء {i+1}/{len(parts)}\n@yuoe80", reply_markup=back_to_main_keyboard())
                    os.remove(part)
                bot.delete_message(chat_id, status_msg.message_id)
                return
        with open(filename, 'rb') as f:
            if filename.endswith(('.jpg', '.png', '.webp')):
                bot.send_photo(chat_id, f, caption=f"تم التحميل ✅ {site_name}", reply_markup=back_to_main_keyboard())
            else:
                bot.send_video(chat_id, f, caption=f"تم التحميل ✅ {site_name}\nالحجم: {size:.1f} ميجا\n@yuoe80", reply_markup=back_to_main_keyboard())
        os.remove(filename)
        bot.delete_message(chat_id, status_msg.message_id)
    except Exception as e:
        print(f"do_download error: {e}")
        try: bot.edit_message_text("❌ حصل غلط في التحميل، جرب تاني", chat_id, status_msg.message_id, reply_markup=download_menu_keyboard())
        except: pass

def do_ban_after_10_sec(user_id, user_name, full_name):
    time.sleep(10)
    if is_subscribed(int(user_id)):
        pending_ban.pop(user_id, None)
        try: bot.send_message(int(user_id), "✅ **الحمدلله لحقت نفسك**\n\nانت رجعت اشتركت في اقل من 10 ثواني، فمتحظرتش 💙", parse_mode="Markdown", reply_markup=main_keyboard(False))
        except: pass
        return
    if user_id in banned: return
    banned.add(user_id); save_banned(); pending_ban.pop(user_id, None)
    log_to_channel(f"🚫 **واحد اتحظر**\n\n👤 الاسم: {full_name}\n🔗 اليوزر: {user_name}\n🆔 الايدي: `{user_id}`\n❓ السبب: طلع من القناة @yuoe80 ومارجعش في 10 ثواني")
    try: bot.send_message(int(user_id), BANNED_MSG + f"\n\n🆔 الايدي بتاعك: `{user_id}`", reply_markup=banned_keyboard(), parse_mode="Markdown")
    except: pass

@bot.chat_member_handler()
def on_chat_member(update):
    try:
        chat_username = getattr(update.chat, 'username', '')
        if chat_username and chat_username != "yuoe80": return
        old = update.old_chat_member.status; new = update.new_chat_member.status
        user = update.new_chat_member.user; user_id = str(user.id)
        user_name = f"@{user.username}" if user.username else "بدون يوزر"; full_name = user.first_name or ""
        if new == 'member' and user_id in pending_ban: return
        if new == 'member' and user_id in banned:
            log_to_channel(f"⚠️ **محظور رجع اشترك**\n\n👤 الاسم: {full_name}\n🔗 اليوزر: {user_name}\n🆔 الايدي: `{user_id}`")
            try: bot.send_message(int(user_id), BANNED_MSG + f"\n\n🆔 الايدي بتاعك: `{user_id}`", reply_markup=banned_keyboard(), parse_mode="Markdown")
            except: pass
            return
        if update.new_chat_member.user.username == OWNER: return
        if old in ['member', 'administrator', 'creator'] and new in ['left', 'kicked']:
            if user_id in pending_ban: return
            pending_ban[user_id] = True
            try: bot.send_message(int(user_id), WARN_MSG, reply_markup=warn_keyboard(), parse_mode="Markdown")
            except: pass
            Thread(target=do_ban_after_10_sec, args=(user_id, user_name, full_name), daemon=True).start()
    except Exception as e:
        print(f"chat_member error: {e}")

@bot.pre_checkout_query_handler(func=lambda q: True)
def pre_checkout(q):
    bot.answer_pre_checkout_query(q.id, ok=True)

@bot.message_handler(content_types=['successful_payment'])
def on_payment(m):
    try:
        payload = m.successful_payment.invoice_payload
        stars = int(payload.split("_")[1])
        amount_points = stars * STAR_TO_POINT
        new_total = add_points(m.from_user.id, amount_points)
        bot.reply_to(m, f"✅ **تم الشحن بنجاح! 💙**\n\n⭐ دفعت {stars} نجمة\n💰 خدت {amount_points} نقطة\n\nرصيدك دلوقتي: **{new_total} نقطة**\n\nدلوقتي تقدر تحفر اسمك على فيديو ✨", reply_markup=main_keyboard(is_owner(m)), parse_mode="Markdown")
        log_to_channel(f"⭐ **واحد شحن بالنجوم**\n\n🔗 اليوزر: @{m.from_user.username}\n🆔 الايدي: `{m.from_user.id}`\n⭐ دفع: {stars} نجمة\n💰 خد: {amount_points} نقطة\n📊 رصيده: {new_total}")
    except Exception as e:
        print(f"payment error: {e}")

@bot.message_handler(commands=['start'])
def start(m):
    try:
        save_user(m)
        if BOT_OFF and not is_owner(m):
            bot.reply_to(m, "🔴 البوت مطفي دلوقتي", reply_markup=back_to_main_keyboard()); return
        uid = str(m.from_user.id)
        if uid in banned:
            bot.reply_to(m, BANNED_MSG + f"\n\n🆔 الايدي بتاعك: `{uid}`", reply_markup=banned_keyboard(), parse_mode="Markdown"); return
        if uid in pending_ban:
            bot.reply_to(m, "⏰ **انت لسه في فترة الـ 10 ثواني**", reply_markup=warn_keyboard(), parse_mode="Markdown"); return
        if not is_subscribed(m.from_user.id):
            bot.reply_to(m, "👋 أهلاً بيك في بوت التحميل 💙\n\n🔒 **لازم تشترك في القناة الأول**", reply_markup=sub_keyboard(), parse_mode="Markdown"); return
        p = get_points(uid)
        bot.reply_to(m, f"أهلاً بيك 💙🔥\n**بوت تنزيل الفيديوهات + حفر اسمك**\n\n💰 رصيدك: **{p} نقطة**\n\nاختار اللي عايزه من الأزرار 👇", reply_markup=main_keyboard(is_owner(m)), parse_mode="Markdown")
    except Exception as e:
        print(f"start error: {e}")

@bot.message_handler(commands=['admin', 'owner', 'panel', 'points', 'daily', 'balance', 'help'])
def admin_cmd(m):
    if m.text.startswith('/points') or m.text.startswith('/daily') or m.text.startswith('/balance'):
        bot.reply_to(m, f"💰 رصيدك: **{get_points(m.from_user.id)} نقطة** 💙", reply_markup=points_keyboard(m.from_user.id), parse_mode="Markdown")
        return
    if m.text.startswith('/help'):
        bot.reply_to(m, "📖 **ازاي تستخدم البوت؟**\n\n📥 تحميل: دوس تحميل > اختار الموقع > ابعت اللينك\n✨ حفر: دوس حفر > اختار ستايل > ابعت الفيديو > اكتب اسمك\n🎁 هدايا: دوس النقاط > خد هدية يومية / أسبوعية\n⭐ شحن: دوس شحن > اختار من 1 لـ 100 نجمة", reply_markup=main_keyboard(is_owner(m)), parse_mode="Markdown")
        return
    if not is_owner(m):
        bot.reply_to(m, "مش ليك 😅", reply_markup=back_to_main_keyboard()); return
    bot.reply_to(m, "👑 **لوحة الأونر**", reply_markup=owner_keyboard(), parse_mode="Markdown")

@bot.callback_query_handler(func=lambda c: True)
def callbacks(c):
    global BOT_OFF
    try:
        data = c.data; uid = str(c.from_user.id); chat_id = c.message.chat.id; msg_id = c.message.message_id
        now = time.time()
        # ===== رصيدي =====
        if data == "my_balance":
            p = get_points(uid)
            u = points.get(uid, {})
            bot.edit_message_text(f"💰 **رصيدك**\n\n💙 رصيدك الحالي: **{p} نقطة**\n📊 إجمالي اللي جمعته: {u.get('total_earned', 0)}\n📊 إجمالي اللي صرفته: {u.get('total_spent', 0)}\n\n✨ الحفر = 100 نقطة (10 نجوم)\n🎁 هدية يومية = +5\n🎁 هدية أسبوعية = +35", chat_id, msg_id, reply_markup=points_keyboard(uid), parse_mode="Markdown")
            return
        if data == "open_points":
            p = get_points(uid)
            u = points.get(uid, {})
            daily_left = int((u.get("daily", 0) + 86400 - now) / 3600) if u.get("daily", 0) + 86400 > now else 0
            weekly_left = int((u.get("weekly", 0) + 604800 - now) / 86400) if u.get("weekly", 0) + 604800 > now else 0
            txt = f"🎁 **النقاط والهدايا 💙**\n\n💰 رصيدك: **{p} نقطة**\n📊 إجمالي اللي جمعته: {u.get('total_earned', 0)}\n\n🎁 هدية يومية: +5 نقاط\n"
            txt += f"⏰ متاحة بعد: {daily_left} ساعة\n" if daily_left > 0 else "✅ متاحة دلوقتي! دوس عليها 👇\n"
            txt += f"\n🎁 هدية أسبوعية: +35 نقطة\n"
            txt += f"⏰ متاحة بعد: {weekly_left} يوم\n" if weekly_left > 0 else "✅ متاحة دلوقتي! دوس عليها 👇\n"
            txt += f"\n✨ حفر الاسم = 100 نقطة (10 نجوم)\n⭐ 1 نجمة = 10 نقاط"
            bot.edit_message_text(txt, chat_id, msg_id, reply_markup=points_keyboard(uid), parse_mode="Markdown")
            return
        if data == "gift_daily":
            u = points.get(uid, {"points": 0, "daily": 0, "weekly": 0, "total_earned": 0, "total_spent": 0})
            if now - u.get("daily", 0) < 86400:
                left = int((u["daily"] + 86400 - now) / 3600)
                bot.answer_callback_query(c.id, f"❌ لسه فاضل {left} ساعة", show_alert=True); return
            u["daily"] = now; points[uid] = u
            new_total = add_points(uid, 5)
            bot.answer_callback_query(c.id, "✅ خدت 5 نقاط! 💙", show_alert=True)
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("🎁 خد الهدية الأسبوعية كمان", callback_data="gift_weekly"))
            kb.add(InlineKeyboardButton("✨ احفر اسمك دلوقتي", callback_data="open_engrave"))
            kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙", callback_data="back_main"))
            bot.edit_message_text(f"🎁 **مبروك! خدت هدية يومية 💙**\n\n+5 نقاط\n💰 رصيدك: **{new_total} نقطة**\n\nتعالى بكرة خد تاني!", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        if data == "gift_weekly":
            u = points.get(uid, {"points": 0, "daily": 0, "weekly": 0, "total_earned": 0, "total_spent": 0})
            if now - u.get("weekly", 0) < 604800:
                left = int((u["weekly"] + 604800 - now) / 86400)
                bot.answer_callback_query(c.id, f"❌ لسه فاضل {left} يوم", show_alert=True); return
            u["weekly"] = now; points[uid] = u
            new_total = add_points(uid, 35)
            bot.answer_callback_query(c.id, "✅ خدت 35 نقطة! 💙", show_alert=True)
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("✨ احفر اسمك دلوقتي", callback_data="open_engrave"))
            kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙", callback_data="back_main"))
            bot.edit_message_text(f"🎁 **مبروك! خدت هدية أسبوعية 💙**\n\n+35 نقطة\n💰 رصيدك: **{new_total} نقطة**", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        # ===== شحن =====
        if data == "open_stars":
            bot.edit_message_text("⭐ **شحن نقاط بالنجوم 💙**\n\nمن 1 نجمة لحد 100 نجمة\n\n⭐ 1 نجمة = 10 نقاط\n⭐ 10 نجوم = 100 نقطة = حفرة واحدة ✨\n⭐ 100 نجمة = 1000 نقطة = 10 حفرات ✨\n\nاختار عدد النجوم من الأزرار 👇", chat_id, msg_id, reply_markup=stars_keyboard(), parse_mode="Markdown")
            return
        if data == "buy_custom":
            waiting[c.from_user.id] = "custom_stars"
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("❌ الغاء", callback_data="open_stars"))
            kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙", callback_data="back_main"))
            bot.edit_message_text("✍️ **اكتب عدد النجوم اللي عايز تشحن بيها**\n\nمن **1** لحد **100** نجمة\n\nمثال: اكتب `7` هتشحن 7 نجوم = 70 نقطة\nمثال: اكتب `100` هتشحن 100 نجمة = 1000 نقطة", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        if data.startswith("buy_"):
            try:
                stars = int(data.split("_")[1])
            except: return
            if stars < 1: stars = 1
            if stars > 100: stars = 100
            amount_points = stars * STAR_TO_POINT
            prices = [LabeledPrice(label=f"{amount_points} نقطة", amount=stars)]
            try:
                bot.send_invoice(chat_id, title=f"شحن {amount_points} نقطة 💙", description=f"هتدفع {stars} نجمة وهتاخد {amount_points} نقطة", invoice_payload=f"buy_{stars}", provider_token="", currency="XTR", prices=prices)
            except Exception as e:
                bot.send_message(chat_id, f"❌ الشحن بالنجوم مش متفعل\nكلم الأونر @TRAN_5 يفعله من @BotFather", reply_markup=stars_keyboard())
            return
        # ===== حفر =====
        if data == "open_engrave":
            p = get_points(uid)
            if p < 100:
                kb = InlineKeyboardMarkup()
                kb.add(InlineKeyboardButton("🎁 خد هدية يومية +5", callback_data="gift_daily"))
                kb.add(InlineKeyboardButton("🎁 خد هدية أسبوعية +35", callback_data="gift_weekly"))
                kb.add(InlineKeyboardButton("⭐ اشحن بالنجوم (1-100)", callback_data="open_stars"))
                kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙", callback_data="back_main"))
                bot.edit_message_text(f"❌ **رصيدك مش كفاية! 💙**\n\n💰 رصيدك: **{p} نقطة**\n✨ الحفر محتاج: **100 نقطة**\n\nناقصك {100-p} نقطة\n\n🎁 خد هدية أو اشحن 👇\n⭐ 1 نجمة = 10 نقاط، يعني بـ {((100-p + 9)//10)} نجمة تكمل", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
                return
            bot.edit_message_text(f"✨ **حفر اسمك على الفيديو 💙**\n\nاختار ستايل الحفر:\n\n🎨 كلاسيك: أبيض بظل أسود\n🔥 ناري: برتقالي ناري\n💎 ذهبي: ذهبي فخم\n🌈 ملون: سماوي + بنفسجي\n\nالسعر: **100 نقطة**\nرصيدك: **{p} نقطة**", chat_id, msg_id, reply_markup=engrave_keyboard(), parse_mode="Markdown")
            return
        if data == "cancel_engrave":
            waiting.pop(c.from_user.id, None)
            bot.edit_message_text("❌ **تم الغاء الحفر**\n\nماتخصمش منك حاجة 💙", chat_id, msg_id, reply_markup=main_keyboard(c.from_user.username == OWNER), parse_mode="Markdown")
            return
        if data.startswith("engrave_"):
            style = data.replace("engrave_", "")
            waiting[c.from_user.id] = f"engrave_video_{style}"
            bot.edit_message_text("🎬 **ابعت الفيديو اللي عايز تحفر اسمك عليه**\n\nابعت فيديو من موبايلك (مش لينك)\n\n⚠️ لازم يكون فيديو، مش صورة\nالسعر: 100 نقطة هيتخصم بعد الحفر\n\nلو غيرت رأيك دوس الغاء 👇", chat_id, msg_id, reply_markup=engrave_wait_keyboard(), parse_mode="Markdown")
            return
        # ===== تحميل =====
        if data == "open_download":
            bot.edit_message_text("📥 **اختار الموقع اللي عايز تحمل منه:**\n\nدوس على الموقع وبعدين ابعت اللينك بتاعه 👇", chat_id, msg_id, reply_markup=download_menu_keyboard(), parse_mode="Markdown")
            return
        if data in SITES:
            site = SITES[data]
            waiting[c.from_user.id] = data
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("❌ الغاء", callback_data="open_download"))
            kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙", callback_data="back_main"))
            bot.edit_message_text(f"{site['emoji']} **تحميل من {site['name']}**\n\nابعت دلوقتي لينك {site['name']} اللي عايز تحمله\n\n✅ بيدعم الفيديوهات الكبيرة 💙", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        if data == "check_sub":
            if uid in banned:
                bot.send_message(chat_id, BANNED_MSG + f"\n\n🆔 الايدي بتاعك: `{uid}`", reply_markup=banned_keyboard(), parse_mode="Markdown"); return
            if is_subscribed(c.from_user.id):
                bot.edit_message_text("✅ **تم التحقق، انت اشتركت 💙**\n\nدلوقتي اختار اللي عايزه 👇", chat_id, msg_id, reply_markup=main_keyboard(c.from_user.username == OWNER), parse_mode="Markdown")
            else:
                bot.answer_callback_query(c.id, "❌ انت لسه مشتركتش!", show_alert=True)
                bot.send_message(chat_id, "❌ **لسه مشتركتش في القناة**", reply_markup=sub_keyboard(), parse_mode="Markdown")
            return
        if data == "how":
            bot.edit_message_text("📖 **ازاي تستخدم البوت؟ 💙**\n\n📥 **تحميل:**\n1- دوس 📥 تحميل فيديو\n2- اختار الموقع\n3- ابعت لينك الفيديو\n\n✨ **حفر اسمك:**\n1- دوس ✨ حفر اسمك\n2- اختار ستايل\n3- ابعت الفيديو + اكتب اسمك\n4- هيتخصم 100 نقطة\n\n🎁 **نقاط مجانية:**\n- هدية يومية +5 كل 24 ساعة\n- هدية أسبوعية +35 كل 7 أيام\n\n⭐ **شحن:**\n- من 1 لـ 100 نجمة\n- 1 نجمة = 10 نقاط", chat_id, msg_id, reply_markup=main_keyboard(c.from_user.username == OWNER), parse_mode="Markdown")
            return
        if data == "back_main":
            waiting.pop(c.from_user.id, None)
            p = get_points(uid)
            bot.edit_message_text(f"أهلاً بيك 💙🔥\n**بوت تنزيل الفيديوهات + حفر اسمك**\n\n💰 رصيدك: **{p} نقطة**\n\nاختار اللي عايزه من الأزرار 👇", chat_id, msg_id, reply_markup=main_keyboard(c.from_user.username == OWNER), parse_mode="Markdown")
            return
        # ===== الأونر - كله أزرار =====
        if data == "owner_panel":
            if c.from_user.username != OWNER:
                bot.answer_callback_query(c.id, "مش ليك 😅", show_alert=True); return
            bot.edit_message_text("👑 **لوحة الأونر 💙**\n\nاختار اللي عايز تعمله من الأزرار 👇", chat_id, msg_id, reply_markup=owner_keyboard(), parse_mode="Markdown")
            return
        if data == "owner_users":
            if c.from_user.username != OWNER: return
            total_points = sum([points.get(u, {}).get("points", 0) for u in users])
            txt = f"👥 **كل المستخدمين 💙**\n\n👤 العدد: {len(users)}\n💰 إجمالي النقاط: {total_points}\n🚫 المحظورين: {len(banned)}\n\n**آخر 20 واحد:**\n\n"
            for uid2, info in list(users.items())[-20:]:
                p2 = points.get(uid2, {}).get("points", 0)
                ban_mark = "🚫" if uid2 in banned else "✅"
                txt += f"{ban_mark} @{info.get('username','')} | {info.get('name','')} | `{uid2}` | 💰 {p2}\n"
            bot.edit_message_text(txt, chat_id, msg_id, reply_markup=back_to_owner_keyboard(), parse_mode="Markdown")
            return
        if data == "owner_addpoints":
            if c.from_user.username != OWNER: return
            waiting[c.from_user.id] = "addpoints"
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("❌ الغاء", callback_data="owner_panel"))
            kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙", callback_data="back_main"))
            bot.edit_message_text("💰 **اضافة نقاط**\n\nابعت بالشكل ده:\n`الايدي النقاط`\n\nمثال:\n`123456789 500`\n\nهيضيف 500 نقطة للشخص ده", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        if data == "owner_add_all":
            if c.from_user.username != OWNER: return
            waiting[c.from_user.id] = "add_all"
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("❌ الغاء", callback_data="owner_panel"))
            bot.edit_message_text("🎁 **اضافة نقاط للكل**\n\nابعت عدد النقاط اللي عايز تضيفها لكل المستخدمين\n\nمثال: `50` هيضيف 50 نقطة لكل واحد", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        if data == "owner_ban":
            if c.from_user.username != OWNER: return
            waiting[c.from_user.id] = "ban"
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("❌ الغاء", callback_data="owner_panel"))
            bot.edit_message_text("🚫 **حظر حد**\n\nابعت ايدي الشخص أو اعمله فوروارد من الشات بتاعه", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        if data == "owner_unban":
            if c.from_user.username != OWNER: return
            waiting[c.from_user.id] = "unban"
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("❌ الغاء", callback_data="owner_panel"))
            bot.edit_message_text("✅ **فك حظر**\n\nابعت ايدي الشخص", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        if data == "owner_list":
            if c.from_user.username != OWNER: return
            txt = "مفيش حد محظور ✅" if not banned else "📋 **المحظورين:**\n\n" + "\n".join([f"`{x}`" for x in list(banned)[:30]])
            bot.edit_message_text(txt, chat_id, msg_id, reply_markup=back_to_owner_keyboard(), parse_mode="Markdown")
            return
        if data == "owner_stats":
            if c.from_user.username != OWNER: return
            status = "🔴 مطفي" if BOT_OFF else "🟢 شغال"
            total_points = sum([points.get(u, {}).get("points", 0) for u in users])
            total_earned = sum([points.get(u, {}).get("total_earned", 0) for u in users])
            bot.edit_message_text(f"📊 **احصائيات 💙**\n\nحالة البوت: {status}\n👥 المستخدمين: {len(users)}\n💰 إجمالي النقاط الحالية: {total_points}\n🎁 إجمالي اللي اتوزع: {total_earned}\n🚫 المحظورين: {len(banned)}", chat_id, msg_id, reply_markup=back_to_owner_keyboard(), parse_mode="Markdown")
            return
        if data == "owner_off":
            if c.from_user.username != OWNER: return
            BOT_OFF = True
            log_to_channel(f"🔴 **البوت اتطفى**")
            bot.edit_message_text("🔴 **البوت اتطفى**", chat_id, msg_id, reply_markup=owner_keyboard(), parse_mode="Markdown")
            return
        if data == "owner_on":
            if c.from_user.username != OWNER: return
            BOT_OFF = False
            log_to_channel(f"🟢 **البوت اشتغل تاني**")
            bot.edit_message_text("🟢 **البوت اشتغل تاني**", chat_id, msg_id, reply_markup=owner_keyboard(), parse_mode="Markdown")
            return
    except Exception as e:
        print(f"callback error: {e} {traceback.format_exc()}")

@bot.message_handler(content_types=['video', 'document'])
def handle_video(m):
    try:
        uid = str(m.from_user.id)
        if uid in banned:
            bot.reply_to(m, BANNED_MSG, reply_markup=banned_keyboard(), parse_mode="Markdown"); return
        if m.from_user.id in waiting and isinstance(waiting[m.from_user.id], str) and waiting[m.from_user.id].startswith("engrave_video_"):
            style = waiting[m.from_user.id].replace("engrave_video_", "")
            if get_points(uid) < 100:
                bot.reply_to(m, "❌ رصيدك مش كفاية! محتاج 100 نقطة", reply_markup=points_keyboard(uid)); return
            waiting[m.from_user.id] = f"engrave_name_{style}_{m.video.file_id if m.video else m.document.file_id}"
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("❌ الغاء الحفر", callback_data="cancel_engrave"))
            bot.reply_to(m, "✍️ **اكتب الاسم اللي عايز تحفره على الفيديو**\n\nمثال: `TRAN` أو `عہدي`\n\nهيتحفر بجرافيك احترافي طول الفيديو 💙", reply_markup=kb, parse_mode="Markdown")
            return
        bot.reply_to(m, "ابعت فيديو من قسم ✨ حفر اسمك الأول", reply_markup=main_keyboard(is_owner(m)))
    except Exception as e:
        print(f"video error: {e}")

@bot.message_handler(func=lambda m: m.text and ("http" in m.text or "tiktok" in m.text or "instagram" in m.text or "youtu" in m.text or "facebook" in m.text or "fb.watch" in m.text or "bit.ly" in m.text or "t.co" in m.text))
def download(m):
    try:
        if BOT_OFF and not is_owner(m):
            bot.reply_to(m, "🔴 البوت مطفي دلوقتي", reply_markup=back_to_main_keyboard()); return
        uid = str(m.from_user.id)
        if uid in banned:
            bot.reply_to(m, BANNED_MSG + f"\n\n🆔 الايدي بتاعك: `{uid}`", reply_markup=banned_keyboard(), parse_mode="Markdown"); return
        if not is_subscribed(m.from_user.id):
            bot.reply_to(m, "🔒 **لازم تشترك الأول**", reply_markup=sub_keyboard(), parse_mode="Markdown"); return
        url = fix_url(m.text.strip())
        if m.from_user.id in waiting and waiting[m.from_user.id] in SITES:
            site_key = waiting.pop(m.from_user.id)
            site = SITES[site_key]
            if site_key != "dl_other":
                ok = any(d in url.lower() for d in site["domains"])
                if not ok:
                    bot.reply_to(m, f"❌ ده مش لينك {site['name']}\n\nانت اختارت {site['name']}، ابعت لينك {site['name']} بس", reply_markup=download_menu_keyboard(), parse_mode="Markdown"); return
            do_download(m, url, site["name"]); return
        do_download(m, url, "عام")
    except Exception as e:
        print(f"download error: {e}")

@bot.message_handler(func=lambda m: True)
def other(m):
    try:
        if m.from_user.id in waiting:
            w = waiting[m.from_user.id]
            if w == "custom_stars":
                waiting.pop(m.from_user.id)
                try:
                    stars = int(re.findall(r'\d+', m.text or "")[0])
                except:
                    bot.reply_to(m, "❌ اكتب رقم من 1 لـ 100", reply_markup=stars_keyboard()); return
                if stars < 1 or stars > 100:
                    bot.reply_to(m, "❌ لازم من 1 لـ 100 نجمة بس!\n\nمثال: اكتب `10`", reply_markup=stars_keyboard()); return
                amount_points = stars * STAR_TO_POINT
                prices = [LabeledPrice(label=f"{amount_points} نقطة", amount=stars)]
                try:
                    bot.send_invoice(m.chat.id, title=f"شحن {amount_points} نقطة 💙", description=f"هتدفع {stars} نجمة وهتاخد {amount_points} نقطة", invoice_payload=f"buy_{stars}", provider_token="", currency="XTR", prices=prices)
                except:
                    bot.send_message(m.chat.id, f"❌ الشحن بالنجوم مش متفعل\nكلم الأونر @TRAN_5 يفعله من @BotFather", reply_markup=stars_keyboard())
                return
            if isinstance(w, str) and w.startswith("engrave_name_"):
                parts = w.split("_")
                style = parts[2]
                file_id = "_".join(parts[3:])
                name_to_engrave = (m.text or "").strip()
                if not name_to_engrave or len(name_to_engrave) > 20:
                    bot.reply_to(m, "❌ اكتب اسم صح، اقل من 20 حرف", reply_markup=engrave_wait_keyboard()); return
                waiting.pop(m.from_user.id)
                uid = str(m.from_user.id)
                if get_points(uid) < 100:
                    bot.reply_to(m, "❌ رصيدك مش كفاية!", reply_markup=points_keyboard(uid)); return
                msg = bot.reply_to(m, f"🎨 بحفر اسم **{name_to_engrave}** على الفيديو بستايل {style}...\n\nاستنى شوية، الجرافيك بياخد وقت ⏳💙", parse_mode="Markdown")
                try:
                    file_info = bot.get_file(file_id)
                    downloaded = bot.download_file(file_info.file_path)
                    input_path = f"engrave_in_{uid}.mp4"
                    output_path = f"engrave_out_{uid}.mp4"
                    with open(input_path, "wb") as f: f.write(downloaded)
                    ok = engrave_video(input_path, output_path, name_to_engrave, style)
                    if not ok or not os.path.exists(output_path):
                        bot.edit_message_text("❌ مقدرتش احفر على الفيديو ده، جرب فيديو تاني", m.chat.id, msg.message_id, reply_markup=engrave_keyboard())
                        if os.path.exists(input_path): os.remove(input_path)
                        return
                    new_total = add_points(uid, -100)
                    kb = InlineKeyboardMarkup()
                    kb.add(InlineKeyboardButton("✨ احفر فيديو تاني", callback_data="open_engrave"))
                    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙", callback_data="back_main"))
                    with open(output_path, "rb") as f:
                        bot.send_video(m.chat.id, f, caption=f"✨ تم حفر اسمك بنجاح! 💙\n\n🎨 الاسم: {name_to_engrave}\n🎨 الستايل: {style}\n💰 اتخصم 100 نقطة\n💰 رصيدك: {new_total} نقطة\n\n@yuoe80", reply_markup=kb)
                    for p in [input_path, output_path]:
                        if os.path.exists(p): os.remove(p)
                    bot.delete_message(m.chat.id, msg.message_id)
                    log_to_channel(f"✨ **واحد حفر اسمه**\n\n🔗 @{m.from_user.username} | `{uid}`\n🎨 الاسم: {name_to_engrave}\n🎨 الستايل: {style}\n💰 رصيده: {new_total}")
                except Exception as e:
                    print(f"engrave error: {e}")
                    bot.edit_message_text("❌ حصل غلط في الحفر، جرب تاني", m.chat.id, msg.message_id, reply_markup=engrave_keyboard())
                return
            if w in SITES:
                bot.reply_to(m, f"ابعت لينك {SITES[w]['name']} بس 🔗", reply_markup=download_menu_keyboard()); return
            if w == "addpoints":
                waiting.pop(m.from_user.id)
                parts = (m.text or "").split()
                if len(parts) < 2:
                    bot.reply_to(m, "❌ ابعت: `الايدي النقاط`\nمثال: `123456 500`", reply_markup=back_to_owner_keyboard(), parse_mode="Markdown"); return
                try:
                    target = parts[0]; amount = int(parts[1])
                    new_total = add_points(target, amount)
                    kb = InlineKeyboardMarkup()
                    kb.add(InlineKeyboardButton("💰 اضافة لواحد تاني", callback_data="owner_addpoints"))
                    kb.add(InlineKeyboardButton("👥 شوف المستخدمين", callback_data="owner_users"))
                    kb.add(InlineKeyboardButton("🔙 لوحة الأونر", callback_data="owner_panel"))
                    bot.reply_to(m, f"✅ ضفت {amount} نقطة لـ `{target}` 💙\nرصيده دلوقتي: {new_total}", reply_markup=kb, parse_mode="Markdown")
                    log_to_channel(f"💰 **الأونر ضاف نقاط**\n\n🆔 لـ: `{target}`\n💰 الكمية: {amount}\n📊 رصيده: {new_total}")
                    try: bot.send_message(int(target), f"🎁 **الأونر ضافلك {amount} نقطة! 💙**\n\n💰 رصيدك: {new_total} نقطة", reply_markup=main_keyboard(False))
                    except: pass
                except:
                    bot.reply_to(m, "❌ اكتب ارقام صح", reply_markup=back_to_owner_keyboard()); return
                return
            if w == "add_all":
                waiting.pop(m.from_user.id)
                try:
                    amount = int(re.findall(r'\d+', m.text or "")[0])
                    for uid2 in list(users.keys()):
                        add_points(uid2, amount)
                    bot.reply_to(m, f"✅ ضفت {amount} نقطة لكل المستخدمين ({len(users)} واحد) 💙", reply_markup=owner_keyboard(), parse_mode="Markdown")
                    log_to_channel(f"🎁 **الأونر ضاف {amount} نقطة للكل**\n👥 العدد: {len(users)}")
                except:
                    bot.reply_to(m, "❌ اكتب رقم صح", reply_markup=back_to_owner_keyboard())
                return
            action = waiting.pop(m.from_user.id)
            target_id = None; target_name = ""
            if m.forward_from:
                target_id = str(m.forward_from.id); target_name = f"@{m.forward_from.username}" if m.forward_from.username else m.forward_from.first_name
            else:
                nums = re.findall(r'\d+', m.text or "")
                if nums: target_id = nums[0]
            if not target_id:
                bot.reply_to(m, "❌ ابعت ايدي صح أو فوروارد", reply_markup=owner_keyboard()); return
            if action == "ban":
                banned.add(target_id); save_banned()
                log_to_channel(f"🚫 **حظر يدوي**\n\n🔗 {target_name}\n🆔 `{target_id}`")
                kb = InlineKeyboardMarkup()
                kb.add(InlineKeyboardButton("✅ فك حظره", callback_data="owner_unban"))
                kb.add(InlineKeyboardButton("🔙 لوحة الأونر", callback_data="owner_panel"))
                bot.reply_to(m, f"🚫 تم حظر `{target_id}`", reply_markup=kb, parse_mode="Markdown")
                try: bot.send_message(int(target_id), BANNED_MSG + f"\n\n🆔 الايدي بتاعك: `{target_id}`", reply_markup=banned_keyboard(), parse_mode="Markdown")
                except: pass
            else:
                if target_id in banned:
                    banned.remove(target_id); save_banned()
                    log_to_channel(f"✅ **فك حظر**\n\n🆔 `{target_id}`")
                    bot.reply_to(m, f"✅ فكيت الحظر عن `{target_id}` 💙", reply_markup=owner_keyboard(), parse_mode="Markdown")
                    try: bot.send_message(int(target_id), "✅ اتفك عنك الحظر 💙", reply_markup=main_keyboard(False))
                    except: pass
                else:
                    bot.reply_to(m, "مش محظور اصلا", reply_markup=owner_keyboard())
            return
        if BOT_OFF and not is_owner(m):
            bot.reply_to(m, "🔴 البوت مطفي دلوقتي.", reply_markup=back_to_main_keyboard()); return
        uid = str(m.from_user.id)
        if uid in banned:
            bot.reply_to(m, BANNED_MSG + f"\n\n🆔 الايدي بتاعك: `{uid}`", reply_markup=banned_keyboard(), parse_mode="Markdown"); return
        if not is_subscribed(m.from_user.id):
            bot.reply_to(m, "🔒 **لازم تشترك الأول**", reply_markup=sub_keyboard(), parse_mode="Markdown"); return
        bot.reply_to(m, "اختار اللي عايزه من الأزرار 👇💙", reply_markup=main_keyboard(is_owner(m)))
    except Exception as e:
        print(f"other error: {e}")

def run_bot():
    while True:
        try:
            print("Bot polling started... 💙")
            bot.infinity_polling(allowed_updates=["message", "callback_query", "chat_member", "my_chat_member", "pre_checkout_query"], timeout=60, long_polling_timeout=60)
        except Exception as e:
            print(f"Polling stopped, restarting in 5 sec: {e}")
            traceback.print_exc()
            time.sleep(5)

Thread(target=run_bot).start()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
