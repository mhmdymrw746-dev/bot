# ╔══════════════════════════════════════════════════╗
#   👑 بـوت الـمـعـلـم V3 - الـحـارس الـمـجـنـون + مـزاد حـقـيـقـي 👑
#   🛡️ قـسـم ا خـتـراق الـحـارس + 🏷️ مـزاد بـا نـسـحـاب + عـقـابـات صـعـبـة
# ╚══════════════════════════════════════════════════╝
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import json, os, time, random, re, requests, threading, string
from datetime import date
from flask import Flask

app = Flask(__name__)
@app.route('/')
def home(): return "👑 بوت المعلم V3 شغال 🔥"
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

# ──── 🛡️ اعدادات الحارس V2 ────
BAD_WORDS = ["كسم","متناك","شرموط","خول","عرص","زبي","كس","نيك","متناكة","يابن","يابن الكلب","يا كلب","يا حيوان","احا","خنزير","قحبة","زانية","عرص","متناك","كسمك","يا وسخ","يا زبالة","يا حمار","غبي","متخلف","ابن كلب","ابن وسخة","يا معرص","متناك","خول","شرموطه","fuck","shit","bitch","damn","asshole","bastard","whore","dick","pussy","كس امك","كسم امك","يابن الوسخة","يابن الحرام","يا ابن","يا عرص","يا خول","يا شرموط","يا متناك","كلب","حمار","حيوان","زبالة","وسخ","قذر","معفن","اهبل","عبيط","متخلف","مجنون","غبي"]
BAD_LINKS = ["t.me/","telegram.me/","http","www.",".com",".net",".org","bit.ly","tiktok.com","instagram.com","facebook.com","youtube.com","youtu.be"]
SPAM_LIMIT = 4
MAX_LINK_POINTS = 11000000000000000000000

if os.path.exists("data.json"):
    data = json.load(open("data.json"))
else:
    data = {"users": [], "blocked": [], "last_msg": {}, "map": {}, "online": True, "off_msg": "المعلم اوفلاين دلوقتي", "points": {}, "refs": {}, "last_daily": {}, "last_spin": {}, "vip": [], "mode": {}, "jail": {}, "vault_logs": [], "vault_opens": 0, "streak": {}, "temp_target": {}, "links": {}, "auctions": {}, "auction_id": 0, "warns": {}, "muted": {}, "spam": {}, "guard_log": [], "guard_on": True, "hack_tries": {}, "last_text": {}, "guard_settings": {"anti_bad": True, "anti_link": True, "anti_spam": True, "anti_caps": True, "anti_emoji": True, "anti_forward": True, "anti_sticker": True}}

for k in ["jail","vault_logs","streak","temp_target","links","auctions","warns","muted","spam","guard_log","hack_tries","last_text","guard_settings"]:
    if k not in data: data[k] = {}
if "vault_opens" not in data: data["vault_opens"] = 0
if "auction_id" not in data: data["auction_id"] = 0
if "guard_on" not in data: data["guard_on"] = True
if "guard_settings" not in data or not data["guard_settings"]:
    data["guard_settings"] = {"anti_bad": True, "anti_link": True, "anti_spam": True, "anti_caps": True, "anti_emoji": True, "anti_forward": True, "anti_sticker": True}

READY_AUCTIONS = [
    ("👑 لقب VIP لمدة اسبوع", "اللي يكسب هيبقى VIP اسبوع كامل", 50),
    ("📌 تثبيت رسالتك في القناة يوم كامل", "رسالتك هتتثبت والكل يشوفها", 50),
    ("✨ زخرفة اسمك + تنزل في القناة", "زخرفة مخصوص من المعلم", 30),
    ("💬 المعلم يرد عليك فويس مخصوص", "فويس باسمك من المعلم", 100),
    ("🏆 اسمك في لوحة الشرف اول واحد", "اسمك اول واحد في لوحة الشرف", 200),
    ("💰 5000 نقطة", "5000 نقطة على طول", 100),
    ("💰 20000 نقطة", "20000 نقطة - هتبقى غني", 500),
    ("😈 حصانة من السجن اسبوع", "محدش يقدر يحبسك اسبوع", 500),
    ("🔓 فك حبس صاحبك من السجن", "تفك حبس اي واحد صاحبك", 1000),
    ("🎰 3 لفات عجلة حظ", "3 لفات - ممكن تكسب 10000", 100),
    ("😂 المعلم يتريق على صاحبك في القناة", "نضحك على صاحبك كلنا", 50),
    ("📢 المعلم ينزل بوست باسمك", "بوست مخصوص باسمك في القناة", 100),
    ("👑 تبقى انت المعلم يوم كامل", "تتحكم في البوت يوم كامل", 2000),
    ("🎤 المعلم يغنيلك اغنية بصوته", "اغنية باسمك بصوت المعلم", 200),
    ("😈 تختار واحد يتحبس في السجن", "اختار اي واحد والمعلم يحبسه", 1000),
    ("🛡️ حماية من السجن لمدة شهر", "شهر كامل محدش يقدر يحبسك", 1000),
    ("🔑 مفتاح الخزينة - تفتحها مرة من غير سجن", "افتح الخزينة مرة واحدة من غير عقاب", 5000),
    ("🎬 حساب نتفليكس شهر", "حساب نتفليكس اصلي شهر", 500),
    ("📺 حساب شاهد VIP", "شاهد VIP شهر كامل", 400),
    ("🎵 سبوتيفاي بريميوم شهر", "اسمع اغاني من غير اعلانات", 400),
    ("📱 تليجرام بريميوم شهر", "تليجرام بريميوم", 600),
    ("🎨 كانفا برو شهر", "تصمم زي المحترفين", 300),
    ("🎮 حساب فري فاير فيه سكنات", "حساب جامد", 1000),
    ("🎮 حساب ببجي فيه لبس نادر", "حساب نادر", 1000),
    ("💎 شحن 100 جوهرة فري فاير", "100 جوهرة على طول", 1000),
    ("💎 شحن 60 شدة ببجي", "60 شدة", 1000),
    ("📱 كارت شحن 10 جنيه", "كارت شحن حقيقي", 1000),
    ("📱 كارت شحن 25 جنيه", "كارت شحن حقيقي", 2000),
    ("🎧 سماعة بلوتوث", "سماعة بلوتوث اصلية", 5000),
    ("💸 كاش 50 جنيه فودافون كاش", "50 جنيه كاش حقيقي", 5000),
    ("🏆 سيارة لعبة في المزاد الكبير", "مزاد تقيل جدا", 100000000000),
    ("👑 قصر المعلم - لقب اسطوري للابد", "لقب مش هيتكرر", 100000000000),
]

VAULT_PASSWORD = "123"
JAIL_DAYS = 365

def save():
    try: json.dump(data, open("data.json","w"))
    except: pass
def pts(uid): return data["points"].get(str(uid), 0)
def add_pts(uid, n):
    data["points"][str(uid)] = pts(uid) + int(n); save()
def set_pts(uid, n):
    data["points"][str(uid)] = int(n); save()
def total_points(): return sum(data["points"].values())
def fmt(n):
    try: return f"{int(n):,}"
    except: return str(n)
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
        m = bot.get_chat_member(FORCE_CHANNEL, uid)
        return m.status in ["member","administrator","creator","restricted"]
    except: return True
def force_kb():
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(InlineKeyboardButton("📢 ┃ اشترك في القناة ┃ 📢", url=FORCE_LINK), InlineKeyboardButton("✅ ┃ اتأكد اني اشتركت ┃ ✅", callback_data="check_sub"), InlineKeyboardButton("👑 ┃ المعلم ┃ 👑", callback_data="owner"))
    return kb
def force_text(): return "⚠️ اشترك الاول ⚠️\n\n📢 لازم تشترك في قناة المعلم\n👑 عشان البوت يفتحلك"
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
    data["jail"][str(uid)] = {"until": time.time() + (JAIL_DAYS*86400), "start": time.time(), "reason": reason, "days": JAIL_DAYS}; save()
def is_muted(uid):
    info = data["muted"].get(str(uid))
    if not info: return False
    if time.time() > info["until"]:
        del data["muted"][str(uid)]; save(); return False
    return True
