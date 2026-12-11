# ╔══════════════════════════════════════════╗
#   👑 بـوت الـمـعـلـم - نـسـخـة الـوحـش 👑
#   💰 رابـط نـقـاط + 🏷️ مـزاد + 🏅 رتـب جـديـدة
# ╚══════════════════════════════════════════╝
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import json, os, time, random, re, requests, threading, string
from datetime import date
from flask import Flask

app = Flask(__name__)
@app.route('/')
def home(): return "👑 بوت المعلم شغال 🔥"
def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
threading.Thread(target=run_flask, daemon=True).start()

BOT_TOKEN = os.getenv("BOT_TOKEN")
OWNER_ID = 8188263997
OWNER_USERNAME = "@adi_amr"
FORCE_CHANNEL = "@yuoe80"
FORCE_LINK = "https://t.me/yuoe80"

bot = telebot.TeleBot(BOT_TOKEN)

if os.path.exists("data.json"):
    data = json.load(open("data.json"))
else:
    data = {"users": [], "blocked": [], "last_msg": {}, "map": {}, "online": True, "off_msg": "المعلم اوفلاين دلوقتي", "points": {}, "refs": {}, "last_daily": {}, "last_spin": {}, "vip": [], "mode": {}, "jail": {}, "vault_logs": [], "vault_opens": 0, "streak": {}, "temp_target": {}, "links": {}, "auctions": {}, "auction_id": 0}

for k in ["jail","vault_logs","streak","temp_target","links","auctions"]:
    if k not in data: data[k] = {}
if "vault_opens" not in data: data["vault_opens"] = 0
if "auction_id" not in data: data["auction_id"] = 0

VAULT_PASSWORD = "123"
JAIL_DAYS = 365
MAX_LINK_POINTS = 11000000000000000000000

def save():
    try: json.dump(data, open("data.json","w"))
    except: pass
def pts(uid): return data["points"].get(str(uid), 0)
def add_pts(uid, n):
    data["points"][str(uid)] = pts(uid) + int(n)
    save()
def set_pts(uid, n):
    data["points"][str(uid)] = int(n)
    save()
def total_points(): return sum(data["points"].values())
def fmt(n):
    # تنسيق الرقم الكبير
    try:
        n = int(n)
        if n >= 1000000000000000000000: return f"{n:,}"
        return f"{n:,}"
    except: return str(n)

# ──── رتب جديدة - من عضو لحد إله المملكة ────
def rank(uid):
    p = pts(uid)
    if p >= 11000000000000000000000: return "👑👑 إله المملكة الأعظم"
    if p >= 1000000000000000000000: return "🌌 إله الكون"
    if p >= 1000000000000000000: return "💎 ملك المجرة"
    if p >= 1000000000000000: return "🔥 إمبراطور الكون"
    if p >= 1000000000000: return "👑 إمبراطور"
    if p >= 1000000000: return "💎 ملياردير المملكة"
    if p >= 100000000: return "🏆 مليونير"
    if p >= 10000000: return "👑 ملك الملوك"
    if p >= 1000000: return "🔥 أسطورة الأساطير"
    if p >= 100000: return "💎 أسطورة ذهبية"
    if p >= 10000: return "⭐ أسطورة"
    if p >= 5000: return "🏅 بطل المملكة"
    if p >= 1000: return "👑 أسطورة الأساطير"
    if p >= 500: return "👑 أسطورة"
    if p >= 200: return "💎 VIP"
    if p >= 100: return "🔥 مميز"
    if p >= 50: return "⭐ نشط"
    if p >= 10: return "👤 عضو نشط"
    return "👤 عضو جديد"

def is_sub(uid):
    if uid == OWNER_ID: return True
    try:
        member = bot.get_chat_member(FORCE_CHANNEL, uid)
        if member.status in ["member", "administrator", "creator", "restricted"]: return True
        return False
    except: return True

def force_kb():
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(
        InlineKeyboardButton("📢 ┃ ا شـتـرك فـي الـقـنـاة ┃ 📢", url=FORCE_LINK),
        InlineKeyboardButton("✅ ┃ ا تـأكـد انـي ا شـتـركـت ┃ ✅", callback_data="check_sub"),
        InlineKeyboardButton("👑 ┃ الـمـعـلـم ┃ 👑", callback_data="owner"),
    )
    return kb

def force_text():
    return """╔══════════════════════╗
   ⚠️  ا شـتـرك الاول  ⚠️
╚══════════════════════╝

📢 ┃ لـازم تـشـتـرك فـي قـنـاة الـمـعـلـم ┃ 📢
👑 ┃ عـشـان الـبـوت يـفـتـحـلـك ┃ 👑

━━━━━━━━━━━━━━━━━━━━
1 - دوس اشترك في القناة
2 - ارجع هنا ودوس اتأكد اني اشتركت
3 - القايمة هتفتحلك على طول 🔥
━━━━━━━━━━━━━━━━━━━━
"""

def is_jailed(uid):
    info = data["jail"].get(str(uid))
    if not info: return False
    if time.time() > info["until"]:
        del data["jail"][str(uid)]; save(); return False
    return True
