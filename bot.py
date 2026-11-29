import os, re, requests, time, traceback, subprocess, math, json, datetime, random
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

POINTS_FILE = "points.json"
USERS_FILE = "users.json"
BANNED_FILE = "banned.txt"
SHOP_FILE = "shop.json"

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
shop_data = load_json(SHOP_FILE, {})
banned = set()
if os.path.exists(BANNED_FILE):
    with open(BANNED_FILE, "r") as f:
        banned = set(line.strip() for line in f if line.strip())

def save_banned():
    with open(BANNED_FILE, "w") as f:
        for uid in banned:
            f.write(str(uid) + "\n")

def save_shop():
    save_json(SHOP_FILE, shop_data)

def get_points(uid):
    uid = str(uid)
    if uid not in points:
        points[uid] = {"points": 0, "daily": 0, "weekly": 0, "total_earned": 0, "total_spent": 0, "referrals": 0, "streak": 0, "last_daily_date": ""}
    return points[uid]["points"]

def add_points(uid, amount):
    uid = str(uid)
    if uid not in points:
        points[uid] = {"points": 0, "daily": 0, "weekly": 0, "total_earned": 0, "total_spent": 0, "referrals": 0, "streak": 0, "last_daily_date": ""}
    points[uid]["points"] += amount
    if amount > 0:
        points[uid]["total_earned"] += amount
    else:
        points[uid]["total_spent"] += abs(amount)
    save_json(POINTS_FILE, points)
    return points[uid]["points"]

def is_vip(uid):
    return shop_data.get(str(uid), {}).get("vip_until", 0) > time.time()

def engrave_cost(uid):
    # لو عنده باكدج يبقى ببلاش
    if shop_data.get(str(uid), {}).get("pack", 0) > 0:
        return 0
    return 50 if is_vip(uid) else 100