def mute_remaining(uid):
    info = data["muted"].get(str(uid))
    if not info: return 0
    return max(0, int((info["until"] - time.time()) // 60))

# ──── 🛡️ الحارس V2 - 12 حماية ────
def guard_check(uid, text, msg):
    if uid == OWNER_ID: return None
    if not data.get("guard_on", True): return None
    gs = data.get("guard_settings", {})
    if msg.content_type == 'sticker' and gs.get("anti_sticker"):
        lst = data["spam"].get(str(uid)+"_sticker", [])
        now = time.time(); lst = [t for t in lst if now - t < 10]; lst.append(now); data["spam"][str(uid)+"_sticker"] = lst; save()
        if len(lst) >= 3: return ("sticker_spam", "استيكر سبام")
        return None
    if msg.forward_from or msg.forward_from_chat:
        if gs.get("anti_forward"): return ("forward", "تحويل رسايل")
    if not text: return None
    low = text.lower()
    if gs.get("anti_bad"):
        for w in BAD_WORDS:
            if w in low: return ("bad_word", w)
    if gs.get("anti_link"):
        for l in BAD_LINKS:
            if l in low and "yuoe80" not in low: return ("link", l)
    if gs.get("anti_spam"):
        now = time.time(); lst = data["spam"].get(str(uid), []); lst = [t for t in lst if now - t < 10]; lst.append(now); data["spam"][str(uid)] = lst; save()
        if len(lst) >= SPAM_LIMIT: return ("spam", "سبام")
        # تكرار نفس الرسالة
        if data["last_text"].get(str(uid)) == text: return ("repeat", "تكرار نفس الرسالة")
        data["last_text"][str(uid)] = text; save()
    if gs.get("anti_caps") and len(text) > 10 and sum(1 for c in text if c.isupper()) / len(text) > 0.8:
        return ("caps", "كابس لوك")
    if gs.get("anti_emoji"):
        emojis = len(re.findall(r'[\U0001F600-\U0001F64F\U0001F300-\U0001F5FF\U0001F680-\U0001F6FF]', text))
        if emojis >= 8: return ("emoji", "ايموجي كتير")
    if text.count("@") >= 3: return ("mention", "منشن كتير")
    if len(text) > 1000: return ("long", "رسالة طويلة")
    return None

def punish(uid, reason, chat_id, name="", level=1):
    warns = data["warns"].get(str(uid), 0) + 1
    data["warns"][str(uid)] = warns; save()
    data["guard_log"].append({"uid": uid, "name": name, "reason": reason, "warn": warns, "time": time.time()}); save()
    if warns == 1:
        bot.send_message(chat_id, f"⚠️ ┃ تحذير 1 / 5 ┃ ⚠️\n\n👤 {name}\n📜 السبب: {reason}\n\n💡 لو كررتها تاني هتتعاقب جامد")
    elif warns == 2:
        add_pts(uid, -100)
        bot.send_message(chat_id, f"⚠️ ┃ تحذير 2 / 5 ┃ ⚠️\n\n👤 {name}\n📜 {reason}\n➖ خصمت منك 100 نقطة\n💎 نقاطك: {fmt(pts(uid))}")
    elif warns == 3:
        add_pts(uid, -500)
        data["muted"][str(uid)] = {"until": time.time() + 7200, "reason": reason}; save()
        bot.send_message(chat_id, f"🔇 ┃ اتكتمت ساعتين + خصم 500 ┃ 🔇\n\n👤 {name}\n📜 {reason}\n⏰ هتتفك بعد ساعتين")
    elif warns == 4:
        add_pts(uid, -5000)
        jail_user(uid, reason=f"الحارس حبسك - {reason}")
        bot.send_message(chat_id, f"⛓️ ┃ اتحبست سنة + خصم 5000 ┃ ⛓️\n\n👤 {name}\n📜 {reason}\n💎 نقاطك: {fmt(pts(uid))}")
    else:
        set_pts(uid, 0)
        if uid not in data["blocked"]: data["blocked"].append(uid); save()
        bot.send_message(chat_id, f"🚫 ┃ اتحظرت نهائي + صفرت نقاطك ┃ 🚫\n\n👤 {name}\n📜 {reason} - 5 تحذيرات\n💀 نقاطك بقت 0")
    try: bot.send_message(OWNER_ID, f"🛡️ ┃ الحارس عاقب واحد ┃\n👤 {name} - {uid}\n📜 {reason}\n⚠️ تحذير {warns} / 5\n💎 نقاطه: {fmt(pts(uid))}")
    except: pass

def harsh_punish_hack(uid, chat_id, name):
    # عقاب صعب جدا للي بيحاول يخترق الحارس
    add_pts(uid, -10000)
    data["muted"][str(uid)] = {"until": time.time() + 86400, "reason": "حاول يخترق الحارس"}; save()
    jail_user(uid, reason="حاول يخترق الحارس - عقاب صعب")
    data["warns"][str(uid)] = 4; save()
    bot.send_message(chat_id, f"""╔══════════════════════╗
   🚨  اتقفشت يا هاكر !  🚨
╚══════════════════════╝

😈 الحارس كان مستنيك !

👤 {name}
📜 السبب: حاولت تخترق الحارس وتعدل عليه

💀 العقاب الصعب:
➖ خصم 10000 نقطة
🔇 كتم 24 ساعة
⛓️ سجن سنة كاملة
📢 فضيحة في القناة

💎 نقاطك دلوقتي: {fmt(pts(uid))}

😂 فكرت نفسك هاكر ؟ الحارس اذكى منك
""")
    try:
        bot.send_message(OWNER_ID, f"🚨 ┃ واحد حاول يخترق الحارس واتقفش ! ┃\n👤 {name} - {uid}\n💀 خصمت منه 10000 + سجن + كتم")
        for u in data["users"]:
            try: bot.send_message(u, f"🚨 ┃ واحد اتقفش بيحاول يخترق الحارس 😂 ┃\n\n👤 {name}\n💀 اتخصم منه 10000 نقطة واتحبس سنة\n\n😈 اوعى حد يجرب !")
            except: pass
    except: pass

def off_text(): return f"🔴 البوت مطفي 🔴\n\n{data.get('off_msg','')}\n\n👑 المعلم : عدي عمرو\n📢 @yuoe80"

def user_kb(uid):
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("💬 ┃ كلم المعلم ┃ 💬", callback_data="how_send"),
        InlineKeyboardButton("📥 ┃ تنزيل فيديو ┃ 📥", callback_data="download_menu"),
        InlineKeyboardButton("🎵 ┃ تنزيل اغنية ┃ 🎵", callback_data="music_menu"),
        InlineKeyboardButton("🔐 ┃ فك تشفير ┃ 🔐", callback_data="decode_menu"),
        InlineKeyboardButton("🔗 ┃ اختصار رابط ┃ 🔗", callback_data="short_menu"),
        InlineKeyboardButton("✨ ┃ زخرفة ┃ ✨", callback_data="deco_menu"),
        InlineKeyboardButton("🤖 ┃ اسأل الذكاء ┃ 🤖", callback_data="ai_menu"),
        InlineKeyboardButton("🎁 ┃ دعوتي ┃ 🎁", callback_data="invite"),
        InlineKeyboardButton("💎 ┃ نقاطي ┃ 💎", callback_data="my_points"),
        InlineKeyboardButton("🎁 ┃ هدية اليوم ┃ 🎁", callback_data="daily"),
        InlineKeyboardButton("🎰 ┃ عجلة الحظ ┃ 🎰", callback_data="spin"),
        InlineKeyboardButton("🎲 ┃ حظك اليوم ┃ 🎲", callback_data="luck"),
        InlineKeyboardButton("🪙 ┃ ملك ولا كتابة ┃ 🪙", callback_data="coin"),
        InlineKeyboardButton("❓ ┃ سؤال وجواب ┃ ❓", callback_data="quiz"),
        InlineKeyboardButton("🔥 ┃ سلسلتي ┃ 🔥", callback_data="streak"),
        InlineKeyboardButton("🏷️ ┃ المزاد ┃ 🏷️", callback_data="auction_list"),
        InlineKeyboardButton("🛡️ ┃ اخترق الحارس ┃ 🛡️", callback_data="hack_guard_menu"),
        InlineKeyboardButton("🏅 ┃ الرتب ┃ 🏅", callback_data="ranks"),
        InlineKeyboardButton("🛒 ┃ المتجر ┃ 🛒", callback_data="shop"),
        InlineKeyboardButton("🏆 ┃ لوحة الشرف ┃ 🏆", callback_data="top"),
        InlineKeyboardButton(f"🏦 ┃ خزينة : {fmt(total_points())} ┃ 🏦", callback_data="vault_menu"),
        InlineKeyboardButton("👑 ┃ المعلم ┃ 👑", callback_data="owner"),
        InlineKeyboardButton("📢 ┃ القناة ┃ 📢", url=FORCE_LINK),
    )
    return kb
def prison_kb(uid):
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(InlineKeyboardButton(f"⛓️ ┃ فاضلك {jail_remaining(uid)} يوم ┃ ⛓️", callback_data="prison_status"), InlineKeyboardButton("📜 ┃ ليه اتحبست ؟ ┃ 📜", callback_data="prison_reason"), InlineKeyboardButton("🙏 ┃ اطلب عفو ┃ 🙏", callback_data="prison_appeal"), InlineKeyboardButton("👑 ┃ المعلم ┃ 👑", callback_data="owner"))
    return kb
def vault_kb():
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(InlineKeyboardButton("🔓 ┃ افتح الخزينة ┃ 🔓", callback_data="vault_open"), InlineKeyboardButton("👀 ┃ شوف الخزينة من بره ┃ 👀", callback_data="vault_peek"), InlineKeyboardButton("🔙 ┃ رجوع ┃ 🔙", callback_data="back_home"))
    return kb
def vault_open_kb():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(InlineKeyboardButton("💰 ┃ اجمالي النقاط ┃ 💰", callback_data="vault_total"), InlineKeyboardButton("👥 ┃ نقاط كل الناس ┃ 👥", callback_data="vault_all"), InlineKeyboardButton("🏆 ┃ اغنى 5 ┃ 🏆", callback_data="vault_top5"), InlineKeyboardButton("🔒 ┃ اقفل الخزينة ┃ 🔒", callback_data="back_home"))
    return kb
def admin_kb():
    kb = InlineKeyboardMarkup(row_width=2)
    if data["online"]: kb.add(InlineKeyboardButton("🔴 ┃ طفي البوت ┃ 🔴", callback_data="turn_off"))
    else: kb.add(InlineKeyboardButton("🟢 ┃ شغل البوت ┃ 🟢", callback_data="turn_on"))
    kb.add(
        InlineKeyboardButton("💰 ┃ زود نقاط ┃ 💰", callback_data="admin_add"),
        InlineKeyboardButton("➖ ┃ انقص نقاط ┃ ➖", callback_data="admin_rem"),
        InlineKeyboardButton("🎯 ┃ اظبط نقاط ┃ 🎯", callback_data="admin_set"),
        InlineKeyboardButton("👁️ ┃ شوف نقاط حد ┃ 👁️", callback_data="admin_check_pts"),
        InlineKeyboardButton("🔗 ┃ عمل رابط نقاط ┃ 🔗", callback_data="admin_make_link"),
        InlineKeyboardButton("📋 ┃ روابط النقاط ┃ 📋", callback_data="admin_links_list"),
        InlineKeyboardButton("🏷️ ┃ اعمل مزاد ┃ 🏷️", callback_data="admin_make_auction"),
        InlineKeyboardButton("🏷️ ┃ مزادات جاهزة ┃ 🏷️", callback_data="ready_auctions"),
        InlineKeyboardButton("🏷️ ┃ ادارة المزاد ┃ 🏷️", callback_data="admin_auction_manage"),
        InlineKeyboardButton("🎁 ┃ هدية لشخص ┃ 🎁", callback_data="admin_gift_one"),
        InlineKeyboardButton("👑 ┃ ادي VIP ┃ 👑", callback_data="admin_give_vip"),
        InlineKeyboardButton("🔥 ┃ صفر نقاط الكل ┃ 🔥", callback_data="admin_reset_all"),
        InlineKeyboardButton("🏅 ┃ الرتب ┃ 🏅", callback_data="ranks"),
        InlineKeyboardButton(f"🛡️ ┃ الحارس - {'شغال' if data.get('guard_on') else 'مطفي'} ┃ 🛡️", callback_data="toggle_guard"),
        InlineKeyboardButton("🛡️ ┃ اعدادات الحارس ┃ 🛡️", callback_data="guard_settings"),
        InlineKeyboardButton("📋 ┃ سجل الحارس ┃ 📋", callback_data="guard_log"),
        InlineKeyboardButton("⚠️ ┃ فك تحذير حد ┃ ⚠️", callback_data="admin_unwarn"),
        InlineKeyboardButton("🔇 ┃ فك كتم حد ┃ 🔇", callback_data="admin_unmute"),
        InlineKeyboardButton("📝 ┃ غير رسالة الطفي ┃ 📝", callback_data="change_off_msg"),
        InlineKeyboardButton("👀 ┃ شوف رسالة الطفي ┃ 👀", callback_data="show_off_msg"),
        InlineKeyboardButton(f"🏦 ┃ الخزينة : {fmt(total_points())} ┃ 🏦", callback_data="vault_menu_admin"),
        InlineKeyboardButton(f"⛓️ ┃ المحبوسين : {len(data['jail'])} ┃ ⛓️", callback_data="prison_list"),
        InlineKeyboardButton("📊 ┃ احصائيات ┃ 📊", callback_data="stats"),
        InlineKeyboardButton("🏆 ┃ لوحة الشرف ┃ 🏆", callback_data="top"),
        InlineKeyboardButton("🚫 ┃ المحظورين ┃ 🚫", callback_data="blocked_list"),
        InlineKeyboardButton("📢 ┃ اذاعة ┃ 📢", callback_data="broadcast_btn"),
        InlineKeyboardButton("🎁 ┃ هدية للكل ┃ 🎁", callback_data="gift_all"),
    )
    return kb
def points_admin_kb():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(InlineKeyboardButton("💰 +10", callback_data="quick_add_10"), InlineKeyboardButton("💰 +50", callback_data="quick_add_50"), InlineKeyboardButton("💰 +100", callback_data="quick_add_100"), InlineKeyboardButton("💰 +500", callback_data="quick_add_500"), InlineKeyboardButton("💰 +1,000", callback_data="quick_add_1000"), InlineKeyboardButton("💰 +10,000", callback_data="quick_add_10000"), InlineKeyboardButton("💰 +100,000", callback_data="quick_add_100000"), InlineKeyboardButton("💰 +1,000,000", callback_data="quick_add_1000000"), InlineKeyboardButton("💰 +1 مليار", callback_data="quick_add_1000000000"), InlineKeyboardButton("💰 +100 مليار", callback_data="quick_add_100000000000"), InlineKeyboardButton("💰 +11 سيكستليون", callback_data="quick_add_max"), InlineKeyboardButton("✍️ اكتب رقم مختلف", callback_data="admin_add_custom"), InlineKeyboardButton("🔙 رجوع للوحة", callback_data="back_home"))
    return kb
def link_amount_kb():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(InlineKeyboardButton("💰 100", callback_data="link_amt_100"), InlineKeyboardButton("💰 500", callback_data="link_amt_500"), InlineKeyboardButton("💰 1,000", callback_data="link_amt_1000"), InlineKeyboardButton("💰 10,000", callback_data="link_amt_10000"), InlineKeyboardButton("💰 100,000", callback_data="link_amt_100000"), InlineKeyboardButton("💰 1,000,000", callback_data="link_amt_1000000"), InlineKeyboardButton("💰 1 مليار", callback_data="link_amt_1000000000"), InlineKeyboardButton("💰 100 مليار", callback_data="link_amt_100000000000"), InlineKeyboardButton("💰 1 تريليون", callback_data="link_amt_1000000000000"), InlineKeyboardButton("👑 11 سيكستليون - MAX", callback_data="link_amt_max"), InlineKeyboardButton("✍️ اكتب رقم مختلف", callback_data="link_amt_custom"), InlineKeyboardButton("🔙 رجوع", callback_data="back_home"))
    return kb

def auction_kb(aid, uid):
    a = data["auctions"].get(aid, {})
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("➕ زود 100", callback_data=f"bid_{aid}_100"),
        InlineKeyboardButton("➕ زود 1,000", callback_data=f"bid_{aid}_1000"),
        InlineKeyboardButton("➕ زود 10,000", callback_data=f"bid_{aid}_10000"),
        InlineKeyboardButton("➕ زود 1,000,000", callback_data=f"bid_{aid}_1000000"),
        InlineKeyboardButton("➕ زود 1 مليار", callback_data=f"bid_{aid}_1000000000"),
        InlineKeyboardButton("➕ زود 100 مليار", callback_data=f"bid_{aid}_100000000000"),
        InlineKeyboardButton("✍️ اكتب اي رقم براحتك", callback_data=f"bid_custom_{aid}"),
        InlineKeyboardButton("📋 سجل المزايدات", callback_data=f"auction_history_{aid}"),
        InlineKeyboardButton("🏳️ انسحب من المزاد", callback_data=f"withdraw_{aid}"),
        InlineKeyboardButton("🔙 رجوع للمزاد", callback_data="auction_list"),
    )
    return kb