def jail_remaining(uid):
    info = data["jail"].get(str(uid))
    if not info: return 0
    return max(0, int((info["until"] - time.time()) // 86400))
def jail_user(uid, reason="فتح الخزينة"):
    now = time.time()
    data["jail"][str(uid)] = {"until": now + (JAIL_DAYS * 86400), "start": now, "reason": reason, "days": JAIL_DAYS}
    save()

def off_text():
    return f"╭───────────╮\n   🔴 الـبـوت مـطـفـي 🔴\n╰───────────╯\n\n{data.get('off_msg','')}\n\n━━━━━━━━━━\n👑 الـمـعـلـم : عـدي عـمـرو\n📢 @yuoe80"

def user_kb(uid):
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("💬 ┃ كـلـم الـمـعـلـم ┃ 💬", callback_data="how_send"),
        InlineKeyboardButton("📥 ┃ تـنـزيـل فـيـديـو ┃ 📥", callback_data="download_menu"),
        InlineKeyboardButton("🎵 ┃ تـنـزيـل ا غـنـيـة ┃ 🎵", callback_data="music_menu"),
        InlineKeyboardButton("🔐 ┃ فـك تـشـفـيـر ┃ 🔐", callback_data="decode_menu"),
        InlineKeyboardButton("🔗 ┃ ا خـتـصـار رابـط ┃ 🔗", callback_data="short_menu"),
        InlineKeyboardButton("✨ ┃ زخـرفـة ┃ ✨", callback_data="deco_menu"),
        InlineKeyboardButton("🤖 ┃ ا سـأل الـذكـاء ┃ 🤖", callback_data="ai_menu"),
        InlineKeyboardButton("🎁 ┃ دعـوتـي ┃ 🎁", callback_data="invite"),
        InlineKeyboardButton("💎 ┃ نـقـاطـي ┃ 💎", callback_data="my_points"),
        InlineKeyboardButton("🎁 ┃ هـديـة الـيـوم ┃ 🎁", callback_data="daily"),
        InlineKeyboardButton("🎰 ┃ عـجـلـة الـحـظ ┃ 🎰", callback_data="spin"),
        InlineKeyboardButton("🎲 ┃ حـظـك الـيـوم ┃ 🎲", callback_data="luck"),
        InlineKeyboardButton("🪙 ┃ مـلـك ولا كـتـابـة ┃ 🪙", callback_data="coin"),
        InlineKeyboardButton("❓ ┃ سـؤال وجـواب ┃ ❓", callback_data="quiz"),
        InlineKeyboardButton("🔥 ┃ سـلـسـلـتـي ┃ 🔥", callback_data="streak"),
        InlineKeyboardButton("🏷️ ┃ الـمـزاد ┃ 🏷️", callback_data="auction_list"),
        InlineKeyboardButton("🏅 ┃ الـرتـب ┃ 🏅", callback_data="ranks"),
        InlineKeyboardButton("🛒 ┃ الـمـتـجـر ┃ 🛒", callback_data="shop"),
        InlineKeyboardButton("🏆 ┃ لـوحـة الـشـرف ┃ 🏆", callback_data="top"),
        InlineKeyboardButton(f"🏦 ┃ خـزيـنـة : {fmt(total_points())} ┃ 🏦", callback_data="vault_menu"),
        InlineKeyboardButton("👑 ┃ الـمـعـلـم ┃ 👑", callback_data="owner"),
        InlineKeyboardButton("📢 ┃ الـقـنـاة ┃ 📢", url=FORCE_LINK),
    )
    return kb

def prison_kb(uid):
    kb = InlineKeyboardMarkup(row_width=1)
    left = jail_remaining(uid)
    kb.add(
        InlineKeyboardButton(f"⛓️ ┃ فـاضـلـك {left} يـوم ┃ ⛓️", callback_data="prison_status"),
        InlineKeyboardButton("📜 ┃ لـيـه ا تـحـبـسـت ؟ ┃ 📜", callback_data="prison_reason"),
        InlineKeyboardButton("🙏 ┃ ا طـلـب عـفـو ┃ 🙏", callback_data="prison_appeal"),
        InlineKeyboardButton("👑 ┃ الـمـعـلـم ┃ 👑", callback_data="owner"),
    )
    return kb

def vault_kb():
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(
        InlineKeyboardButton("🔓 ┃ ا فـتـح الـخـزيـنـة ┃ 🔓", callback_data="vault_open"),
        InlineKeyboardButton("👀 ┃ شـوف الـخـزيـنـة مـن بـره ┃ 👀", callback_data="vault_peek"),
        InlineKeyboardButton("🔙 ┃ رجـوع ┃ 🔙", callback_data="back_home"),
    )
    return kb

def vault_open_kb():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("💰 ┃ ا جـمـالـي الـنـقـاط ┃ 💰", callback_data="vault_total"),
        InlineKeyboardButton("👥 ┃ نـقـاط كـل الـنـاس ┃ 👥", callback_data="vault_all"),
        InlineKeyboardButton("🏆 ┃ ا غـنـى 5 ┃ 🏆", callback_data="vault_top5"),
        InlineKeyboardButton("🔒 ┃ ا قـفـل الـخـزيـنـة ┃ 🔒", callback_data="back_home"),
    )
    return kb