def get_vip_left(uid):
    left = shop_data.get(str(uid), {}).get("vip_until", 0) - time.time()
    if left <= 0: return "مش VIP"
    days = int(left // 86400)
    if days > 0: return f"VIP فاضل {days} يوم 👑"
    return f"VIP فاضل {int(left//3600)} ساعة 👑"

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

# ================= كيبوردات =================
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
    kb.add(InlineKeyboardButton("🛒 متجر النقاط 🛍️", callback_data="open_shop"))
    kb.add(InlineKeyboardButton("🏆 الصدارة", callback_data="leaderboard"), InlineKeyboardButton("👥 دعوة صحابك +20", callback_data="referral"))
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
    kb.add(InlineKeyboardButton("🛒 متجر النقاط", callback_data="open_shop"))
    kb.add(InlineKeyboardButton("✨ حفر اسمك", callback_data="open_engrave"))
    kb.add(InlineKeyboardButton("👥 دعوة صحابك +20", callback_data="referral"))
    kb.add(InlineKeyboardButton("🏆 الصدارة", callback_data="leaderboard"))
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

def shop_keyboard(uid):
    uid = str(uid)
    p = get_points(uid)
    vip = is_vip(uid)
    s = shop_data.get(uid, {})
    kb = InlineKeyboardMarkup(row_width=1)
    if vip:
        kb.add(InlineKeyboardButton(f"👑 انت VIP - {get_vip_left(uid)}", callback_data="my_balance"))
    else:
        kb.add(InlineKeyboardButton("👑 VIP أسبوع - 500 نقطة (الحفر بـ 50)", callback_data="shop_vip7"))
        kb.add(InlineKeyboardButton("👑 VIP شهر - 1500 نقطة (الحفر بـ 50)", callback_data="shop_vip30"))
    if s.get("legend"):
        kb.add(InlineKeyboardButton("✅ ستايل أسطوري مفتوح 🎨", callback_data="open_engrave"))
    else:
        kb.add(InlineKeyboardButton("🎨 ستايل أسطوري - 250 نقطة (دائم)", callback_data="shop_legend"))
    if s.get("no_logo"):
        kb.add(InlineKeyboardButton("✅ حفر بدون لوجو مفتوح", callback_data="open_engrave"))
    else:
        kb.add(InlineKeyboardButton("🚫 حفر بدون لوجو - 200 نقطة (دائم)", callback_data="shop_nologo"))
    if s.get("double_until", 0) > time.time():
        kb.add(InlineKeyboardButton("✅ مضاعف النقاط شغال ✖️2", callback_data="my_balance"))
    else:
        kb.add(InlineKeyboardButton("✖️2 مضاعف النقاط 7 أيام - 400 نقطة", callback_data="shop_double"))
    if s.get("4k_until", 0) > time.time():
        kb.add(InlineKeyboardButton("✅ تحميل 4K شغال 📺", callback_data="my_balance"))
    else:
        kb.add(InlineKeyboardButton("📺 تحميل 4K لمدة 30 يوم - 600 نقطة", callback_data="shop_4k"))
    kb.add(InlineKeyboardButton("🎵 حفر + أغنية على الفيديو - 150 نقطة", callback_data="shop_song"))
    if s.get("gold_name"):
        kb.add(InlineKeyboardButton("✅ اسمك ذهبي 👑", callback_data="my_balance"))
    else:
        kb.add(InlineKeyboardButton("👑 اسم ذهبي في القايمة - 1000 نقطة (دائم)", callback_data="shop_goldname"))
    if s.get("pack", 0) > 0:
        kb.add(InlineKeyboardButton(f"📦 عندك باكدج: {s['pack']} حفرة جاهزة", callback_data="open_engrave"))
    else:
        kb.add(InlineKeyboardButton("📦 باكدج 3 حفرات - 250 نقطة", callback_data="shop_pack"))
    if s.get("remind"):
        kb.add(InlineKeyboardButton("✅ تنبيه الهدية شغال 🔔", callback_data="my_balance"))
    else:
        kb.add(InlineKeyboardButton("🔔 تنبيه الهدية اليومية - 100 نقطة (دائم)", callback_data="shop_remind"))
    if s.get("streak_protect"):
        kb.add(InlineKeyboardButton("✅ حماية السلسلة شغالة 🛡️", callback_data="my_balance"))
    else:
        kb.add(InlineKeyboardButton("🛡️ حماية سلسلة الهدايا - 150 نقطة", callback_data="shop_protect"))
    kb.add(InlineKeyboardButton("🎲 حظك اليوم - 50 نقطة (اكسب لحد 500)", callback_data="shop_luck"))
    kb.add(InlineKeyboardButton("⚡ تحميل سريع 7 أيام - 300 نقطة", callback_data="shop_fast"))
    kb.add(InlineKeyboardButton("🎁 ابعت هدية 100 نقطة لصاحبك", callback_data="shop_gift"))
    kb.add(InlineKeyboardButton(f"💰 رصيدك: {p} نقطة", callback_data="my_balance"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙", callback_data="back_main"))
    return kb

def engrave_keyboard_for_user(uid):
    uid = str(uid)
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(InlineKeyboardButton("🎨 كلاسيك", callback_data="engrave_classic"), InlineKeyboardButton("🔥 ناري", callback_data="engrave_fire"))
    kb.add(InlineKeyboardButton("💎 ذهبي", callback_data="engrave_gold"), InlineKeyboardButton("🌈 ملون", callback_data="engrave_rainbow"))
    if shop_data.get(uid, {}).get("legend"):
        kb.add(InlineKeyboardButton("👑 أسطوري (مفتوح)", callback_data="engrave_legend"))
    else:
        kb.add(InlineKeyboardButton("🔒 أسطوري - اشتريه من المتجر 250", callback_data="open_shop"))
    kb.add(InlineKeyboardButton("🛒 متجر النقاط", callback_data="open_shop"))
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
    kb.add(InlineKeyboardButton("♻️ تصفير نقاط الكل", callback_data="owner_reset_all"))
    kb.add(InlineKeyboardButton("♻️ تصفير نقاط واحد", callback_data="owner_reset_one"))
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

def engrave_video(input_path, output_path, name, style="classic", no_logo=False, uid=""):
    styles = {
        "classic": {"fontcolor": "white", "boxcolor": "black@0.6", "shadowcolor": "black", "fontsize": 60, "borderw": 3},
        "fire": {"fontcolor": "0xFF4500", "boxcolor": "black@0.7", "shadowcolor": "0xFF0000", "fontsize": 70, "borderw": 4},
        "gold": {"fontcolor": "0xFFD700", "boxcolor": "black@0.6", "shadowcolor": "0x8B4513", "fontsize": 70, "borderw": 4},
        "rainbow": {"fontcolor": "0x00FFFF", "boxcolor": "0x800080@0.5", "shadowcolor": "black", "fontsize": 65, "borderw": 3},
        "legend": {"fontcolor": "0xFFD700", "boxcolor": "0xFF0000@0.6", "shadowcolor": "0xFFD700", "fontsize": 80, "borderw": 5},
    }
    s = styles.get(style, styles["classic"])
    escaped = name.replace(":", "\\:").replace("'", "")
    filter_str = (
        f"drawtext=text='{escaped}':fontcolor={s['fontcolor']}:fontsize={s['fontsize']}:"
        f"box=1:boxcolor={s['boxcolor']}:boxborderw=15:"
        f"borderw={s['borderw']}:bordercolor=black:"
        f"shadowcolor={s['shadowcolor']}:shadowx=3:shadowy=3:"
        f"x=(w-text_w)/2:y=h-text_h-80"
    )
    if not no_logo:
        filter_str += f",drawtext=text='@{OWNER} | @yuoe80':fontcolor=white@0.7:fontsize=28:x=w-text_w-20:y=20:box=1:boxcolor=black@0.4:boxborderw=8"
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
        # لو عنده 4K حمل بجودة عالية
        is_4k = shop_data.get(str(m.from_user.id), {}).get("4k_until", 0) > time.time()
        if is_4k:
            formats_to_try = ['best[height<=2160][filesize<48M]/best[height<=2160]', 'best[height<=1080][filesize<48M]/best[height<=1080]', 'best']
        else:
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
        # دعوة صحابك
        args = m.text.split()
        if len(args) > 1 and args[1].startswith("ref_"):
            try:
                inviter = args[1].replace("ref_", "")
                if inviter != str(m.from_user.id) and str(m.from_user.id) not in users:
                    add_points(inviter, 20)
                    if inviter in points:
                        points[inviter]["referrals"] = points[inviter].get("referrals", 0) + 1
                        save_json(POINTS_FILE, points)
                    try:
                        bot.send_message(int(inviter), f"🎉 **حد دخل من لينكك!**\n\n💰 خدت 20 نقطة\n📊 دعيت {points[inviter].get('referrals', 0)} واحد", reply_markup=main_keyboard(False))
                    except: pass
            except: pass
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
        streak = points.get(uid, {}).get("streak", 0)
        bot.reply_to(m, f"أهلاً بيك 💙🔥\n**بوت تنزيل الفيديوهات + حفر اسمك**\n\n💰 رصيدك: **{p} نقطة**\n🔥 سلسلة الهدايا: {streak} يوم\n{get_vip_left(uid)}\n\nاختار اللي عايزه من الأزرار 👇", reply_markup=main_keyboard(is_owner(m)), parse_mode="Markdown")
    except Exception as e:
        print(f"start error: {e}")

@bot.message_handler(commands=['admin', 'owner', 'panel', 'points', 'daily', 'balance', 'help', 'shop', 'top'])
def admin_cmd(m):
    if m.text.startswith('/points') or m.text.startswith('/daily') or m.text.startswith('/balance'):
        bot.reply_to(m, f"💰 رصيدك: **{get_points(m.from_user.id)} نقطة** 💙", reply_markup=points_keyboard(m.from_user.id), parse_mode="Markdown")
        return
    if m.text.startswith('/shop'):
        bot.reply_to(m, "🛒 متجر النقاط", reply_markup=shop_keyboard(m.from_user.id), parse_mode="Markdown")
        return
    if m.text.startswith('/top'):
        show_leaderboard(m.chat.id, None)
        return
    if m.text.startswith('/help'):
        bot.reply_to(m, "📖 **ازاي تستخدم البوت؟**\n\n📥 تحميل: دوس تحميل > اختار الموقع > ابعت اللينك\n✨ حفر: دوس حفر > اختار ستايل > ابعت الفيديو > اكتب اسمك\n🎁 هدايا: دوس النقاط > خد هدية يومية / أسبوعية\n⭐ شحن: دوس شحن > اختار من 1 لـ 100 نجمة\n👥 دعوة: ابعت لينكك وخد 20 نقطة لكل واحد", reply_markup=main_keyboard(is_owner(m)), parse_mode="Markdown")
        return
    if not is_owner(m):
        bot.reply_to(m, "مش ليك 😅", reply_markup=back_to_main_keyboard()); return
    bot.reply_to(m, "👑 **لوحة الأونر**", reply_markup=owner_keyboard(), parse_mode="Markdown")

def show_leaderboard(chat_id, msg_id):
    sorted_users = sorted(points.items(), key=lambda x: x[1].get("total_earned", 0), reverse=True)[:10]
    txt = "🏆 **لوحة الصدارة - Top 10**\n\n"
    medals = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]
    for i, (uid2, data) in enumerate(sorted_users):
        info = users.get(uid2, {})
        name = info.get("name", "بدون اسم")
        gold = "👑" if shop_data.get(uid2, {}).get("gold_name") else ""
        txt += f"{medals[i]} {gold} {name} | @{info.get('username','')} | 💰 {data.get('total_earned', 0)} نقطة\n"
    if not sorted_users:
        txt += "لسه مفيش حد 😅"
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("👥 دعوة صحابك +20", callback_data="referral"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙", callback_data="back_main"))
    if msg_id:
        bot.edit_message_text(txt, chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
    else:
        bot.send_message(chat_id, txt, reply_markup=kb, parse_mode="Markdown")

@bot.callback_query_handler(func=lambda c: True)
def callbacks(c):
    global BOT_OFF
    try:
        data = c.data; uid = str(c.from_user.id); chat_id = c.message.chat.id; msg_id = c.message.message_id
        now = time.time()
        if data == "leaderboard":
            show_leaderboard(chat_id, msg_id)
            return
        if data == "referral":
            me = bot.get_me()
            link = f"https://t.me/{me.username}?start=ref_{uid}"
            refs = points.get(uid, {}).get("referrals", 0)
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("📤 شير لينكك", url=f"https://t.me/share/url?url={link}&text=تعالى خد نقاط مجانية وحفر اسمك على الفيديو 💙"))
            kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙", callback_data="back_main"))
            bot.edit_message_text(f"👥 **دعوة صحابك**\n\n🔗 لينكك:\n`{link}`\n\n💰 كل واحد يدخل من لينكك = **20 نقطة** ليك\n📊 دعيت: **{refs} واحد**\n💰 كسبت من الدعوات: {refs*20} نقطة\n\nابعت اللينك لصحابك وخد نقاط ببلاش 💙", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        if data == "my_balance":
            p = get_points(uid)
            u = points.get(uid, {})
            s = shop_data.get(uid, {})
            txt = f"💰 **رصيدك**\n\n💙 رصيدك الحالي: **{p} نقطة**\n📊 إجمالي اللي جمعته: {u.get('total_earned', 0)}\n📊 إجمالي اللي صرفته: {u.get('total_spent', 0)}\n🔥 سلسلة الهدايا: {u.get('streak', 0)} يوم\n👥 دعيت: {u.get('referrals', 0)} واحد\n{get_vip_left(uid)}\n"
            if s.get("pack", 0) > 0: txt += f"📦 باكدج: {s['pack']} حفرة جاهزة\n"
            if s.get("double_until", 0) > now: txt += "✖️2 مضاعف النقاط شغال\n"
            txt += "\n✨ الحفر = " + str(engrave_cost(uid)) + " نقطة\n🎁 هدية يومية = +5\n🎁 هدية أسبوعية = +35"
            bot.edit_message_text(txt, chat_id, msg_id, reply_markup=points_keyboard(uid), parse_mode="Markdown")
            return
        if data == "open_points":
            p = get_points(uid)
            u = points.get(uid, {})
            daily_left = int((u.get("daily", 0) + 86400 - now) / 3600) if u.get("daily", 0) + 86400 > now else 0
            weekly_left = int((u.get("weekly", 0) + 604800 - now) / 86400) if u.get("weekly", 0) + 604800 > now else 0
            txt = f"🎁 **النقاط والهدايا 💙**\n\n💰 رصيدك: **{p} نقطة**\n📊 إجمالي اللي جمعته: {u.get('total_earned', 0)}\n🔥 سلسلة الهدايا: {u.get('streak', 0)} يوم\n\n🎁 هدية يومية: +5 نقاط\n"
            txt += f"⏰ متاحة بعد: {daily_left} ساعة\n" if daily_left > 0 else "✅ متاحة دلوقتي! دوس عليها 👇\n"
            txt += f"\n🎁 هدية أسبوعية: +35 نقطة\n"
            txt += f"⏰ متاحة بعد: {weekly_left} يوم\n" if weekly_left > 0 else "✅ متاحة دلوقتي! دوس عليها 👇\n"
            txt += f"\n✨ حفر الاسم = {engrave_cost(uid)} نقطة\n⭐ 1 نجمة = 10 نقاط"
            bot.edit_message_text(txt, chat_id, msg_id, reply_markup=points_keyboard(uid), parse_mode="Markdown")
            return
        if data == "gift_daily":
            u = points.get(uid, {"points": 0, "daily": 0, "weekly": 0, "total_earned": 0, "total_spent": 0, "referrals": 0, "streak": 0, "last_daily_date": ""})
            if now - u.get("daily", 0) < 86400:
                left = int((u["daily"] + 86400 - now) / 3600)
                bot.answer_callback_query(c.id, f"❌ لسه فاضل {left} ساعة", show_alert=True); return
            # سلسلة الهدايا
            today = datetime.datetime.now().strftime("%Y-%m-%d")
            yesterday = (datetime.datetime.now() - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
            if u.get("last_daily_date") == yesterday:
                u["streak"] = u.get("streak", 0) + 1
            elif u.get("last_daily_date") == today:
                u["streak"] = u.get("streak", 0)
            else:
                # لو عنده حماية سلسلة متصفرش
                if not shop_data.get(uid, {}).get("streak_protect"):
                    u["streak"] = 1
            u["last_daily_date"] = today
            u["daily"] = now; points[uid] = u
            is_double = shop_data.get(uid, {}).get("double_until", 0) > now
            base_gift = 10 if is_double else 5
            streak_bonus = min(u.get("streak", 1) - 1, 10)  # كل يوم زيادة 1 لحد 10
            gift = base_gift + streak_bonus
            new_total = add_points(uid, gift)
            bot.answer_callback_query(c.id, f"✅ خدت {gift} نقطة! 💙", show_alert=True)
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("🎁 خد الهدية الأسبوعية كمان", callback_data="gift_weekly"))
            kb.add(InlineKeyboardButton("✨ احفر اسمك دلوقتي", callback_data="open_engrave"))
            kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙", callback_data="back_main"))
            bot.edit_message_text(f"🎁 **مبروك! خدت هدية يومية 💙**\n\n+{gift} نقطة (أساسي {base_gift} + بونص سلسلة {streak_bonus})\n🔥 سلسلتك: {u.get('streak', 1)} يوم\n💰 رصيدك: **{new_total} نقطة**\n\nتعالى بكرة خد تاني!", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        if data == "gift_weekly":
            u = points.get(uid, {"points": 0, "daily": 0, "weekly": 0, "total_earned": 0, "total_spent": 0, "referrals": 0, "streak": 0, "last_daily_date": ""})
            if now - u.get("weekly", 0) < 604800:
                left = int((u["weekly"] + 604800 - now) / 86400)
                bot.answer_callback_query(c.id, f"❌ لسه فاضل {left} يوم", show_alert=True); return
            u["weekly"] = now; points[uid] = u
            is_double = shop_data.get(uid, {}).get("double_until", 0) > now
            gift = 70 if is_double else 35
            new_total = add_points(uid, gift)
            bot.answer_callback_query(c.id, f"✅ خدت {gift} نقطة! 💙", show_alert=True)
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("✨ احفر اسمك دلوقتي", callback_data="open_engrave"))
            kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙", callback_data="back_main"))
            bot.edit_message_text(f"🎁 **مبروك! خدت هدية أسبوعية 💙**\n\n+{gift} نقطة\n💰 رصيدك: **{new_total} نقطة**", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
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
            except:
                bot.send_message(chat_id, f"❌ الشحن بالنجوم مش متفعل\nكلم الأونر @TRAN_5 يفعله من @BotFather", reply_markup=stars_keyboard())
            return
        # ===== متجر =====
        if data == "open_shop":
            p = get_points(uid)
            txt = f"🛒 **متجر النقاط 🛍️**\n\n💰 رصيدك: **{p} نقطة**\n{get_vip_left(uid)}\n\n👑 VIP: الحفر بـ 50 بدل 100\n🎨 أسطوري: ستايل خامس فخم\n🚫 بدون لوجو: اسمك بس\n✖️2 مضاعف: هديتك تتضاعف\n📺 4K: تحميل بجودة عالية\n🎵 أغنية: أغنية على الفيديو\n👑 ذهبي: اسمك ذهبي\n📦 باكدج: 3 حفرات بسعر 2.5\n\nاختار اللي عايز تشتريه 👇"
            bot.edit_message_text(txt, chat_id, msg_id, reply_markup=shop_keyboard(uid), parse_mode="Markdown")
            return
        if data == "shop_vip7":
            if get_points(uid) < 500:
                bot.answer_callback_query(c.id, "❌ محتاج 500 نقطة", show_alert=True); return
            old = shop_data.get(uid, {}).get("vip_until", 0)
            base = max(old, now)
            if uid not in shop_data: shop_data[uid] = {}
            shop_data[uid]["vip_until"] = base + 7*86400
            save_shop()
            new_total = add_points(uid, -500)
            bot.answer_callback_query(c.id, "✅ بقيت VIP أسبوع! 👑", show_alert=True)
            bot.edit_message_text(f"🎉 **مبروك بقيت VIP 👑**\n\n✅ الحفر بـ 50 نقطة بدل 100\n✅ لمدة 7 أيام\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=shop_keyboard(uid), parse_mode="Markdown")
            log_to_channel(f"👑 **واحد اشترى VIP أسبوع**\n🔗 @{c.from_user.username} | `{uid}`")
            return
        if data == "shop_vip30":
            if get_points(uid) < 1500:
                bot.answer_callback_query(c.id, "❌ محتاج 1500 نقطة", show_alert=True); return
            old = shop_data.get(uid, {}).get("vip_until", 0)
            base = max(old, now)
            if uid not in shop_data: shop_data[uid] = {}
            shop_data[uid]["vip_until"] = base + 30*86400
            save_shop()
            new_total = add_points(uid, -1500)
            bot.answer_callback_query(c.id, "✅ بقيت VIP شهر! 👑", show_alert=True)
            bot.edit_message_text(f"🎉 **مبروك بقيت VIP شهر 👑**\n\n✅ الحفر بـ 50 نقطة لمدة 30 يوم\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=shop_keyboard(uid), parse_mode="Markdown")
            return
        if data == "shop_legend":
            if shop_data.get(uid, {}).get("legend"):
                bot.answer_callback_query(c.id, "عندك أصلاً ✅", show_alert=True); return
            if get_points(uid) < 250:
                bot.answer_callback_query(c.id, "❌ محتاج 250 نقطة", show_alert=True); return
            if uid not in shop_data: shop_data[uid] = {}
            shop_data[uid]["legend"] = True
            save_shop()
            new_total = add_points(uid, -250)
            bot.answer_callback_query(c.id, "✅ فتحت الأسطوري!", show_alert=True)
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("✨ جربه دلوقتي", callback_data="open_engrave"))
            kb.add(InlineKeyboardButton("🔙 المتجر", callback_data="open_shop"))
            bot.edit_message_text(f"🎨 **فتحت الستايل الأسطوري!**\n\nستايل ذهبي + أحمر ناري فخم\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        if data == "shop_nologo":
            if shop_data.get(uid, {}).get("no_logo"):
                bot.answer_callback_query(c.id, "عندك أصلاً ✅", show_alert=True); return
            if get_points(uid) < 200:
                bot.answer_callback_query(c.id, "❌ محتاج 200 نقطة", show_alert=True); return
            if uid not in shop_data: shop_data[uid] = {}
            shop_data[uid]["no_logo"] = True
            save_shop()
            new_total = add_points(uid, -200)
            bot.answer_callback_query(c.id, "✅ فتحت بدون لوجو!", show_alert=True)
            bot.edit_message_text(f"🚫 **فتحت حفر بدون لوجو!**\n\nدلوقتي الفيديو هيكون باسمك بس\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=shop_keyboard(uid), parse_mode="Markdown")
            return
        if data == "shop_double":
            if get_points(uid) < 400:
                bot.answer_callback_query(c.id, "❌ محتاج 400 نقطة", show_alert=True); return
            if uid not in shop_data: shop_data[uid] = {}
            shop_data[uid]["double_until"] = max(shop_data[uid].get("double_until", 0), now) + 7*86400
            save_shop()
            new_total = add_points(uid, -400)
            bot.answer_callback_query(c.id, "✅ فعلت المضاعف!", show_alert=True)
            bot.edit_message_text(f"✖️2 **فعلت مضاعف النقاط!**\n\n🎁 هديتك اليومية بقت 10 بدل 5\n🎁 الأسبوعية بقت 70 بدل 35\n⏰ لمدة 7 أيام\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=shop_keyboard(uid), parse_mode="Markdown")
            return
        if data == "shop_4k":
            if get_points(uid) < 600:
                bot.answer_callback_query(c.id, "❌ محتاج 600 نقطة", show_alert=True); return
            if uid not in shop_data: shop_data[uid] = {}
            shop_data[uid]["4k_until"] = max(shop_data[uid].get("4k_until", 0), now) + 30*86400
            save_shop()
            new_total = add_points(uid, -600)
            bot.answer_callback_query(c.id, "✅ فعلت 4K!", show_alert=True)
            bot.edit_message_text(f"📺 **فعلت تحميل 4K!**\n\nتحميلك هيبقى بجودة 4K لمدة 30 يوم\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=shop_keyboard(uid), parse_mode="Markdown")
            return
        if data == "shop_song":
            if get_points(uid) < 150:
                bot.answer_callback_query(c.id, "❌ محتاج 150 نقطة", show_alert=True); return
            waiting[c.from_user.id] = "shop_song_video"
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("❌ الغاء", callback_data="open_shop"))
            bot.edit_message_text("🎵 **حفر + أغنية**\n\nابعت الفيديو اللي عايز تحفر عليه + أغنية\n\nالسعر: 150 نقطة", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        if data == "shop_goldname":
            if shop_data.get(uid, {}).get("gold_name"):
                bot.answer_callback_query(c.id, "عندك أصلاً ✅", show_alert=True); return
            if get_points(uid) < 1000:
                bot.answer_callback_query(c.id, "❌ محتاج 1000 نقطة", show_alert=True); return
            if uid not in shop_data: shop_data[uid] = {}
            shop_data[uid]["gold_name"] = True
            save_shop()
            new_total = add_points(uid, -1000)
            bot.answer_callback_query(c.id, "✅ اسمك بقى ذهبي!", show_alert=True)
            bot.edit_message_text(f"👑 **اسمك بقى ذهبي!**\n\nدلوقتي اسمك هيظهر 👑 في القايمة\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=shop_keyboard(uid), parse_mode="Markdown")
            return
        if data == "shop_pack":
            if get_points(uid) < 250:
                bot.answer_callback_query(c.id, "❌ محتاج 250 نقطة", show_alert=True); return
            if uid not in shop_data: shop_data[uid] = {}
            shop_data[uid]["pack"] = shop_data[uid].get("pack", 0) + 3
            save_shop()
            new_total = add_points(uid, -250)
            bot.answer_callback_query(c.id, "✅ خدت 3 حفرات!", show_alert=True)
            bot.edit_message_text(f"📦 **خدت باكدج 3 حفرات!**\n\nعندك دلوقتي {shop_data[uid]['pack']} حفرة مجانية\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=shop_keyboard(uid), parse_mode="Markdown")
            return
        if data == "shop_remind":
            if shop_data.get(uid, {}).get("remind"):
                bot.answer_callback_query(c.id, "شغال أصلاً ✅", show_alert=True); return
            if get_points(uid) < 100:
                bot.answer_callback_query(c.id, "❌ محتاج 100 نقطة", show_alert=True); return
            if uid not in shop_data: shop_data[uid] = {}
            shop_data[uid]["remind"] = True
            save_shop()
            new_total = add_points(uid, -100)
            bot.answer_callback_query(c.id, "✅ فعلت التنبيه!", show_alert=True)
            bot.edit_message_text(f"🔔 **فعلت تنبيه الهدية!**\n\nهنفكرك كل يوم تاخد هديتك\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=shop_keyboard(uid), parse_mode="Markdown")
            return
        if data == "shop_protect":
            if shop_data.get(uid, {}).get("streak_protect"):
                bot.answer_callback_query(c.id, "عندك أصلاً ✅", show_alert=True); return
            if get_points(uid) < 150:
                bot.answer_callback_query(c.id, "❌ محتاج 150 نقطة", show_alert=True); return
            if uid not in shop_data: shop_data[uid] = {}
            shop_data[uid]["streak_protect"] = True
            save_shop()
            new_total = add_points(uid, -150)
            bot.answer_callback_query(c.id, "✅ فعلت الحماية!", show_alert=True)
            bot.edit_message_text(f"🛡️ **فعلت حماية السلسلة!**\n\nلو نسيت يوم، سلسلتك مش هتتصفر\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=shop_keyboard(uid), parse_mode="Markdown")
            return
        if data == "shop_luck":
            if get_points(uid) < 50:
                bot.answer_callback_query(c.id, "❌ محتاج 50 نقطة", show_alert=True); return
            new_total = add_points(uid, -50)
            # حظ: 40% يخسر، 30% ياخد 50، 20% ياخد 150، 10% ياخد 500
            r = random.randint(1, 100)
            if r <= 40:
                win = 0
                txt = "😢 **خسرت!**\n\nمكسبتش حاجة المرة دي\nجرب تاني حظك هيتظبط"
            elif r <= 70:
                win = 50
                txt = "😐 **كسبت 50 نقطة**\n\nرجعت فلوسك"
            elif r <= 90:
                win = 150
                txt = "🎉 **كسبت 150 نقطة!**\n\nمبروك كسبت 3 أضعاف"
            else:
                win = 500
                txt = "🔥🔥 **كسبت 500 نقطة!!!**\n\nيا وحش! كسبت الجاكبوت"
            if win > 0:
                new_total = add_points(uid, win)
            bot.answer_callback_query(c.id, f"🎲 {txt[:20]}", show_alert=True)
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("🎲 العب تاني - 50 نقطة", callback_data="shop_luck"))
            kb.add(InlineKeyboardButton("🛒 المتجر", callback_data="open_shop"))
            bot.edit_message_text(f"🎲 **حظك اليوم**\n\n{txt}\n\n💰 رصيدك: {new_total} نقطة", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        if data == "shop_fast":
            if get_points(uid) < 300:
                bot.answer_callback_query(c.id, "❌ محتاج 300 نقطة", show_alert=True); return
            if uid not in shop_data: shop_data[uid] = {}
            shop_data[uid]["fast_until"] = max(shop_data[uid].get("fast_until", 0), now) + 7*86400
            save_shop()
            new_total = add_points(uid, -300)
            bot.answer_callback_query(c.id, "✅ فعلت السريع!", show_alert=True)
            bot.edit_message_text(f"⚡ **فعلت التحميل السريع!**\n\nتحميلك أولوية 7 أيام\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=shop_keyboard(uid), parse_mode="Markdown")
            return
        if data == "shop_gift":
            waiting[c.from_user.id] = "shop_gift"
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("❌ الغاء", callback_data="open_shop"))
            bot.edit_message_text("🎁 **ابعت هدية لصاحبك**\n\nابعت ايدي صاحبك\n\nهيوصله 100 نقطة من رصيدك\nمثال: `123456789`", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        # ===== حفر =====
        if data == "open_engrave":
            cost = engrave_cost(uid)
            p = get_points(uid)
            pack = shop_data.get(uid, {}).get("pack", 0)
            if pack > 0:
                bot.edit_message_text(f"📦 **عندك {pack} حفرة مجانية من الباكدج!**\n\nاختار الستايل وهتتحفر ببلاش", chat_id, msg_id, reply_markup=engrave_keyboard_for_user(uid), parse_mode="Markdown")
                return
            if p < cost:
                kb = InlineKeyboardMarkup()
                kb.add(InlineKeyboardButton("🎁 خد هدية يومية +5", callback_data="gift_daily"))
                kb.add(InlineKeyboardButton("🎁 خد هدية أسبوعية +35", callback_data="gift_weekly"))
                kb.add(InlineKeyboardButton("⭐ اشحن بالنجوم (1-100)", callback_data="open_stars"))
                kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙", callback_data="back_main"))
                bot.edit_message_text(f"❌ **رصيدك مش كفاية! 💙**\n\n💰 رصيدك: **{p} نقطة**\n✨ الحفر محتاج: **{cost} نقطة**\n\nناقصك {cost-p} نقطة\n\n🎁 خد هدية أو اشحن 👇\n⭐ 1 نجمة = 10 نقاط", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
                return
            bot.edit_message_text(f"✨ **حفر اسمك على الفيديو 💙**\n\nاختار ستايل الحفر:\n\n🎨 كلاسيك / 🔥 ناري / 💎 ذهبي / 🌈 ملون / 👑 أسطوري\n\nالسعر: **{cost} نقطة**\nرصيدك: **{p} نقطة**", chat_id, msg_id, reply_markup=engrave_keyboard_for_user(uid), parse_mode="Markdown")
            return
        if data == "cancel_engrave":
            waiting.pop(c.from_user.id, None)
            bot.edit_message_text("❌ **تم الغاء الحفر**\n\nماتخصمش منك حاجة 💙", chat_id, msg_id, reply_markup=main_keyboard(c.from_user.username == OWNER), parse_mode="Markdown")
            return
        if data.startswith("engrave_"):
            style = data.replace("engrave_", "")
            if style == "legend" and not shop_data.get(uid, {}).get("legend"):
                bot.answer_callback_query(c.id, "❌ اشتري الأسطوري الأول من المتجر 250", show_alert=True)
                bot.edit_message_text("🔒 **الستايل الأسطوري مقفول**\n\nاشتريه من المتجر بـ 250 نقطة", chat_id, msg_id, reply_markup=shop_keyboard(uid), parse_mode="Markdown")
                return
            waiting[c.from_user.id] = f"engrave_video_{style}"
            cost = engrave_cost(uid)
            bot.edit_message_text(f"🎬 **ابعت الفيديو اللي عايز تحفر اسمك عليه**\n\nابعت فيديو من موبايلك (مش لينك)\n\nالسعر: {cost} نقطة هيتخصم بعد الحفر", chat_id, msg_id, reply_markup=engrave_wait_keyboard(), parse_mode="Markdown")
            return
        if data == "open_download":
            bot.edit_message_text("📥 **اختار الموقع اللي عايز تحمل منه:**\n\nدوس على الموقع وبعدين ابعت اللينك بتاعه 👇", chat_id, msg_id, reply_markup=download_menu_keyboard(), parse_mode="Markdown")
            return
        if data in SITES:
            site = SITES[data]
            waiting[c.from_user.id] = data
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("❌ الغاء", callback_data="open_download"))
            kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙", callback_data="back_main"))
            bot.edit_message_text(f"{site['emoji']} **تحميل من {site['name']}**\n\nابعت دلوقتي لينك {site['name']} اللي عايز تحمله", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        if data == "check_sub":
            if uid in banned:
                bot.send_message(chat_id, BANNED_MSG + f"\n\n🆔 الايدي بتاعك: `{uid}`", reply_markup=banned_keyboard(), parse_mode="Markdown"); return
            if is_subscribed(c.from_user.id):
                bot.edit_message_text("✅ **تم التحقق، انت اشتركت 💙**", chat_id, msg_id, reply_markup=main_keyboard(c.from_user.username == OWNER), parse_mode="Markdown")
            else:
                bot.answer_callback_query(c.id, "❌ انت لسه مشتركتش!", show_alert=True)
                bot.send_message(chat_id, "❌ **لسه مشتركتش في القناة**", reply_markup=sub_keyboard(), parse_mode="Markdown")
            return
        if data == "how":
            bot.edit_message_text("📖 **ازاي تستخدم البوت؟ 💙**\n\n📥 **تحميل:**\n1- دوس 📥 تحميل فيديو\n2- اختار الموقع\n3- ابعت لينك الفيديو\n\n✨ **حفر اسمك:**\n1- دوس ✨ حفر اسمك\n2- اختار ستايل\n3- ابعت الفيديو + اكتب اسمك\n4- هيتخصم نقاط\n\n🎁 **نقاط مجانية:**\n- هدية يومية +5 كل 24 ساعة\n- هدية أسبوعية +35 كل 7 أيام\n- دعوة صحابك +20 لكل واحد\n\n⭐ **شحن:**\n- من 1 لـ 100 نجمة\n- 1 نجمة = 10 نقاط\n\n🛒 **متجر:**\n- VIP، أسطوري، بدون لوجو، مضاعف، 4K، حظ، باكدج، والمزيد", chat_id, msg_id, reply_markup=main_keyboard(c.from_user.username == OWNER), parse_mode="Markdown")
            return
        if data == "back_main":
            waiting.pop(c.from_user.id, None)
            p = get_points(uid)
            bot.edit_message_text(f"أهلاً بيك 💙🔥\n**بوت تنزيل الفيديوهات + حفر اسمك**\n\n💰 رصيدك: **{p} نقطة**\n\nاختار اللي عايزه من الأزرار 👇", chat_id, msg_id, reply_markup=main_keyboard(c.from_user.username == OWNER), parse_mode="Markdown")
            return
        if data == "owner_panel":
            if c.from_user.username != OWNER:
                bot.answer_callback_query(c.id, "مش ليك 😅", show_alert=True); return
            bot.edit_message_text("👑 **لوحة الأونر 💙**", chat_id, msg_id, reply_markup=owner_keyboard(), parse_mode="Markdown")
            return
        if data == "owner_users":
            if c.from_user.username != OWNER: return
            total_points = sum([points.get(u, {}).get("points", 0) for u in users])
            txt = f"👥 **كل المستخدمين 💙**\n\n👤 العدد: {len(users)}\n💰 إجمالي النقاط: {total_points}\n🚫 المحظورين: {len(banned)}\n\n**آخر 20:**\n\n"
            for uid2, info in list(users.items())[-20:]:
                p2 = points.get(uid2, {}).get("points", 0)
                ban_mark = "🚫" if uid2 in banned else "✅"
                gold = "👑" if shop_data.get(uid2, {}).get("gold_name") else ""
                vip_mark = "👑 VIP" if is_vip(uid2) else ""
                txt += f"{ban_mark} {gold} @{info.get('username','')} | {info.get('name','')} | `{uid2}` | 💰 {p2} {vip_mark}\n"
            bot.edit_message_text(txt, chat_id, msg_id, reply_markup=back_to_owner_keyboard(), parse_mode="Markdown")
            return
        if data == "owner_addpoints":
            if c.from_user.username != OWNER: return
            waiting[c.from_user.id] = "addpoints"
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("❌ الغاء", callback_data="owner_panel"))
            bot.edit_message_text("💰 **اضافة نقاط**\n\nابعت: `الايدي النقاط`\nمثال: `123456789 500`", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        if data == "owner_add_all":
            if c.from_user.username != OWNER: return
            waiting[c.from_user.id] = "add_all"
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("❌ الغاء", callback_data="owner_panel"))
            bot.edit_message_text("🎁 **اضافة نقاط للكل**\n\nابعت عدد النقاط اللي عايز تضيفها لكل المستخدمين\n\nمثال: `50`", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        if data == "owner_reset_all":
            if c.from_user.username != OWNER: return
            kb = InlineKeyboardMarkup(row_width=2)
            kb.add(InlineKeyboardButton("✅ ايوه صفر الكل", callback_data="confirm_reset_all"))
            kb.add(InlineKeyboardButton("❌ لا، الغاء", callback_data="owner_panel"))
            bot.edit_message_text(f"⚠️ **متأكد؟**\n\nهتصفر نقاط **كل المستخدمين** وتبقى 0\n\nالعدد: {len(users)} واحد", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        if data == "confirm_reset_all":
            if c.from_user.username != OWNER: return
            for uid2 in list(points.keys()):
                points[uid2]["points"] = 0
            save_json(POINTS_FILE, points)
            log_to_channel(f"♻️ **الأونر صفر نقاط الكل**\n\n👥 العدد: {len(users)}")
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("🔙 لوحة الأونر", callback_data="owner_panel"))
            bot.edit_message_text("✅ **تم تصفير نقاط الكل**\n\nكل الناس بقى رصيدها 0 نقطة 💙", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        if data == "owner_reset_one":
            if c.from_user.username != OWNER: return
            waiting[c.from_user.id] = "reset_one"
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("❌ الغاء", callback_data="owner_panel"))
            bot.edit_message_text("♻️ **تصفير نقاط واحد**\n\nابعت ايدي الشخص اللي عايز تصفر نقاطه", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        if data.startswith("confirm_reset_one_"):
            if c.from_user.username != OWNER: return
            target = data.replace("confirm_reset_one_", "")
            if target in points:
                points[target]["points"] = 0
                save_json(POINTS_FILE, points)
            log_to_channel(f"♻️ **الأونر صفر نقاط واحد**\n\n🆔 لـ: `{target}`")
            try:
                bot.send_message(int(target), "♻️ **الأونر صفر نقاطك**\n\nرصيدك بقى 0 نقطة\n\nخد هدية يومية واجمع تاني 💙", reply_markup=main_keyboard(False))
            except: pass
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("♻️ صفر واحد تاني", callback_data="owner_reset_one"))
            kb.add(InlineKeyboardButton("🔙 لوحة الأونر", callback_data="owner_panel"))
            bot.edit_message_text(f"✅ **تم تصفير نقاط** `{target}`\n\nرصيده بقى 0 💙", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        if data == "owner_ban":
            if c.from_user.username != OWNER: return
            waiting[c.from_user.id] = "ban"
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("❌ الغاء", callback_data="owner_panel"))
            bot.edit_message_text("🚫 **حظر حد**\n\nابعت ايدي الشخص أو اعمله فوروارد", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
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
            vip_count = sum(1 for u in users if is_vip(u))
            bot.edit_message_text(f"📊 **احصائيات 💙**\n\nحالة البوت: {status}\n👥 المستخدمين: {len(users)}\n💰 إجمالي النقاط الحالية: {total_points}\n🎁 إجمالي اللي اتوزع: {total_earned}\n👑 VIP: {vip_count} واحد\n🚫 المحظورين: {len(banned)}", chat_id, msg_id, reply_markup=back_to_owner_keyboard(), parse_mode="Markdown")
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
        if m.from_user.id in waiting and isinstance(waiting[m.from_user.id], str) and (waiting[m.from_user.id].startswith("engrave_video_") or waiting[m.from_user.id] == "shop_song_video"):
            is_song = waiting[m.from_user.id] == "shop_song_video"
            style = "classic" if is_song else waiting[m.from_user.id].replace("engrave_video_", "")
            cost = 150 if is_song else engrave_cost(uid)
            if get_points(uid) < cost and not (not is_song and shop_data.get(uid, {}).get("pack", 0) > 0):
                bot.reply_to(m, f"❌ رصيدك مش كفاية! محتاج {cost} نقطة", reply_markup=points_keyboard(uid)); return
            waiting[m.from_user.id] = f"engrave_name_{style}_{m.video.file_id if m.video else m.document.file_id}_{'song' if is_song else 'normal'}"
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("❌ الغاء الحفر", callback_data="cancel_engrave"))
            bot.reply_to(m, "✍️ **اكتب الاسم اللي عايز تحفره على الفيديو**\n\nمثال: `TRAN` أو `عہدي`", reply_markup=kb, parse_mode="Markdown")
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
                    bot.reply_to(m, f"❌ ده مش لينك {site['name']}", reply_markup=download_menu_keyboard(), parse_mode="Markdown"); return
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
                    bot.reply_to(m, "❌ لازم من 1 لـ 100 نجمة بس!", reply_markup=stars_keyboard()); return
                amount_points = stars * STAR_TO_POINT
                prices = [LabeledPrice(label=f"{amount_points} نقطة", amount=stars)]
                try:
                    bot.send_invoice(m.chat.id, title=f"شحن {amount_points} نقطة 💙", description=f"هتدفع {stars} نجمة وهتاخد {amount_points} نقطة", invoice_payload=f"buy_{stars}", provider_token="", currency="XTR", prices=prices)
                except:
                    bot.send_message(m.chat.id, f"❌ الشحن بالنجوم مش متفعل\nكلم الأونر @TRAN_5 يفعله من @BotFather", reply_markup=stars_keyboard())
                return
            if w == "shop_gift":
                waiting.pop(m.from_user.id)
                target = re.findall(r'\d+', m.text or "")
                if not target:
                    bot.reply_to(m, "❌ ابعت ايدي صح", reply_markup=shop_keyboard(m.from_user.id)); return
                target = target[0]
                if target == str(m.from_user.id):
                    bot.reply_to(m, "❌ مينفعش تبعت لنفسك 😅", reply_markup=shop_keyboard(m.from_user.id)); return
                if get_points(m.from_user.id) < 100:
                    bot.reply_to(m, "❌ رصيدك مش كفاية! محتاج 100 نقطة", reply_markup=shop_keyboard(m.from_user.id)); return
                new_sender = add_points(m.from_user.id, -100)
                new_target = add_points(target, 100)
                bot.reply_to(m, f"🎁 **بعت 100 نقطة لـ `{target}`**\n\n💰 رصيدك: {new_sender}", reply_markup=shop_keyboard(m.from_user.id), parse_mode="Markdown")
                try:
                    bot.send_message(int(target), f"🎁 **صاحبك بعتلك هدية!**\n\n💰 خدت 100 نقطة من @{m.from_user.username}\n💰 رصيدك: {new_target} نقطة 💙", reply_markup=main_keyboard(False))
                except: pass
                return
            if isinstance(w, str) and w.startswith("engrave_name_"):
                parts = w.split("_")
                style = parts[2]
                file_id = parts[3]
                mode = parts[4] if len(parts) > 4 else "normal"
                name_to_engrave = (m.text or "").strip()
                if not name_to_engrave or len(name_to_engrave) > 20:
                    bot.reply_to(m, "❌ اكتب اسم صح، اقل من 20 حرف", reply_markup=engrave_wait_keyboard()); return
                waiting.pop(m.from_user.id)
                uid = str(m.from_user.id)
                cost = 150 if mode == "song" else engrave_cost(uid)
                has_pack = shop_data.get(uid, {}).get("pack", 0) > 0 and mode == "normal"
                if not has_pack and get_points(uid) < cost:
                    bot.reply_to(m, "❌ رصيدك مش كفاية!", reply_markup=points_keyboard(uid)); return
                msg = bot.reply_to(m, f"🎨 بحفر اسم **{name_to_engrave}** على الفيديو بستايل {style}...\n\nاستنى شوية ⏳💙", parse_mode="Markdown")
                try:
                    file_info = bot.get_file(file_id)
                    downloaded = bot.download_file(file_info.file_path)
                    input_path = f"engrave_in_{uid}.mp4"
                    output_path = f"engrave_out_{uid}.mp4"
                    with open(input_path, "wb") as f: f.write(downloaded)
                    no_logo = shop_data.get(uid, {}).get("no_logo", False)
                    ok = engrave_video(input_path, output_path, name_to_engrave, style, no_logo=no_logo, uid=uid)
                    if not ok or not os.path.exists(output_path):
                        bot.edit_message_text("❌ مقدرتش احفر على الفيديو ده", m.chat.id, msg.message_id, reply_markup=engrave_keyboard_for_user(uid))
                        if os.path.exists(input_path): os.remove(input_path)
                        return
                    if has_pack:
                        shop_data[uid]["pack"] -= 1
                        save_shop()
                        new_total = get_points(uid)
                        cost_text = "0 نقطة (من الباكدج 📦)"
                    else:
                        new_total = add_points(uid, -cost)
                        cost_text = f"{cost} نقطة"
                    kb = InlineKeyboardMarkup()
                    kb.add(InlineKeyboardButton("✨ احفر فيديو تاني", callback_data="open_engrave"))
                    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙", callback_data="back_main"))
                    with open(output_path, "rb") as f:
                        bot.send_video(m.chat.id, f, caption=f"✨ تم حفر اسمك بنجاح! 💙\n\n🎨 الاسم: {name_to_engrave}\n🎨 الستايل: {style}\n💰 اتخصم {cost_text}\n💰 رصيدك: {new_total} نقطة\n\n@yuoe80", reply_markup=kb)
                    for p in [input_path, output_path]:
                        if os.path.exists(p): os.remove(p)
                    bot.delete_message(m.chat.id, msg.message_id)
                    log_to_channel(f"✨ **واحد حفر اسمه**\n\n🔗 @{m.from_user.username} | `{uid}`\n🎨 الاسم: {name_to_engrave}\n🎨 الستايل: {style}\n💰 رصيده: {new_total}")
                except Exception as e:
                    print(f"engrave error: {e}")
                    bot.edit_message_text("❌ حصل غلط في الحفر", m.chat.id, msg.message_id, reply_markup=engrave_keyboard_for_user(uid))
                return
            if w in SITES:
                bot.reply_to(m, f"ابعت لينك {SITES[w]['name']} بس 🔗", reply_markup=download_menu_keyboard()); return
            if w == "reset_one":
                waiting.pop(m.from_user.id)
                target = re.findall(r'\d+', m.text or "")
                if not target:
                    bot.reply_to(m, "❌ ابعت ايدي صح", reply_markup=back_to_owner_keyboard()); return
                target = target[0]
                old = points.get(target, {}).get("points", 0)
                kb = InlineKeyboardMarkup(row_width=2)
                kb.add(InlineKeyboardButton("✅ ايوه صفره", callback_data=f"confirm_reset_one_{target}"))
                kb.add(InlineKeyboardButton("❌ الغاء", callback_data="owner_panel"))
                bot.reply_to(m, f"⚠️ **متأكد تصفر نقاط** `{target}` ؟\n\n💰 رصيده الحالي: {old} نقطة", reply_markup=kb, parse_mode="Markdown")
                return
            if w == "addpoints":
                waiting.pop(m.from_user.id)
                parts = (m.text or "").split()
                if len(parts) < 2:
                    bot.reply_to(m, "❌ ابعت: `الايدي النقاط`", reply_markup=back_to_owner_keyboard(), parse_mode="Markdown"); return
                try:
                    target = parts[0]; amount = int(parts[1])
                    new_total = add_points(target, amount)
                    kb = InlineKeyboardMarkup()
                    kb.add(InlineKeyboardButton("💰 اضافة لواحد تاني", callback_data="owner_addpoints"))
                    kb.add(InlineKeyboardButton("👥 شوف المستخدمين", callback_data="owner_users"))
                    kb.add(InlineKeyboardButton("🔙 لوحة الأونر", callback_data="owner_panel"))
                    bot.reply_to(m, f"✅ ضفت {amount} نقطة لـ `{target}` 💙\nرصيده: {new_total}", reply_markup=kb, parse_mode="Markdown")
                    log_to_channel(f"💰 **الأونر ضاف نقاط**\n\n🆔 لـ: `{target}`\n💰 الكمية: {amount}")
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