def hack_guard_kb():
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(
        InlineKeyboardButton("🔓 حاول تطفي الحارس", callback_data="hack_try_off"),
        InlineKeyboardButton("✏️ حاول تغير كلمة شتيمة", callback_data="hack_try_word"),
        InlineKeyboardButton("🔗 حاول تسمح باللينكات", callback_data="hack_try_link"),
        InlineKeyboardButton("💰 حاول تسرق نقاط من الحارس", callback_data="hack_try_steal"),
        InlineKeyboardButton("👑 حاول تبقى ادمن", callback_data="hack_try_admin"),
        InlineKeyboardButton("🔙 رجوع", callback_data="back_home"),
    )
    return kb

WELCOME = "╔══════════════════════╗\n   👑  مملكة المعلم V3  👑\n╚══════════════════════╝\n\n🔥  المعلم : عدي عمرو\n💎  اليوزر : @adi_amr\n📢  القناة : @yuoe80\n\n━━━━━━━━━━━━━━━━━━━━\n💬  كلم المعلم مباشر\n📥  نزل اي فيديو - حتى المشفر\n🏷️  مزاد حقيقي - زايد بأي رقم\n🛡️  اخترق الحارس .. لو تقدر 😈\n━━━━━━━━━━━━━━━━━━━━\n🏦  الخزينة فيها مفاجأة\n💰  جرب تفتحها .. لو تعرف 😈\n━━━━━━━━━━━━━━━━━━━━\n"
PRISON_WELCOME = "╔══════════════════════╗\n   ⛓️  سجن المعلم  ⛓️\n╚══════════════════════╝\n\n😂  انت اتقفشت !\n━━━━━━━━━━━━━━━━━━━━\n"
RANKS_TEXT = "╔══════════════════════╗\n   🏅  رتب المملكة  🏅\n╚══════════════════════╝\n\n👤 عضو جديد - 0\n👤 عضو نشط - 10\n⭐ نشط - 50\n🔥 مميز - 100\n💎 VIP - 200\n👑 أسطورة - 500\n👑 أسطورة الأساطير - 1,000\n🏅 بطل المملكة - 5,000\n⭐ أسطورة - 10,000\n💎 أسطورة ذهبية - 100,000\n👑 ملك الملوك - 10,000,000\n🏆 مليونير - 100,000,000\n💎 ملياردير المملكة - 1,000,000,000\n👑 إمبراطور - 1,000,000,000,000\n🔥 إمبراطور الكون - 1,000,000,000,000,000\n💎 ملك المجرة - 1,000,000,000,000,000,000\n🌌 إله الكون - 1,000,000,000,000,000,000,000\n👑👑 إله المملكة الأعظم - 11,000,000,000,000,000,000,000\n"
HACK_TEXT = """╔══════════════════════╗
   🛡️  قسم اختراق الحارس  🛡️
╚══════════════════════╝

😈 فاكر نفسك هاكر ؟

هنا تقدر تحاول تعدل على الحارس:
🔓 تطفي الحارس
✏️ تغير كلمة شتيمة
🔗 تسمح باللينكات
💰 تسرق نقاط من الحارس
👑 تبقى ادمن

━━━━━━━━━━━━━━━━━━━━
⚠️ تحذير خطير:
نسبة النجاح 5% بس !
نسبة انك تتكشف 95% !

💀 لو اتكشفت:
➖ خصم 10000 نقطة
🔇 كتم 24 ساعة
⛓️ سجن سنة
📢 فضيحة في القناة لكل الناس

🎁 لو نجحت:
💰 هتاخد 50000 نقطة
👑 هتبقى اسطورة الهاكرز
━━━━━━━━━━━━━━━━━━━━
😈 هتجرب ؟ ولا خايف ؟
"""
QUIZ_Q = [("عاصمة مصر ايه ؟", ["القاهرة","اسكندرية","الجيزة"],0),("كم عدد ايام السنة ؟", ["365","360","366"],0),("اكبر كوكب ؟", ["المشتري","الارض","المريخ"],0),("لون السماء ؟", ["ازرق","احمر","اخضر"],0),("1+1 = ?", ["2","3","4"],0),("مين المعلم ؟", ["عدي عمرو","حد تاني","مش عارف"],0)]

def decode_link(text):
    import base64, urllib.parse
    text = text.strip().replace("\n","").replace(" ","")
    if "%" in text:
        try: text = urllib.parse.unquote(text)
        except: pass
    if "http" not in text:
        try:
            s = re.sub(r'[^A-Za-z0-9+/=]', '', text); s += "=" * (-len(s) % 4)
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
    bot.send_message(chat_id, "⏳ ┃ جاري التنزيل .. ┃ 🔥")
    decoded = decode_link(raw)
    try:
        import yt_dlp
        opts = {'format': 'bestaudio/best' if only_audio else 'mp4/best/best','outtmpl': 'dl_%(id)s.%(ext)s', 'quiet': True, 'no_warnings': True, 'max_filesize': 50*1024*1024, 'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3'}] if only_audio else []}
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(decoded, download=True); fn = ydl.prepare_filename(info)
            if only_audio: fn = os.path.splitext(fn)[0] + ".mp3"
            title = info.get('title','')[:80]
            with open(fn,'rb') as f:
                if only_audio: bot.send_audio(chat_id, f, caption=f"🎵 ┃ {title} ┃\n\n📥 بوت المعلم 👑 @yuoe80")
                else: bot.send_video(chat_id, f, caption=f"🎬 ┃ {title} ┃\n\n📥 بوت المعلم 👑 @yuoe80")
            os.remove(fn); add_pts(chat_id, 2); return True
    except:
        bot.send_message(chat_id, f"⚠️ ┃ مش قدرت انزله ┃\n\n🔗 {decoded}"); return False
def make_link_code(): return ''.join(random.choices(string.ascii_letters + string.digits, k=8))

@bot.message_handler(commands=['start','panel'])
def cmds(m):
    uid = m.from_user.id; txt = m.text or ""
    if txt.startswith("/start"):
        args = txt.split()
        if len(args) > 1 and args[1].startswith("LINK_"):
            code = args[1].replace("LINK_",""); link = data["links"].get(code)
            if not link: bot.send_message(m.chat.id, "❌ ┃ الرابط ده مش شغال او اتخلص ┃"); return
            if str(uid) in link.get("used", []): bot.send_message(m.chat.id, "⚠️ ┃ انت اخدت من الرابط ده قبل كده ┃"); return
            if link.get("max_use",1) > 0 and len(link.get("used",[])) >= link["max_use"]: bot.send_message(m.chat.id, "❌ ┃ الرابط ده اتخلص ┃"); return
            amount = int(link["amount"]); add_pts(uid, amount); link["used"].append(str(uid)); save()
            bot.send_message(m.chat.id, f"🎉 ┃ مبروك ! ┃ 🎉\n\n💰 ┃ اخدت {fmt(amount)} نقطة ┃ 💰\n💎 ┃ نقاطك دلوقتي : {fmt(pts(uid))} ┃\n🏅 ┃ رتبتك : {rank(uid)} ┃", reply_markup=user_kb(uid))
            try: bot.send_message(OWNER_ID, f"🔗 ┃ حد اخد من رابط النقاط ┃\n👤 {m.from_user.first_name}\n💰 {fmt(amount)}")
            except: pass
            return
        if len(args)>1 and args[1].isdigit() and int(args[1])!=uid and str(uid) not in data.get("refs",{}):
            data["refs"][str(uid)]=args[1]; data["points"][args[1]] = data["points"].get(args[1],0)+10
            try: bot.send_message(int(args[1]), "🎉 ┃ واحد دخل من دعوتك ! +10 نقاط ┃ 🎉")
            except: pass
        if uid not in data["users"]: data["users"].append(uid); save()
        if uid in data["blocked"]: bot.send_message(m.chat.id,"🚫 ┃ انت محظور ┃ 🚫"); return
        if is_jailed(uid) and uid != OWNER_ID:
            left = jail_remaining(uid); bot.send_message(m.chat.id, PRISON_WELCOME + f"\n\n⛓️ ┃ فاضلك : {left} يوم ┃ ⛓️\n📜 ┃ السبب : {data['jail'][str(uid)]['reason']} ┃", reply_markup=prison_kb(uid)); return
        if uid == OWNER_ID:
            bot.send_message(m.chat.id, f"👑 اهلا يا معلم 👑\n\n📶 {'🟢 شغال' if data['online'] else '🔴 مطفي'}\n🏦 الخزينة : {fmt(total_points())} نقطة\n👥 الناس : {len(data['users'])}\n⛓️ المحبوسين : {len(data['jail'])}\n🛡️ الحارس : {'🟢 شغال' if data.get('guard_on') else '🔴 مطفي'}\n⚠️ تحذيرات : {len(data['guard_log'])}\n🏷️ مزادات شغالة : {len([a for a in data['auctions'].values() if a.get('active')])}", reply_markup=admin_kb()); return
        if not data["online"]: bot.send_message(m.chat.id, off_text()); return
        if not is_sub(uid): bot.send_message(m.chat.id, force_text(), reply_markup=force_kb()); return
        bot.send_message(m.chat.id, WELCOME, reply_markup=user_kb(uid)); return