def admin_kb():
    kb = InlineKeyboardMarkup(row_width=2)
    if data["online"]:
        kb.add(InlineKeyboardButton("🔴 ┃ طـفـي الـبـوت ┃ 🔴", callback_data="turn_off"))
    else:
        kb.add(InlineKeyboardButton("🟢 ┃ شـغـل الـبـوت ┃ 🟢", callback_data="turn_on"))
    kb.add(
        InlineKeyboardButton("💰 ┃ زود نـقـاط ┃ 💰", callback_data="admin_add"),
        InlineKeyboardButton("➖ ┃ ا نـقـص نـقـاط ┃ ➖", callback_data="admin_rem"),
        InlineKeyboardButton("🎯 ┃ ا ظـبـط نـقـاط ┃ 🎯", callback_data="admin_set"),
        InlineKeyboardButton("👁️ ┃ شـوف نـقـاط حـد ┃ 👁️", callback_data="admin_check_pts"),
        InlineKeyboardButton("🔗 ┃ عـمـل رابـط نـقـاط ┃ 🔗", callback_data="admin_make_link"),
        InlineKeyboardButton("📋 ┃ روابـط الـنـقـاط ┃ 📋", callback_data="admin_links_list"),
        InlineKeyboardButton("🏷️ ┃ ا عـمـل مـزاد ┃ 🏷️", callback_data="admin_make_auction"),
        InlineKeyboardButton("🏷️ ┃ ا دارة الـمـزاد ┃ 🏷️", callback_data="admin_auction_manage"),
        InlineKeyboardButton("🎁 ┃ هـديـة لـشـخـص ┃ 🎁", callback_data="admin_gift_one"),
        InlineKeyboardButton("👑 ┃ ا دي VIP ┃ 👑", callback_data="admin_give_vip"),
        InlineKeyboardButton("🔥 ┃ صـفـر نـقـاط الـكـل ┃ 🔥", callback_data="admin_reset_all"),
        InlineKeyboardButton("🏅 ┃ الـرتـب ┃ 🏅", callback_data="ranks"),
        InlineKeyboardButton("📝 ┃ غـيـر رسـالـة الـطـفـي ┃ 📝", callback_data="change_off_msg"),
        InlineKeyboardButton("👀 ┃ شـوف رسـالـة الـطـفـي ┃ 👀", callback_data="show_off_msg"),
        InlineKeyboardButton(f"🏦 ┃ الـخـزيـنـة : {fmt(total_points())} ┃ 🏦", callback_data="vault_menu_admin"),
        InlineKeyboardButton(f"⛓️ ┃ الـمـحـبـوسـيـن : {len(data['jail'])} ┃ ⛓️", callback_data="prison_list"),
        InlineKeyboardButton("📊 ┃ ا حـصـائـيـات ┃ 📊", callback_data="stats"),
        InlineKeyboardButton("🏆 ┃ لـوحـة الـشـرف ┃ 🏆", callback_data="top"),
        InlineKeyboardButton("🚫 ┃ الـمـحـظـوريـن ┃ 🚫", callback_data="blocked_list"),
        InlineKeyboardButton("📢 ┃ ا ذ ا عـة ┃ 📢", callback_data="broadcast_btn"),
        InlineKeyboardButton("🎁 ┃ هـديـة لـلـكـل ┃ 🎁", callback_data="gift_all"),
    )
    return kb

def points_admin_kb():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("💰 +10", callback_data="quick_add_10"),
        InlineKeyboardButton("💰 +50", callback_data="quick_add_50"),
        InlineKeyboardButton("💰 +100", callback_data="quick_add_100"),
        InlineKeyboardButton("💰 +500", callback_data="quick_add_500"),
        InlineKeyboardButton("💰 +1,000", callback_data="quick_add_1000"),
        InlineKeyboardButton("💰 +10,000", callback_data="quick_add_10000"),
        InlineKeyboardButton("💰 +100,000", callback_data="quick_add_100000"),
        InlineKeyboardButton("💰 +1,000,000", callback_data="quick_add_1000000"),
        InlineKeyboardButton("💰 +1 مليار", callback_data="quick_add_1000000000"),
        InlineKeyboardButton("💰 +11 سيكستليون", callback_data="quick_add_max"),
        InlineKeyboardButton("✍️ ا كـتـب رقـم مـخـتـلـف", callback_data="admin_add_custom"),
        InlineKeyboardButton("🔙 رجـوع لـلـوحـة", callback_data="back_home"),
    )
    return kb

