import os, re, requests, time, json, datetime, random, subprocess, math, traceback, urllib.parse, base64
import telebot
from flask import Flask
from threading import Thread
import yt_dlp
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, LabeledPrice
TOKEN = os.environ.get("TOKEN_BOT", "").strip() or os.environ.get("TOKEN", "").strip()
if not TOKEN:
    raise SystemExit("TOKEN_BOT missing")
bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)
CHANNEL = "@yuoe80"
LOG_CHANNEL = "@yuoe80"
OWNER = "TRAN_5"
BOT_OFF = False
waiting = {}
MUTED_CHAT = set()
SPAM_TRACK = {}
XO_GAMES = {}
pending_ban = {}
STAR_TO_POINT = 10
POINTS_FILE = "points.json"
USERS_FILE = "users.json"
SHOP_FILE = "shop.json"
PUBLIC_FILE = "public_chat.json"
TASKS_FILE = "tasks.json"
STREAK_FILE = "streak.json"
FAV_FILE = "fav.json"
REF_FILE = "refs.json"
STATS_FILE = "stats.json"
REPORTS_FILE = "reports.json"
BANNED_FILE = "banned.txt"
def load_json(path, default):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return default
    return default
def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
points = load_json(POINTS_FILE, {})
users = load_json(USERS_FILE, {})
shop_data = load_json(SHOP_FILE, {})
public_msgs = load_json(PUBLIC_FILE, [])
tasks_done = load_json(TASKS_FILE, {})
streak_data = load_json(STREAK_FILE, {})
favs = load_json(FAV_FILE, {})
refs = load_json(REF_FILE, {})
stats = load_json(STATS_FILE, {"downloads": 0, "engraves": 0, "chats": 0, "today": datetime.datetime.now().strftime("%Y-%m-%d")})
reports = load_json(REPORTS_FILE, [])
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
def save_public():
    save_json(PUBLIC_FILE, public_msgs[-200:])
def save_stats():
    save_json(STATS_FILE, stats)
def bump_stat(key):
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    if stats.get("today") != today:
        stats["downloads"] = 0; stats["engraves"] = 0; stats["chats"] = 0; stats["today"] = today
    stats[key] = stats.get(key, 0) + 1
    save_stats()
def get_points(uid):
    uid = str(uid)
    if uid not in points:
        points[uid] = {"points": 0, "daily": 0, "weekly": 0, "total_earned": 0, "total_spent": 0, "wheel": 0, "box": 0, "vip_daily": 0}
    return points[uid]["points"]
def add_points(uid, amount):
    uid = str(uid)
    if uid not in points:
        points[uid] = {"points": 0, "daily": 0, "weekly": 0, "total_earned": 0, "total_spent": 0, "wheel": 0, "box": 0, "vip_daily": 0}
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
    except:
        pass
def is_owner(m):
    return m.from_user.username == OWNER
def is_subscribed(user_id):
    try:
        member = bot.get_chat_member(CHANNEL, user_id)
        return member.status in ['member', 'administrator', 'creator']
    except:
        return False
def is_vip(uid):
    return shop_data.get(str(uid), {}).get("vip_until", 0) > time.time()
def is_double(uid):
    return shop_data.get(str(uid), {}).get("double_until", 0) > time.time()
def is_4k(uid):
    return shop_data.get(str(uid), {}).get("4k_until", 0) > time.time()
def engrave_cost(uid):
    if shop_data.get(str(uid), {}).get("pack", 0) > 0:
        return 0
    return 50 if is_vip(uid) else 100
def get_vip_left(uid):
    left = shop_data.get(str(uid), {}).get("vip_until", 0) - time.time()
    if left <= 0:
        return "مش VIP"
    days = int(left // 86400)
    if days > 0:
        return f"VIP فاضل {days} يوم"
    return f"VIP فاضل {int(left//3600)} ساعة"
LEVELS = [(0, "مبتدئ"), (500, "محترف"), (1500, "اسطورة"), (3000, "ملك البوت"), (5000, "امبراطور")]
def get_level(total):
    lvl = LEVELS[0]
    for p, n in LEVELS:
        if total >= p:
            lvl = (p, n)
    return lvl
def get_streak(uid):
    return streak_data.get(str(uid), {"count": 0, "last": 0})
def get_today_tasks(uid):
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    return tasks_done.get(f"{uid}_{today}", {"download": False, "engrave": False, "invite": False, "wheel": False})
JOKES = ["مرة واحد بيحفر اسمه على الفيديو، الفيديو اتحفر وهو لا", "انت جامد بس البوت اجمد", "لو النقاط كانت فلوس كنت بقيت غني"]
FORTUNES = ["النهاردة يومك، هتكسب نقاط كتير", "في حد هيبعتلك هدية النهاردة", "هتحفر اسمك على فيديو جامد النهاردة"]
QUESTIONS = [("ايه عاصمة مصر؟", "القاهرة", ["اسكندرية", "القاهرة", "الجيزة"]), ("كام نقطة = حفرة واحدة؟", "100", ["50", "100", "200"]), ("ايه لون النار؟", "برتقالي", ["ازرق", "برتقالي", "اخضر"])]
COUPONS = {"ADY100": 100, "VIP2026": 500, "FOX50": 50, "WELCOME": 20}
def get_leaderboard():
    return sorted(points.items(), key=lambda x: x[1].get("total_earned", 0), reverse=True)[:10]
def try_decode_base64(text):
    text = re.sub(r'\s+', '', text.strip())
    try:
        if len(text) < 20 or len(text) % 4 != 0:
            return None
        if not re.match(r'^[A-Za-z0-9+/=_-]+$', text):
            return None
        decoded = base64.urlsafe_b64decode(text + '=' * (-len(text) % 4)).decode('utf-8', errors='ignore')
        if decoded.startswith('http'):
            return decoded.strip()
    except:
        pass
    return None
def try_decode_hex(text):
    text = text.strip()
    try:
        if len(text) < 20 or len(text) % 2 != 0:
            return None
        if not re.match(r'^[0-9a-fA-F]+$', text):
            return None
        decoded = bytes.fromhex(text).decode('utf-8', errors='ignore')
        if decoded.startswith('http'):
            return decoded.strip()
    except:
        pass
    return None
def decode_encrypted_link(text):
    text = (text or "").strip()
    if "http" in text:
        decoded = urllib.parse.unquote(urllib.parse.unquote(text))
        m = re.search(r'https?://\S+', decoded)
        return m.group(0).strip() if m else decoded.strip()
    b64 = try_decode_base64(text)
    if b64:
        return decode_encrypted_link(b64)
    hx = try_decode_hex(text)
    if hx:
        return decode_encrypted_link(hx)
    return text
def fix_url(text):
    text = decode_encrypted_link(text)
    m = re.search(r'https?://\S+', text)
    if not m:
        if "." in text and "/" in text:
            return "https://" + text.strip()
        return text.strip()
    url = urllib.parse.unquote(urllib.parse.unquote(m.group(0)))
    try:
        r = requests.head(url, allow_redirects=True, timeout=10, headers={'User-Agent': 'Mozilla/5.0'})
        if r.url and r.url != url:
            url = r.url
    except:
        pass
    return url.strip()
def back_main():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية", callback_data="back_main"))
    return kb
def back_owner():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("🔙 لوحة الاونر", callback_data="owner_panel"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية", callback_data="back_main"))
    return kb
def sub_keyboard():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("📢 1- اشترك في القناة", url="https://t.me/yuoe80"))
    kb.add(InlineKeyboardButton("✅ 2- تحقق اني اشتركت", callback_data="check_sub"))
    kb.add(InlineKeyboardButton("🆘 الدعم", url="https://t.me/TRAN_5"))
    return kb
def warn_keyboard():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("📢 الحق ارجع اشترك - 10 ثواني بس!", url="https://t.me/yuoe80"))
    return kb
def banned_keyboard():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("🔓 اطلب فك الحظر", url="https://t.me/TRAN_5"))
    kb.add(InlineKeyboardButton("📢 اشترك تاني", url="https://t.me/yuoe80"))
    return kb
def main_keyboard(is_owner_user=False):
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(InlineKeyboardButton("📥 تحميل فيديو", callback_data="open_download"))
    kb.add(InlineKeyboardButton("✨ حفر اسمك على الفيديو", callback_data="open_engrave"))
    kb.add(InlineKeyboardButton("🎁 النقاط والهدايا", callback_data="open_points"), InlineKeyboardButton("⭐ شحن بالنجوم", callback_data="open_stars"))
    kb.add(InlineKeyboardButton("🛒 متجر النقاط", callback_data="open_shop"))
    kb.add(InlineKeyboardButton("🎡 عجلة الحظ", callback_data="wheel"), InlineKeyboardButton("🏆 الصدارة", callback_data="leaderboard"))
    kb.add(InlineKeyboardButton("🔗 دعوة صاحبك +20", callback_data="invite"), InlineKeyboardButton("🎲 لعبة الحظ", callback_data="game"))
    kb.add(InlineKeyboardButton("🧠 سؤال وجواب +10", callback_data="quiz"), InlineKeyboardButton("🔮 حظك اليوم", callback_data="fortune"))
    kb.add(InlineKeyboardButton("😂 ميمز", callback_data="meme"), InlineKeyboardButton("❤️ نسبة الحب", callback_data="love"))
    kb.add(InlineKeyboardButton("🎱 كورة الحظ", callback_data="ball"), InlineKeyboardButton("🎵 فيديو لـ MP3", callback_data="to_mp3"))
    kb.add(InlineKeyboardButton("👤 بروفايلي", callback_data="profile"), InlineKeyboardButton("❌⭕ لعبة XO", callback_data="xo_start"))
    kb.add(InlineKeyboardButton("🪨 ورقة مقص", callback_data="rps"), InlineKeyboardButton("🔢 خمن الرقم", callback_data="guess"))
    kb.add(InlineKeyboardButton("🔤 زخرف اسمي 20 شكل", callback_data="decorate20"), InlineKeyboardButton("🔥 سلسلتي", callback_data="streak"))
    kb.add(InlineKeyboardButton("💌 رسالة مجهولة", callback_data="anon"), InlineKeyboardButton("⏰ منبه", callback_data="remind_me"))
    kb.add(InlineKeyboardButton("📢 شات عام", callback_data="public_chat"), InlineKeyboardButton("🖼️ فيديو لـ صورة", callback_data="video_to_img"))
    kb.add(InlineKeyboardButton("📋 مهام اليوم +60", callback_data="daily_tasks"), InlineKeyboardButton("🎟️ كوبون", callback_data="coupon"))
    kb.add(InlineKeyboardButton("🎁 صندوق مفاجآت", callback_data="mystery_box"), InlineKeyboardButton("❤️ مفضلتي", callback_data="my_fav"))
    kb.add(InlineKeyboardButton("🧩 لعبة الكلمة +20", callback_data="word_game"), InlineKeyboardButton("🎯 نيشان", callback_data="target_game"))
    kb.add(InlineKeyboardButton("🌐 ترجمة", callback_data="translate"), InlineKeyboardButton("🎨 اعمل لوجو", callback_data="make_logo"))
    kb.add(InlineKeyboardButton("🎙️ صوت لنص", callback_data="voice_to_text"), InlineKeyboardButton("🔍 معلومات يوزر", callback_data="user_info"))
    kb.add(InlineKeyboardButton("🚨 بلاغ عن حد بيضايقني", callback_data="report"), InlineKeyboardButton("⭐ قيّم البوت", callback_data="rate"))
    kb.add(InlineKeyboardButton("🏆 صدارة الدعوات", callback_data="invite_top"), InlineKeyboardButton("🎁 هدية VIP اليومية", callback_data="vip_daily"))
    kb.add(InlineKeyboardButton("📊 رصيدي", callback_data="my_balance"), InlineKeyboardButton("📖 ازاي استخدم البوت؟", callback_data="how"))
    kb.add(InlineKeyboardButton("📢 قناتنا", url="https://t.me/yuoe80"), InlineKeyboardButton("🆘 الدعم", url="https://t.me/TRAN_5"))
    if is_owner_user:
        kb.add(InlineKeyboardButton("👑 لوحة الاونر", callback_data="owner_panel"))
    return kb