@bot.callback_query_handler(func=lambda c: True)
def cb(c):
    uid=c.from_user.id; d=c.data
    try:
        if d == "check_sub":
            if is_sub(uid): bot.answer_callback_query(c.id, "✅ تمام اشتركت !", show_alert=True); bot.send_message(c.message.chat.id, WELCOME, reply_markup=user_kb(uid))
            else: bot.answer_callback_query(c.id, "❌ لسه مش اشتركت !", show_alert=True); bot.send_message(c.message.chat.id, force_text(), reply_markup=force_kb())
            return
        if d == "owner": bot.send_message(c.message.chat.id, f"👑 المعلم 👑\n\n🔥 عدي عمرو\n💎 {OWNER_USERNAME}\n📢 {FORCE_LINK}"); return
        if d == "ranks": bot.send_message(c.message.chat.id, RANKS_TEXT + f"\n\n💎 نقاطك : {fmt(pts(uid))}\n🏅 رتبتك : {rank(uid)}"); return
        if uid != OWNER_ID and not is_sub(uid): bot.send_message(c.message.chat.id, force_text(), reply_markup=force_kb()); return
        if is_jailed(uid) and uid != OWNER_ID:
            if d not in ["prison_status","prison_reason","prison_appeal","prison_list","owner"]:
                left = jail_remaining(uid); bot.answer_callback_query(c.id, f"⛓️ انت محبوس ! فاضلك {left} يوم", show_alert=True); bot.send_message(c.message.chat.id, f"⛓️ ┃ انت محبوس ┃ ⛓️\n\n📜 {data['jail'][str(uid)]['reason']}\n⏳ فاضلك : {left} يوم", reply_markup=prison_kb(uid)); return
        if not data["online"] and uid != OWNER_ID: bot.send_message(c.message.chat.id, off_text()); return
        if is_muted(uid) and uid != OWNER_ID and d not in ["owner","prison_status"]:
            bot.send_message(c.message.chat.id, f"🔇 ┃ انت متكتم ┃ 🔇\n⏰ فاضلك {mute_remaining(uid)} دقيقة\n📜 {data['muted'][str(uid)]['reason']}"); return

        # ──── 🛡️ قسم اختراق الحارس ────
        if d == "hack_guard_menu":
            bot.send_message(c.message.chat.id, HACK_TEXT, reply_markup=hack_guard_kb()); return
        if d.startswith("hack_try_"):
            # محاولات اختراق - 5% نجاح فقط
            tries = data["hack_tries"].get(str(uid), 0)
            if tries >= 3:
                bot.send_message(c.message.chat.id, "🚫 ┃ خلصت محاولاتك النهارده ┃\n😈 الحارس قفشك كتير - جرب بكرة"); return
            data["hack_tries"][str(uid)] = tries + 1; save()
            # رسالة تشويق
            bot.send_message(c.message.chat.id, "⏳ ┃ جاري الاختراق ... ┃\n\n💻 جاري اختراق الحارس ...\n🔓 جاري فك التشفير ...\n👀 الحارس بيبص عليك ...")
            time.sleep(1)
            # 5% نجاح
            if random.randint(1, 100) <= 5:
                add_pts(uid, 50000)
                bot.send_message(c.message.chat.id, f"🎉 ┃ نجحت يا هاكر مجنون ! ┃ 🎉\n\n😱 اخترقت الحارس بجد !\n💰 اخدت 50000 نقطة\n👑 بقيت اسطورة الهاكرز\n💎 نقاطك: {fmt(pts(uid))}\n\n🔥 المعلم نفسه مصدوم منك")
                try: bot.send_message(OWNER_ID, f"😱 ┃ واحد اخترق الحارس ونجح ! ┃\n👤 {c.from_user.first_name} - {uid}\n💰 اخد 50000")
                except: pass
                for u in data["users"]:
                    try: bot.send_message(u, f"😱 ┃ واحد اخترق الحارس ونجح ! ┃\n\n👤 {c.from_user.first_name} اخترق الحارس واخد 50000 نقطة\n👑 بقى اسطورة الهاكرز")
                    except: pass
            else:
                harsh_punish_hack(uid, c.message.chat.id, c.from_user.first_name)
            return

        # ──── 🛡️ اعدادات الحارس للمعلم ────
        if uid == OWNER_ID and d == "toggle_guard":
            data["guard_on"] = not data.get("guard_on", True); save()
            bot.send_message(c.message.chat.id, f"🛡️ ┃ الحارس بقى {'🟢 شغال' if data['guard_on'] else '🔴 مطفي'} ┃", reply_markup=admin_kb()); return
        if uid == OWNER_ID and d == "guard_settings":
            gs = data.get("guard_settings", {})
            kb = InlineKeyboardMarkup(row_width=2)
            for key, label in [("anti_bad","🚫 منع الشتيمة"),("anti_link","🔗 منع اللينكات"),("anti_spam","📩 منع السبام"),("anti_caps","🔠 منع الكابس لوك"),("anti_emoji","😂 منع الايموجي الكتير"),("anti_forward","↩️ منع التحويل"),("anti_sticker","🎭 منع استيكر سبام")]:
                kb.add(InlineKeyboardButton(f"{label} : {'🟢' if gs.get(key) else '🔴'}", callback_data=f"toggle_gs_{key}"))
            kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back_home"))
            bot.send_message(c.message.chat.id, "🛡️ ┃ اعدادات الحارس ┃ 🛡️\n\nدوس على اي حماية عشان تشغلها او تطفيها", reply_markup=kb); return
        if uid == OWNER_ID and d.startswith("toggle_gs_"):
            key = d.replace("toggle_gs_","")
            data["guard_settings"][key] = not data["guard_settings"].get(key, True); save()
            bot.send_message(c.message.chat.id, f"✅ ┃ اتغيرت {key} ┃ ✅", reply_markup=admin_kb()); return
        if uid == OWNER_ID and d == "guard_log":
            if not data["guard_log"]: bot.send_message(c.message.chat.id, "✅ ┃ الحارس مامسكش حد لسه ┃ ✅"); return
            txt = "🛡️ ┃ سجل الحارس ┃ 🛡️\n\n"
            for g in data["guard_log"][-20:]:
                txt += f"👤 {g.get('name')} - {g.get('reason')} - تحذير {g.get('warn')}\n"
            bot.send_message(c.message.chat.id, txt, reply_markup=admin_kb()); return
        if uid == OWNER_ID and d == "admin_unwarn":
            data["mode"][str(uid)] = "admin_unwarn_id"; save(); bot.send_message(c.message.chat.id, "⚠️ ┃ فك تحذير حد ┃\n\n✍️ ابعت ID الشخص"); return
        if uid == OWNER_ID and d == "admin_unmute":
            data["mode"][str(uid)] = "admin_unmute_id"; save(); bot.send_message(c.message.chat.id, "🔇 ┃ فك كتم حد ┃\n\n✍️ ابعت ID الشخص"); return

        # ──── 🏷️ مزادات جاهزة ────
        if uid == OWNER_ID and d == "ready_auctions":
            kb = InlineKeyboardMarkup(row_width=1)
            for i, (title, desc, price) in enumerate(READY_AUCTIONS):
                kb.add(InlineKeyboardButton(f"{title} - {fmt(price)}", callback_data=f"ready_start_{i}"))
            kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back_home"))
            bot.send_message(c.message.chat.id, "🏷️ ┃ مزادات جاهزة ┃ 🏷️\n\n👆 دوس على اي واحد عشان تشغله على طول", reply_markup=kb); return
        if uid == OWNER_ID and d.startswith("ready_start_"):
            idx = int(d.replace("ready_start_","")); title, desc, price = READY_AUCTIONS[idx]
            data["auction_id"] += 1; aid = str(data["auction_id"])
            data["auctions"][aid] = {"item": title, "desc": desc, "start_price": price, "top_bid": price, "top_bidder": None, "bids": [], "active": True, "time": time.time(), "end_time": time.time() + 86400}; save()
            kb = InlineKeyboardMarkup(row_width=1); kb.add(InlineKeyboardButton("🏷️ شوف المزاد", callback_data=f"auction_view_{aid}"))
            bot.send_message(c.message.chat.id, f"✅ ┃ اتعمل المزاد ! ┃ ✅\n\n🏷️ ┃ {title} ┃\n📝 ┃ {desc} ┃\n💰 ┃ بداية : {fmt(price)} ┃\n⏰ ┃ هيخلص بعد 24 ساعة ┃", reply_markup=kb)
            for u in data["users"]:
                try: bot.send_message(u, f"🏷️ ┃ مزاد جديد ! ┃ 🏷️\n\n🏷️ {title}\n📝 {desc}\n💰 بداية : {fmt(price)}\n\n👑 ┃ اكتر واحد يزود هيفوز - تقدر تزايد بـ 100 مليار ┃", reply_markup=InlineKeyboardMarkup().add(InlineKeyboardButton("🏷️ ادخل المزاد", callback_data=f"auction_view_{aid}")))
                except: pass
            return

        # ──── رابط نقاط ────
        if uid == OWNER_ID and d == "admin_make_link":
            data["mode"][str(uid)] = "link_choose_amount"; save(); bot.send_message(c.message.chat.id, "🔗 ┃ عمل رابط نقاط ┃ 🔗\n\n💰 ┃ اختار كم نقطة في الرابط ┃", reply_markup=link_amount_kb()); return
        if uid == OWNER_ID and d.startswith("link_amt_"):
            val = d.replace("link_amt_","")
            if val == "max": amount = MAX_LINK_POINTS
            elif val == "custom": data["mode"][str(uid)] = "link_custom_amount"; save(); bot.send_message(c.message.chat.id, "✍️ ┃ اكتب كم نقطة في الرابط ┃"); return
            else: amount = int(val)
            data["temp_target"][str(uid)] = str(amount); data["mode"][str(uid)] = "link_choose_use"; save()
            kb = InlineKeyboardMarkup(row_width=2); kb.add(InlineKeyboardButton("👤 مرة واحدة بس", callback_data="link_use_1"), InlineKeyboardButton("👥 5 مرات", callback_data="link_use_5"), InlineKeyboardButton("👥 10 مرات", callback_data="link_use_10"), InlineKeyboardButton("♾️ مفتوح", callback_data="link_use_0"), InlineKeyboardButton("🔙 رجوع", callback_data="back_home"))
            bot.send_message(c.message.chat.id, f"🔗 ┃ الرابط هيكون فيه {fmt(amount)} نقطة ┃ 🔗\n\n👥 ┃ كم واحد يقدر ياخد منه ؟ ┃", reply_markup=kb); return
        if uid == OWNER_ID and d.startswith("link_use_"):
            amount = int(data["temp_target"].get(str(uid), "0")); max_use = int(d.replace("link_use_","")); code = make_link_code()
            data["links"][code] = {"amount": str(amount), "max_use": max_use, "used": [], "by": str(uid), "time": time.time()}; data["mode"][str(uid)] = ""; save()
            link = f"https://t.me/{bot.get_me().username}?start=LINK_{code}"
            bot.send_message(c.message.chat.id, f"✅ ┃ اتعمل الرابط ! ┃ ✅\n\n💰 ┃ فيه : {fmt(amount)} نقطة ┃\n👥 ┃ يقدر ياخد منه : {'مفتوح' if max_use==0 else str(max_use)} ┃\n\n🔗 ┃ الرابط :\n{link}"); return
        if uid == OWNER_ID and d == "admin_links_list":
            if not data["links"]: bot.send_message(c.message.chat.id, "📋 ┃ مفيش روابط ┃ 📋"); return
            txt = "📋 ┃ روابط النقاط ┃ 📋\n\n"; kb = InlineKeyboardMarkup(row_width=1)
            for code, l in list(data["links"].items()):
                txt += f"🔗 {code} - {fmt(int(l['amount']))} - استخدمه {len(l.get('used',[]))} / {l.get('max_use','-')}\n"
                kb.add(InlineKeyboardButton(f"🗑️ امسح رابط {code} - {fmt(int(l['amount']))}", callback_data=f"del_link_{code}"))
            kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back_home")); bot.send_message(c.message.chat.id, txt, reply_markup=kb); return
        if uid == OWNER_ID and d.startswith("del_link_"):
            code = d.replace("del_link_","")
            if code in data["links"]: del data["links"][code]; save()
            bot.send_message(c.message.chat.id, f"✅ ┃ اتمسح الرابط {code} ┃ ✅", reply_markup=admin_kb()); return

        # ──── 🏷️ المزاد V2 ────
        if d == "auction_list":
            active = {k:v for k,v in data["auctions"].items() if v.get("active")}
            if not active: bot.send_message(c.message.chat.id, "🏷️ ┃ مفيش مزادات شغالة دلوقتي ┃ 🏷️\n\n👑 ┃ استنى المعلم يعمل مزاد جديد ┃"); return
            txt = "╔══════════════════╗\n   🏷️  المزادات  🏷️\n╚══════════════════╝\n\n"; kb = InlineKeyboardMarkup(row_width=1)
            for aid, a in active.items():
                try: leader = bot.get_chat(int(a["top_bidder"])).first_name if a.get("top_bidder") else "مفيش"
                except: leader = a.get("top_bidder","مفيش")
                left_h = int((a.get("end_time", time.time()+86400) - time.time()) // 3600)
                txt += f"🏷️ {a['item']}\n💰 أعلى مزايدة : {fmt(a['top_bid'])} - {leader}\n👥 عدد المزايدين : {len(a.get('bids',[]))}\n⏰ فاضل : {left_h} ساعة\n━━━━━━━━━━\n"
                kb.add(InlineKeyboardButton(f"🏷️ {a['item']} - {fmt(a['top_bid'])}", callback_data=f"auction_view_{aid}"))
            kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back_home")); bot.send_message(c.message.chat.id, txt, reply_markup=kb); return
        if d.startswith("auction_view_"):
            aid = d.replace("auction_view_",""); a = data["auctions"].get(aid)
            if not a or not a.get("active"): bot.send_message(c.message.chat.id, "❌ ┃ المزاد ده اتقفل ┃ ❌"); return
            try: leader = bot.get_chat(int(a["top_bidder"])).first_name if a.get("top_bidder") else "مفيش حد زايد"
            except: leader = "مفيش"
            # التاني
            bids = sorted(a.get("bids",[]), key=lambda x: x["bid"], reverse=True)
            second = "مفيش"
            if len(bids) >= 2:
                try: second = bot.get_chat(int(bids[1]["uid"])).first_name + f" - {fmt(bids[1]['bid'])}"
                except: second = f"{bids[1]['uid']} - {fmt(bids[1]['bid'])}"
            left_h = int((a.get("end_time", time.time()+86400) - time.time()) // 3600)
            bot.send_message(c.message.chat.id, f"🏷️ ┃ {a['item']} ┃ 🏷️\n\n📝 ┃ {a.get('desc','')} ┃\n\n💰 ┃ اعلى مزايدة : {fmt(a['top_bid'])} ┃\n👑 ┃ المتصدر : {leader} ┃\n🥈 ┃ التاني : {second} ┃\n👥 ┃ عدد المزايدين : {len(bids)} ┃\n⏰ ┃ فاضل : {left_h} ساعة ┃\n💎 ┃ نقاطك : {fmt(pts(uid))} ┃\n\n💡 ┃ زايد بأي رقم - حتى 100 مليار - اكتب الرقم اللي يعجبك ┃\n🏳️ ┃ لو انسحبت التاني هياخد المزاد ┃", reply_markup=auction_kb(aid, uid)); return
        if d.startswith("auction_history_"):
            aid = d.replace("auction_history_",""); a = data["auctions"].get(aid)
            if not a: return
            bids = sorted(a.get("bids",[]), key=lambda x: x["bid"], reverse=True)
            if not bids: bot.send_message(c.message.chat.id, "📋 ┃ لسه محدش زايد ┃"); return
            txt = f"📋 ┃ سجل المزايدات - {a['item']} ┃ 📋\n\n"
            for i, b in enumerate(bids[:20]):
                try: name = bot.get_chat(int(b["uid"])).first_name
                except: name = b["uid"]
                medal = "🥇" if i==0 else "🥈" if i==1 else "🥉" if i==2 else f"{i+1} -"
                txt += f"{medal} {name} : {fmt(b['bid'])}\n"
            bot.send_message(c.message.chat.id, txt, reply_markup=auction_kb(aid, uid)); return
        if d.startswith("withdraw_"):
            aid = d.replace("withdraw_",""); a = data["auctions"].get(aid)
            if not a or not a.get("active"): bot.send_message(c.message.chat.id, "❌ المزاد اتقفل"); return
            bids = a.get("bids", [])
            my_bids = [b for b in bids if b["uid"] == str(uid)]
            if not my_bids: bot.send_message(c.message.chat.id, "⚠️ ┃ انت مش مزايد اصلا عشان تنسحب ┃"); return
            # امسح مزايداتي
            a["bids"] = [b for b in bids if b["uid"] != str(uid)]
            # لو كنت المتصدر - التاني يبقى متصدر
            if a.get("top_bidder") == str(uid):
                if a["bids"]:
                    new_top = max(a["bids"], key=lambda x: x["bid"])
                    a["top_bid"] = new_top["bid"]; a["top_bidder"] = new_top["uid"]
                    try: new_name = bot.get_chat(int(new_top["uid"])).first_name
                    except: new_name = new_top["uid"]
                    bot.send_message(c.message.chat.id, f"🏳️ ┃ انسحبت من المزاد ┃\n\n🏷️ {a['item']}\n👑 المتصدر الجديد : {new_name} - {fmt(new_top['bid'])}\n\n💡 التاني اخد مكانك تلقائي")
                    try: bot.send_message(int(new_top["uid"]), f"🎉 ┃ بقيت المتصدر ! ┃ 🎉\n\n🏷️ {a['item']}\n👑 المتصدر انسحب وانت بقيت الاول بـ {fmt(new_top['bid'])}")
                    except: pass
                else:
                    a["top_bid"] = a["start_price"]; a["top_bidder"] = None
                    bot.send_message(c.message.chat.id, f"🏳️ ┃ انسحبت من المزاد ┃\n\n🏷️ {a['item']}\n💰 رجع للبداية : {fmt(a['start_price'])}")
            else:
                bot.send_message(c.message.chat.id, f"🏳️ ┃ انسحبت من المزاد ┃\n\n🏷️ {a['item']}")
            save()
            # عقاب خفيف للانسحاب - عشان محدش يهزر
            add_pts(uid, -10)
            bot.send_message(c.message.chat.id, "➖ خصمت منك 10 نقاط عقاب انسحاب")
            return
        if d.startswith("bid_"):
            parts = d.split("_"); aid = parts[1]; inc = int(parts[2]); a = data["auctions"].get(aid)
            if not a or not a.get("active"): bot.send_message(c.message.chat.id, "❌ ┃ المزاد اتقفل ┃"); return
            new_bid = int(a["top_bid"]) + inc
            if pts(uid) < new_bid:
                bot.send_message(c.message.chat.id, f"❌ ┃ نقاطك مش كفاية ┃ ❌\n💎 ┃ نقاطك : {fmt(pts(uid))} ┃\n💰 ┃ محتاج : {fmt(new_bid)} ┃\n\n💡 اشحن نقاط من المتجر او من الهدية اليومية"); return
            # سجل المزايدة - مش بنخصم دلوقتي - بنخصم لما يفوز بس
            a["top_bid"] = new_bid; a["top_bidder"] = str(uid); a["bids"] = a.get("bids", []); a["bids"].append({"uid": str(uid), "bid": new_bid, "time": time.time()}); save()
            bot.send_message(c.message.chat.id, f"✅ ┃ زايدت ! ┃ ✅\n\n🏷️ ┃ {a['item']} ┃\n💰 ┃ مزايدتك : {fmt(new_bid)} ┃\n👑 ┃ انت المتصدر دلوقتي ┃\n💡 ┃ مش هنخصم منك دلوقتي - هنخصم لما تفوز بس ┃", reply_markup=auction_kb(aid, uid))
            try: bot.send_message(OWNER_ID, f"🏷️ ┃ حد زايد في المزاد ┃\n👤 {c.from_user.first_name}\n🏷️ {a['item']}\n💰 {fmt(new_bid)}")
            except: pass
            return
        if d.startswith("bid_custom_"):
            aid = d.replace("bid_custom_",""); data["mode"][str(uid)] = f"bid_custom_{aid}"; save(); bot.send_message(c.message.chat.id, "✍️ ┃ اكتب المزايدة بتاعتك بأي رقم ┃\n\n💡 تقدر تكتب 100000000000 او 5000000000 او اي رقم\n💡 لازم تكون اكبر من اعلى مزايدة\n\nمثال: اكتب 100000000000"); return
        if uid == OWNER_ID and d == "admin_make_auction":
            data["mode"][str(uid)] = "auction_item"; save(); bot.send_message(c.message.chat.id, "🏷️ ┃ اعمل مزاد جديد ┃ 🏷️\n\n✍️ ┃ ابعت اسم الحاجة اللي هتتباع ┃"); return
        if uid == OWNER_ID and d == "admin_auction_manage":
            if not data["auctions"]: bot.send_message(c.message.chat.id, "🏷️ ┃ مفيش مزادات ┃"); return
            txt = "🏷️ ┃ ادارة المزاد ┃ 🏷️\n\n"; kb = InlineKeyboardMarkup(row_width=1)
            for aid, a in list(data["auctions"].items()):
                status = "🟢 شغال" if a.get("active") else "🔴 مقفول"; txt += f"{aid} - {a['item']} - {status} - أعلى : {fmt(a['top_bid'])}\n"
                if a.get("active"):
                    kb.add(InlineKeyboardButton(f"🏆 انهي واعلن فائز - {a['item']}", callback_data=f"auction_end_{aid}")); kb.add(InlineKeyboardButton(f"🗑️ امسح - {a['item']}", callback_data=f"auction_del_{aid}"))
            kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back_home")); bot.send_message(c.message.chat.id, txt, reply_markup=kb); return
        if uid == OWNER_ID and d.startswith("auction_end_"):
            aid = d.replace("auction_end_",""); a = data["auctions"].get(aid)
            if not a: return
            a["active"] = False; save()
            if a.get("top_bidder"):
                winner = int(a["top_bidder"]); win_bid = int(a["top_bid"])
                # لو الفائز مش معاه نقاط - التاني ياخد
                if pts(winner) < win_bid:
                    bids = sorted(a.get("bids",[]), key=lambda x: x["bid"], reverse=True)
                    found = False
                    for b in bids[1:]:
                        if pts(int(b["uid"])) >= int(b["bid"]):
                            winner = int(b["uid"]); win_bid = int(b["bid"]); found = True; break
                    if not found:
                        bot.send_message(c.message.chat.id, "❌ ┃ محدش معاه نقاط كفاية - المزاد اتلغى ┃", reply_markup=admin_kb()); return
                add_pts(winner, -win_bid)
                try: winner_name = bot.get_chat(winner).first_name
                except: winner_name = winner
                bot.send_message(c.message.chat.id, f"🏆 ┃ المزاد اتقفل ! ┃ 🏆\n\n🏷️ ┃ {a['item']} ┃\n👑 ┃ الفائز : {winner_name} ┃\n💰 ┃ بـ {fmt(win_bid)} نقطة ┃\n💎 ┃ نقاطه بعد الخصم : {fmt(pts(winner))} ┃", reply_markup=admin_kb())
                try: bot.send_message(winner, f"🎉 ┃ مبروك ! كسبت المزاد ┃ 🎉\n\n🏷️ ┃ {a['item']} ┃\n💰 ┃ بـ {fmt(win_bid)} نقطة ┃\n👑 ┃ كلم المعلم عشان تستلم ┃")
                except: pass
                for u in data["users"]:
                    if str(u) != str(winner):
                        try: bot.send_message(u, f"🏆 ┃ المزاد اتقفل ┃ 🏆\n\n🏷️ {a['item']}\n👑 فاز بيه : {winner_name} بـ {fmt(win_bid)}")
                        except: pass
            else: bot.send_message(c.message.chat.id, f"❌ ┃ المزاد اتقفل ومحدش زايد ┃", reply_markup=admin_kb())
            return
        if uid == OWNER_ID and d.startswith("auction_del_"):
            aid = d.replace("auction_del_","")
            if aid in data["auctions"]: del data["auctions"][aid]; save()
            bot.send_message(c.message.chat.id, "✅ ┃ اتمسح المزاد ┃ ✅", reply_markup=admin_kb()); return

        # ──── خدمات المعلم ────
        if uid == OWNER_ID and d in ["admin_add","admin_rem","admin_set","admin_check_pts","admin_gift_one","admin_give_vip","admin_add_custom"]:
            if d == "admin_add": data["mode"][str(uid)] = "admin_add_id"; save(); bot.send_message(c.message.chat.id, "💰 ┃ زود نقاط ┃ 💰\n\n✍️ ┃ ابعت ID الشخص ┃"); return
            if d == "admin_rem": data["mode"][str(uid)] = "admin_rem_id"; save(); bot.send_message(c.message.chat.id, "➖ ┃ انقص نقاط ┃ ➖\n\n✍️ ┃ ابعت ID الشخص ┃"); return
            if d == "admin_set": data["mode"][str(uid)] = "admin_set_id"; save(); bot.send_message(c.message.chat.id, "🎯 ┃ اظبط نقاط ┃ 🎯\n\n✍️ ┃ ابعت ID الشخص ┃"); return
            if d == "admin_check_pts": data["mode"][str(uid)] = "admin_check_pts"; save(); bot.send_message(c.message.chat.id, "👁️ ┃ شوف نقاط حد ┃ 👁️\n\n✍️ ┃ ابعت ID الشخص ┃"); return
            if d == "admin_gift_one": data["mode"][str(uid)] = "admin_gift_id"; save(); bot.send_message(c.message.chat.id, "🎁 ┃ هدية لشخص ┃ 🎁\n\n✍️ ┃ ابعت ID الشخص ┃"); return
            if d == "admin_give_vip": data["mode"][str(uid)] = "admin_vip_id"; save(); bot.send_message(c.message.chat.id, "👑 ┃ ادي VIP ┃ 👑\n\n✍️ ┃ ابعت ID الشخص ┃"); return
            if d == "admin_add_custom": data["mode"][str(uid)] = "admin_add_amount"; save(); bot.send_message(c.message.chat.id, "✍️ ┃ اكتب الرقم اللي عايز تزوده ┃"); return
        if uid == OWNER_ID and d.startswith("quick_add_"):
            target = data["temp_target"].get(str(uid))
            if not target: bot.send_message(c.message.chat.id, "⚠️ دوس زود نقاط الاول وابعت ID"); return
            amount = MAX_LINK_POINTS if d == "quick_add_max" else int(d.replace("quick_add_","")); add_pts(int(target), amount)
            try: bot.send_message(int(target), f"🎁 ┃ المعلم زودلك +{fmt(amount)} نقطة ┃ 🎁\n💎 ┃ نقاطك : {fmt(pts(int(target)))} ┃\n🏅 ┃ رتبتك : {rank(int(target))} ┃")
            except: pass
            bot.send_message(c.message.chat.id, f"✅ ┃ زودت +{fmt(amount)} لـ {target} ┃\n💎 ┃ نقاطه : {fmt(pts(int(target)))} ┃\n🏅 ┃ رتبته : {rank(int(target))} ┃", reply_markup=points_admin_kb()); return
        if uid == OWNER_ID and d == "admin_reset_all":
            kb = InlineKeyboardMarkup(row_width=2); kb.add(InlineKeyboardButton("✅ ايوه صفر الكل", callback_data="confirm_reset_all"), InlineKeyboardButton("❌ لا", callback_data="back_home")); bot.send_message(c.message.chat.id, f"⚠️ ┃ هتصفر نقاط الكل ؟ ┃ ⚠️\n\n🏦 ┃ اجمالي : {fmt(total_points())} ┃\n👥 ┃ الناس : {len(data['users'])} ┃", reply_markup=kb); return
        if uid == OWNER_ID and d == "confirm_reset_all": data["points"] = {}; save(); bot.send_message(c.message.chat.id, "🔥 ┃ صفرت نقاط الكل ┃ 🔥", reply_markup=admin_kb()); return

        if d == "vault_menu": bot.send_message(c.message.chat.id, f"🏦 خزينة النقاط 🏦\n\n💰 جوها نقاط كل الناس\n👥 الناس : {len(data['users'])}\n💎 اجمالي النقاط : {fmt(total_points())}\n🏆 اغنى واحد : {fmt(max(data['points'].values()) if data['points'] else 0)}\n\n🔐 مقفولة بقفل\n💡 تلميح : كلمة السر سهلة جدا 😈\n", reply_markup=vault_kb()); return
        if d == "vault_peek": bot.send_message(c.message.chat.id, f"👀 ┃ بتبص من بره ؟ ┃ 👀\n\n🏦 ┃ الخزينة مليانة ┃\n💰 ┃ اجمالي : {fmt(total_points())} نقطة ┃\n👥 ┃ نقاط {len(data['users'])} شخص جوها ┃\n\n😈 ┃ جرب تفتحها .. لو تعرف ┃", reply_markup=vault_kb()); return
        if d == "vault_open":
            if uid == OWNER_ID: bot.send_message(c.message.chat.id, f"👑 ┃ اهلا يا معلم .. الخزينة اتفتحت ┃ 👑\n\n💰 ┃ اجمالي : {fmt(total_points())} نقطة ┃", reply_markup=vault_open_kb()); return
            data["mode"][str(uid)] = "vault_password"; save(); bot.send_message(c.message.chat.id, "🏦 ┃ الخزينة مقفولة ┃ 🏦\n\n🔐 ┃ اكتب كلمة السر ┃\n\n💡 ┃ تلميح : 123 ┃\n✨ ┃ لو عرفتها .. هتاخد مفاجأة كبيرة 😈"); return
        if d == "vault_menu_admin" and uid == OWNER_ID: bot.send_message(c.message.chat.id, f"🏦 ┃ خزينة المعلم ┃ 🏦\n\n💰 اجمالي : {fmt(total_points())}\n👥 الناس : {len(data['users'])}\n👀 اللي حاولوا : {data.get('vault_opens',0)}", reply_markup=vault_open_kb()); return
        if d == "vault_total" and uid == OWNER_ID: bot.send_message(c.message.chat.id, f"💰 ┃ اجمالي النقاط : {fmt(total_points())} ┃ 💰\n👥 ┃ من {len(data['users'])} شخص ┃", reply_markup=vault_open_kb()); return
        if d == "vault_all" and uid == OWNER_ID:
            s = sorted(data["points"].items(), key=lambda x: x[1], reverse=True); txt = "🏦 ┃ نقاط كل الناس ┃ 🏦\n\n"
            for u,p in s[:30]:
                try: name = bot.get_chat(int(u)).first_name
                except: name = u
                txt += f"• {name} - {fmt(p)}\n"
            bot.send_message(c.message.chat.id, txt, reply_markup=vault_open_kb()); return
        if d == "vault_top5" and uid == OWNER_ID:
            s = sorted(data["points"].items(), key=lambda x: x[1], reverse=True)[:5]; txt = "🏆 ┃ اغنى 5 ┃ 🏆\n\n"
            for i,(u,p) in enumerate(s):
                try: name = bot.get_chat(int(u)).first_name
                except: name = u
                txt += f"{i+1} - {name} - {fmt(p)}\n"
            bot.send_message(c.message.chat.id, txt, reply_markup=vault_open_kb()); return

        if d == "prison_list":
            if uid != OWNER_ID: bot.send_message(c.message.chat.id, "✅ ┃ السجن فاضي ┃ ✅"); return
            if not data["jail"]: bot.send_message(c.message.chat.id, "✅ ┃ السجن فاضي ┃ ✅"); return
            txt = "⛓️ سجن المعلم ⛓️\n\n"
            for u, info in data["jail"].items():
                try: name = bot.get_chat(int(u)).first_name
                except: name = u
                txt += f"⛓️ {name}\n   ID : {u}\n   {info['reason']}\n   فاضله {jail_remaining(int(u))} يوم\n\n"
            kb = InlineKeyboardMarkup(row_width=1)
            for u in list(data["jail"].keys()):
                try: name = bot.get_chat(int(u)).first_name
                except: name = u
                kb.add(InlineKeyboardButton(f"🔓 فك حبس {name}", callback_data=f"unjail_{u}"))
            kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back_home")); bot.send_message(c.message.chat.id, txt, reply_markup=kb); return
        if d == "prison_status":
            if is_jailed(uid): bot.send_message(c.message.chat.id, f"⛓️ ┃ انت محبوس ┃ ⛓️\n\n📜 {data['jail'][str(uid)]['reason']}\n⏳ فاضلك : {jail_remaining(uid)} يوم", reply_markup=prison_kb(uid))
            else: bot.send_message(c.message.chat.id, "✅ انت مش محبوس", reply_markup=user_kb(uid))
            return
        if d == "prison_reason":
            if is_jailed(uid): bot.send_message(c.message.chat.id, f"📜 ┃ اتحبست ليه ؟ ┃\n\n{data['jail'][str(uid)]['reason']}", reply_markup=prison_kb(uid))
            return
        if d == "prison_appeal":
            name = c.from_user.first_name; bot.send_message(OWNER_ID, f"🙏 ┃ طلب عفو ┃ 🙏\n\n👤 {name}\n🆔 {uid}"); bot.send_message(c.message.chat.id, "🙏 ┃ بعت طلب عفو للمعلم ┃ 🙏", reply_markup=prison_kb(uid)); return
        if d.startswith("unjail_") and uid == OWNER_ID:
            target = d.split("_")[1]
            if target in data["jail"]: del data["jail"][target]; save()
            try: bot.send_message(int(target), "🎉 ┃ المعلم فك حبسك ! انت حر دلوقتي ┃ 🎉")
            except: pass
            bot.send_message(c.message.chat.id, f"✅ ┃ فكيت حبس {target} ┃ ✅", reply_markup=admin_kb()); return
        if uid == OWNER_ID:
            if d == "turn_off": data["online"]=False; save(); bot.send_message(c.message.chat.id, "🔴 ┃ البوت اتطفى ┃ 🔴", reply_markup=admin_kb()); return
            if d == "turn_on": data["online"]=True; save(); bot.send_message(c.message.chat.id, "🟢 ┃ البوت اشتغل ┃ 🟢", reply_markup=admin_kb()); return
            if d == "change_off_msg": data["mode"][str(uid)]="change_off"; save(); bot.send_message(c.message.chat.id, f"📝 ┃ رسالة الطفي ┃\n{data.get('off_msg','')}\n\n✍️ ┃ ابعت الجديدة ┃"); return
            if d == "show_off_msg": bot.send_message(c.message.chat.id, f"👀 ┃ رسالة الطفي ┃\n{data.get('off_msg','')}", reply_markup=admin_kb()); return
            if d == "broadcast_btn": data["mode"][str(uid)]="broadcast"; save(); bot.send_message(c.message.chat.id, "📢 ┃ ابعت رسالة الاذاعة ┃ 📢"); return
            if d == "gift_all":
                for u in data["users"]:
                    try: add_pts(u,20); bot.send_message(u,"🎁 ┃ المعلم بعتلك +20 نقطة ┃ 🎁")
                    except: pass
                bot.send_message(c.message.chat.id,"✅ ┃ اتبعتت للكل ┃ ✅", reply_markup=admin_kb()); return
            if d == "blocked_list": bot.send_message(c.message.chat.id,"✅ مفيش حد محظور" if not data["blocked"] else "🚫 المحظورين", reply_markup=admin_kb()); return
            if d == "stats": bot.send_message(c.message.chat.id,f"📊 ┃ احصائيات ┃ 📊\n\n👥 الناس : {len(data['users'])}\n💰 اجمالي : {fmt(total_points())}\n⛓️ المحبوسين : {len(data['jail'])}\n👀 حاولوا يفتحوا الخزينة : {data.get('vault_opens',0)}\n👑 VIP : {len(data['vip'])}\n🔗 روابط : {len(data['links'])}\n🏷️ مزادات : {len(data['auctions'])}\n🛡️ الحارس مسك : {len(data['guard_log'])} واحد\n⚠️ تحذيرات : {sum(data['warns'].values())}\n💻 محاولات اختراق : {sum(data['hack_tries'].values())}", reply_markup=admin_kb()); return

        if d=="back_home":
            if uid==OWNER_ID: bot.send_message(c.message.chat.id,"👑 لوحة المعلم", reply_markup=admin_kb())
            else: bot.send_message(c.message.chat.id, WELCOME, reply_markup=user_kb(uid))
            return
        elif d=="my_points": bot.send_message(c.message.chat.id, f"💎 نقاطك 💎\n\n💎 نقطك : {fmt(pts(uid))}\n🏅 رتبتك : {rank(uid)}\n⚠️ تحذيراتك : {data['warns'].get(str(uid),0)} / 5\n💻 محاولات اختراقك : {data['hack_tries'].get(str(uid),0)} / 3\n🏦 خزينة الكل : {fmt(total_points())}")
        elif d=="invite": bot.send_message(c.message.chat.id,f"🎁 ┃ لينك دعوتك ┃ 🎁\n\nhttps://t.me/{bot.get_me().username}?start={uid}\n\n💎 ┃ كل واحد يدخل منك +10 ┃")
        elif d=="daily":
            today=str(date.today())
            if data["last_daily"].get(str(uid))==today: bot.send_message(c.message.chat.id,"⏳ ┃ اخدت هديتك خلاص ┃ ⏳")
            else:
                data["last_daily"][str(uid)]=today; streak = data["streak"].get(str(uid),0)+1; data["streak"][str(uid)]=streak; bonus = 20 + (streak*2); add_pts(uid,bonus); bot.send_message(c.message.chat.id,f"🎁 ┃ +{bonus} نقطة ┃ 🎁\n🔥 ┃ سلسلتك : {streak} يوم ┃\n💎 ┃ نقطك : {fmt(pts(uid))} ┃")
        elif d=="streak": bot.send_message(c.message.chat.id, f"🔥 ┃ سلسلتك ┃ 🔥\n\n🔥 ┃ {data['streak'].get(str(uid),0)} يوم متتالي ┃")
        elif d=="spin":
            today=str(date.today())
            if data["last_spin"].get(str(uid))==today: bot.send_message(c.message.chat.id,"🎰 ┃ ليك لفة واحدة في اليوم ┃ 🎰")
            else: data["last_spin"][str(uid)]=today; win=random.choice([5,10,10,20,20,30,50,100,0]); add_pts(uid,win); bot.send_message(c.message.chat.id,f"🎰 ┃ كسبت {win} نقطة ! ┃ 🎰\n💎 ┃ نقطك : {fmt(pts(uid))} ┃")
        elif d=="luck": bot.send_message(c.message.chat.id, f"🎲 ┃ حظك اليوم ┃ 🎲\n\n{random.choice(['🔥 يومك جامد النهارده - هتكسب كتير','💎 في مفاجأة مستنياك النهارده','😈 اوعى تفتح الخزينة النهارده','👑 المعلم راضي عنك النهارده','🎲 حظك 100% - جرب عجلة الحظ','💰 فلوس جاية في الطريق'])}")
        elif d=="coin":
            res = random.choice(["ملك 👑","كتابة ✍️"]); win = random.choice([5,10]); add_pts(uid, win); bot.send_message(c.message.chat.id, f"🪙 ┃ طلع : {res} ┃ 🪙\n\n🎁 ┃ +{win} نقطة ┃")
        elif d=="quiz":
            q, opts, correct = random.choice(QUIZ_Q); kb = InlineKeyboardMarkup(row_width=1)
            for i, o in enumerate(opts): kb.add(InlineKeyboardButton(f"{o}", callback_data=f"quiz_ans_{QUIZ_Q.index((q,opts,correct))}_{i}"))
            bot.send_message(c.message.chat.id, f"❓ ┃ سؤال وجواب ┃ ❓\n\n{q}\n\n💎 ┃ لو جاوبت صح +15 ┃", reply_markup=kb)
        elif d.startswith("quiz_ans_"):
            parts = d.split("_"); qi = int(parts[2]); ai = int(parts[3]); q, opts, correct = QUIZ_Q[qi]
            if ai == correct: add_pts(uid, 15); bot.send_message(c.message.chat.id, f"✅ ┃ صح ! +15 نقطة ┃ ✅\n💎 ┃ نقطك : {fmt(pts(uid))} ┃")
            else: bot.send_message(c.message.chat.id, f"❌ ┃ غلط ! الاجابة : {opts[correct]} ┃ ❌")
        elif d=="top":
            s=sorted(data["points"].items(), key=lambda x: x[1], reverse=True)[:10]; txt="🏆 لوحة الشرف 🏆\n\n"
            for i,(u,p) in enumerate(s):
                try: name=bot.get_chat(int(u)).first_name
                except: name=u
                medal = "🥇" if i==0 else "🥈" if i==1 else "🥉" if i==2 else f"{i+1} -"; txt+=f"{medal} {name} : {fmt(p)} - {rank(int(u))}\n"
            txt+=f"\n🏦 ┃ اجمالي الخزينة : {fmt(total_points())} ┃"; bot.send_message(c.message.chat.id, txt)
        elif d=="how_send": bot.send_message(c.message.chat.id,"💬 ┃ ابعت اي حاجة هنا .. هتوصل للمعلم فورا ┃ 💬")
        elif d=="shop":
            kb=InlineKeyboardMarkup(row_width=1); kb.add(InlineKeyboardButton("👑 ┃ لقب VIP - 100 نقطة ┃ 👑", callback_data="buy_vip"), InlineKeyboardButton("📌 ┃ تثبيت - 50 ┃ 📌", callback_data="buy_pin"), InlineKeyboardButton("🎲 ┃ لفة اضافية - 30 ┃ 🎲", callback_data="buy_spin")); bot.send_message(c.message.chat.id, f"🛒 ┃ متجر المعلم ┃ 🛒\n💎 ┃ نقطك : {fmt(pts(uid))} ┃", reply_markup=kb)
        elif d=="buy_vip":
            if pts(uid)>=100: add_pts(uid,-100); data["vip"].append(uid); save(); bot.send_message(c.message.chat.id,"👑 ┃ مبروك بقيت VIP ! ┃ 👑")
            else: bot.send_message(c.message.chat.id,"❌ ┃ محتاج 100 نقطة ┃ ❌")
        elif d=="buy_pin":
            if pts(uid)>=50: add_pts(uid,-50); bot.send_message(c.message.chat.id,"📌 ┃ ابعت رسالتك ┃ 📌")
            else: bot.send_message(c.message.chat.id,"❌ ┃ محتاج 50 نقطة ┃ ❌")
        elif d=="buy_spin":
            if pts(uid)>=30: add_pts(uid,-30); data["last_spin"].pop(str(uid), None); save(); bot.send_message(c.message.chat.id,"🎰 ┃ اشتريت لفة اضافية ! دوس عجلة الحظ تاني ┃ 🎰")
            else: bot.send_message(c.message.chat.id,"❌ ┃ محتاج 30 نقطة ┃ ❌")
        elif d.startswith("block_"):
            t=int(d.split("_")[1])
            if t not in data["blocked"]: data["blocked"].append(t); save()
            bot.send_message(c.message.chat.id,f"🚫 تم حظر {t}")
        elif d.startswith("unblock_"):
            t=int(d.split("_")[1])
            if t in data["blocked"]: data["blocked"].remove(t); save()
            bot.send_message(c.message.chat.id,f"✅ تم فك حظر {t}")
        elif d in ["download_menu","music_menu","decode_menu","short_menu","deco_menu","ai_menu"]: data["mode"][str(uid)] = d.replace("_menu",""); save(); bot.send_message(c.message.chat.id, "💬 ┃ ابعت اللينك / النص هنا ┃ 💬")
        else: bot.send_message(c.message.chat.id, "💬 ┃ ابعت اي حاجة هنا ┃ 💬")
    except Exception as e:
        print("خطأ:", e)
        try: bot.send_message(c.message.chat.id, WELCOME, reply_markup=user_kb(uid))
        except: pass

@bot.message_handler(content_types=['text','photo','voice','video','sticker','document','audio','animation','video_note'])
def direct(m):
    uid=m.from_user.id
    if uid in data["blocked"]: return
    txt=m.text or ""; mode=data["mode"].get(str(uid),"")

    # ──── 🛡️ الحارس يشتغل على اي رسالة ────
    if uid != OWNER_ID and not txt.startswith("/"):
        if is_muted(uid):
            bot.send_message(m.chat.id, f"🔇 ┃ انت متكتم ┃ 🔇\n⏰ فاضلك {mute_remaining(uid)} دقيقة\n📜 {data['muted'][str(uid)]['reason']}"); return
        if is_jailed(uid):
            bot.send_message(m.chat.id, f"⛓️ ┃ انت محبوس ┃ ⛓️\n\n📜 {data['jail'][str(uid)]['reason']}\n⏳ فاضلك : {jail_remaining(uid)} يوم", reply_markup=prison_kb(uid)); return
        if mode not in ["vault_password","broadcast","change_off"] and not mode.startswith("bid_custom_") and not mode.startswith("admin_") and not mode.startswith("auction_") and not mode.startswith("link_"):
            res = guard_check(uid, txt, m)
            if res:
                kind, detail = res
                mapping = {"bad_word": f"شتيمة: {detail}", "link": "بعت لينك ممنوع", "spam": "سبام - رسايل كتير ورا بعض", "repeat": "تكرار نفس الرسالة", "caps": "كابس لوك", "emoji": "ايموجي كتير", "mention": "منشن كتير", "long": "رسالة طويلة جدا", "sticker_spam": "استيكر سبام", "forward": "تحويل رسايل ممنوع"}
                punish(uid, mapping.get(kind, kind), m.chat.id, m.from_user.first_name)
                return

    if is_jailed(uid) and uid != OWNER_ID:
        bot.send_message(m.chat.id, f"⛓️ ┃ انت محبوس ┃ ⛓️\n\n📜 {data['jail'][str(uid)]['reason']}\n⏳ فاضلك : {jail_remaining(uid)} يوم", reply_markup=prison_kb(uid)); return
    if is_muted(uid) and uid != OWNER_ID:
        bot.send_message(m.chat.id, f"🔇 ┃ انت متكتم ┃ 🔇\n⏰ فاضلك {mute_remaining(uid)} دقيقة"); return

    if uid==OWNER_ID and m.content_type=='text':
        if mode == "admin_unwarn_id":
            try: tid = int(txt.strip()); data["warns"][str(tid)] = 0; data["mode"][str(uid)] = ""; save(); bot.send_message(m.chat.id, f"✅ ┃ فكيت تحذيرات {tid} ┃ ✅", reply_markup=admin_kb()); return
            except: bot.send_message(m.chat.id, "⚠️ ابعت ID صح"); return
        if mode == "admin_unmute_id":
            try: tid = int(txt.strip())
            except: bot.send_message(m.chat.id, "⚠️ ابعت ID صح"); return
            if str(tid) in data["muted"]: del data["muted"][str(tid)]; save()
            data["mode"][str(uid)] = ""; save(); bot.send_message(m.chat.id, f"✅ ┃ فكيت كتم {tid} ┃ ✅", reply_markup=admin_kb()); return
        if mode == "link_custom_amount":
            try:
                amount = int(txt.strip())
                if amount <= 0 or amount > MAX_LINK_POINTS: bot.send_message(m.chat.id, f"⚠️ ┃ الرقم لازم بين 1 و {fmt(MAX_LINK_POINTS)} ┃"); return
                data["temp_target"][str(uid)] = str(amount); data["mode"][str(uid)] = "link_choose_use"; save()
                kb = InlineKeyboardMarkup(row_width=2); kb.add(InlineKeyboardButton("👤 مرة واحدة", callback_data="link_use_1"), InlineKeyboardButton("👥 5 مرات", callback_data="link_use_5"), InlineKeyboardButton("👥 10 مرات", callback_data="link_use_10"), InlineKeyboardButton("♾️ مفتوح", callback_data="link_use_0"))
                bot.send_message(m.chat.id, f"🔗 ┃ الرابط هيكون فيه {fmt(amount)} ┃\n\n👥 ┃ كم واحد يقدر ياخد منه ؟ ┃", reply_markup=kb); return
            except: bot.send_message(m.chat.id, "⚠️ ┃ ابعت رقم صح ┃"); return
        if mode == "auction_item": data["temp_target"][str(uid)] = txt.strip(); data["mode"][str(uid)] = "auction_desc"; save(); bot.send_message(m.chat.id, "✍️ ┃ ابعت وصف الحاجة ┃"); return
        if mode == "auction_desc": item = data["temp_target"].get(str(uid), "مزاد"); data["temp_target"][str(uid)+"_desc"] = txt.strip(); data["mode"][str(uid)] = "auction_price"; save(); bot.send_message(m.chat.id, "💰 ┃ ابعت سعر البداية - تقدر تكتب 100000000000 ┃"); return
        if mode == "auction_price":
            try:
                price = int(txt.strip()); item = data["temp_target"].get(str(uid), "مزاد"); desc = data["temp_target"].get(str(uid)+"_desc", "")
                data["auction_id"] += 1; aid = str(data["auction_id"]); data["auctions"][aid] = {"item": item, "desc": desc, "start_price": price, "top_bid": price, "top_bidder": None, "bids": [], "active": True, "time": time.time(), "end_time": time.time() + 86400}; data["mode"][str(uid)] = ""; save()
                kb = InlineKeyboardMarkup(row_width=1); kb.add(InlineKeyboardButton("🏷️ شوف المزاد", callback_data=f"auction_view_{aid}")); bot.send_message(m.chat.id, f"✅ ┃ اتعمل المزاد ! ┃ ✅\n\n🏷️ ┃ {item} ┃\n📝 ┃ {desc} ┃\n💰 ┃ بداية : {fmt(price)} ┃", reply_markup=kb)
                for u in data["users"]:
                    try: bot.send_message(u, f"🏷️ ┃ مزاد جديد ! ┃ 🏷️\n\n🏷️ {item}\n📝 {desc}\n💰 بداية : {fmt(price)}\n\n👑 ┃ اكتر واحد يزود هيفوز ┃", reply_markup=InlineKeyboardMarkup().add(InlineKeyboardButton("🏷️ ادخل المزاد", callback_data=f"auction_view_{aid}")))
                    except: pass
                return
            except: bot.send_message(m.chat.id, "⚠️ ┃ ابعت رقم صح ┃"); return
        if mode.startswith("bid_custom_"):
            aid = mode.replace("bid_custom_","")
            try:
                bid = int(txt.strip()); a = data["auctions"].get(aid)
                if not a or not a.get("active"): bot.send_message(m.chat.id, "❌ المزاد اتقفل"); data["mode"][str(uid)]=""; save(); return
                if bid <= int(a["top_bid"]): bot.send_message(m.chat.id, f"❌ ┃ لازم تزود اكتر من {fmt(a['top_bid'])} ┃\n💡 اكتب رقم اكبر - مثلا {fmt(int(a['top_bid'])+1000)}"); return
                if bid > MAX_LINK_POINTS: bot.send_message(m.chat.id, f"❌ ┃ الرقم كبير اوي - اخرك {fmt(MAX_LINK_POINTS)} ┃"); return
                if pts(uid) < bid: bot.send_message(m.chat.id, f"❌ ┃ نقاطك مش كفاية ┃\n💎 {fmt(pts(uid))}\n💰 محتاج {fmt(bid)}"); return
                a["top_bid"] = bid; a["top_bidder"] = str(uid); a["bids"].append({"uid": str(uid), "bid": bid, "time": time.time()}); save(); data["mode"][str(uid)]=""; save(); bot.send_message(m.chat.id, f"✅ ┃ زايدت بـ {fmt(bid)} ! ┃ ✅\n👑 ┃ انت المتصدر ┃\n💡 مش هنخصم دلوقتي - هنخصم لما تفوز بس", reply_markup=auction_kb(aid, uid)); return
            except: bot.send_message(m.chat.id, "⚠️ ┃ ابعت رقم صح - مثال 100000000000 ┃"); return
        if mode == "admin_add_id":
            try: tid = int(txt.strip()); data["temp_target"][str(uid)] = tid; data["mode"][str(uid)] = "admin_add_amount"; save()
            except: bot.send_message(m.chat.id, "⚠️ ┃ ابعت ID صح ┃"); return
            try: name = bot.get_chat(tid).first_name
            except: name = tid
            bot.send_message(m.chat.id, f"💰 ┃ هتزود لـ {name} ┃ 💰\n🆔 ┃ {tid} ┃\n💎 ┃ نقاطه : {fmt(pts(tid))} ┃\n\n✍️ ┃ ابعت الرقم ┃", reply_markup=points_admin_kb()); return
        if mode == "admin_add_amount":
            try: amount = int(txt.strip()); tid = int(data["temp_target"].get(str(uid), 0)); add_pts(tid, amount); data["mode"][str(uid)] = ""; save(); bot.send_message(m.chat.id, f"✅ ┃ زودت +{fmt(amount)} لـ {tid} ┃ ✅\n💎 ┃ نقاطه : {fmt(pts(tid))} ┃\n🏅 ┃ رتبته : {rank(tid)} ┃", reply_markup=admin_kb())
            except: bot.send_message(m.chat.id, "⚠️ ┃ ابعت رقم صح ┃"); return
            try: bot.send_message(tid, f"🎁 ┃ المعلم زودلك +{fmt(amount)} نقطة ┃ 🎁\n💎 ┃ نقاطك : {fmt(pts(tid))} ┃\n🏅 ┃ رتبتك : {rank(tid)} ┃")
            except: pass
            return
        if mode == "admin_rem_id":
            try: tid = int(txt.strip()); data["temp_target"][str(uid)] = tid; data["mode"][str(uid)] = "admin_rem_amount"; save(); bot.send_message(m.chat.id, f"➖ ┃ هتنقص من {tid} ┃ ➖\n💎 ┃ نقاطه : {fmt(pts(tid))} ┃\n\n✍️ ┃ ابعت الرقم ┃"); return
            except: bot.send_message(m.chat.id, "⚠️ ┃ ابعت ID صح ┃"); return
        if mode == "admin_rem_amount":
            try: amount = int(txt.strip()); tid = int(data["temp_target"].get(str(uid), 0)); add_pts(tid, -amount); data["mode"][str(uid)] = ""; save(); bot.send_message(m.chat.id, f"✅ ┃ نقصت -{fmt(amount)} من {tid} ┃ ✅\n💎 ┃ نقاطه : {fmt(pts(tid))} ┃", reply_markup=admin_kb())
            except: bot.send_message(m.chat.id, "⚠️ ┃ ابعت رقم صح ┃"); return
            try: bot.send_message(tid, f"➖ ┃ المعلم نقص منك {fmt(amount)} ┃\n💎 ┃ نقاطك : {fmt(pts(tid))} ┃")
            except: pass
            return
        if mode == "admin_set_id":
            try: tid = int(txt.strip()); data["temp_target"][str(uid)] = tid; data["mode"][str(uid)] = "admin_set_amount"; save(); bot.send_message(m.chat.id, f"🎯 ┃ هتظبط نقاط {tid} ┃ 🎯\n💎 ┃ نقاطه : {fmt(pts(tid))} ┃\n\n✍️ ┃ ابعت الرقم الجديد ┃"); return
            except: bot.send_message(m.chat.id, "⚠️ ┃ ابعت ID صح ┃"); return
        if mode == "admin_set_amount":
            try: amount = int(txt.strip()); tid = int(data["temp_target"].get(str(uid), 0)); set_pts(tid, amount); data["mode"][str(uid)] = ""; save(); bot.send_message(m.chat.id, f"✅ ┃ ظبطت نقاط {tid} على {fmt(amount)} ┃ ✅", reply_markup=admin_kb())
            except: bot.send_message(m.chat.id, "⚠️ ┃ ابعت رقم صح ┃"); return
            try: bot.send_message(tid, f"🎯 ┃ المعلم ظبط نقاطك على {fmt(amount)} ┃")
            except: pass
            return
        if mode == "admin_check_pts":
            try: tid = int(txt.strip()); data["mode"][str(uid)] = ""; save()
            except: bot.send_message(m.chat.id, "⚠️ ┃ ابعت ID صح ┃"); return
            try: name = bot.get_chat(tid).first_name
            except: name = tid
            bot.send_message(m.chat.id, f"👁️ ┃ نقاط {name} ┃ 👁️\n\n🆔 ┃ {tid} ┃\n💎 ┃ نقاطه : {fmt(pts(tid))} ┃\n🏅 ┃ رتبته : {rank(tid)} ┃\n⚠️ ┃ تحذيراته : {data['warns'].get(str(tid),0)} ┃", reply_markup=admin_kb()); return
        if mode == "admin_gift_id":
            try: tid = int(txt.strip()); data["temp_target"][str(uid)] = tid; data["mode"][str(uid)] = "admin_gift_amount"; save(); bot.send_message(m.chat.id, f"🎁 ┃ هتبعت هدية لـ {tid} ┃ 🎁\n\n✍️ ┃ ابعت الرقم ┃"); return
            except: bot.send_message(m.chat.id, "⚠️ ┃ ابعت ID صح ┃"); return
        if mode == "admin_gift_amount":
            try: amount = int(txt.strip()); tid = int(data["temp_target"].get(str(uid), 0)); add_pts(tid, amount); data["mode"][str(uid)] = ""; save(); bot.send_message(m.chat.id, f"✅ ┃ بعت هدية +{fmt(amount)} لـ {tid} ┃ ✅", reply_markup=admin_kb())
            except: bot.send_message(m.chat.id, "⚠️ ┃ ابعت رقم صح ┃"); return
            try: bot.send_message(tid, f"🎁 ┃ المعلم بعتلك هدية +{fmt(amount)} نقطة ┃ 🎁\n💎 ┃ نقاطك : {fmt(pts(tid))} ┃")
            except: pass
            return
        if mode == "admin_vip_id":
            try: tid = int(txt.strip()); data["mode"][str(uid)] = ""; save()
            except: bot.send_message(m.chat.id, "⚠️ ┃ ابعت ID صح ┃"); return
            if tid not in data["vip"]: data["vip"].append(tid); save()
            bot.send_message(m.chat.id, f"👑 ┃ اديت VIP لـ {tid} ┃ 👑", reply_markup=admin_kb())
            try: bot.send_message(tid, "👑 ┃ المعلم اداك VIP ┃ 👑")
            except: pass
            return
        if mode=="change_off": data["off_msg"]=txt.strip(); data["mode"][str(uid)]=""; save(); bot.send_message(m.chat.id, f"✅ ┃ اتغيرت رسالة الطفي ┃ ✅\n\n📝 {txt}", reply_markup=admin_kb()); return
        if mode=="broadcast":
            data["mode"][str(uid)]=""; save(); c=0
            for u in data["users"]:
                try: bot.send_message(u, f"📢 ┃ رسالة من المعلم 👑 ┃ 📢\n\n{txt}"); c+=1
                except: pass
            bot.send_message(m.chat.id, f"✅ ┃ اتبعتت لـ {c} ┃ ✅", reply_markup=admin_kb()); return
        if m.reply_to_message:
            orig=str(m.reply_to_message.message_id)
            if orig in data["map"]:
                target=data["map"][orig]
                try:
                    if m.content_type=='text': bot.send_message(target,f"👑 ┃ رد المعلم ┃ 👑\n\n{m.text}")
                    else: bot.send_message(target,"👑 ┃ المعلم بعتلك رسالة ┃ 👑"); bot.copy_message(target,m.chat.id,m.message_id)
                    bot.reply_to(m,"✅ تم ارسال ردك")
                except: bot.reply_to(m,"❌ مش عارف ابعتله")
                return
            else: bot.reply_to(m,"⚠️ اعمل Reply"); return
        else:
            if m.text and m.text.startswith("/"): return
            bot.reply_to(m,"💬 اعمل Reply عشان ترد", reply_markup=admin_kb()); return

    if m.content_type=='text' and mode.startswith("bid_custom_") and uid != OWNER_ID:
        aid = mode.replace("bid_custom_","")
        try:
            bid = int(txt.strip()); a = data["auctions"].get(aid)
            if not a or not a.get("active"): bot.send_message(m.chat.id, "❌ المزاد اتقفل"); data["mode"][str(uid)]=""; save(); return
            if bid <= int(a["top_bid"]): bot.send_message(m.chat.id, f"❌ ┃ لازم تزود اكتر من {fmt(a['top_bid'])} ┃\n💡 اكتب رقم اكبر - مثلا {fmt(int(a['top_bid'])+1000)}"); return
            if bid > MAX_LINK_POINTS: bot.send_message(m.chat.id, f"❌ ┃ الرقم كبير اوي - اخرك {fmt(MAX_LINK_POINTS)} ┃"); return
            if pts(uid) < bid: bot.send_message(m.chat.id, f"❌ ┃ نقاطك مش كفاية ┃\n💎 {fmt(pts(uid))}\n💰 محتاج {fmt(bid)}"); return
            a["top_bid"] = bid; a["top_bidder"] = str(uid); a["bids"].append({"uid": str(uid), "bid": bid, "time": time.time()}); save(); data["mode"][str(uid)]=""; save(); bot.send_message(m.chat.id, f"✅ ┃ زايدت بـ {fmt(bid)} ! ┃ ✅\n👑 ┃ انت المتصدر ┃", reply_markup=auction_kb(aid, uid)); return
        except: bot.send_message(m.chat.id, "⚠️ ┃ ابعت رقم صح - مثال 100000000000 ┃"); return

    if m.content_type=='text' and mode=="vault_password":
        data["mode"][str(uid)]=""; save(); data["vault_opens"] = data.get("vault_opens",0)+1; save()
        if txt.strip() == VAULT_PASSWORD:
            jail_user(uid, reason="فتح خزينة النقاط من غير إذن المعلم"); name = m.from_user.first_name
            bot.send_message(OWNER_ID, f"🚨 ┃ حرامي اتقفش ! ┃ 🚨\n\n👤 {name}\n🆔 {uid}\n\n🏦 ┃ فتح الخزينة بكلمة السر 123 ┃\n⛓️ ┃ اتحبس سنة سجن تلقائي ┃")
            bot.send_message(m.chat.id, f"😈 اتقفشت !\n\n🏦 فتحت الخزينة بكلمة السر 123\n💰 الخزينة كان فيها {fmt(total_points())} نقطة\n\n⛓️ اتحكم عليك بسنة سجن\n⏳ فاضلك : 365 يوم\n\n😈 المعلم عملها فيك .. مفاجأة\n", reply_markup=prison_kb(uid))
            data["vault_logs"].append({"uid": uid, "name": name, "time": time.time()}); save(); return
        else: bot.send_message(m.chat.id, f"❌ ┃ كلمة السر غلط ┃ ❌\n\n🔐 ┃ حاول تاني ┃", reply_markup=vault_kb()); return

    if not data["online"]: bot.send_message(m.chat.id, off_text()); return
    if uid != OWNER_ID and not is_sub(uid): bot.send_message(m.chat.id, force_text(), reply_markup=force_kb()); return

    if m.content_type=='text':
        if mode=="download" or mode=="decode":
            if is_video_link(txt): download_video(txt, m.chat.id); data["mode"][str(uid)]=""; save(); return
            elif mode=="decode": bot.send_message(m.chat.id, f"🔓 ┃ فك التشفير ┃ 🔓\n\n{decode_link(txt)}"); data["mode"][str(uid)]=""; save(); return
        if mode=="music": bot.send_message(m.chat.id, "🎵 ┃ بدور عليها .. ┃ 🎵"); data["mode"][str(uid)]=""; save(); return
        if mode=="short" and "http" in txt:
            try: r = requests.get(f"https://is.gd/create.php?format=simple&url={txt}", timeout=10); bot.send_message(m.chat.id, f"🔗 ┃ المختصر ┃ 🔗\n\n{r.text.strip()}")
            except: bot.send_message(m.chat.id, "❌ مش عارف اختصره")
            data["mode"][str(uid)]=""; save(); return
        if mode=="deco": w=txt.strip(); bot.send_message(m.chat.id, f"✨ ┃ زخرفتك ┃ ✨\n\n1 - «{w}» 👑\n2 - ★彡[{w}]彡★\n3 - ꧁༒☬{w}☬༒꧂\n4 - ╔═ {w} ═╗\n5 - •°• {w} •°•"); return
        if mode=="ai": bot.send_message(m.chat.id, "🤖 ┃ سؤالك حلو .. ابعته للمعلم وهو هيرد ┃ 🤖"); data["mode"][str(uid)]=""; save(); return
        if is_video_link(txt): download_video(txt, m.chat.id); return

    now=time.time()
    if now - data["last_msg"].get(str(uid),0) < 1.2: return
    data["last_msg"][str(uid)]=now; save()
    name=m.from_user.first_name; username="@"+m.from_user.username if m.from_user.username else "مفيش يوزر"
    head=f"📩 ┃ رسالة جديدة ┃ 📩\n\n👤 {name}\n🆔 {uid}\n🔗 {username}\n💎 {fmt(pts(uid))} نقطة | {rank(uid)}\n⚠️ تحذيرات: {data['warns'].get(str(uid),0)}\n━━━━━━━━━━\n↩️ ┃ اعمل Reply عشان ترد ┃"
    bot.send_message(OWNER_ID, head); sent=bot.copy_message(OWNER_ID, m.chat.id, m.message_id); data["map"][str(sent.message_id)]=uid; save()
    kb=InlineKeyboardMarkup(row_width=2); kb.add(InlineKeyboardButton("🚫 ┃ بلوك ┃", callback_data=f"block_{uid}"), InlineKeyboardButton("✅ ┃ فك بلوك ┃", callback_data=f"unblock_{uid}"))
    bot.send_message(OWNER_ID,"👆 ┃ رسالته ┃", reply_markup=kb); bot.send_message(m.chat.id,"✅ ┃ وصلت للمعلم 👑 ┃ ✅")

print("👑 بوت المعلم V3 - الحارس المجنون + مزاد حقيقي")
try: bot.remove_webhook(); time.sleep(1)
except: pass
bot.infinity_polling(skip_pending=True, timeout=20)