def link_amount_kb():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("💰 100", callback_data="link_amt_100"),
        InlineKeyboardButton("💰 500", callback_data="link_amt_500"),
        InlineKeyboardButton("💰 1,000", callback_data="link_amt_1000"),
        InlineKeyboardButton("💰 10,000", callback_data="link_amt_10000"),
        InlineKeyboardButton("💰 100,000", callback_data="link_amt_100000"),
        InlineKeyboardButton("💰 1,000,000", callback_data="link_amt_1000000"),
        InlineKeyboardButton("💰 1 مليار", callback_data="link_amt_1000000000"),
        InlineKeyboardButton("💰 1 تريليون", callback_data="link_amt_1000000000000"),
        InlineKeyboardButton("👑 11 سيكستليون - MAX", callback_data="link_amt_max"),
        InlineKeyboardButton("✍️ ا كـتـب رقـم مـخـتـلـف", callback_data="link_amt_custom"),
        InlineKeyboardButton("🔙 رجـوع", callback_data="back_home"),
    )
    return kb

def auction_kb(aid):
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("➕ زود 10", callback_data=f"bid_{aid}_10"),
        InlineKeyboardButton("➕ زود 50", callback_data=f"bid_{aid}_50"),
        InlineKeyboardButton("➕ زود 100", callback_data=f"bid_{aid}_100"),
        InlineKeyboardButton("➕ زود 500", callback_data=f"bid_{aid}_500"),
        InlineKeyboardButton("➕ زود 1,000", callback_data=f"bid_{aid}_1000"),
        InlineKeyboardButton("✍️ زود رقـم مـخـتـلـف", callback_data=f"bid_custom_{aid}"),
        InlineKeyboardButton("🔙 رجـوع للـمـزاد", callback_data="auction_list"),
    )
    return kb

WELCOME = """╔══════════════════════╗
   👑  مـمـلـكـة الـمـعـلـم  👑
╚══════════════════════╝

🔥  الـمـعـلـم : عـدي عـمـرو
💎  الـيـوزر : @adi_amr
📢  الـقـنـاة : @yuoe80

━━━━━━━━━━━━━━━━━━━━
💬  كـلـم الـمـعـلـم مـبـاشـر
📥  نـزل اي فـيـديـو - حـتـى الـمـشـفـر
🏷️  مـزاد - ا كـتـر واحـد يـزود يـفـوز
🏅  رتـب جـديـدة - لـحـد إلـه الـمـمـلـكـة

━━━━━━━━━━━━━━━━━━━━
🏦  الـخـزيـنـة فـيـهـا مـفـاجـأة
💰  جـرب تـفـتـحـهـا .. لـو تـعـرف 😈
━━━━━━━━━━━━━━━━━━━━
"""

PRISON_WELCOME = """╔══════════════════════╗
   ⛓️  سـجـن الـمـعـلـم  ⛓️
╚══════════════════════╝

😂  ا نـت ا تـقـفـشـت !
━━━━━━━━━━━━━━━━━━━━
"""

RANKS_TEXT = """╔══════════════════════╗
   🏅  رتـب الـمـمـلـكـة  🏅
╚══════════════════════╝

👤 عضو جديد - 0
👤 عضو نشط - 10
⭐ نشط - 50
🔥 مميز - 100
💎 VIP - 200
👑 أسطورة - 500
👑 أسطورة الأساطير - 1,000
🏅 بطل المملكة - 5,000
⭐ أسطورة - 10,000
💎 أسطورة ذهبية - 100,000
👑 ملك الملوك - 10,000,000
🏆 مليونير - 100,000,000
💎 ملياردير المملكة - 1,000,000,000
👑 إمبراطور - 1,000,000,000,000
🔥 إمبراطور الكون - 1,000,000,000,000,000
💎 ملك المجرة - 1,000,000,000,000,000,000
🌌 إله الكون - 1,000,000,000,000,000,000,000
👑👑 إله المملكة الأعظم - 11,000,000,000,000,000,000,000

━━━━━━━━━━━━━━━━━━━━
💡 كل ما نقاطك تزيد رتبتك تعلى
🏦 الخزينة فيها نقاط كل الناس
━━━━━━━━━━━━━━━━━━━━
"""

QUIZ_Q = [
    ("عاصمة مصر ايه ؟", ["القاهرة", "اسكندرية", "الجيزة"], 0),
    ("كم عدد ايام السنة ؟", ["365", "360", "366"], 0),
    ("اكبر كوكب ؟", ["المشتري", "الارض", "المريخ"], 0),
    ("لون السماء ؟", ["ازرق", "احمر", "اخضر"], 0),
    ("1+1 = ?", ["2", "3", "4"], 0),
    ("مين المعلم ؟", ["عدي عمرو", "حد تاني", "مش عارف"], 0),
]

def decode_link(text):
    import base64, urllib.parse
    text = text.strip().replace("\n","").replace(" ","")
    if "%" in text:
        try: text = urllib.parse.unquote(text)
        except: pass
    if "http" not in text:
        try:
            s = re.sub(r'[^A-Za-z0-9+/=]', '', text)
            s += "=" * (-len(s) % 4)
            dec = base64.b64decode(s).decode('utf-8', errors='ignore')
            if "http" in dec: return dec
        except: pass
    m = re.search(r'https?://[^\s]+', text)
    if m: return m.group(0).rstrip(").,]'\"")
    return text