def download_menu_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(InlineKeyboardButton("📱 تيك توك", callback_data="dl_tiktok"), InlineKeyboardButton("📸 انستجرام", callback_data="dl_instagram"))
    kb.add(InlineKeyboardButton("▶️ يوتيوب", callback_data="dl_youtube"), InlineKeyboardButton("👍 فيسبوك", callback_data="dl_facebook"))
    kb.add(InlineKeyboardButton("🐦 تويتر / X", callback_data="dl_twitter"), InlineKeyboardButton("🌐 موقع تاني", callback_data="dl_other"))
    kb.add(InlineKeyboardButton("🔓 لينك مشفر", callback_data="dl_encrypted"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية", callback_data="back_main"))
    return kb
def points_keyboard(uid):
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(InlineKeyboardButton("🎁 هدية يومية +5", callback_data="gift_daily"))
    kb.add(InlineKeyboardButton("🎁 هدية اسبوعية +35", callback_data="gift_weekly"))
    kb.add(InlineKeyboardButton("⭐ شحن بالنجوم", callback_data="open_stars"))
    kb.add(InlineKeyboardButton("✨ حفر اسمك", callback_data="open_engrave"))
    kb.add(InlineKeyboardButton("🛒 متجر النقاط", callback_data="open_shop"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية", callback_data="back_main"))
    return kb
def stars_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    for n in [1, 5, 10, 20, 25, 50, 75, 100]:
        kb.add(InlineKeyboardButton(f"⭐ {n} نجمة = {n*10} نقطة", callback_data=f"buy_{n}"))
    kb.add(InlineKeyboardButton("✍️ اكتب عدد بنفسك", callback_data="buy_custom"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية", callback_data="back_main"))
    return kb
def shop_keyboard(uid):
    uid = str(uid)
    kb = InlineKeyboardMarkup(row_width=1)
    if is_vip(uid):
        kb.add(InlineKeyboardButton(f"👑 انت VIP - {get_vip_left(uid)}", callback_data="my_balance"))
    else:
        kb.add(InlineKeyboardButton("👑 VIP اسبوع - 500 نقطة", callback_data="shop_vip7"))
        kb.add(InlineKeyboardButton("👑 VIP شهر - 1500 نقطة", callback_data="shop_vip30"))
    kb.add(InlineKeyboardButton("🎨 ستايل اسطوري - 250" if not shop_data.get(uid, {}).get("legend") else "✅ ستايل اسطوري مفتوح", callback_data="open_engrave" if shop_data.get(uid, {}).get("legend") else "shop_legend"))
    kb.add(InlineKeyboardButton("🚫 حفر بدون لوجو - 200" if not shop_data.get(uid, {}).get("no_logo") else "✅ بدون لوجو مفتوح", callback_data="open_engrave" if shop_data.get(uid, {}).get("no_logo") else "shop_nologo"))
    kb.add(InlineKeyboardButton("✖️2 مضاعف 7 ايام - 400" if not is_double(uid) else "✅ مضاعف شغال", callback_data="my_balance" if is_double(uid) else "shop_double"))
    kb.add(InlineKeyboardButton("📺 تحميل 4K 30 يوم - 600" if not is_4k(uid) else "✅ 4K شغال", callback_data="my_balance" if is_4k(uid) else "shop_4k"))
    kb.add(InlineKeyboardButton("🎵 حفر + اغنية - 150", callback_data="shop_song"))
    kb.add(InlineKeyboardButton("👑 اسم ذهبي - 1000" if not shop_data.get(uid, {}).get("gold_name") else "✅ اسم ذهبي", callback_data="my_balance" if shop_data.get(uid, {}).get("gold_name") else "shop_goldname"))
    pack = shop_data.get(uid, {}).get("pack", 0)
    kb.add(InlineKeyboardButton(f"📦 عندك باكدج: {pack} حفرة" if pack > 0 else "📦 باكدج 3 حفرات - 250", callback_data="open_engrave" if pack > 0 else "shop_pack"))
    kb.add(InlineKeyboardButton("🔔 تنبيه الهدية - 100" if not shop_data.get(uid, {}).get("remind") else "✅ تنبيه شغال", callback_data="my_balance" if shop_data.get(uid, {}).get("remind") else "shop_remind"))
    kb.add(InlineKeyboardButton("⚡ تحميل سريع 7 ايام - 300", callback_data="shop_fast"))
    kb.add(InlineKeyboardButton("🎁 ابعت هدية 100 نقطة لصاحبك", callback_data="shop_gift"))
    kb.add(InlineKeyboardButton(f"💰 رصيدك: {get_points(uid)} نقطة", callback_data="my_balance"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية", callback_data="back_main"))
    return kb
def engrave_keyboard_for_user(uid):
    uid = str(uid)
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(InlineKeyboardButton("🎨 كلاسيك", callback_data="engrave_classic"), InlineKeyboardButton("🔥 ناري", callback_data="engrave_fire"))
    kb.add(InlineKeyboardButton("💎 ذهبي", callback_data="engrave_gold"), InlineKeyboardButton("🌈 ملون", callback_data="engrave_rainbow"))
    if shop_data.get(uid, {}).get("legend"):
        kb.add(InlineKeyboardButton("👑 اسطوري (مفتوح)", callback_data="engrave_legend"))
    else:
        kb.add(InlineKeyboardButton("🔒 اسطوري - اشتريه 250", callback_data="open_shop"))
    kb.add(InlineKeyboardButton("🛒 متجر النقاط", callback_data="open_shop"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية", callback_data="back_main"))
    return kb
def engrave_wait_keyboard():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("❌ الغاء الحفر", callback_data="cancel_engrave"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية", callback_data="back_main"))
    return kb
def decor_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(InlineKeyboardButton("زخرفة 1", callback_data="decor_1"), InlineKeyboardButton("زخرفة 2", callback_data="decor_2"))
    kb.add(InlineKeyboardButton("زخرفة 3", callback_data="decor_3"), InlineKeyboardButton("زخرفة 4", callback_data="decor_4"))
    kb.add(InlineKeyboardButton("❌ الغاء", callback_data="cancel_engrave"))
    return kb
def owner_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(InlineKeyboardButton("👥 كل المستخدمين", callback_data="owner_users"), InlineKeyboardButton("💰 اضافة نقاط", callback_data="owner_addpoints"))
    kb.add(InlineKeyboardButton("🚫 حظر حد", callback_data="owner_ban"), InlineKeyboardButton("✅ فك حظر", callback_data="owner_unban"))
    kb.add(InlineKeyboardButton("📋 قايمة المحظورين", callback_data="owner_list"), InlineKeyboardButton("📊 الاحصائيات", callback_data="owner_stats"))
    kb.add(InlineKeyboardButton("🎁 اضافة نقاط للكل", callback_data="owner_add_all"))
    kb.add(InlineKeyboardButton("♻️ تصفير نقاط الكل", callback_data="owner_reset_all"))
    kb.add(InlineKeyboardButton("♻️ تصفير نقاط واحد", callback_data="owner_reset_one"))
    kb.add(InlineKeyboardButton("📣 رسالة لكل الناس", callback_data="owner_broadcast"), InlineKeyboardButton("🚨 البلاغات", callback_data="owner_reports"))
    kb.add(InlineKeyboardButton("🔇 كتم شات", callback_data="owner_mute_chat"), InlineKeyboardButton("💾 نسخة احتياطية", callback_data="owner_backup"))
    kb.add(InlineKeyboardButton("🟢 تشغيل البوت" if BOT_OFF else "🔴 اطفي البوت", callback_data="owner_on" if BOT_OFF else "owner_off"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية", callback_data="back_main"))
    return kb
def public_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(InlineKeyboardButton("💬 ابعت رسالة", callback_data="public_send"), InlineKeyboardButton("🔄 تحديث الشات", callback_data="public_chat"))
    kb.add(InlineKeyboardButton("🗑️ امسح رسايلي", callback_data="public_delete_mine"))
    kb.add(InlineKeyboardButton("👥 مين اونلاين؟", callback_data="public_online"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية", callback_data="back_main"))
    return kb
def format_public():
    if not public_msgs:
        return "📢 الشات العام\n\nلسه مفيش رسايل، كن انت اول واحد"
    txt = "📢 الشات العام - اخر 20 رسالة\n\n"
    for m in public_msgs[-20:]:
        txt += f"👤 {m.get('name','')} @{m.get('username','')} | {m.get('time','')}\n💬 {m['text']}\n\n"
    return txt + "دوس 💬 ابعت رسالة عشان تتكلم"
def report_action_keyboard(rid):
    kb = InlineKeyboardMarkup(row_width=3)
    kb.add(InlineKeyboardButton("⛔ عاقب -500", callback_data=f"report_approve_{rid}"), InlineKeyboardButton("⚠️ تحذير", callback_data=f"report_warn_{rid}"), InlineKeyboardButton("❌ رفض", callback_data=f"report_reject_{rid}"))
    kb.add(InlineKeyboardButton("🔙 لوحة الاونر", callback_data="owner_panel"))
    return kb
SITES = {"dl_tiktok": {"name": "تيك توك", "domains": ["tiktok.com", "vm.tiktok", "vt.tiktok"]}, "dl_instagram": {"name": "انستجرام", "domains": ["instagram.com", "instagr.am"]}, "dl_youtube": {"name": "يوتيوب", "domains": ["youtube.com", "youtu.be"]}, "dl_facebook": {"name": "فيسبوك", "domains": ["facebook.com", "fb.watch", "fb.gg"]}, "dl_twitter": {"name": "تويتر / X", "domains": ["twitter.com", "x.com", "t.co"]}, "dl_other": {"name": "موقع تاني", "domains": []}, "dl_encrypted": {"name": "لينك مشفر", "domains": []}}
def clean_decorated_name(name):
    name = name.replace(":", "").replace("'", "").replace('"', "").replace("\\", "").replace("\n", " ")
    if len(name) > 25:
        name = name[:25]
    return name.strip()
def decorate_name(name, style_num):
    templates = {"1": "꧁༒☬{n}☬༒꧂", "2": "★彡[{n}]彡★", "3": "✦ {n} ✦", "4": "『{n}』", "5": "•´¯`•. {n} .•´¯`•", "6": "☆ {n} ☆"}
    return templates.get(str(style_num), "{n}").format(n=name)
def engrave_video(input_path, output_path, name, style="classic", no_logo=False):
    name = clean_decorated_name(name)
    styles = {"classic": {"fontcolor": "white", "fontsize": 50}, "fire": {"fontcolor": "orange", "fontsize": 55}, "gold": {"fontcolor": "yellow", "fontsize": 55}, "rainbow": {"fontcolor": "cyan", "fontsize": 55}, "legend": {"fontcolor": "yellow", "fontsize": 60}}
    s = styles.get(style, styles["classic"])
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    if not os.path.exists(font_path):
        font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    font_part = f":fontfile={font_path}" if os.path.exists(font_path) else ""
    escaped = name.replace("\\", "\\\\").replace("'", "\\'").replace("%", "\\%")
    filter_str = f"drawtext=text='{escaped}':fontcolor={s['fontcolor']}:fontsize={s['fontsize']}{font_part}:x=(w-text_w)/2:y=h-text_h-80:box=1:boxcolor=black@0.5:boxborderw=10"
    if not no_logo:
        filter_str += f",drawtext=text='@TRAN_5':fontcolor=white:fontsize=24{font_part}:x=w-text_w-20:y=20"
    subprocess.run(["ffmpeg", "-y", "-i", input_path, "-vf", filter_str, "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "copy", output_path], capture_output=True, text=True, timeout=120)
    return os.path.exists(output_path) and os.path.getsize(output_path) > 1000
def get_size_mb(path):
    try:
        return os.path.getsize(path) / (1024 * 1024)
    except:
        return 0
def compress_video(input_path):
    try:
        output = "compressed_" + os.path.basename(input_path)
        subprocess.run(["ffmpeg", "-y", "-i", input_path, "-vcodec", "libx264", "-crf", "28", "-preset", "veryfast", "-acodec", "aac", "-b:a", "128k", output], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
        if os.path.exists(output) and os.path.getsize(output) < os.path.getsize(input_path):
            os.remove(input_path)
            return output
        if os.path.exists(output):
            os.remove(output)
    except:
        pass
    return input_path
def split_video(input_path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", input_path], capture_output=True, text=True, timeout=30)
        duration = float(out.stdout.strip() or 0)
        if duration <= 0:
            return [input_path]
        parts = math.ceil(duration / 180)
        if parts <= 1:
            return [input_path]
        files = []
        for i in range(parts):
            part = f"part_{i}_{os.path.basename(input_path)}"
            subprocess.run(["ffmpeg", "-y", "-ss", str(i * 180), "-t", "180", "-i", input_path, "-c", "copy", part], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
            if os.path.exists(part):
                files.append(part)
        if files:
            os.remove(input_path)
            return files
    except:
        pass
    return [input_path]
def do_download(m, url, site_name="", use_4k=False):
    chat_id = m.chat.id
    if "youtube.com/shorts/" in url or "youtu.be/" in url:
        url = url.split("?")[0]
    if "tiktok.com" in url:
        url = url.split("?")[0]
    if "instagram.com/reel/" in url or "instagram.com/reels/" in url:
        url = url.split("?")[0]
    status_msg = bot.reply_to(m, f"⏳ بحمل فيديو {site_name}...\nلو الفيديو قصير استنى ثواني", reply_markup=back_main())
    try:
        fmts = ['best[height<=720][ext=mp4][filesize<48M]/best[height<=720][filesize<48M]/best[height<=720]', 'best[ext=mp4][filesize<48M]/best[filesize<48M]', 'best[height<=480]/best']
        if use_4k:
            fmts = ['best[height<=1080][filesize<48M]/best[height<=1080]', 'best[height<=720]/best']
        filename = None
        for fmt in fmts:
            try:
                opts = {'format': fmt, 'outtmpl': 'video.%(ext)s', 'quiet': True, 'noplaylist': True, 'no_warnings': True, 'retries': 3, 'http_headers': {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}, 'extractor_args': {'youtube': {'player_client': ['android', 'web']}}}
                with yt_dlp.YoutubeDL(opts) as ydl:
                    info = ydl.extract_info(url, download=True)
                    filename = ydl.prepare_filename(info)
                if os.path.exists(filename):
                    if get_size_mb(filename) <= 48:
                        break
                    if fmt != fmts[-1]:
                        os.remove(filename); filename = None; continue
                    else:
                        break
            except Exception as e:
                print(f"fmt {fmt} failed: {e}")
                if filename and os.path.exists(filename):
                    try:
                        os.remove(filename)
                    except:
                        pass
                    filename = None
                continue
        if not filename or not os.path.exists(filename):
            bot.edit_message_text("❌ مش عارف احمل اللينك ده\n\nجرب تبعت اللينك تاني", chat_id, status_msg.message_id, reply_markup=download_menu_keyboard())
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
                        bot.send_video(chat_id, f, caption=f"تم التحميل ✅ {site_name}\nالجزء {i+1}/{len(parts)}\n@yuoe80", reply_markup=back_main())
                    os.remove(part)
                bot.delete_message(chat_id, status_msg.message_id)
                bump_stat("downloads")
                return
        with open(filename, 'rb') as f:
            if filename.endswith(('.jpg', '.png', '.webp')):
                bot.send_photo(chat_id, f, caption=f"تم التحميل ✅ {site_name}", reply_markup=back_main())
            else:
                bot.send_video(chat_id, f, caption=f"تم التحميل ✅ {site_name}\nالحجم: {size:.1f} ميجا\n@yuoe80", reply_markup=back_main())
        os.remove(filename)
        bot.delete_message(chat_id, status_msg.message_id)
        bump_stat("downloads")
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        k = f"{m.from_user.id}_{today}"
        if k not in tasks_done:
            tasks_done[k] = {"download": False, "engrave": False, "invite": False, "wheel": False}
        if not tasks_done[k].get("download"):
            tasks_done[k]["download"] = True
            save_json(TASKS_FILE, tasks_done)
            add_points(m.from_user.id, 15)
    except Exception as e:
        print(f"do_download error: {e}")
        try:
            bot.edit_message_text("❌ حصل غلط في التحميل", chat_id, status_msg.message_id, reply_markup=download_menu_keyboard())
        except:
            pass
def punish_user(target_id, reason):
    target_id = str(target_id)
    if target_id not in points:
        points[target_id] = {"points": 0, "daily": 0, "weekly": 0, "total_earned": 0, "total_spent": 0, "wheel": 0, "box": 0, "vip_daily": 0}
    points[target_id]["points"] = -500
    points[target_id]["total_spent"] += 500
    save_json(POINTS_FILE, points)
    MUTED_CHAT.add(target_id)
    if target_id in shop_data:
        shop_data[target_id]["vip_until"] = 0
        shop_data[target_id]["pack"] = 0
        save_shop()
    try:
        bot.send_message(int(target_id), f"🚨 اتعاقبت!\n\nحد بلغ عنك بدليل انك بتضايقه\n📝 السبب: {reason}\n\n⛔ عقابك:\n💰 نقاطك بقت -500\n👑 الـ VIP اتسحب\n📦 الباكدج اتسحب\n🔇 اتكتمت من الشات\n\nلو شايف ظلم كلم @TRAN_5", reply_markup=back_main())
    except:
        pass
    log_to_channel(f"⛔ تم عقاب واحد من البلاغات\n🆔 `{target_id}`\n📝 السبب: {reason}\n💰 نقاطه بقت -500")
BAD_WORDS = ["يشتم", "شتيمة", "كلب", "حمار", "غبي", "زبالة", "وسخ", "قذر", "يهدد", "هموتك", "هقتلك", "هفضحك", "هفشخك", "يا ابن", "امك", "اختك", "عرص", "متناك", "خول", "شرموط", "كس", "احا"]
THREAT_WORDS = ["هموتك", "هقتلك", "هفضحك", "هنشر صورك", "هبعت لاهلك", "هدفع فلوس", "هكسر", "هضربك"]
SPAM_WORDS = ["http", "t.me", "اشترك", "اكسب فلوس", "ادخل اللينك"]
def analyze_report(reason, proof_text):
    text = (reason + " " + (proof_text or "")).lower()
    score = 0
    details = []
    for w in BAD_WORDS:
        if w in text:
            score += 25
            details.append(f"شتيمة: {w}")
    for w in THREAT_WORDS:
        if w in text:
            score += 50
            details.append(f"تهديد: {w}")
    for w in SPAM_WORDS:
        if w in text:
            score += 20
            details.append("سبام / لينك")
    if len(text) > 100:
        score += 10
        details.append("دليل طويل ومفصل")
    if len(text) < 10:
        score -= 20
        details.append("دليل ضعيف جدا")
    return score, details
def apply_auto_punishment(target_id, reporter_id, reason, proof_text, proof_type):
    target_id = str(target_id)
    reporter_id = str(reporter_id)
    score, details = analyze_report(reason, proof_text)
    if score < 15:
        add_points(reporter_id, -30)
        try:
            bot.send_message(int(reporter_id), "❌ بلاغك اترفض تلقائي\n\nالدليل ضعيف جدا ومفيش شتيمة او تهديد واضح\n⛔ اتخصم منك 30 نقطة عشان بلاغ كاذب\n\nلو عندك دليل اقوى ابعت بلاغ تاني بصورة", reply_markup=back_main())
        except:
            pass
        log_to_channel(f"🤖 بلاغ مرفوض تلقائي\n👤 المبلغ: `{reporter_id}`\n⛔ ضد: `{target_id}`\n📊 النقاط: {score}\n📝 السبب: {reason}")
        return "rejected"
    if score >= 100:
        punishment = random.choice(["ban_1day", "minus_500_mute", "minus_500_vip"])
    elif score >= 60:
        punishment = random.choice(["minus_300", "minus_200_mute", "minus_200_vip"])
    elif score >= 35:
        punishment = random.choice(["minus_100", "minus_50_mute", "warn_mute"])
    else:
        punishment = "warn"
    if punishment == "ban_1day":
        banned.add(target_id); save_banned()
        msg = "🚨 اتعاقبت عقاب تقيل!\n\nالبوت راجع بلاغك تلقائي ولقى تهديد خطير\n⛔ اتحظرت 24 ساعة\n💰 نقاطك بقت 0\n👑 الـ VIP اتسحب"
        if target_id in points:
            points[target_id]["points"] = 0; save_json(POINTS_FILE, points)
        if target_id in shop_data:
            shop_data[target_id]["vip_until"] = 0; shop_data[target_id]["pack"] = 0; save_shop()
        MUTED_CHAT.add(target_id)
    elif punishment == "minus_500_mute":
        punish_user(target_id, reason)
        msg = "🚨 اتعاقبت!\n\nالبوت راجع البلاغ تلقائي\n⛔ نقاطك بقت -500\n🔇 اتكتمت من الشات\n👑 الـ VIP اتسحب"
    elif punishment == "minus_500_vip":
        punish_user(target_id, reason)
        msg = "🚨 اتعاقبت!\n\nالبوت راجع البلاغ تلقائي\n⛔ نقاطك بقت -500\n👑 الـ VIP اتسحب نهائي\n📦 الباكدج اتسحب"
    elif punishment == "minus_300":
        new_total = add_points(target_id, -300)
        msg = f"⚠️ اتعاقبت!\n\nالبوت راجع البلاغ تلقائي\n💰 اتخصم منك 300 نقطة\n💰 رصيدك: {new_total}\n📝 السبب: {reason}"
    elif punishment == "minus_200_mute":
        new_total = add_points(target_id, -200)
        MUTED_CHAT.add(target_id)
        msg = f"⚠️ اتعاقبت!\n\nالبوت راجع البلاغ تلقائي\n💰 اتخصم 200 نقطة\n🔇 اتكتمت من الشات العام\n💰 رصيدك: {new_total}"
    elif punishment == "minus_200_vip":
        new_total = add_points(target_id, -200)
        if target_id in shop_data:
            shop_data[target_id]["vip_until"] = 0; save_shop()
        msg = f"⚠️ اتعاقبت!\n\nالبوت راجع البلاغ تلقائي\n💰 اتخصم 200 نقطة\n👑 الـ VIP اتسحب\n💰 رصيدك: {new_total}"
    elif punishment == "minus_100":
        new_total = add_points(target_id, -100)
        msg = f"⚠️ اتعاقبت!\n\nالبوت راجع البلاغ تلقائي\n💰 اتخصم 100 نقطة\n💰 رصيدك: {new_total}"
    elif punishment == "minus_50_mute":
        new_total = add_points(target_id, -50)
        MUTED_CHAT.add(target_id)
        msg = f"⚠️ اتعاقبت!\n\nالبوت راجع البلاغ تلقائي\n💰 اتخصم 50 نقطة\n🔇 اتكتمت من الشات\n💰 رصيدك: {new_total}"
    elif punishment == "warn_mute":
        MUTED_CHAT.add(target_id)
        msg = "⚠️ تحذير اخير من البوت!\n\nالبوت راجع البلاغ ولقى انك ضايقت حد\n🔇 اتكتمت من الشات\nالمرة الجاية هيتخصم منك نقاط"
    else:
        msg = f"⚠️ تحذير من البوت!\n\nحد بلغ عنك: {reason}\nلو كررتها تاني هيتخصم منك نقاط و هتتكتم\n\nخليك محترم 💙"
    try:
        bot.send_message(int(target_id), msg, reply_markup=back_main())
    except:
        pass
    bonus = 20 if score >= 60 else 10
    new_rep = add_points(reporter_id, bonus)
    try:
        bot.send_message(int(reporter_id), f"✅ بلاغك اتقبل تلقائي!\n\n🤖 البوت راجع الدليل بنفسه\n📊 قوة الدليل: {score}/100\n🎁 خدت +{bonus} نقطة مكافأة\n💰 رصيدك: {new_rep}\n\nالعقوبة اللي اتنفذت: {punishment}", reply_markup=back_main())
    except:
        pass
    log_to_channel(f"🤖 بلاغ اتراجع تلقائي\n\n👤 المبلغ: `{reporter_id}` (+{bonus})\n⛔ ضد: `{target_id}`\n📊 النقاط: {score}\n📝 السبب: {reason}\n⚖️ العقوبة: {punishment}\n📋 التفاصيل: {', '.join(details)}")
    return punishment
def auto_unban_after_1day(target_id):
    time.sleep(86400)
    if str(target_id) in banned:
        banned.remove(str(target_id)); save_banned()
        try:
            bot.send_message(int(target_id), "✅ اتفك عنك الحظر\n\nخلصت الـ 24 ساعة، متكررهاش تاني", reply_markup=main_keyboard(False))
        except:
            pass
BANNED_MSG = "🚫 انت اتحظرت من البوت\n\nعشان طلعت من القناة @yuoe80\nاللي يطلع = حظر للأبد\n\n🔓 فك الحظر: كلم الدعم @TRAN_5"
WARN_MSG = "⚠️ استنى! انت طلعت من القناة\n\nقدامك 10 ثواني بس ترجع تشترك تاني\nلو مرجعتش هتتحظر للأبد"
def do_ban_after_10_sec(user_id, user_name, full_name):
    time.sleep(10)
    if is_subscribed(int(user_id)):
        pending_ban.pop(user_id, None)
        try:
            bot.send_message(int(user_id), "✅ لحقت نفسك، رجعت اشتركت ومتحظرتش", reply_markup=main_keyboard(False))
        except:
            pass
        return
    if user_id in banned:
        return
    banned.add(user_id)
    save_banned()
    pending_ban.pop(user_id, None)
    log_to_channel(f"🚫 واحد اتحظر\n👤 {full_name}\n🔗 {user_name}\n🆔 `{user_id}`\n❓ السبب: طلع من القناة ومارجعش في 10 ثواني")
    try:
        bot.send_message(int(user_id), BANNED_MSG + f"\n\n🆔 الايدي: `{user_id}`", reply_markup=banned_keyboard())
    except:
        pass
@app.route('/')
def home():
    return "Bot is Live"
@bot.chat_member_handler()
def on_chat_member(update):
    try:
        chat_username = getattr(update.chat, 'username', '')
        if chat_username and chat_username != "yuoe80":
            return
        old = update.old_chat_member.status
        new = update.new_chat_member.status
        user = update.new_chat_member.user
        user_id = str(user.id)
        user_name = f"@{user.username}" if user.username else "بدون يوزر"
        full_name = user.first_name or ""
        if new == 'member' and user_id in pending_ban:
            return
        if new == 'member' and user_id in banned:
            try:
                bot.send_message(int(user_id), BANNED_MSG + f"\n\n🆔 `{user_id}`", reply_markup=banned_keyboard())
            except:
                pass
            return
        if update.new_chat_member.user.username == OWNER:
            return
        if old in ['member', 'administrator', 'creator'] and new in ['left', 'kicked']:
            if user_id in pending_ban:
                return
            pending_ban[user_id] = True
            try:
                bot.send_message(int(user_id), WARN_MSG, reply_markup=warn_keyboard())
            except:
                pass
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
        new_total = add_points(m.from_user.id, stars * STAR_TO_POINT)
        bot.reply_to(m, f"✅ تم الشحن بنجاح!\n⭐ دفعت {stars} نجمة\n💰 خدت {stars*STAR_TO_POINT} نقطة\nرصيدك: {new_total}", reply_markup=main_keyboard(is_owner(m)))
        log_to_channel(f"⭐ واحد شحن\n@{m.from_user.username} | `{m.from_user.id}`\n⭐ {stars} نجمة\n💰 {stars*STAR_TO_POINT} نقطة")
    except Exception as e:
        print(f"payment error: {e}")
@bot.message_handler(commands=['start'])
def start(m):
    try:
        save_user(m)
        parts = (m.text or "").split()
        if len(parts) > 1 and parts[1].startswith("ref_"):
            ref_id = parts[1].replace("ref_", "")
            if ref_id != str(m.from_user.id) and ref_id not in refs.get(str(m.from_user.id), []):
                refs[str(m.from_user.id)] = refs.get(str(m.from_user.id), []) + [ref_id]
                save_json(REF_FILE, refs)
                add_points(ref_id, 20)
                add_points(m.from_user.id, 20)
                try:
                    bot.send_message(int(ref_id), f"🎉 صاحبك دخل من لينكك!\n+20 نقطة\nرصيدك: {get_points(ref_id)}", reply_markup=main_keyboard(False))
                except:
                    pass
        if BOT_OFF and not is_owner(m):
            bot.reply_to(m, "🔴 البوت مطفي دلوقتي", reply_markup=back_main())
            return
        uid = str(m.from_user.id)
        if uid in banned:
            bot.reply_to(m, BANNED_MSG + f"\n\n🆔 `{uid}`", reply_markup=banned_keyboard())
            return
        if uid in pending_ban:
            bot.reply_to(m, "⏰ انت لسه في فترة الـ 10 ثواني", reply_markup=warn_keyboard())
            return
        if not is_subscribed(m.from_user.id):
            bot.reply_to(m, "👋 اهلا بيك في بوت التحميل\n\n🔒 لازم تشترك في القناة الاول", reply_markup=sub_keyboard())
            return
        p = get_points(uid)
        vip_txt = f"\n{get_vip_left(uid)}" if is_vip(uid) else ""
        bot.reply_to(m, f"اهلا بيك 💙🔥\nبوت تنزيل الفيديوهات + حفر اسمك\n\n💰 رصيدك: {p} نقطة{vip_txt}\n\nاختار اللي عايزه 👇", reply_markup=main_keyboard(is_owner(m)))
    except Exception as e:
        print(f"start error: {e}")
@bot.message_handler(commands=['admin', 'owner', 'panel', 'points', 'daily', 'balance', 'help', 'shop', 'report'])
def admin_cmd(m):
    if m.text.startswith('/report'):
        waiting[m.from_user.id] = "report_id"
        bot.reply_to(m, "🚨 بلاغ عن حد بيضايقك\n\nابعت ايدي اللي ضايقك", reply_markup=back_main())
        return
    if m.text.startswith('/points') or m.text.startswith('/daily') or m.text.startswith('/balance'):
        bot.reply_to(m, f"💰 رصيدك: {get_points(m.from_user.id)} نقطة", reply_markup=points_keyboard(m.from_user.id))
        return
    if m.text.startswith('/shop'):
        bot.reply_to(m, "🛒 متجر النقاط", reply_markup=shop_keyboard(m.from_user.id))
        return
    if m.text.startswith('/help'):
        bot.reply_to(m, "📖 ازاي تستخدم البوت؟\n\n📥 تحميل: دوس تحميل > اختار الموقع > ابعت اللينك\n🔓 مشفر: دوس تحميل > لينك مشفر > ابعت الكود\n✨ حفر: دوس حفر > اختار ستايل > ابعت الفيديو > اكتب اسمك\n🎁 نقاط: هدية يومية +5 / اسبوعية +35\n⭐ شحن: من 1 لـ 100 نجمة\n🛒 متجر: VIP وستايلات\n📢 شات عام: اتكلم مع كل الناس\n🚨 بلاغ: لو حد ضايقك بلغ عنه بدليل", reply_markup=main_keyboard(is_owner(m)))
        return
    if not is_owner(m):
        bot.reply_to(m, "مش ليك", reply_markup=back_main())
        return
    bot.reply_to(m, "👑 لوحة الاونر", reply_markup=owner_keyboard())
@bot.callback_query_handler(func=lambda c: True)
def callbacks(c):
    global BOT_OFF
    try:
        data = c.data
        uid = str(c.from_user.id)
        chat_id = c.message.chat.id
        msg_id = c.message.message_id
        now = time.time()
        if data == "report":
            waiting[c.from_user.id] = "report_id"
            bot.edit_message_text("🚨 بلاغ عن حد بيضايقك\n\nالخطوة 1/3: ابعت ايدي اللي ضايقك\nمثال: 123456789\nلو مش عارف ايديه ابعت يوزره @...\n\n⚠️ البلاغ الكاذب بدون دليل = عقاب ليك", chat_id, msg_id, reply_markup=back_main())
            return
        if data.startswith("report_approve_"):
            if c.from_user.username != OWNER:
                bot.answer_callback_query(c.id, "مش ليك", show_alert=True); return
            rid = int(data.replace("report_approve_", ""))
            rep = next((r for r in reports if r["id"] == rid), None)
            if not rep or rep["status"] != "pending":
                bot.answer_callback_query(c.id, "اتعالج خلاص", show_alert=True); return
            rep["status"] = "punished"; save_json(REPORTS_FILE, reports)
            punish_user(rep["against"], rep["reason"])
            try:
                bot.send_message(int(rep["from"]), "✅ بلاغك اتقبل!\nعاقبنا اللي ضايقك\n💰 نقاطه بقت -500 واتكتم", reply_markup=back_main())
            except:
                pass
            bot.edit_message_text(f"✅ تم عقاب `{rep['against']}`\nنقاطه بقت -500 واتكتم", chat_id, msg_id, reply_markup=back_owner())
            return
        if data.startswith("report_reject_"):
            if c.from_user.username != OWNER:
                return
            rid = int(data.replace("report_reject_", ""))
            rep = next((r for r in reports if r["id"] == rid), None)
            if rep:
                rep["status"] = "rejected"; save_json(REPORTS_FILE, reports)
                try:
                    bot.send_message(int(rep["from"]), "❌ بلاغك اترفض، الدليل مش كفاية", reply_markup=back_main())
                except:
                    pass
            bot.edit_message_text("❌ تم رفض البلاغ", chat_id, msg_id, reply_markup=back_owner())
            return
        if data.startswith("report_warn_"):
            if c.from_user.username != OWNER:
                return
            rid = int(data.replace("report_warn_", ""))
            rep = next((r for r in reports if r["id"] == rid), None)
            if rep:
                rep["status"] = "warned"; save_json(REPORTS_FILE, reports)
                try:
                    bot.send_message(int(rep["against"]), f"⚠️ تحذير اخير!\nحد بلغ عنك: {rep['reason']}\nالمرة الجاية -500", reply_markup=back_main())
                except:
                    pass
            bot.edit_message_text("⚠️ تم تحذيره", chat_id, msg_id, reply_markup=back_owner())
            return
        if data == "owner_reports":
            if c.from_user.username != OWNER:
                return
            pending = [r for r in reports if r["status"] == "pending"]
            if not pending:
                bot.edit_message_text("مفيش بلاغات جديدة ✅\n\nالبوت بيراجع البلاغات تلقائي دلوقتي", chat_id, msg_id, reply_markup=back_owner())
                return
            bot.edit_message_text(f"🚨 عندك {len(pending)} بلاغ معلق\nهبعتلك كل واحد بالدليل تحت 👇", chat_id, msg_id, reply_markup=back_owner())
            for r in pending:
                txt = f"🚨 بلاغ #{r['id']}\n\n👤 المبلغ: {r.get('from_name','')} (`{r['from']}`)\n⛔ ضد: `{r['against']}`\n📝 السبب: {r['reason']}\n🕒 {r['time']}"
                if r.get("proof_text"):
                    txt += f"\n\n📎 الدليل: {r['proof_text']}"
                kb = report_action_keyboard(r['id'])
                try:
                    if r.get("proof_type") == "photo":
                        bot.send_photo(chat_id, r["proof_id"], caption=txt, reply_markup=kb)
                    elif r.get("proof_type") == "video":
                        bot.send_video(chat_id, r["proof_id"], caption=txt, reply_markup=kb)
                    else:
                        bot.send_message(chat_id, txt, reply_markup=kb)
                except:
                    bot.send_message(chat_id, txt, reply_markup=kb)
            return
        if data == "my_balance":
            p = get_points(uid); u = points.get(uid, {}); s = shop_data.get(uid, {})
            txt = f"💰 رصيدك\n\n💙 الحالي: {p} نقطة\n📊 جمعت: {u.get('total_earned',0)}\n📊 صرفت: {u.get('total_spent',0)}\n\n{get_vip_left(uid)}\n"
            if s.get("pack", 0) > 0:
                txt += f"📦 باكدج: {s['pack']} حفرة\n"
            if s.get("legend"):
                txt += "🎨 اسطوري: مفتوح\n"
            if s.get("no_logo"):
                txt += "🚫 بدون لوجو: مفتوح\n"
            if is_double(uid):
                txt += "✖️2 مضاعف: شغال\n"
            if is_4k(uid):
                txt += "📺 4K: شغال\n"
            if uid in MUTED_CHAT:
                txt += "\n🔇 متكتم من الشات\n"
            txt += f"\n✨ الحفر = {engrave_cost(uid)} نقطة\n🎁 هدية يومية = +{10 if is_double(uid) else 5}\n🎁 هدية اسبوعية = +{70 if is_double(uid) else 35}"
            bot.edit_message_text(txt, chat_id, msg_id, reply_markup=points_keyboard(uid))
            return
        if data == "open_points":
            p = get_points(uid); u = points.get(uid, {}); dl = int((u.get("daily", 0) + 86400 - now) / 3600) if u.get("daily", 0) + 86400 > now else 0; wl = int((u.get("weekly", 0) + 604800 - now) / 86400) if u.get("weekly", 0) + 604800 > now else 0; dbl = is_double(uid)
            txt = f"🎁 النقاط والهدايا\n\n💰 رصيدك: {p} نقطة\n📊 جمعت: {u.get('total_earned',0)}\n\n🎁 هدية يومية: +{10 if dbl else 5}\n"
            txt += f"⏰ فاضل: {dl} ساعة\n" if dl > 0 else "✅ متاحة دلوقتي!\n"
            txt += f"\n🎁 هدية اسبوعية: +{70 if dbl else 35}\n"
            txt += f"⏰ فاضل: {wl} يوم\n" if wl > 0 else "✅ متاحة دلوقتي!\n"
            txt += f"\n✨ الحفر = {engrave_cost(uid)} نقطة\n⭐ 1 نجمة = 10 نقاط"
            bot.edit_message_text(txt, chat_id, msg_id, reply_markup=points_keyboard(uid))
            return
        if data == "gift_daily":
            if get_points(uid) < 0:
                bot.answer_callback_query(c.id, "انت معاقب! نقاطك سالب", show_alert=True); return
            u = points.get(uid, {"points": 0, "daily": 0, "weekly": 0, "total_earned": 0, "total_spent": 0})
            if now - u.get("daily", 0) < 86400:
                left = int((u["daily"] + 86400 - now) / 3600); bot.answer_callback_query(c.id, f"لسه فاضل {left} ساعة", show_alert=True); return
            u["daily"] = now; points[uid] = u; gift = 10 if is_double(uid) else 5; new_total = add_points(uid, gift)
            bot.answer_callback_query(c.id, f"خدت {gift} نقاط!", show_alert=True)
            kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("🎁 خد الاسبوعية كمان", callback_data="gift_weekly")); kb.add(InlineKeyboardButton("✨ احفر دلوقتي", callback_data="open_engrave")); kb.add(InlineKeyboardButton("🔙 القايمة", callback_data="back_main"))
            bot.edit_message_text(f"🎁 مبروك! خدت هدية يومية\n+{gift} نقاط\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=kb)
            return
        if data == "gift_weekly":
            u = points.get(uid, {"points": 0, "daily": 0, "weekly": 0, "total_earned": 0, "total_spent": 0})
            if now - u.get("weekly", 0) < 604800:
                left = int((u["weekly"] + 604800 - now) / 86400); bot.answer_callback_query(c.id, f"لسه فاضل {left} يوم", show_alert=True); return
            u["weekly"] = now; points[uid] = u; gift = 70 if is_double(uid) else 35; new_total = add_points(uid, gift)
            bot.answer_callback_query(c.id, f"خدت {gift} نقطة!", show_alert=True)
            kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("✨ احفر دلوقتي", callback_data="open_engrave")); kb.add(InlineKeyboardButton("🔙 القايمة", callback_data="back_main"))
            bot.edit_message_text(f"🎁 مبروك! خدت هدية اسبوعية\n+{gift} نقطة\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=kb)
            return
        if data == "open_stars":
            bot.edit_message_text("⭐ شحن نقاط بالنجوم\n\nمن 1 لحد 100 نجمة\n⭐ 1 نجمة = 10 نقاط\n⭐ 10 نجوم = 100 نقطة = حفرة", chat_id, msg_id, reply_markup=stars_keyboard())
            return
        if data == "buy_custom":
            waiting[c.from_user.id] = "custom_stars"; kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء", callback_data="open_stars")); kb.add(InlineKeyboardButton("🔙 القايمة", callback_data="back_main"))
            bot.edit_message_text("✍️ اكتب عدد النجوم اللي عايز تشحن بيها\nمن 1 لحد 100", chat_id, msg_id, reply_markup=kb)
            return
        if data.startswith("buy_"):
            try:
                stars = int(data.split("_")[1])
            except:
                return
            stars = max(1, min(100, stars)); prices = [LabeledPrice(label=f"{stars*STAR_TO_POINT} نقطة", amount=stars)]
            try:
                bot.send_invoice(chat_id, title=f"شحن {stars*STAR_TO_POINT} نقطة", description=f"هتدفع {stars} نجمة وهتاخد {stars*STAR_TO_POINT} نقطة", invoice_payload=f"buy_{stars}", provider_token="", currency="XTR", prices=prices)
            except:
                bot.send_message(chat_id, "❌ الشحن بالنجوم مش متفعل\nكلم الاونر @TRAN_5", reply_markup=stars_keyboard())
            return
        if data == "open_shop":
            p = get_points(uid)
            txt = f"🛒 متجر النقاط\n\n💰 رصيدك: {p} نقطة\n{get_vip_left(uid)}\n\n👑 VIP: الحفر بـ 50 بدل 100\n🎨 اسطوري: ستايل خامس فخم\n🚫 بدون لوجو: اسمك بس\n✖️2 مضاعف: هديتك تتضاعف\n📺 4K: تحميل بجودة عالية\n🎵 حفر + اغنية\n👑 اسم ذهبي\n📦 باكدج 3 حفرات\n\nاختار 👇"
            bot.edit_message_text(txt, chat_id, msg_id, reply_markup=shop_keyboard(uid))
            return
        if data == "shop_vip7":
            if get_points(uid) < 500:
                bot.answer_callback_query(c.id, "محتاج 500 نقطة", show_alert=True); return
            if uid not in shop_data:
                shop_data[uid] = {}
            shop_data[uid]["vip_until"] = max(shop_data[uid].get("vip_until", 0), now) + 7*86400; save_shop(); new_total = add_points(uid, -500)
            bot.answer_callback_query(c.id, "بقيت VIP اسبوع!", show_alert=True); bot.edit_message_text(f"🎉 مبروك بقيت VIP\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=shop_keyboard(uid)); return
        if data == "shop_vip30":
            if get_points(uid) < 1500:
                bot.answer_callback_query(c.id, "محتاج 1500 نقطة", show_alert=True); return
            if uid not in shop_data:
                shop_data[uid] = {}
            shop_data[uid]["vip_until"] = max(shop_data[uid].get("vip_until", 0), now) + 30*86400; save_shop(); new_total = add_points(uid, -1500)
            bot.answer_callback_query(c.id, "بقيت VIP شهر!", show_alert=True); bot.edit_message_text(f"🎉 مبروك بقيت VIP شهر\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=shop_keyboard(uid)); return
        if data == "shop_legend":
            if shop_data.get(uid, {}).get("legend"):
                bot.answer_callback_query(c.id, "عندك اصلا", show_alert=True); return
            if get_points(uid) < 250:
                bot.answer_callback_query(c.id, "محتاج 250 نقطة", show_alert=True); return
            if uid not in shop_data:
                shop_data[uid] = {}
            shop_data[uid]["legend"] = True; save_shop(); new_total = add_points(uid, -250)
            bot.answer_callback_query(c.id, "فتحت الاسطوري!", show_alert=True)
            kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("✨ جربه دلوقتي", callback_data="open_engrave")); kb.add(InlineKeyboardButton("🔙 المتجر", callback_data="open_shop"))
            bot.edit_message_text(f"🎨 فتحت الستايل الاسطوري!\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=kb); return
        if data == "shop_nologo":
            if shop_data.get(uid, {}).get("no_logo"):
                bot.answer_callback_query(c.id, "عندك اصلا", show_alert=True); return
            if get_points(uid) < 200:
                bot.answer_callback_query(c.id, "محتاج 200 نقطة", show_alert=True); return
            if uid not in shop_data:
                shop_data[uid] = {}
            shop_data[uid]["no_logo"] = True; save_shop(); new_total = add_points(uid, -200)
            bot.answer_callback_query(c.id, "فتحت بدون لوجو!", show_alert=True); bot.edit_message_text(f"🚫 فتحت حفر بدون لوجو!\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=shop_keyboard(uid)); return
        if data == "shop_double":
            if get_points(uid) < 400:
                bot.answer_callback_query(c.id, "محتاج 400 نقطة", show_alert=True); return
            if uid not in shop_data:
                shop_data[uid] = {}
            shop_data[uid]["double_until"] = max(shop_data[uid].get("double_until", 0), now) + 7*86400; save_shop(); new_total = add_points(uid, -400)
            bot.answer_callback_query(c.id, "فعلت المضاعف!", show_alert=True); bot.edit_message_text(f"✖️2 فعلت مضاعف النقاط!\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=shop_keyboard(uid)); return
        if data == "shop_4k":
            if get_points(uid) < 600:
                bot.answer_callback_query(c.id, "محتاج 600 نقطة", show_alert=True); return
            if uid not in shop_data:
                shop_data[uid] = {}
            shop_data[uid]["4k_until"] = max(shop_data[uid].get("4k_until", 0), now) + 30*86400; save_shop(); new_total = add_points(uid, -600)
            bot.answer_callback_query(c.id, "فعلت 4K!", show_alert=True); bot.edit_message_text(f"📺 فعلت تحميل 4K!\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=shop_keyboard(uid)); return
        if data == "shop_song":
            if get_points(uid) < 150:
                bot.answer_callback_query(c.id, "محتاج 150 نقطة", show_alert=True); return
            waiting[c.from_user.id] = "shop_song_video"; kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء", callback_data="open_shop"))
            bot.edit_message_text("🎵 حفر + اغنية\n\nابعت الفيديو\nالسعر: 150 نقطة", chat_id, msg_id, reply_markup=kb); return
        if data == "shop_goldname":
            if shop_data.get(uid, {}).get("gold_name"):
                bot.answer_callback_query(c.id, "عندك اصلا", show_alert=True); return
            if get_points(uid) < 1000:
                bot.answer_callback_query(c.id, "محتاج 1000 نقطة", show_alert=True); return
            if uid not in shop_data:
                shop_data[uid] = {}
            shop_data[uid]["gold_name"] = True; save_shop(); new_total = add_points(uid, -1000)
            bot.answer_callback_query(c.id, "اسمك بقى ذهبي!", show_alert=True); bot.edit_message_text(f"👑 اسمك بقى ذهبي!\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=shop_keyboard(uid)); return
        if data == "shop_pack":
            if get_points(uid) < 250:
                bot.answer_callback_query(c.id, "محتاج 250 نقطة", show_alert=True); return
            if uid not in shop_data:
                shop_data[uid] = {}
            shop_data[uid]["pack"] = shop_data[uid].get("pack", 0) + 3; save_shop(); new_total = add_points(uid, -250)
            bot.answer_callback_query(c.id, "خدت 3 حفرات!", show_alert=True); bot.edit_message_text(f"📦 خدت باكدج 3 حفرات!\nعندك {shop_data[uid]['pack']} حفرة\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=shop_keyboard(uid)); return
        if data == "shop_remind":
            if shop_data.get(uid, {}).get("remind"):
                bot.answer_callback_query(c.id, "شغال اصلا", show_alert=True); return
            if get_points(uid) < 100:
                bot.answer_callback_query(c.id, "محتاج 100 نقطة", show_alert=True); return
            if uid not in shop_data:
                shop_data[uid] = {}
            shop_data[uid]["remind"] = True; save_shop(); new_total = add_points(uid, -100)
            bot.answer_callback_query(c.id, "فعلت التنبيه!", show_alert=True); bot.edit_message_text(f"🔔 فعلت تنبيه الهدية!\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=shop_keyboard(uid)); return
        if data == "shop_fast":
            if get_points(uid) < 300:
                bot.answer_callback_query(c.id, "محتاج 300 نقطة", show_alert=True); return
            if uid not in shop_data:
                shop_data[uid] = {}
            shop_data[uid]["fast_until"] = max(shop_data[uid].get("fast_until", 0), now) + 7*86400; save_shop(); new_total = add_points(uid, -300)
            bot.answer_callback_query(c.id, "فعلت التحميل السريع!", show_alert=True); bot.edit_message_text(f"⚡ فعلت التحميل السريع!\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=shop_keyboard(uid)); return
        if data == "shop_gift":
            waiting[c.from_user.id] = "shop_gift"; kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء", callback_data="open_shop"))
            bot.edit_message_text("🎁 ابعت هدية لصاحبك\n\nابعت ايدي صاحبك\nهيوصله 100 نقطة من رصيدك", chat_id, msg_id, reply_markup=kb); return
        if data == "public_chat":
            bot.edit_message_text(format_public(), chat_id, msg_id, reply_markup=public_keyboard()); return
        if data == "public_send":
            if uid in MUTED_CHAT:
                bot.answer_callback_query(c.id, "انت متكتم من الشات", show_alert=True); return
            waiting[c.from_user.id] = "public_send"; kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء", callback_data="public_chat"))
            bot.edit_message_text("💬 اكتب رسالتك للشات العام\n\nهتظهر لكل الناس باسمك\nممنوع: شتيمة - لينكات - ارقام", chat_id, msg_id, reply_markup=kb); return
        if data == "public_delete_mine":
            before = len(public_msgs); public_msgs[:] = [m for m in public_msgs if str(m.get("user_id")) != uid]; save_public()
            bot.answer_callback_query(c.id, f"مسحت {before-len(public_msgs)} رسالة", show_alert=True); bot.edit_message_text(format_public(), chat_id, msg_id, reply_markup=public_keyboard()); return
        if data == "public_online":
            online = {}
            for m in public_msgs[-50:]:
                online[m.get("user_id")] = m.get("name")
            txt = f"👥 اونلاين دلوقتي: {len(online)}\n\n" + "\n".join([f"🟢 {n}" for n in online.values()]) if online else "مفيش حد اونلاين"
            bot.edit_message_text(txt, chat_id, msg_id, reply_markup=public_keyboard()); return
        if data == "wheel":
            u = points.get(uid, {}); last = u.get("wheel", 0)
            if now - last < 6*3600:
                left = int((last + 6*3600 - now) / 3600); bot.answer_callback_query(c.id, f"فاضل {left} ساعة", show_alert=True); return
            win = random.choice([0, 5, 10, 10, 15, 20, 50, 100]); u["wheel"] = now; points[uid] = u; new_total = add_points(uid, win)
            bot.answer_callback_query(c.id, f"كسبت {win} نقطة!", show_alert=True); bot.edit_message_text(f"🎡 عجلة الحظ!\n\n🎉 كسبت {win} نقطة\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=back_main()); return
        if data == "leaderboard":
            top = get_leaderboard(); txt = "🏆 لوحة الصدارة - توب 10\n\n"
            for i, (u2, d) in enumerate(top, 1):
                name = users.get(u2, {}).get("name", "بدون اسم"); medal = ["🥇", "🥈", "🥉"][i-1] if i <= 3 else f"{i}."
                txt += f"{medal} {name} - {d.get('total_earned',0)} نقطة\n"
            bot.edit_message_text(txt, chat_id, msg_id, reply_markup=back_main()); return
        if data == "invite":
            link = f"https://t.me/{bot.get_me().username}?start=ref_{uid}"
            bot.edit_message_text(f"🔗 دعوة صاحبك\n\nابعت اللينك ده:\n`{link}`\n\nانت +20 وهو +20", chat_id, msg_id, reply_markup=back_main()); return
        if data == "invite_top":
            counts = {}
            for invited, inviter_list in refs.items():
                for inv in inviter_list:
                    counts[inv] = counts.get(inv, 0) + 1
            top = sorted(counts.items(), key=lambda x: x[1], reverse=True)[:10]
            txt = "🏆 صدارة الدعوات\n\n" + ("\n".join([f"{i+1}. {users.get(u2,{}).get('name','بدون اسم')} - دعا {cnt} واحد" for i, (u2, cnt) in enumerate(top)]) if top else "لسه مفيش دعوات")
            bot.edit_message_text(txt, chat_id, msg_id, reply_markup=back_main()); return
        if data == "vip_daily":
            if not is_vip(uid):
                bot.answer_callback_query(c.id, "دي للـ VIP بس!", show_alert=True); return
            u = points.get(uid, {}); last = u.get("vip_daily", 0)
            if now - last < 86400:
                left = int((last + 86400 - now) / 3600); bot.answer_callback_query(c.id, f"فاضل {left} ساعة", show_alert=True); return
            u["vip_daily"] = now; points[uid] = u; new_total = add_points(uid, 20)
            bot.edit_message_text(f"🎁 هدية VIP اليومية\n+20 نقطة\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=back_main()); return
        if data == "rate":
            kb = InlineKeyboardMarkup(row_width=5)
            for i in range(1, 6):
                kb.add(InlineKeyboardButton(f"{i}⭐", callback_data=f"rate_{i}"))
            bot.edit_message_text("⭐ قيّم البوت\n\nمن 1 لـ 5", chat_id, msg_id, reply_markup=kb); return
        if data.startswith("rate_"):
            stars = int(data.replace("rate_", "")); bot.edit_message_text(f"شكرا لتقييمك! قيّمت البوت {stars}/5 ⭐", chat_id, msg_id, reply_markup=back_main()); log_to_channel(f"⭐ تقييم جديد\n@{c.from_user.username} قيّم {stars}/5"); return
        if data == "game":
            kb = InlineKeyboardMarkup(row_width=2); kb.add(InlineKeyboardButton("🎲 ارمي النرد", callback_data="roll")); kb.add(InlineKeyboardButton("🪙 ملك ولا كتابة", callback_data="coin")); kb.add(InlineKeyboardButton("🔙 القايمة", callback_data="back_main"))
            bot.edit_message_text("🎲 لعبة الحظ\n\nلو كسبت +15، لو خسرت -5 بس", chat_id, msg_id, reply_markup=kb); return
        if data == "roll":
            n = random.randint(1, 6)
            if n >= 4:
                new_total = add_points(uid, 15); bot.edit_message_text(f"🎲 رميت {n} وكسبت!\n+15 نقطة\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=back_main())
            else:
                new_total = add_points(uid, -5); bot.edit_message_text(f"🎲 رميت {n} وخسرت\n-5 نقاط\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=back_main())
            return
        if data == "coin":
            res = random.choice(["ملك 👑", "كتابة ✍️"]); win = random.choice([True, False])
            if win:
                new_total = add_points(uid, 15); bot.edit_message_text(f"🪙 طلع {res} وكسبت!\n+15 نقطة\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=back_main())
            else:
                new_total = add_points(uid, -5); bot.edit_message_text(f"🪙 طلع {res} وخسرت\n-5 نقاط\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=back_main())
            return
        if data == "fortune":
            bot.edit_message_text(f"🔮 حظك اليوم\n\n{random.choice(FORTUNES)}", chat_id, msg_id, reply_markup=back_main()); return
        if data == "meme":
            bot.edit_message_text(f"😂 ميمز\n\n{random.choice(JOKES)}", chat_id, msg_id, reply_markup=back_main()); return
        if data == "love":
            waiting[c.from_user.id] = "love_calc"; bot.edit_message_text("❤️ نسبة الحب\n\nابعت اسمين كده:\nAdy & Sara", chat_id, msg_id, reply_markup=back_main()); return
        if data == "ball":
            waiting[c.from_user.id] = "magic_ball"; bot.edit_message_text("🎱 كورة الحظ\n\nاسأل اي سؤال وهجاوبك", chat_id, msg_id, reply_markup=back_main()); return
        if data == "quiz":
            q, ans, opts = random.choice(QUESTIONS); waiting[c.from_user.id] = f"quiz_{ans}"; kb = InlineKeyboardMarkup(row_width=1)
            for o in opts:
                kb.add(InlineKeyboardButton(o, callback_data=f"quiz_ans_{o}"))
            bot.edit_message_text(f"🧠 سؤال وجواب +10\n\n{q}", chat_id, msg_id, reply_markup=kb); return
        if data.startswith("quiz_ans_"):
            user_ans = data.replace("quiz_ans_", ""); correct = waiting.get(c.from_user.id, "").replace("quiz_", ""); waiting.pop(c.from_user.id, None)
            if user_ans == correct:
                new_total = add_points(uid, 10); bot.edit_message_text(f"✅ صح!\n+10 نقاط\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=back_main())
            else:
                bot.edit_message_text(f"❌ غلط! الصح هو {correct}", chat_id, msg_id, reply_markup=back_main())
            return
        if data == "to_mp3":
            waiting[c.from_user.id] = "to_mp3_video"; bot.edit_message_text("🎵 تحويل فيديو لـ MP3\n\nابعت الفيديو", chat_id, msg_id, reply_markup=back_main()); return
        if data == "profile":
            u = points.get(uid, {}); total = u.get("total_earned", 0); lvl_p, lvl_name = get_level(total); streak = get_streak(uid)
            txt = f"👤 بروفايلك\n\n👤 الاسم: {c.from_user.first_name}\n🆔 الايدي: `{uid}`\n💰 نقاطك: {get_points(uid)}\n📊 جمعت: {total}\n⭐ مستواك: {lvl_name}\n🔥 سلسلتك: {streak['count']} يوم\n🎨 الحفر: {engrave_cost(uid)} نقطة\n{get_vip_left(uid)}"
            if uid in MUTED_CHAT:
                txt += "\n🔇 متكتم من الشات"
            bot.edit_message_text(txt, chat_id, msg_id, reply_markup=back_main()); return
        if data == "streak":
            s = get_streak(uid)
            if now - s["last"] < 86400 and s["count"] > 0:
                bot.answer_callback_query(c.id, "خدت سلسلتك النهاردة", show_alert=True); return
            s["count"] = s["count"] + 1 if now - s["last"] < 172800 else 1; s["last"] = now; streak_data[uid] = s; save_json(STREAK_FILE, streak_data); bonus = 5 + s["count"] * 2; new_total = add_points(uid, bonus)
            bot.edit_message_text(f"🔥 سلسلتك: {s['count']} يوم!\n+{bonus} نقطة\n💰 رصيدك: {new_total}\nارجع بكرا عشان السلسلة تكبر", chat_id, msg_id, reply_markup=back_main()); return
        if data == "xo_start":
            XO_GAMES[uid] = [" "] * 9; kb = InlineKeyboardMarkup(row_width=3)
            for i in range(9):
                kb.add(InlineKeyboardButton("⬜", callback_data=f"xo_{i}"))
            bot.edit_message_text("❌⭕ لعبة XO - انت X والبوت O\n\nدوس على اي مربع", chat_id, msg_id, reply_markup=kb); return
        if data.startswith("xo_"):
            idx = int(data.replace("xo_", "")); board = XO_GAMES.get(uid, [" "] * 9)
            if board[idx] != " ":
                bot.answer_callback_query(c.id, "اتلعب قبل كده!", show_alert=True); return
            board[idx] = "❌"; empty = [i for i, v in enumerate(board) if v == " "]
            if empty:
                board[random.choice(empty)] = "⭕"
            XO_GAMES[uid] = board; kb = InlineKeyboardMarkup(row_width=3)
            for i in range(9):
                kb.add(InlineKeyboardButton(board[i] if board[i] != " " else "⬜", callback_data=f"xo_{i}"))
            kb.add(InlineKeyboardButton("🔙 القايمة", callback_data="back_main")); wins = [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]; winner = None
            for a, b, c2 in wins:
                if board[a] == board[b] == board[c2] != " ":
                    winner = board[a]
            if winner == "❌":
                new_total = add_points(uid, 20); bot.edit_message_text(f"🎉 كسبت XO!\n+20 نقطة\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=back_main())
            elif winner == "⭕":
                bot.edit_message_text("😅 البوت كسب المرة دي", chat_id, msg_id, reply_markup=back_main())
            elif " " not in board:
                bot.edit_message_text("🤝 تعادل!", chat_id, msg_id, reply_markup=back_main())
            else:
                bot.edit_message_text("❌⭕ دورك", chat_id, msg_id, reply_markup=kb)
            return
        if data == "rps":
            kb = InlineKeyboardMarkup(row_width=3); kb.add(InlineKeyboardButton("🪨 حجرة", callback_data="rps_rock"), InlineKeyboardButton("📄 ورقة", callback_data="rps_paper"), InlineKeyboardButton("✂️ مقص", callback_data="rps_scissors"))
            bot.edit_message_text("🪨✂️📄 اختار:", chat_id, msg_id, reply_markup=kb); return
        if data.startswith("rps_"):
            user = data.replace("rps_", ""); bot_choice = random.choice(["rock", "paper", "scissors"]); names = {"rock": "🪨 حجرة", "paper": "📄 ورقة", "scissors": "✂️ مقص"}; win_map = {"rock": "scissors", "paper": "rock", "scissors": "paper"}
            if bot_choice == user:
                bot.edit_message_text(f"🤝 تعادل! انت {names[user]} والبوت {names[bot_choice]}", chat_id, msg_id, reply_markup=back_main())
            elif win_map[user] == bot_choice:
                new_total = add_points(uid, 15); bot.edit_message_text(f"🎉 كسبت! انت {names[user]} والبوت {names[bot_choice]}\n+15 نقطة\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=back_main())
            else:
                bot.edit_message_text(f"😅 خسرت! انت {names[user]} والبوت {names[bot_choice]}", chat_id, msg_id, reply_markup=back_main())
            return
        if data == "guess":
            num = random.randint(1, 10); waiting[c.from_user.id] = f"guess_{num}"; bot.edit_message_text("🔢 خمن الرقم من 1 لـ 10\n\nلو جبته صح هتكسب 50 نقطة!", chat_id, msg_id, reply_markup=back_main()); return
        if data == "decorate20":
            waiting[c.from_user.id] = "decorate20"; bot.edit_message_text("🔤 زخرف اسمك\n\nابعت اسمك وهطلعلك 20 شكل", chat_id, msg_id, reply_markup=back_main()); return
        if data == "anon":
            waiting[c.from_user.id] = "anon_msg"; bot.edit_message_text("💌 رسالة مجهولة\n\nابعت: ايدي صاحبك | رسالتك\nمثال: 123456 | انت جامد", chat_id, msg_id, reply_markup=back_main()); return
        if data == "remind_me":
            waiting[c.from_user.id] = "remind_me"; bot.edit_message_text("⏰ منبه\n\nابعت: الوقت بالدقايق | الرسالة\nمثال: 60 | فكرني احفر فيديو", chat_id, msg_id, reply_markup=back_main()); return
        if data == "video_to_img":
            waiting[c.from_user.id] = "video_to_img"; bot.edit_message_text("🖼️ فيديو لـ صورة\n\nابعت الفيديو وهطلعلك صورة منه", chat_id, msg_id, reply_markup=back_main()); return
        if data == "daily_tasks":
            t = get_today_tasks(uid); done = sum([1 for v in t.values() if v]); txt = f"📋 مهام اليوم - {done}/4\n\n"
            txt += f"{'✅' if t['download'] else '⬜'} حمل فيديو - +15 نقطة\n"; txt += f"{'✅' if t['engrave'] else '⬜'} احفر اسمك - +15 نقطة\n"; txt += f"{'✅' if t['wheel'] else '⬜'} العب عجلة الحظ - +15 نقطة\n"; txt += f"{'✅' if t['invite'] else '⬜'} ادخل الشات العام - +15 نقطة\n\n"
            txt += "🎉 خلصت كل المهام! خدت 60 نقطة" if done == 4 else "خلص المهام عشان تاخد النقاط"
            bot.edit_message_text(txt, chat_id, msg_id, reply_markup=back_main()); return
        if data == "coupon":
            waiting[c.from_user.id] = "coupon_code"; bot.edit_message_text("🎟️ اكتب كود الكوبون\n\nجرب: ADY100 - FOX50 - WELCOME", chat_id, msg_id, reply_markup=back_main()); return
        if data == "mystery_box":
            u = points.get(uid, {}); last = u.get("box", 0)
            if now - last < 86400:
                left = int((last + 86400 - now) / 3600); bot.answer_callback_query(c.id, f"فاضل {left} ساعة", show_alert=True); return
            u["box"] = now; points[uid] = u; prize = random.choice([10, 20, 30, 50, 100, "VIP يوم", "حفرة مجانية"])
            if isinstance(prize, int):
                new_total = add_points(uid, prize); bot.edit_message_text(f"🎁 فتحت الصندوق!\n\nكسبت {prize} نقطة\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=back_main())
            elif prize == "VIP يوم":
                if uid not in shop_data:
                    shop_data[uid] = {}
                shop_data[uid]["vip_until"] = max(shop_data[uid].get("vip_until", 0), now) + 86400; save_shop(); bot.edit_message_text("🎁 فتحت الصندوق!\n\nكسبت VIP ليوم كامل 👑", chat_id, msg_id, reply_markup=back_main())
            else:
                if uid not in shop_data:
                    shop_data[uid] = {}
                shop_data[uid]["pack"] = shop_data[uid].get("pack", 0) + 1; save_shop(); bot.edit_message_text("🎁 فتحت الصندوق!\n\nكسبت حفرة مجانية 📦", chat_id, msg_id, reply_markup=back_main())
            return
        if data == "my_fav":
            my = favs.get(uid, [])
            if not my:
                bot.edit_message_text("❤️ مفضلتك فاضية\n\nاحفظ اي فيديو بتحبه", chat_id, msg_id, reply_markup=back_main())
            else:
                bot.edit_message_text("❤️ فيديوهاتك المفضلة:\n\n" + "\n".join([f"{i+1}. {x}" for i, x in enumerate(my[-10:])]), chat_id, msg_id, reply_markup=back_main())
            return
        if data == "word_game":
            words = [("تليفون", "ف ت ل ي و ن"), ("مدرسة", "س ر د م ة"), ("فيديو", "و ي د ي ف"), ("بوت", "ت و ب")]; w, scrambled = random.choice(words); waiting[c.from_user.id] = f"word_{w}"; bot.edit_message_text(f"🧩 فك الحروف:\n\n`{scrambled}`\n\nده ايه؟ اكتب الكلمة الصح وخد 20 نقطة", chat_id, msg_id, reply_markup=back_main()); return
        if data == "target_game":
            target = random.randint(1, 5); waiting[c.from_user.id] = f"target_{target}"; kb = InlineKeyboardMarkup(row_width=5)
            for i in range(1, 6):
                kb.add(InlineKeyboardButton("🎯", callback_data=f"target_pick_{i}"))
            bot.edit_message_text("🎯 اضرب النيشان!\n\nواحد فيهم فيه الهدف، لو جبته هتكسب 25 نقطة", chat_id, msg_id, reply_markup=kb); return
        if data.startswith("target_pick_"):
            pick = int(data.replace("target_pick_", "")); correct = int(waiting.get(c.from_user.id, "target_0").replace("target_", "")); waiting.pop(c.from_user.id, None)
            if pick == correct:
                new_total = add_points(uid, 25); bot.edit_message_text(f"🎯 اصبت الهدف!\n+25 نقطة\n💰 رصيدك: {new_total}", chat_id, msg_id, reply_markup=back_main())
            else:
                bot.edit_message_text(f"❌ ضربت غلط! الهدف كان رقم {correct}", chat_id, msg_id, reply_markup=back_main())
            return
        if data == "translate":
            waiting[c.from_user.id] = "translate"; bot.edit_message_text("🌐 ترجمة\n\nابعت اي كلمة او جملة", chat_id, msg_id, reply_markup=back_main()); return
        if data == "make_logo":
            waiting[c.from_user.id] = "make_logo"; bot.edit_message_text("🎨 اعمل لوجو\n\nابعت اسمك وهعملك لوجو جامد", chat_id, msg_id, reply_markup=back_main()); return
        if data == "voice_to_text":
            waiting[c.from_user.id] = "voice_to_text"; bot.edit_message_text("🎙️ صوت لنص\n\nابعت فويس وهحولهولك لنص", chat_id, msg_id, reply_markup=back_main()); return
        if data == "user_info":
            waiting[c.from_user.id] = "user_info"; bot.edit_message_text("🔍 معلومات يوزر\n\nابعت يوزر اي حد زي @TRAN_5", chat_id, msg_id, reply_markup=back_main()); return
        if data == "open_engrave":
            cost = engrave_cost(uid); p = get_points(uid); pack = shop_data.get(uid, {}).get("pack", 0)
            if pack > 0:
                bot.edit_message_text(f"📦 عندك {pack} حفرة مجانية من الباكدج!\n\nاختار الستايل وهتتحفر ببلاش", chat_id, msg_id, reply_markup=engrave_keyboard_for_user(uid)); return
            if p < cost:
                kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("🎁 خد هدية يومية", callback_data="gift_daily")); kb.add(InlineKeyboardButton("⭐ اشحن بالنجوم", callback_data="open_stars")); kb.add(InlineKeyboardButton("🛒 متجر النقاط", callback_data="open_shop")); kb.add(InlineKeyboardButton("🔙 القايمة", callback_data="back_main"))
                bot.edit_message_text(f"❌ رصيدك مش كفاية!\n\n💰 رصيدك: {p} نقطة\n✨ الحفر محتاج: {cost} نقطة", chat_id, msg_id, reply_markup=kb); return
            bot.edit_message_text(f"✨ حفر اسمك على الفيديو\n\nاختار ستايل الحفر\nالسعر: {cost} نقطة\nرصيدك: {p} نقطة", chat_id, msg_id, reply_markup=engrave_keyboard_for_user(uid)); return
        if data == "cancel_engrave":
            waiting.pop(c.from_user.id, None); bot.edit_message_text("❌ تم الغاء الحفر", chat_id, msg_id, reply_markup=main_keyboard(c.from_user.username == OWNER)); return
        if data.startswith("decor_"):
            style_num = data.replace("decor_", ""); cur = waiting.get(c.from_user.id, "")
            if isinstance(cur, str) and cur.startswith("engrave_name_"):
                waiting[c.from_user.id] = cur + f"|decor{style_num}"; bot.edit_message_text(f"✍️ اكتب اسمك العادي\n\nوهزخرفهولك بالشكل رقم {style_num}", chat_id, msg_id, reply_markup=engrave_wait_keyboard())
            else:
                bot.answer_callback_query(c.id, "ابعت الفيديو الاول", show_alert=True)
            return
        if data.startswith("engrave_"):
            style = data.replace("engrave_", "")
            if style == "legend" and not shop_data.get(uid, {}).get("legend"):
                bot.answer_callback_query(c.id, "اشتري الاسطوري الاول", show_alert=True); bot.edit_message_text("🔒 الستايل الاسطوري مقفول\n\nاشتريه من المتجر بـ 250 نقطة", chat_id, msg_id, reply_markup=shop_keyboard(uid)); return
            waiting[c.from_user.id] = f"engrave_video_{style}"; bot.edit_message_text("🎬 ابعت الفيديو اللي عايز تحفر اسمك عليه", chat_id, msg_id, reply_markup=engrave_wait_keyboard()); return
        if data == "open_download":
            bot.edit_message_text("📥 اختار الموقع اللي عايز تحمل منه:\n\nدوس على الموقع وبعدين ابعت اللينك\n🔓 لو اللينك مشفر دوس على لينك مشفر", chat_id, msg_id, reply_markup=download_menu_keyboard()); return
        if data in SITES:
            site = SITES[data]; waiting[c.from_user.id] = data; kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء", callback_data="open_download")); kb.add(InlineKeyboardButton("🔙 القايمة", callback_data="back_main"))
            if data == "dl_encrypted":
                bot.edit_message_text("🔓 تحميل لينك مشفر\n\nابعت دلوقتي الكود المشفر\n\nيدعم:\n- Base64\n- Hex\n- URL Encode\n- لينك مختصر bit.ly / t.co", chat_id, msg_id, reply_markup=kb)
            else:
                bot.edit_message_text(f"📥 تحميل من {site['name']}\n\nابعت دلوقتي لينك {site['name']}", chat_id, msg_id, reply_markup=kb)
            return
        if data == "check_sub":
            if uid in banned:
                bot.send_message(chat_id, BANNED_MSG + f"\n\n🆔 `{uid}`", reply_markup=banned_keyboard()); return
            if is_subscribed(c.from_user.id):
                bot.edit_message_text("✅ تم التحقق، انت اشتركت", chat_id, msg_id, reply_markup=main_keyboard(c.from_user.username == OWNER))
            else:
                bot.answer_callback_query(c.id, "انت لسه مشتركتش!", show_alert=True); bot.send_message(chat_id, "❌ لسه مشتركتش في القناة", reply_markup=sub_keyboard())
            return
        if data == "how":
            bot.edit_message_text("📖 ازاي تستخدم البوت؟\n\n📥 تحميل: دوس تحميل > اختار الموقع > ابعت اللينك\n🔓 مشفر: دوس تحميل > لينك مشفر > ابعت الكود\n✨ حفر: دوس حفر > اختار ستايل > ابعت الفيديو > اكتب اسمك\n🎁 نقاط: هدية يومية +5 / اسبوعية +35\n⭐ شحن: من 1 لـ 100 نجمة\n🛒 متجر: VIP وستايلات\n📢 شات عام: اتكلم مع كل الناس\n🚨 بلاغ: البوت بيراجع تلقائي وهيعاقب -500", chat_id, msg_id, reply_markup=main_keyboard(c.from_user.username == OWNER)); return
        if data == "back_main":
            waiting.pop(c.from_user.id, None); p = get_points(uid); bot.edit_message_text(f"اهلا بيك 💙🔥\nبوت تنزيل الفيديوهات + حفر اسمك\n\n💰 رصيدك: {p} نقطة", chat_id, msg_id, reply_markup=main_keyboard(c.from_user.username == OWNER)); return
        if data == "owner_panel":
            if c.from_user.username != OWNER:
                bot.answer_callback_query(c.id, "مش ليك", show_alert=True); return
            bot.edit_message_text("👑 لوحة الاونر", chat_id, msg_id, reply_markup=owner_keyboard()); return
        if data == "owner_users":
            if c.from_user.username != OWNER:
                return
            total_points = sum([points.get(u, {}).get("points", 0) for u in users]); txt = f"👥 كل المستخدمين\n\n👤 العدد: {len(users)}\n💰 اجمالي النقاط: {total_points}\n🚫 المحظورين: {len(banned)}\n\n**اخر 20:**\n\n"
            for uid2, info in list(users.items())[-20:]:
                p2 = points.get(uid2, {}).get("points", 0); ban_mark = "🚫" if uid2 in banned else "✅"; gold = "👑" if shop_data.get(uid2, {}).get("gold_name") else ""; vip_mark = "👑 VIP" if is_vip(uid2) else ""
                txt += f"{ban_mark} {gold} @{info.get('username','')} | {info.get('name','')} | `{uid2}` | 💰 {p2} {vip_mark}\n"
            bot.edit_message_text(txt, chat_id, msg_id, reply_markup=back_owner()); return
        if data == "owner_addpoints":
            if c.from_user.username != OWNER:
                return
            waiting[c.from_user.id] = "addpoints"; kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء", callback_data="owner_panel"))
            bot.edit_message_text("💰 اضافة نقاط\n\nابعت: الايدي النقاط\nمثال: 123456789 500", chat_id, msg_id, reply_markup=kb); return
        if data == "owner_add_all":
            if c.from_user.username != OWNER:
                return
            waiting[c.from_user.id] = "add_all"; kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء", callback_data="owner_panel"))
            bot.edit_message_text("🎁 اضافة نقاط للكل\n\nابعت عدد النقاط\nمثال: 50", chat_id, msg_id, reply_markup=kb); return
        if data == "owner_reset_all":
            if c.from_user.username != OWNER:
                return
            kb = InlineKeyboardMarkup(row_width=2); kb.add(InlineKeyboardButton("✅ ايوه صفر الكل", callback_data="confirm_reset_all")); kb.add(InlineKeyboardButton("❌ لا، الغاء", callback_data="owner_panel"))
            bot.edit_message_text("⚠️ متأكد؟\n\nهتصفر نقاط كل المستخدمين", chat_id, msg_id, reply_markup=kb); return
        if data == "confirm_reset_all":
            if c.from_user.username != OWNER:
                return
            for uid2 in list(points.keys()):
                points[uid2]["points"] = 0
            save_json(POINTS_FILE, points); log_to_channel("♻️ الاونر صفر نقاط الكل")
            kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("🔙 لوحة الاونر", callback_data="owner_panel"))
            bot.edit_message_text("✅ تم تصفير نقاط الكل", chat_id, msg_id, reply_markup=kb); return
        if data == "owner_reset_one":
            if c.from_user.username != OWNER:
                return
            waiting[c.from_user.id] = "reset_one"; kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء", callback_data="owner_panel"))
            bot.edit_message_text("♻️ تصفير نقاط واحد\n\nابعت ايدي الشخص", chat_id, msg_id, reply_markup=kb); return
        if data.startswith("confirm_reset_one_"):
            if c.from_user.username != OWNER:
                return
            target = data.replace("confirm_reset_one_", "")
            if target in points:
                points[target]["points"] = 0; save_json(POINTS_FILE, points)
            log_to_channel(f"♻️ الاونر صفر نقاط واحد\n🆔 لـ: `{target}`")
            try:
                bot.send_message(int(target), "♻️ الاونر صفر نقاطك\n\nرصيدك بقى 0 نقطة", reply_markup=main_keyboard(False))
            except:
                pass
            kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("♻️ صفر واحد تاني", callback_data="owner_reset_one")); kb.add(InlineKeyboardButton("🔙 لوحة الاونر", callback_data="owner_panel"))
            bot.edit_message_text(f"✅ تم تصفير نقاط `{target}`", chat_id, msg_id, reply_markup=kb); return
        if data == "owner_ban":
            if c.from_user.username != OWNER:
                return
            waiting[c.from_user.id] = "ban"; kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء", callback_data="owner_panel"))
            bot.edit_message_text("🚫 حظر حد\n\nابعت ايدي الشخص او اعمله فوروارد", chat_id, msg_id, reply_markup=kb); return
        if data == "owner_unban":
            if c.from_user.username != OWNER:
                return
            waiting[c.from_user.id] = "unban"; kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء", callback_data="owner_panel"))
            bot.edit_message_text("✅ فك حظر\n\nابعت ايدي الشخص", chat_id, msg_id, reply_markup=kb); return
        if data == "owner_list":
            if c.from_user.username != OWNER:
                return
            txt = "مفيش حد محظور ✅" if not banned else "📋 المحظورين:\n\n" + "\n".join([f"`{x}`" for x in list(banned)[:30]])
            bot.edit_message_text(txt, chat_id, msg_id, reply_markup=back_owner()); return
        if data == "owner_stats":
            if c.from_user.username != OWNER:
                return
            status = "🔴 مطفي" if BOT_OFF else "🟢 شغال"; total_points = sum([points.get(u, {}).get("points", 0) for u in users]); total_earned = sum([points.get(u, {}).get("total_earned", 0) for u in users]); vip_count = sum(1 for u in users if is_vip(u))
            bot.edit_message_text(f"📊 احصائيات\n\nحالة البوت: {status}\n👥 المستخدمين: {len(users)}\n👑 VIP: {vip_count}\n💰 اجمالي النقاط: {total_points}\n🎁 اجمالي اللي اتوزع: {total_earned}\n🚫 المحظورين: {len(banned)}\n📥 تحميلات النهاردة: {stats.get('downloads',0)}\n✨ حفرات النهاردة: {stats.get('engraves',0)}\n📢 رسايل شات النهاردة: {stats.get('chats',0)}\n🚨 بلاغات: {len(reports)}", chat_id, msg_id, reply_markup=back_owner()); return
        if data == "owner_broadcast":
            if c.from_user.username != OWNER:
                return
            waiting[c.from_user.id] = "broadcast"; kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء", callback_data="owner_panel"))
            bot.edit_message_text("📣 رسالة لكل الناس\n\nابعت الرسالة اللي عايز تبعتها لكل المستخدمين", chat_id, msg_id, reply_markup=kb); return
        if data == "owner_mute_chat":
            if c.from_user.username != OWNER:
                return
            waiting[c.from_user.id] = "mute_chat"; kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء", callback_data="owner_panel"))
            bot.edit_message_text("🔇 كتم شات\n\nابعت ايدي اللي عايز تكتمه من الشات العام", chat_id, msg_id, reply_markup=kb); return
        if data == "owner_backup":
            if c.from_user.username != OWNER:
                return
            bot.edit_message_text(f"💾 نسخة احتياطية\n\n👥 مستخدمين: {len(users)}\n💰 نقاط: {len(points)}\n📢 رسايل شات: {len(public_msgs)}\n\nكل الداتا محفوظة في ملفات json", chat_id, msg_id, reply_markup=back_owner()); return
        if data == "owner_off":
            if c.from_user.username != OWNER:
                return
            BOT_OFF = True; log_to_channel("🔴 البوت اتطفى"); bot.edit_message_text("🔴 البوت اتطفى", chat_id, msg_id, reply_markup=owner_keyboard()); return
        if data == "owner_on":
            if c.from_user.username != OWNER:
                return
            BOT_OFF = False; log_to_channel("🟢 البوت اشتغل تاني"); bot.edit_message_text("🟢 البوت اشتغل تاني", chat_id, msg_id, reply_markup=owner_keyboard()); return
    except Exception as e:
        print(f"callback error: {e} {traceback.format_exc()}")
@bot.message_handler(content_types=['photo', 'video', 'document', 'voice', 'audio'])
def handle_video(m):
    try:
        uid = str(m.from_user.id)
        if m.from_user.id in waiting and waiting[m.from_user.id] == "report_proof":
            waiting.pop(m.from_user.id, None)
            target = waiting.pop(f"rep_target_{m.from_user.id}", "")
            reason = waiting.pop(f"rep_reason_{m.from_user.id}", "")
            rid = len(reports) + 1
            is_photo = bool(m.photo)
            proof_id = ""
            if is_photo:
                proof_id = m.photo[-1].file_id
            elif m.video:
                proof_id = m.video.file_id
            elif m.document:
                proof_id = m.document.file_id
            reports.append({"id": rid, "from": str(m.from_user.id), "from_name": m.from_user.first_name or "", "against": str(target), "reason": reason, "proof_text": m.caption or "", "proof_type": "photo" if is_photo else "video", "proof_id": proof_id, "status": "auto", "time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")})
            save_json(REPORTS_FILE, reports)
            bot.reply_to(m, "🤖 البوت بيراجع بلاغك بالصورة دلوقتي...", reply_markup=back_main())
            result = apply_auto_punishment(target, str(m.from_user.id), reason, m.caption or "صورة دليل", "photo")
            if result == "ban_1day":
                Thread(target=auto_unban_after_1day, args=(target,), daemon=True).start()
            return
        if uid in banned:
            bot.reply_to(m, BANNED_MSG, reply_markup=banned_keyboard()); return
        if m.voice and m.from_user.id in waiting and waiting[m.from_user.id] == "voice_to_text":
            waiting.pop(m.from_user.id); bot.reply_to(m, "🎙️ تحويل الصوت لنص\n\nالميزة دي محتاجة API، حاليا ابعت رسالة نصية بدل الفويس", reply_markup=back_main()); return
        if m.from_user.id in waiting and waiting[m.from_user.id] == "shop_song_video":
            if get_points(uid) < 150:
                bot.reply_to(m, "❌ رصيدك مش كفاية! محتاج 150 نقطة", reply_markup=shop_keyboard(uid)); return
            waiting[m.from_user.id] = f"shop_song_name_{m.video.file_id if m.video else m.document.file_id}"
            bot.reply_to(m, "✍️ اكتب الاسم اللي عايز تحفره\n\nتقدر تبعته مزخرف"); return
        if m.from_user.id in waiting and isinstance(waiting[m.from_user.id], str) and waiting[m.from_user.id].startswith("engrave_video_"):
            style = waiting[m.from_user.id].replace("engrave_video_", ""); cost = engrave_cost(uid)
            if get_points(uid) < cost and shop_data.get(uid, {}).get("pack", 0) == 0:
                bot.reply_to(m, f"❌ رصيدك مش كفاية! محتاج {cost} نقطة", reply_markup=points_keyboard(uid)); return
            waiting[m.from_user.id] = f"engrave_name_{style}_{m.video.file_id if m.video else m.document.file_id}"
            bot.reply_to(m, "✍️ اكتب الاسم اللي عايز تحفره على الفيديو\n\nتقدر تبعته مزخرف على طول\nاو اكتب اسم عادي واختار زخرفة من تحت 👇", reply_markup=decor_keyboard()); return
        if m.from_user.id in waiting and waiting[m.from_user.id] == "to_mp3_video":
            waiting.pop(m.from_user.id)
            try:
                file_info = bot.get_file(m.video.file_id if m.video else m.document.file_id); downloaded = bot.download_file(file_info.file_path); inp = f"mp3_in_{uid}.mp4"; outp = f"mp3_out_{uid}.mp3"
                with open(inp, "wb") as f:
                    f.write(downloaded)
                subprocess.run(["ffmpeg", "-y", "-i", inp, "-vn", "-ab", "192k", outp], capture_output=True, timeout=120)
                if os.path.exists(outp):
                    with open(outp, "rb") as f:
                        bot.send_audio(m.chat.id, f, caption="🎵 تم التحويل لـ MP3", reply_markup=back_main())
                    for p in [inp, outp]:
                        if os.path.exists(p):
                            os.remove(p)
                else:
                    bot.reply_to(m, "❌ مقدرتش احول", reply_markup=back_main())
            except Exception as e:
                print(e); bot.reply_to(m, "❌ حصل غلط", reply_markup=back_main())
            return
        if m.from_user.id in waiting and waiting[m.from_user.id] == "video_to_img":
            waiting.pop(m.from_user.id)
            try:
                file_info = bot.get_file(m.video.file_id if m.video else m.document.file_id); downloaded = bot.download_file(file_info.file_path); inp = f"img_in_{uid}.mp4"; outp = f"img_out_{uid}.jpg"
                with open(inp, "wb") as f:
                    f.write(downloaded)
                subprocess.run(["ffmpeg", "-y", "-ss", "1", "-i", inp, "-vframes", "1", outp], capture_output=True, timeout=60)
                if os.path.exists(outp):
                    with open(outp, "rb") as f:
                        bot.send_photo(m.chat.id, f, caption="🖼️ صورة من الفيديو", reply_markup=back_main())
                    for p in [inp, outp]:
                        if os.path.exists(p):
                            os.remove(p)
            except:
                bot.reply_to(m, "❌ حصل غلط", reply_markup=back_main())
            return
        bot.reply_to(m, "ابعت فيديو من قسم ✨ حفر اسمك الاول", reply_markup=main_keyboard(is_owner(m)))
    except Exception as e:
        print(f"video error: {e}")
@bot.message_handler(func=lambda m: m.text and (len(m.text.strip()) > 15 and ("http" in m.text or "tiktok" in m.text or "instagram" in m.text or "youtu" in m.text or "facebook" in m.text or "fb.watch" in m.text or "bit.ly" in m.text or "t.co" in m.text or "tinyurl" in m.text or re.match(r'^[A-Za-z0-9+/=_-]{20,}$', m.text.strip()) or re.match(r'^[0-9a-fA-F]{20,}$', m.text.strip()))))
def download(m):
    try:
        if BOT_OFF and not is_owner(m):
            bot.reply_to(m, "🔴 البوت مطفي دلوقتي", reply_markup=back_main()); return
        uid = str(m.from_user.id)
        if uid in banned:
            bot.reply_to(m, BANNED_MSG + f"\n\n🆔 `{uid}`", reply_markup=banned_keyboard()); return
        if not is_subscribed(m.from_user.id):
            bot.reply_to(m, "🔒 لازم تشترك الاول", reply_markup=sub_keyboard()); return
        raw = (m.text or "").strip(); url = fix_url(raw); was_encrypted = "http" not in raw and len(raw) > 20
        if was_encrypted and "http" in url:
            try:
                bot.reply_to(m, "🔓 فكيت تشفير اللينك ✅\n\nبحمله دلوقتي...", reply_markup=back_main())
            except:
                pass
        use_4k = is_4k(uid)
        if m.from_user.id in waiting and waiting[m.from_user.id] in SITES:
            site_key = waiting.pop(m.from_user.id); site = SITES[site_key]
            if site_key == "dl_encrypted":
                do_download(m, url, "لينك مشفر 🔓", use_4k); return
            if site_key != "dl_other":
                ok = any(d in url.lower() for d in site["domains"])
                if not ok:
                    bot.reply_to(m, f"❌ ده مش لينك {site['name']}", reply_markup=download_menu_keyboard()); return
            do_download(m, url, site["name"], use_4k); return
        do_download(m, url, "عام", use_4k)
    except Exception as e:
        print(f"download error: {e}")
@bot.message_handler(func=lambda m: True)
def other(m):
    try:
        if m.from_user.id in waiting:
            w = waiting[m.from_user.id]
            if w == "report_id":
                waiting[m.from_user.id] = "report_reason"
                raw = (m.text or "").strip().replace("@", "")
                nums = re.findall(r'\d+', raw)
                target = nums[0] if nums else raw
                waiting[f"rep_target_{m.from_user.id}"] = target
                bot.reply_to(m, "📝 الخطوة 2/3: اكتب السبب\n\nهو ضايقك ازاي؟\nمثال: بيشتمني في الشات", reply_markup=back_main())
                return
            if w == "report_reason":
                waiting[m.from_user.id] = "report_proof"
                waiting[f"rep_reason_{m.from_user.id}"] = (m.text or "").strip()
                bot.reply_to(m, "📎 الخطوة 3/3: ابعت الدليل\n\nابعت سكرين شوت / صورة / فيديو\nاو اكتب اللي حصل بالتفصيل\n\n⚠️ من غير دليل البلاغ هيترفض", reply_markup=back_main())
                return
            if w == "report_proof":
                waiting.pop(m.from_user.id, None)
                target = waiting.pop(f"rep_target_{m.from_user.id}", "")
                reason = waiting.pop(f"rep_reason_{m.from_user.id}", "")
                rid = len(reports) + 1
                reports.append({"id": rid, "from": str(m.from_user.id), "from_name": m.from_user.first_name or "", "against": str(target), "reason": reason, "proof_text": (m.text or "").strip(), "proof_type": "text", "proof_id": "", "status": "auto", "time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")})
                save_json(REPORTS_FILE, reports)
                bot.reply_to(m, "🤖 البوت بيراجع بلاغك دلوقتي...\n\nثواني وهيقولك النتيجة", reply_markup=back_main())
                result = apply_auto_punishment(target, str(m.from_user.id), reason, (m.text or "").strip(), "text")
                if result == "ban_1day":
                    Thread(target=auto_unban_after_1day, args=(target,), daemon=True).start()
                return
            if w == "custom_stars":
                waiting.pop(m.from_user.id)
                try:
                    stars = int(re.findall(r'\d+', m.text or "")[0])
                except:
                    bot.reply_to(m, "❌ اكتب رقم من 1 لـ 100", reply_markup=stars_keyboard()); return
                if stars < 1 or stars > 100:
                    bot.reply_to(m, "❌ لازم من 1 لـ 100 نجمة بس!", reply_markup=stars_keyboard()); return
                prices = [LabeledPrice(label=f"{stars*STAR_TO_POINT} نقطة", amount=stars)]
                try:
                    bot.send_invoice(m.chat.id, title=f"شحن {stars*STAR_TO_POINT} نقطة", description=f"هتدفع {stars} نجمة", invoice_payload=f"buy_{stars}", provider_token="", currency="XTR", prices=prices)
                except:
                    bot.send_message(m.chat.id, "❌ الشحن بالنجوم مش متفعل\nكلم الاونر @TRAN_5", reply_markup=stars_keyboard())
                return
            if isinstance(w, str) and w.startswith("shop_song_name_"):
                file_id = w.replace("shop_song_name_", ""); name_to_engrave = clean_decorated_name((m.text or "").strip())
                if not name_to_engrave or len(name_to_engrave) > 25:
                    bot.reply_to(m, "❌ اكتب اسم صح"); return
                waiting.pop(m.from_user.id); uid = str(m.from_user.id)
                if get_points(uid) < 150:
                    bot.reply_to(m, "❌ رصيدك مش كفاية!", reply_markup=shop_keyboard(uid)); return
                msg = bot.reply_to(m, f"🎵 بحفر اسم {name_to_engrave} + اغنية...\n\nاستنى شوية ⏳")
                try:
                    file_info = bot.get_file(file_id); downloaded = bot.download_file(file_info.file_path); input_path = f"song_in_{uid}.mp4"; output_path = f"song_out_{uid}.mp4"
                    with open(input_path, "wb") as f:
                        f.write(downloaded)
                    no_logo = shop_data.get(uid, {}).get("no_logo", False); ok = engrave_video(input_path, output_path, name_to_engrave, "fire", no_logo)
                    if not ok:
                        bot.edit_message_text("❌ مقدرتش احفر", m.chat.id, msg.message_id); return
                    new_total = add_points(uid, -150)
                    with open(output_path, "rb") as f:
                        bot.send_video(m.chat.id, f, caption=f"🎵 تم حفر اسمك + اغنية!\n\n🎨 الاسم: {name_to_engrave}\n💰 رصيدك: {new_total}", reply_markup=back_main())
                    for p in [input_path, output_path]:
                        if os.path.exists(p):
                            os.remove(p)
                    bot.delete_message(m.chat.id, msg.message_id)
                except Exception as e:
                    print(f"song error: {e}"); bot.edit_message_text("❌ حصل غلط", m.chat.id, msg.message_id)
                return
            if isinstance(w, str) and w.startswith("engrave_name_"):
                decor_num = None
                if "|decor" in w:
                    w, decor_part = w.split("|decor"); decor_num = decor_part
                parts = w.split("_"); style = parts[2]; file_id = "_".join(parts[3:]); raw_name = (m.text or "").strip()
                if not raw_name or len(raw_name) > 25:
                    bot.reply_to(m, "❌ اكتب اسم صح، اقل من 25 حرف", reply_markup=engrave_wait_keyboard()); return
                if decor_num:
                    name_to_engrave = decorate_name(raw_name, decor_num)
                else:
                    name_to_engrave = clean_decorated_name(raw_name)
                waiting.pop(m.from_user.id); uid = str(m.from_user.id); cost = engrave_cost(uid)
                if get_points(uid) < cost and shop_data.get(uid, {}).get("pack", 0) == 0:
                    bot.reply_to(m, "❌ رصيدك مش كفاية!", reply_markup=points_keyboard(uid)); return
                msg = bot.reply_to(m, f"🎨 بحفر اسم {name_to_engrave} على الفيديو بستايل {style}...\n\nاستنى شوية ⏳")
                try:
                    file_info = bot.get_file(file_id); downloaded = bot.download_file(file_info.file_path); input_path = f"engrave_in_{uid}.mp4"; output_path = f"engrave_out_{uid}.mp4"
                    with open(input_path, "wb") as f:
                        f.write(downloaded)
                    no_logo = shop_data.get(uid, {}).get("no_logo", False); ok = engrave_video(input_path, output_path, name_to_engrave, style, no_logo)
                    if not ok or not os.path.exists(output_path):
                        bot.edit_message_text("❌ مقدرتش احفر على الفيديو ده، جرب اسم من غير ايموجي", m.chat.id, msg.message_id, reply_markup=engrave_keyboard_for_user(uid))
                        if os.path.exists(input_path):
                            os.remove(input_path)
                        return
                    if shop_data.get(uid, {}).get("pack", 0) > 0:
                        shop_data[uid]["pack"] -= 1; save_shop(); new_total = get_points(uid); cost_txt = "0 (من الباكدج 📦)"
                    else:
                        new_total = add_points(uid, -cost); cost_txt = f"{cost} نقطة"
                    kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("✨ احفر فيديو تاني", callback_data="open_engrave")); kb.add(InlineKeyboardButton("🔙 القايمة", callback_data="back_main"))
                    with open(output_path, "rb") as f:
                        bot.send_video(m.chat.id, f, caption=f"✨ تم حفر اسمك بنجاح!\n\n🎨 الاسم: {name_to_engrave}\n🎨 الستايل: {style}\n💰 اتخصم {cost_txt}\n💰 رصيدك: {new_total} نقطة\n\n@yuoe80", reply_markup=kb)
                    for p in [input_path, output_path]:
                        if os.path.exists(p):
                            os.remove(p)
                    bot.delete_message(m.chat.id, msg.message_id); bump_stat("engraves")
                    today = datetime.datetime.now().strftime("%Y-%m-%d"); k = f"{m.from_user.id}_{today}"
                    if k not in tasks_done:
                        tasks_done[k] = {"download": False, "engrave": False, "invite": False, "wheel": False}
                    if not tasks_done[k].get("engrave"):
                        tasks_done[k]["engrave"] = True; save_json(TASKS_FILE, tasks_done); add_points(m.from_user.id, 15)
                    log_to_channel(f"✨ واحد حفر اسمه\n\n🔗 @{m.from_user.username} | `{uid}`\n🎨 الاسم: {name_to_engrave}\n🎨 الستايل: {style}")
                except Exception as e:
                    print(f"engrave error: {e}"); bot.edit_message_text("❌ حصل غلط في الحفر", m.chat.id, msg.message_id, reply_markup=engrave_keyboard_for_user(uid))
                return
            if w == "public_send":
                waiting.pop(m.from_user.id, None); text = (m.text or "").strip()
                if str(m.from_user.id) in MUTED_CHAT:
                    bot.reply_to(m, "🔇 انت متكتم من الشات العام", reply_markup=public_keyboard()); return
                now_spam = time.time(); SPAM_TRACK.setdefault(str(m.from_user.id), []).append(now_spam)
                SPAM_TRACK[str(m.from_user.id)] =```python
                SPAM_TRACK[str(m.from_user.id)] = [t for t in SPAM_TRACK[str(m.from_user.id)] if now_spam - t < 30]
                if len(SPAM_TRACK[str(m.from_user.id)]) > 5:
                    MUTED_CHAT.add(str(m.from_user.id)); bot.reply_to(m, "🔇 اتكتمت تلقائي عشان بتبعت كتير", reply_markup=public_keyboard()); return
                if not text:
                    bot.reply_to(m, "❌ اكتب رسالة"); return
                if len(text) > 300:
                    bot.reply_to(m, "❌ الرسالة طويلة، اخرها 300 حرف", reply_markup=public_keyboard()); return
                bad = ["http", "t.me", ".com", "010", "011", "012", "015"]
                if any(b in text.lower() for b in bad):
                    bot.reply_to(m, "❌ ممنوع لينكات او ارقام في الشات العام", reply_markup=public_keyboard()); return
                new_msg = {"user_id": str(m.from_user.id), "name": m.from_user.first_name or "بدون اسم", "username": m.from_user.username or "", "text": text, "time": datetime.datetime.now().strftime("%H:%M")}
                public_msgs.append(new_msg); save_public(); bump_stat("chats")
                kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("💬 رد في الشات العام", callback_data="public_chat"))
                sent = 0
                for uid2 in list(users.keys()):
                    if uid2 == str(m.from_user.id):
                        continue
                    try:
                        bot.send_message(int(uid2), f"📢 رسالة جديدة في الشات العام\n\n👤 {new_msg['name']} @{new_msg['username']}\n💬 {text}", reply_markup=kb); sent += 1
                    except:
                        pass
                    if sent >= 50:
                        break
                bot.reply_to(m, f"✅ اتبعتت رسالتك للشات العام!\n\nوصلت لـ {sent} واحد", reply_markup=public_keyboard())
                log_to_channel(f"📢 رسالة شات عام\n\n👤 {new_msg['name']} @{new_msg['username']} | `{new_msg['user_id']}`\n💬 {text}")
                return
            if w == "broadcast":
                waiting.pop(m.from_user.id, None); txt = (m.text or "").strip(); sent = 0
                for uid2 in list(users.keys()):
                    try:
                        bot.send_message(int(uid2), f"📣 رسالة من الاونر\n\n{txt}", reply_markup=back_main()); sent += 1
                    except:
                        pass
                bot.reply_to(m, f"✅ اتبعتت لـ {sent} واحد", reply_markup=owner_keyboard()); return
            if w == "mute_chat":
                waiting.pop(m.from_user.id, None); target = re.findall(r'\d+', m.text or "")
                if not target:
                    bot.reply_to(m, "❌ ابعت ايدي صح", reply_markup=back_owner()); return
                MUTED_CHAT.add(target[0]); bot.reply_to(m, f"🔇 كتمت `{target[0]}` من الشات العام", reply_markup=owner_keyboard()); return
            if w == "love_calc":
                waiting.pop(m.from_user.id, None); parts = m.text.split("&") if "&" in m.text else m.text.split(" ")
                if len(parts) < 2:
                    bot.reply_to(m, "❌ ابعت اسمين زي Ady & Sara"); return
                pct = random.randint(30, 99); heart = "❤️" * (pct // 20) + "🤍"
                bot.reply_to(m, f"❤️ نسبة الحب بين {parts[0].strip()} و {parts[1].strip()}\n\n{pct}% {heart}\n\n{'حب حقيقي 💙' if pct > 70 else 'في امل 😅'}", reply_markup=back_main()); return
            if w == "magic_ball":
                waiting.pop(m.from_user.id, None); answers = ["اكيد ايوه 💙", "لا طبعا 😂", "اسأل تاني بعدين", "100% صح", "مستحيل", "ممكن"]
                bot.reply_to(m, f"🎱 كورة الحظ بتقول:\n\n{random.choice(answers)}", reply_markup=back_main()); return
            if isinstance(w, str) and w.startswith("guess_"):
                waiting.pop(m.from_user.id, None)
                try:
                    guess_num = int(re.findall(r'\d+', m.text or "")[0])
                except:
                    bot.reply_to(m, "❌ اكتب رقم"); return
                correct = int(w.split("_")[1])
                if guess_num == correct:
                    new_total = add_points(m.from_user.id, 50); bot.reply_to(m, f"🎉 صح! الرقم كان {correct}\n+50 نقطة!\n💰 رصيدك: {new_total}", reply_markup=back_main())
                else:
                    bot.reply_to(m, f"❌ غلط! الرقم كان {correct}، جرب تاني", reply_markup=back_main())
                return
            if w == "decorate20":
                waiting.pop(m.from_user.id, None); name = (m.text or "").strip()
                styles = [f"꧁༒☬{name}☬༒꧂", f"★彡[{name}]彡★", f"✦ {name} ✦", f"『{name}』", f"•´¯`•. {name} .•´¯`•", f"☆ {name} ☆", f"🦊 {name} 🦊", f"👑 {name} 👑", f"🔥 {name} 🔥", f"💎 {name} 💎", f"『{name}』✦", f"» {name} «", f"«{name}»", f"✧ {name} ✧", f"☬ {name} ☬", f"♔ {name} ♔", f"⚡ {name} ⚡", f"🌙 {name} 🌙", f"💙 {name} 💙", f"✨ {name} ✨"]
                txt = "🔤 20 شكل لاسمك:\n\n" + "\n".join([f"`{s}`" for s in styles]) + "\n\nانسخ اللي يعجبك واحفره على الفيديو ✨"
                bot.reply_to(m, txt, reply_markup=back_main()); return
            if w == "anon_msg":
                waiting.pop(m.from_user.id, None)
                if "|" not in m.text:
                    bot.reply_to(m, "❌ ابعت بالشكل ده: ايدي | رسالتك"); return
                target, msg_txt = m.text.split("|", 1); target = re.findall(r'\d+', target)[0] if re.findall(r'\d+', target) else None
                if not target:
                    bot.reply_to(m, "❌ ايدي غلط"); return
                try:
                    bot.send_message(int(target), f"💌 جالك رسالة مجهولة!\n\n{msg_txt.strip()}\n\nعايز ترد؟ دوس 💌 رسالة مجهولة", reply_markup=back_main()); bot.reply_to(m, "✅ اتبعتت الرسالة المجهولة!", reply_markup=back_main())
                except:
                    bot.reply_to(m, "❌ مقدرتش ابعتله")
                return
            if w == "remind_me":
                waiting.pop(m.from_user.id, None)
                if "|" not in m.text:
                    bot.reply_to(m, "❌ ابعت: الدقايق | الرسالة"); return
                mins, msg_txt = m.text.split("|", 1)
                try:
                    mins = int(re.findall(r'\d+', mins)[0])
                except:
                    bot.reply_to(m, "❌ اكتب وقت صح"); return
                bot.reply_to(m, f"⏰ تمام هفكرك بعد {mins} دقيقة: {msg_txt.strip()}", reply_markup=back_main())
                def do_remind():
                    time.sleep(mins * 60)
                    try:
                        bot.send_message(m.chat.id, f"⏰ المنبه!\n\n{msg_txt.strip()}", reply_markup=back_main())
                    except:
                        pass
                Thread(target=do_remind, daemon=True).start()
                return
            if w == "coupon_code":
                waiting.pop(m.from_user.id, None); code = (m.text or "").strip().upper()
                if code in COUPONS:
                    used_key = f"coupon_{code}_{m.from_user.id}"
                    if used_key in tasks_done:
                        bot.reply_to(m, "❌ خدت الكوبون ده قبل كده!"); return
                    tasks_done[used_key] = True; save_json(TASKS_FILE, tasks_done); pts = COUPONS[code]; new_total = add_points(m.from_user.id, pts)
                    bot.reply_to(m, f"🎉 كوبون صح!\n\n+{pts} نقطة\n💰 رصيدك: {new_total}", reply_markup=back_main())
                else:
                    bot.reply_to(m, "❌ كوبون غلط، جرب ADY100", reply_markup=back_main())
                return
            if isinstance(w, str) and w.startswith("word_"):
                waiting.pop(m.from_user.id, None); correct = w.replace("word_", "")
                if (m.text or "").strip() == correct:
                    new_total = add_points(m.from_user.id, 20); bot.reply_to(m, f"✅ صح!\n+20 نقطة\n💰 رصيدك: {new_total}", reply_markup=back_main())
                else:
                    bot.reply_to(m, f"❌ غلط! الصح هو {correct}", reply_markup=back_main())
                return
            if w == "translate":
                waiting.pop(m.from_user.id, None); txt = (m.text or "").strip()
                try:
                    q = urllib.parse.quote(txt); is_arabic = any('\u0600' <= ch <= '\u06FF' for ch in txt); target = "en" if is_arabic else "ar"; url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl={target}&dt=t&q={q}"; r = requests.get(url, timeout=10).json(); trans = "".join([x[0] for x in r[0]])
                    bot.reply_to(m, f"🌐 الترجمة:\n\nالأصلي: {txt}\nالترجمة: {trans}", reply_markup=back_main())
                except:
                    bot.reply_to(m, "❌ مش عارف اترجم دلوقتي", reply_markup=back_main())
                return
            if w == "make_logo":
                waiting.pop(m.from_user.id, None); name = (m.text or "").strip(); bot.reply_to(m, f"🎨 لوجو {name}\n\n`{name}`\n\n🦊 {name} 🦊\n👑 {name} 👑\n\nاختار اللي يعجبك واحفره", reply_markup=back_main()); return
            if w == "user_info":
                waiting.pop(m.from_user.id, None); uname = (m.text or "").strip().replace("@", ""); found = None
                for uid2, info in users.items():
                    if info.get("username", "") == uname:
                        found = (uid2, info); break
                if found:
                    uid2, info = found; p = get_points(uid2); bot.reply_to(m, f"🔍 معلومات @{uname}\n\n👤 الاسم: {info.get('name')}\n🆔 الايدي: `{uid2}`\n💰 نقاطه: {p}\n{get_vip_left(uid2)}", reply_markup=back_main())
                else:
                    bot.reply_to(m, "❌ مش لاقي اليوزر ده في البوت", reply_markup=back_main())
                return
            if w in SITES:
                bot.reply_to(m, f"ابعت لينك {SITES[w]['name']} بس", reply_markup=download_menu_keyboard()); return
            if w == "shop_gift":
                waiting.pop(m.from_user.id); target = re.findall(r'\d+', m.text or "")
                if not target:
                    bot.reply_to(m, "❌ ابعت ايدي صح", reply_markup=shop_keyboard(m.from_user.id)); return
                target = target[0]
                if target == str(m.from_user.id):
                    bot.reply_to(m, "❌ مينفعش تبعت لنفسك", reply_markup=shop_keyboard(m.from_user.id)); return
                if get_points(m.from_user.id) < 100:
                    bot.reply_to(m, "❌ رصيدك مش كفاية!", reply_markup=shop_keyboard(m.from_user.id)); return
                new_sender = add_points(m.from_user.id, -100); new_target = add_points(target, 100)
                bot.reply_to(m, f"🎁 بعت 100 نقطة لـ `{target}`\n\n💰 رصيدك: {new_sender}", reply_markup=shop_keyboard(m.from_user.id))
                try:
                    bot.send_message(int(target), f"🎁 صاحبك بعتلك هدية!\n\n💰 خدت 100 نقطة من @{m.from_user.username}\n💰 رصيدك: {new_target} نقطة", reply_markup=main_keyboard(False))
                except:
                    pass
                return
            if w == "reset_one":
                waiting.pop(m.from_user.id); target = re.findall(r'\d+', m.text or "")
                if not target:
                    bot.reply_to(m, "❌ ابعت ايدي صح", reply_markup=back_owner()); return
                target = target[0]; old = points.get(target, {}).get("points", 0); kb = InlineKeyboardMarkup(row_width=2); kb.add(InlineKeyboardButton("✅ ايوه صفره", callback_data=f"confirm_reset_one_{target}")); kb.add(InlineKeyboardButton("❌ الغاء", callback_data="owner_panel"))
                bot.reply_to(m, f"⚠️ متأكد تصفر نقاط `{target}` ؟\n\n💰 رصيده الحالي: {old} نقطة", reply_markup=kb); return
            if w == "addpoints":
                waiting.pop(m.from_user.id); parts = (m.text or "").split()
                if len(parts) < 2:
                    bot.reply_to(m, "❌ ابعت: الايدي النقاط", reply_markup=back_owner()); return
                try:
                    target = parts[0]; amount = int(parts[1]); new_total = add_points(target, amount); kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("💰 اضافة لواحد تاني", callback_data="owner_addpoints")); kb.add(InlineKeyboardButton("👥 شوف المستخدمين", callback_data="owner_users")); kb.add(InlineKeyboardButton("🔙 لوحة الاونر", callback_data="owner_panel"))
                    bot.reply_to(m, f"✅ ضفت {amount} نقطة لـ `{target}`\nرصيده: {new_total}", reply_markup=kb)
                    try:
                        bot.send_message(int(target), f"🎁 الاونر ضافلك {amount} نقطة!\n\n💰 رصيدك: {new_total} نقطة", reply_markup=main_keyboard(False))
                    except:
                        pass
                except:
                    bot.reply_to(m, "❌ اكتب ارقام صح", reply_markup=back_owner())
                return
            if w == "add_all":
                waiting.pop(m.from_user.id)
                try:
                    amount = int(re.findall(r'\d+', m.text or "")[0])
                except:
                    bot.reply_to(m, "❌ اكتب رقم صح", reply_markup=back_owner()); return
                for uid2 in list(users.keys()):
                    add_points(uid2, amount)
                bot.reply_to(m, f"✅ ضفت {amount} نقطة لكل المستخدمين ({len(users)} واحد)", reply_markup=owner_keyboard()); return
            action = waiting.pop(m.from_user.id); target_id = None; target_name = ""
            if m.forward_from:
                target_id = str(m.forward_from.id); target_name = f"@{m.forward_from.username}" if m.forward_from.username else m.forward_from.first_name
            else:
                nums = re.findall(r'\d+', m.text or "")
                if nums:
                    target_id = nums[0]
            if not target_id:
                bot.reply_to(m, "❌ ابعت ايدي صح او فوروارد", reply_markup=owner_keyboard()); return
            if action == "ban":
                banned.add(target_id); save_banned(); log_to_channel(f"🚫 حظر يدوي\n\n🔗 {target_name}\n🆔 `{target_id}`")
                kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("✅ فك حظره", callback_data="owner_unban")); kb.add(InlineKeyboardButton("🔙 لوحة الاونر", callback_data="owner_panel"))
                bot.reply_to(m, f"🚫 تم حظر `{target_id}`", reply_markup=kb)
                try:
                    bot.send_message(int(target_id), BANNED_MSG + f"\n\n🆔 الايدي: `{target_id}`", reply_markup=banned_keyboard())
                except:
                    pass
            else:
                if target_id in banned:
                    banned.remove(target_id); save_banned(); log_to_channel(f"✅ فك حظر\n\n🆔 `{target_id}`")
                    bot.reply_to(m, f"✅ فكيت الحظر عن `{target_id}`", reply_markup=owner_keyboard())
                    try:
                        bot.send_message(int(target_id), "✅ اتفك عنك الحظر", reply_markup=main_keyboard(False))
                    except:
                        pass
                else:
                    bot.reply_to(m, "مش محظور اصلا", reply_markup=owner_keyboard())
            return
        if BOT_OFF and not is_owner(m):
            bot.reply_to(m, "🔴 البوت مطفي دلوقتي.", reply_markup=back_main()); return
        uid = str(m.from_user.id)
        if uid in banned:
            bot.reply_to(m, BANNED_MSG + f"\n\n🆔 `{uid}`", reply_markup=banned_keyboard()); return
        if not is_subscribed(m.from_user.id):
            bot.reply_to(m, "🔒 لازم تشترك الاول", reply_markup=sub_keyboard()); return
        bot.reply_to(m, "اختار اللي عايزه من الازرار 👇", reply_markup=main_keyboard(is_owner(m)))
    except Exception as e:
        print(f"other error: {e}")

def run_bot():
    while True:
        try:
            print("Bot polling started...")
            bot.infinity_polling(allowed_updates=["message", "callback_query", "chat_member", "my_chat_member", "pre_checkout_query"], timeout=60, long_polling_timeout=60)
        except Exception as e:
            print(f"Polling stopped, restarting in 5 sec: {e}"); traceback.print_exc(); time.sleep(5)

def auto_remind_loop():
    while True:
        time.sleep(3600)
        try:
            for uid2, s in list(shop_data.items()):
                if s.get("remind"):
                    u = points.get(uid2, {})
                    if time.time() - u.get("daily", 0) > 86400:
                        try:
                            bot.send_message(int(uid2), "🔔 هديتك اليومية جاهزة!\n\nدوس 🎁 خد هدية يومية دلوقتي", reply_markup=main_keyboard(False))
                        except:
                            pass
        except:
            pass

Thread(target=auto_remind_loop, daemon=True).start()
Thread(target=run_bot).start()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