def is_video_link(t):
    d = decode_link(t)
    return any(x in d for x in ["tiktok","youtube","youtu.be","instagram","facebook","fb.watch","twitter","x.com","vm.tiktok"])

def download_video(raw, chat_id, only_audio=False):
    bot.send_message(chat_id, "⏳ ┃ جـاري الـتـنـزيـل .. ┃ 🔥")
    decoded = decode_link(raw)
    try:
        import yt_dlp
        opts = {'format': 'bestaudio/best' if only_audio else 'mp4/best/best','outtmpl': 'dl_%(id)s.%(ext)s', 'quiet': True, 'no_warnings': True, 'max_filesize': 50*1024*1024, 'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3'}] if only_audio else []}
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(decoded, download=True)
            fn = ydl.prepare_filename(info)
            if only_audio: fn = os.path.splitext(fn)[0] + ".mp3"
            title = info.get('title','')[:80]
            with open(fn,'rb') as f:
                if only_audio: bot.send_audio(chat_id, f, caption=f"🎵 ┃ {title} ┃\n\n📥 بـوت الـمـعـلـم 👑 @yuoe80")
                else: bot.send_video(chat_id, f, caption=f"🎬 ┃ {title} ┃\n\n📥 بـوت الـمـعـلـم 👑 @yuoe80")
            os.remove(fn); add_pts(chat_id, 2); return True
    except:
        bot.send_message(chat_id, f"⚠️ ┃ مـش قـدرت انـزلـه ┃\n\n🔗 {decoded}"); return False

def make_link_code():
    return ''.join(random.choices(string.ascii_letters + string.digits, k=8))

@bot.message_handler(commands=['start','panel'])
def cmds(m):
    uid = m.from_user.id
    txt = m.text or ""
    if txt.startswith("/start"):
        args = txt.split()
        # ──── رابط نقاط - LINK_XXXX ────
        if len(args) > 1 and args[1].startswith("LINK_"):
            code = args[1].replace("LINK_", "")
            link = data["links"].get(code)
            if not link:
                bot.send_message(m.chat.id, "❌ ┃ الـرابـط دة مـش شـغـال او ا تـخـلـص ┃"); return
            if str(uid) in link.get("used", []):
                bot.send_message(m.chat.id, "⚠️ ┃ ا نـت ا خـدت مـن الـرابـط دة قـبـل كـده ┃"); return
            if link.get("max_use", 1) > 0 and len(link.get("used", [])) >= link["max_use"]:
                bot.send_message(m.chat.id, "❌ ┃ الـرابـط دة ا تـخـلـص - خـلـص عـدد مـراتـه ┃"); return
            amount = int(link["amount"])
            add_pts(uid, amount)
            link["used"].append(str(uid)); save()
            bot.send_message(m.chat.id, f"🎉 ┃ مـبـروك ! ┃ 🎉\n\n💰 ┃ ا خـدت {fmt(amount)} نـقـطـة ┃ 💰\n💎 ┃ نـقـاطـك دلـوقـتـي : {fmt(pts(uid))} ┃\n🏅 ┃ رتـبـتـك : {rank(uid)} ┃", reply_markup=user_kb(uid))
            try: bot.send_message(OWNER_ID, f"🔗 ┃ حـد ا خـد مـن رابـط الـنـقـاط ┃\n👤 {m.from_user.first_name}\n💰 {fmt(amount)}")
            except: pass
            return
        if len(args)>1 and args[1].isdigit() and int(args[1])!=uid and str(uid) not in data.get("refs",{}):
            data["refs"][str(uid)]=args[1]; data["points"][args[1]] = data["points"].get(args[1],0)+10
            try: bot.send_message(int(args[1]), "🎉 ┃ واحـد دخـل مـن دعـوتـك ! +10 نـقـاط ┃ 🎉")
            except: pass
        if uid not in data["users"]: data["users"].append(uid); save()
        if uid in data["blocked"]:
            bot.send_message(m.chat.id,"🚫 ┃ ا نـت مـحـظـور ┃ 🚫"); return
        if is_jailed(uid) and uid != OWNER_ID:
            left = jail_remaining(uid)
            bot.send_message(m.chat.id, PRISON_WELCOME + f"\n\n⛓️ ┃ فـاضـلـك : {left} يـوم ┃ ⛓️\n📜 ┃ الـسـبـب : {data['jail'][str(uid)]['reason']} ┃", reply_markup=prison_kb(uid)); return
        if uid == OWNER_ID:
            bot.send_message(m.chat.id, f"╔══════════════════╗\n   👑  ا هـلا يـا مـعـلـم  👑\n╚══════════════════╝\n\n📶 ┃ {'🟢 شـغـال' if data['online'] else '🔴 مـطـفـي'} ┃\n🏦 ┃ الـخـزيـنـة : {fmt(total_points())} نـقـطـة ┃\n👥 ┃ الـنـاس : {len(data['users'])} ┃\n⛓️ ┃ الـمـحـبـوسـيـن : {len(data['jail'])} ┃\n🔗 ┃ روابـط الـنـقـاط : {len(data['links'])} ┃\n🏷️ ┃ مـزادات شـغـالـة : {len([a for a in data['auctions'].values() if a.get('active')])} ┃", reply_markup=admin_kb()); return
        if not data["online"]:
            bot.send_message(m.chat.id, off_text()); return
        if not is_sub(uid):
            bot.send_message(m.chat.id, force_text(), reply_markup=force_kb()); return
        bot.send_message(m.chat.id, WELCOME, reply_markup=user_kb(uid))
        return

@bot.callback_query_handler(func=lambda c: True)
def cb(c):
    uid=c.from_user.id; d=c.data
    try:
        if d == "check_sub":
            if is_sub(uid):
                bot.answer_callback_query(c.id, "✅ تمام اشتركت !", show_alert=True)
                bot.send_message(c.message.chat.id, WELCOME, reply_markup=user_kb(uid))
            else:
                bot.answer_callback_query(c.id, "❌ لسه مش اشتركت !", show_alert=True)
                bot.send_message(c.message.chat.id, force_text(), reply_markup=force_kb())
            return
        if d == "owner":
            bot.send_message(c.message.chat.id, f"╔══════════════════╗\n   👑  الـمـعـلـم  👑\n╚══════════════════╝\n\n🔥 عـدي عـمـرو\n💎 {OWNER_USERNAME}\n📢 {FORCE_LINK}")
            return
        if d == "ranks":
            bot.send_message(c.message.chat.id, RANKS_TEXT + f"\n\n💎 ┃ نـقـاطـك : {fmt(pts(uid))} ┃\n🏅 ┃ رتـبـتـك : {rank(uid)} ┃")
            return
        if uid != OWNER_ID and not is_sub(uid):
            bot.send_message(c.message.chat.id, force_text(), reply_markup=force_kb()); return

        if is_jailed(uid) and uid != OWNER_ID:
            if d in ["prison_status","prison_reason","prison_appeal","prison_list","owner"]:
                pass
            else:
                left = jail_remaining(uid)
                bot.answer_callback_query(c.id, f"⛓️ انت محبوس ! فاضلك {left} يوم", show_alert=True)
                bot.send_message(c.message.chat.id, f"⛓️ ┃ ا نـت مـحـبـوس ┃ ⛓️\n\n📜 {data['jail'][str(uid)]['reason']}\n⏳ فـاضـلـك : {left} يـوم", reply_markup=prison_kb(uid)); return
        if not data["online"] and uid != OWNER_ID:
            bot.send_message(c.message.chat.id, off_text()); return

        # ═══════════ رابط نقاط - ازرار ═══════════
        if uid == OWNER_ID and d == "admin_make_link":
            data["mode"][str(uid)] = "link_choose_amount"; save()
            bot.send_message(c.message.chat.id, "🔗 ┃ عـمـل رابـط نـقـاط ┃ 🔗\n\n💰 ┃ ا خـتـار كـم نـقـطـة فـي الـرابـط ┃\n⚡ ┃ مـمـكـن يـوصـل لـ 11,000,000,000,000,000,000,000 ┃", reply_markup=link_amount_kb()); return
        if uid == OWNER_ID and d.startswith("link_amt_"):
            val = d.replace("link_amt_","")
            if val == "max": amount = MAX_LINK_POINTS
            elif val == "custom":
                data["mode"][str(uid)] = "link_custom_amount"; save()
                bot.send_message(c.message.chat.id, "✍️ ┃ ا كـتـب كـم نـقـطـة فـي الـرابـط ┃\n⚡ ┃ مـمـكـن تـكـتـب لـحـد 11000000000000000000000 ┃"); return
            else: amount = int(val)
            data["temp_target"][str(uid)] = str(amount); data["mode"][str(uid)] = "link_choose_use"; save()
            kb = InlineKeyboardMarkup(row_width=2)
            kb.add(
                InlineKeyboardButton("👤 مـرة واحـدة بـس", callback_data="link_use_1"),
                InlineKeyboardButton("👥 5 مـرات", callback_data="link_use_5"),
                InlineKeyboardButton("👥 10 مـرات", callback_data="link_use_10"),
                InlineKeyboardButton("♾️ مـفـتـوح", callback_data="link_use_0"),
                InlineKeyboardButton("🔙 رجـوع", callback_data="back_home"),
            )
            bot.send_message(c.message.chat.id, f"🔗 ┃ الـرابـط هـيـكـون فـيـه {fmt(amount)} نـقـطـة ┃ 🔗\n\n👥 ┃ كـم واحـد يـقـدر يـا خـد مـنـه ؟ ┃", reply_markup=kb); return
        if uid == OWNER_ID and d.startswith("link_use_"):
            amount = int(data["temp_target"].get(str(uid), "0"))
            max_use = int(d.replace("link_use_",""))
            code = make_link_code()
            data["links"][code] = {"amount": str(amount), "max_use": max_use, "used": [], "by": str(uid), "time": time.time()}
            data["mode"][str(uid)] = ""; save()
            link = f"https://t.me/{bot.get_me().username}?start=LINK_{code}"
            kb = InlineKeyboardMarkup(row_width=1)
            kb.add(InlineKeyboardButton("📢 ا نـشـر الـرابـط فـي الـقـنـاة", callback_data=f"publish_link_{code}"))
            bot.send_message(c.message.chat.id, f"✅ ┃ ا تـعـمـل الـرابـط ! ┃ ✅\n\n💰 ┃ فـيـه : {fmt(amount)} نـقـطـة ┃\n👥 ┃ يـقـدر يـا خـد مـنـه : {'مـفـتـوح' if max_use==0 else str(max_use)} ┃\n\n🔗 ┃ الـرابـط :\n{link}\n\n💡 ┃ ا بـعـتـه لـلـنـاس - الـلـي يـدوس عـلـيـه يـا خـد الـنـقـاط ┃", reply_markup=kb); return
        if uid == OWNER_ID and d.startswith("publish_link_"):
            code = d.replace("publish_link_","")
            link_data = data["links"].get(code)
            if link_data:
                link = f"https://t.me/{bot.get_me().username}?start=LINK_{code}"
                bot.send_message(c.message.chat.id, f"📢 ┃ هـنـشـر الـرابـط فـي الـقـنـاة ؟ ديـه تـجـربـة - ا نـسـخـه و ا بـعـتـه بـنـفـسـك ┃\n\n{link}\n💰 {fmt(int(link_data['amount']))} نـقـطـة")
            return
        if uid == OWNER_ID and d == "admin_links_list":
            if not data["links"]:
                bot.send_message(c.message.chat.id, "📋 ┃ مـفـيـش روابـط ┃ 📋"); return
            txt = "📋 ┃ روابـط الـنـقـاط ┃ 📋\n\n"
            kb = InlineKeyboardMarkup(row_width=1)
            for code, l in list(data["links"].items()):
                txt += f"🔗 {code} - {fmt(int(l['amount']))} - استخدمه {len(l.get('used',[]))} / {l.get('max_use','-')}\n"
                kb.add(InlineKeyboardButton(f"🗑️ امسح رابط {code} - {fmt(int(l['amount']))}", callback_data=f"del_link_{code}"))
            kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back_home"))
            bot.send_message(c.message.chat.id, txt, reply_markup=kb); return
        if uid == OWNER_ID and d.startswith("del_link_"):
            code = d.replace("del_link_","")
            if code in data["links"]: del data["links"][code]; save()
            bot.send_message(c.message.chat.id, f"✅ ┃ ا تـمـسـح الـرابـط {code} ┃ ✅", reply_markup=admin_kb()); return

        # ═══════════ المزاد - ازرار ═══════════
        if d == "auction_list":
            active = {k:v for k,v in data["auctions"].items() if v.get("active")}
            if not active:
                bot.send_message(c.message.chat.id, "🏷️ ┃ مـفـيـش مـزادات شـغـالـة دلـوقـتـي ┃ 🏷️\n\n👑 ┃ ا سـتـنـى الـمـعـلـم يـعـمـل مـزاد جـديـد ┃"); return
            txt = "╔══════════════════╗\n   🏷️  الـمـزادات  🏷️\n╚══════════════════╝\n\n"
            kb = InlineKeyboardMarkup(row_width=1)
            for aid, a in active.items():
                try: leader = bot.get_chat(int(a["top_bidder"])).first_name if a.get("top_bidder") else "مفيش"
                except: leader = a.get("top_bidder","مفيش")
                txt += f"🏷️ {a['item']}\n💰 أعلى مزايدة : {fmt(a['top_bid'])} - {leader}\n⏰ بداية : {fmt(a['start_price'])}\n━━━━━━━━━━\n"
                kb.add(InlineKeyboardButton(f"🏷️ {a['item']} - {fmt(a['top_bid'])}", callback_data=f"auction_view_{aid}"))
            kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back_home"))
            bot.send_message(c.message.chat.id, txt, reply_markup=kb); return
        if d.startswith("auction_view_"):
            aid = d.replace("auction_view_","")
            a = data["auctions"].get(aid)
            if not a or not a.get("active"):
                bot.send_message(c.message.chat.id, "❌ ┃ الـمـزاد دة ا تـقـفـل ┃ ❌"); return
            try: leader = bot.get_chat(int(a["top_bidder"])).first_name if a.get("top_bidder") else "مفيش حد زايد"
            except: leader = "مفيش"
            bot.send_message(c.message.chat.id, f"🏷️ ┃ {a['item']} ┃ 🏷️\n\n📝 ┃ {a.get('desc','')} ┃\n\n💰 ┃ ا عـلـى مـزايـدة : {fmt(a['top_bid'])} ┃\n👑 ┃ الـمـتـصـدر : {leader} ┃\n💎 ┃ نـقـاطـك : {fmt(pts(uid))} ┃\n\n💡 ┃ زود ا كـتـر مـن الـلـي قـبـلـك عـشـان تـفـوز ┃", reply_markup=auction_kb(aid)); return
        if d.startswith("bid_"):
            parts = d.split("_")
            aid = parts[1]; inc = int(parts[2])
            a = data["auctions"].get(aid)
            if not a or not a.get("active"):
                bot.send_message(c.message.chat.id, "❌ ┃ الـمـزاد ا تـقـفـل ┃"); return
            new_bid = int(a["top_bid"]) + inc
            if pts(uid) < new_bid:
                bot.send_message(c.message.chat.id, f"❌ ┃ نـقـاطـك مـش كـفـايـة ┃ ❌\n💎 ┃ نـقـاطـك : {fmt(pts(uid))} ┃\n💰 ┃ مـحـتـاج : {fmt(new_bid)} ┃"); return
            a["top_bid"] = new_bid; a["top_bidder"] = str(uid); a["bids"] = a.get("bids", [])
            a["bids"].append({"uid": str(uid), "bid": new_bid, "time": time.time()}); save()
            bot.send_message(c.message.chat.id, f"✅ ┃ زا يـدت ! ┃ ✅\n\n🏷️ ┃ {a['item']} ┃\n💰 ┃ مـزايـدتـك : {fmt(new_bid)} ┃\n👑 ┃ ا نـت الـمـتـصـدر دلـوقـتـي ┃", reply_markup=auction_kb(aid))
            try: bot.send_message(OWNER_ID, f"🏷️ ┃ حـد زا يـد فـي الـمـزاد ┃\n👤 {c.from_user.first_name}\n🏷️ {a['item']}\n💰 {fmt(new_bid)}")
            except: pass
            return
        if d.startswith("bid_custom_"):
            aid = d.replace("bid_custom_","")
            data["mode"][str(uid)] = f"bid_custom_{aid}"; save()
            bot.send_message(c.message.chat.id, "✍️ ┃ ا كـتـب الـمـزايـدة بـتـاعـتـك ┃\n💡 ┃ لـازم تـكـون ا كـبـر مـن ا عـلـى مـزايـدة ┃"); return
        if uid == OWNER_ID and d == "admin_make_auction":
            data["mode"][str(uid)] = "auction_item"; save()
            bot.send_message(c.message.chat.id, "🏷️ ┃ ا عـمـل مـزاد جـديـد ┃ 🏷️\n\n✍️ ┃ ا بـعـت ا سـم الـحـاجـة الـلـي هـتـتـبـاع ┃\n💡 ┃ مـثـال : ايـفـون 16 - حـسـاب نـتـفـلـكـس - لـقـب VIP ┃"); return
        if uid == OWNER_ID and d == "admin_auction_manage":
            if not data["auctions"]:
                bot.send_message(c.message.chat.id, "🏷️ ┃ مـفـيـش مـزادات ┃"); return
            txt = "🏷️ ┃ ا دارة الـمـزاد ┃ 🏷️\n\n"
            kb = InlineKeyboardMarkup(row_width=1)
            for aid, a in list(data["auctions"].items()):
                status = "🟢 شغال" if a.get("active") else "🔴 مقفول"
                txt += f"{aid} - {a['item']} - {status} - أعلى : {fmt(a['top_bid'])}\n"
                if a.get("active"):
                    kb.add(InlineKeyboardButton(f"🏆 انهي واعلن فائز - {a['item']}", callback_data=f"auction_end_{aid}"))
                    kb.add(InlineKeyboardButton(f"🗑️ امسح - {a['item']}", callback_data=f"auction_del_{aid}"))
            kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back_home"))
            bot.send_message(c.message.chat.id, txt, reply_markup=kb); return
        if uid == OWNER_ID and d.startswith("auction_end_"):
            aid = d.replace("auction_end_","")
            a = data["auctions"].get(aid)
            if not a: return
            a["active"] = False; save()
            if a.get("top_bidder"):
                winner = int(a["top_bidder"]); win_bid = int(a["top_bid"])
                # اخصم من الفائز
                add_pts(winner, -win_bid)
                try:
                    winner_name = bot.get_chat(winner).first_name
                except: winner_name = winner
                bot.send_message(c.message.chat.id, f"🏆 ┃ الـمـزاد ا تـقـفـل ! ┃ 🏆\n\n🏷️ ┃ {a['item']} ┃\n👑 ┃ الـفـائـز : {winner_name} ┃\n💰 ┃ بـ {fmt(win_bid)} نـقـطـة ┃\n💎 ┃ نـقـاطـه بـعـد الـخـصـم : {fmt(pts(winner))} ┃", reply_markup=admin_kb())
                try: bot.send_message(winner, f"🎉 ┃ مـبـروك ! كـسـبـت الـمـزاد ┃ 🎉\n\n🏷️ ┃ {a['item']} ┃\n💰 ┃ بـ {fmt(win_bid)} نـقـطـة ┃\n👑 ┃ كـلـم الـمـعـلـم عـشـان تـسـتـلـم ┃")
                except: pass
                #
