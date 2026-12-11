# ╔══════════════════════════════════════════╗
#   👑 بـوت الـمـعـلـم V5 - الـحـارس الـمـلـك 👑
#   🛡️ حـمـايـة عـلـى الـكـل مـعـادا الـتـنـزيـل + 🏦 خـزيـنـة جـديـدة + 👑 مـلـك الـحـارس
# ╚══════════════════════════════════════════╝
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import json, os, time, random, re, requests, threading, string
from datetime import date
from flask import Flask

app = Flask(__name__)
@app.route('/')
def home(): return "👑 بوت المعلم V5 شغال 🔥"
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

# ──── 🛡️ الحارس على الكل معادا التنزيل ────
# دي بس الاقسام اللي الحارس مش بيشتغل فيها
SAFE_MODES = ["download", "music", "decode", "short"]
# اي حاجة تانية - المزاد - الخزينة - الزخرفة - المتجر - كلم المعلم - الحارس شغال فيها

BAD_WORDS = ["كسم","متناك","شرموط","خول","عرص","زبي","كس","نيك","متناكة","يابن الكلب","يا كلب","يا حيوان","احا","خنزير","قحبة","زانية","كسمك","يا وسخ","يا زبالة","يا حمار","غبي","متخلف","ابن كلب","ابن وسخة","يا معرص","شرموطه","fuck","shit","bitch","asshole","bastard","whore","dick","pussy","كس امك","كسم امك","يابن الوسخة","يابن الحرام","يا عرص","يا خول","يا شرموط","يا متناك","كلب","حمار","حيوان","زبالة","وسخ","قذر","معفن","اهبل","عبيط","متخلف","مجنون"]
BAD_LINKS = ["t.me/","telegram.me/","bit.ly"]
DOWNLOAD_LINKS = ["tiktok.com","vt.tiktok.com","youtube.com","youtu.be","instagram.com","facebook.com","fb.watch","twitter.com","x.com"]

MAX_LINK_POINTS = 11000000000000000000000
SPAM_LIMIT = 4
HACK_SUCCESS = 40  # نسبة نجاح الاختراق 40%
KING_DURATION = 3600  # ملك الحارس لمدة ساعة

if os.path.exists("data.json"):
    data = json.load(open("data.json"))
else:
    data = {"users": [], "blocked": [], "last_msg": {}, "map": {}, "online": True, "off_msg": "المعلم اوفلاين دلوقتي", "points": {}, "refs": {}, "last_daily": {}, "last_spin": {}, "vip": [], "mode": {}, "jail": {}, "vault_logs": [], "vault_opens": 0, "streak": {}, "temp_target": {}, "links": {}, "auctions": {}, "auction_id": 0, "warns": {}, "muted": {}, "spam": {}, "guard_log": [], "guard_on": True, "hack_tries": {}, "last_text": {}, "guard_settings": {"anti_bad": True, "anti_link": True, "anti_spam": True, "anti_caps": True, "anti_emoji": True, "anti_forward": True, "anti_sticker": True}, "download_mode_until": {}, "hack_king": {}, "vault": {"level": 1, "balance": 0, "last_interest": 0, "locked": False, "lock_by_guard": False, "wrong_tries": {}, "keys": {}}, "vault_level": 1}

for k in ["jail","vault_logs","streak","temp_target","links","auctions","warns","muted","spam","guard_log","hack_tries","last_text","guard_settings","download_mode_until","hack_king"]:
    if k not in data: data[k] = {}
if "vault" not in data or not isinstance(data.get("vault"), dict):
    data["vault"] = {"level": 1, "balance": 0, "last_interest": time.time(), "locked": False, "lock_by_guard": False, "wrong_tries": {}, "keys": {}}
if "vault_opens" not in data: data["vault_opens"] = 0
if "auction_id" not in data: data["auction_id"] = 0
if "guard_on" not in data: data["guard_on"] = True

# ──── 🏦 مستويات الخزينة ────
VAULT_LEVELS = [
    {"name": "🥉 خزينة برونز", "min": 0, "interest": 10, "prize": 1000},
    {"name": "🥈 خزينة فضة", "min": 100000, "interest": 50, "prize": 5000},
    {"name": "🥇 خزينة ذهب", "min": 1000000, "interest": 200, "prize": 20000},
    {"name": "💎 خزينة الماس", "min": 10000000, "interest": 1000, "prize": 100000},
]
VAULT_PASSWORD = "123"
JAIL_DAYS = 365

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
    ("🔑 مفتاح الخزينة الذهبي", "افتح الخزينة الذهبية مرة", 10000),
    ("👑 ملك الحارس لمدة ساعة", "اخترق الحارس وابقى ملكه", 20000),
]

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

# ──── 👑 هل ده ملك الحارس ؟ ────
def is_hack_king(uid):
    k = data.get("hack_king", {}).get(str(uid))
    if not k: return False
    if time.time() > k["until"]:
        del data["hack_king"][str(uid)]; save(); return False
    return True
def hack_king_left(uid):
    k = data.get("hack_king", {}).get(str(uid))
    if not k: return 0
    return max(0, int((k["until"] - time.time()) // 60))

# ──── 🏦 الخزينة الجديدة ────
def vault_level_info():
    total = total_points()
    lvl = 0
    for i, l in enumerate(VAULT_LEVELS):
        if total >= l["min"]: lvl = i
    return lvl, VAULT_LEVELS[lvl]
def vault_add_interest():
    v = data["vault"]
    now = time.time()
    # كل ساعة الخزينة بتزيد
    if now - v.get("last_interest", 0) >= 3600:
        lvl, info = vault_level_info()
        v["balance"] = v.get("balance", 0) + info["interest"]
        v["last_interest"] = now; v["level"] = lvl; save()
def vault_text():
    vault_add_interest()
    lvl, info = vault_level_info()
    v = data["vault"]
    locked = "🔒 مقفولة بالحارس" if v.get("locked") else "🔓 مفتوحة"
    return f"""╔══════════════════════╗
   🏦  خزينة المعلم  🏦
╚══════════════════════╝

{info['name']}
💰 رصيد الخزينة: {fmt(v.get('balance',0))} نقطة
💎 اجمالي نقاط الناس: {fmt(total_points())}
📈 فايدة كل ساعة: +{fmt(info['interest'])}
🎁 جايزة الفتح: {fmt(info['prize'])}
🔐 الحالة: {locked}
🛡️ الحارس: {'🟢 بيحرسها' if data.get('guard_on') else '🔴 نايم'}
👥 الناس: {len(data['users'])}

💡 لو فتحتها صح هتاخد الجايزة
😈 لو غلطت 3 مرات الحارس هيحبسك
"""

def is_safe_mode(uid):
    mode = data["mode"].get(str(uid), "")
    if not mode: return False
    for s in SAFE_MODES:
        if mode.startswith(s): return True
    until = data.get("download_mode_until", {}).get(str(uid), 0)
    if time.time() < until: return True
    return False
def is_download_link(text):
    if not text: return False
    low = text.lower()
    return any(x in low for x in DOWNLOAD_LINKS)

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

# ──── 🛡️ الحارس V5 - على الكل معادا التنزيل ────
def guard_check(uid, text, msg):
    if uid == OWNER_ID: return None
    # 👑 ملك الحارس مش بيتعاقب - هو اللي بيحكم
    if is_hack_king(uid): return None
    if not data.get("guard_on", True): return None
    # 🔥 التنزيل بس اللي آمن
    if is_safe_mode(uid): return None
    if is_download_link(text): return None
    gs = data.get("guard_settings", {})
    # الحارس بيحمي كل الاقسام - حتى المزاد والخزينة والزخرفة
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
            if l in low and "yuoe80" not in low and not is_download_link(text):
                return ("link", l)
    if gs.get("anti_spam"):
        now = time.time(); lst = data["spam"].get(str(uid), []); lst = [t for t in lst if now - t < 10]; lst.append(now); data["spam"][str(uid)] = lst; save()
        if len(lst) >= SPAM_LIMIT: return ("spam", "سبام")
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

def punish(uid, reason, chat_id, name=""):
    warns = data["warns"].get(str(uid), 0) + 1
    data["warns"][str(uid)] = warns; save()
    data["guard_log"].append({"uid": uid, "name": name, "reason": reason, "warn": warns, "time": time.time()}); save()
    if warns == 1:
        bot.send_message(chat_id, f"⚠️ ┃ تحذير 1 / 5 ┃ ⚠️\n\n👤 {name}\n📜 السبب: {reason}\n\n💡 الحارس شايفك في كل الاقسام")
    elif warns == 2:
        add_pts(uid, -100)
        bot.send_message(chat_id, f"⚠️ ┃ تحذير 2 / 5 ┃ ⚠️\n\n👤 {name}\n📜 {reason}\n➖ خصمت منك 100 نقطة\n💎 نقاطك: {fmt(pts(uid))}")
    elif warns == 3:
        add_pts(uid, -500)
        data["muted"][str(uid)] = {"until": time.time() + 7200, "reason": reason}; save()
        bot.send_message(chat_id, f"🔇 ┃ اتكتمت ساعتين + خصم 500 ┃ 🔇\n\n👤 {name}\n📜 {reason}")
    elif warns == 4:
        add_pts(uid, -5000)
        jail_user(uid, reason=f"الحارس حبسك - {reason}")
        bot.send_message(chat_id, f"⛓️ ┃ اتحبست سنة + خصم 5000 ┃ ⛓️\n\n👤 {name}\n📜 {reason}")
    else:
        set_pts(uid, 0)
        if uid not in data["blocked"]: data["blocked"].append(uid); save()
        bot.send_message(chat_id, f"🚫 ┃ اتحظرت نهائي + صفرت نقاطك ┃ 🚫\n\n👤 {name}\n📜 {reason} - 5 تحذيرات")
    try: bot.send_message(OWNER_ID, f"🛡️ ┃ الحارس عاقب واحد ┃\n👤 {name} - {uid}\n📜 {reason}\n⚠️ تحذير {warns} / 5")
    except: pass

def harsh_punish_hack(uid, chat_id, name):
    add_pts(uid, -10000)
    data["muted"][str(uid)] = {"until": time.time() + 86400, "reason": "حاول يخترق الحارس"}; save()
    jail_user(uid, reason="حاول يخترق الحارس - عقاب صعب")
    data["warns"][str(uid)] = 4; save()
    bot.send_message(chat_id, f"🚨 اتقفشت يا هاكر ! 🚨\n\n😈 الحارس كان مستنيك !\n\n👤 {name}\n📜 حاولت تخترق الحارس\n\n💀 العقاب:\n➖ خصم 10000 نقطة\n🔇 كتم 24 ساعة\n⛓️ سجن سنة\n📢 فضيحة في القناة\n\n💎 نقاطك: {fmt(pts(uid))}")
    try:
        bot.send_message(OWNER_ID, f"🚨 ┃ واحد حاول يخترق الحارس واتقفش ! ┃\n👤 {name} - {uid}")
        for u in data["users"]:
            try: bot.send_message(u, f"🚨 ┃ واحد اتقفش بيحاول يخترق الحارس 😂 ┃\n\n👤 {name}\n💀 اتخصم منه 10000 واتحبس سنة")
            except: pass
    except: pass

# ──── 👑 ملك الحارس - لما ينجح في الاختراق ────
def become_hack_king(uid, chat_id, name):
    vault_add_interest()
    lvl, info = vault_level_info()
    prize = 50000 + info["prize"]  # 50000 + جايزة الخزينة
    add_pts(uid, prize)
    data["hack_king"][str(uid)] = {"until": time.time() + KING_DURATION, "start": time.time(), "prize": prize}; save()
    # الحارس بيفتح الخزينة للملك مرة
    data["vault"]["keys"][str(uid)] = 1; save()
    bot.send_message(chat_id, f"""╔══════════════════════╗
   👑  بقيت ملك الحارس !  👑
╚══════════════════════╝

😱 اخترقت الحارس بجد ! نسبة نجاحك 40% ونجحت !

👤 {name}
⏰ ملك لمدة: 60 دقيقة
💰 جايزتك: {fmt(prize)} نقطة
    - 50000 من الاختراق
    - {fmt(info['prize'])} من الخزينة
🔑 معاك مفتاح الخزينة - تقدر تفتحها مرة

👑 تقدر تتحكم في الحارس:
🛡️ تطفي وتشغل الحارس
📜 تغير قوانينه
🔇 تكتم اي حد
🔓 تفك حبس حد
🏦 تفتح الخزينة وتسحب منها

💎 نقاطك: {fmt(pts(uid))}

🔥 المعلم نفسه مصدوم منك
""")
    try:
        bot.send_message(OWNER_ID, f"👑 ┃ واحد بقى ملك الحارس ! ┃\n👤 {name} - {uid}\n💰 اخد {fmt(prize)}\n⏰ ملك لمدة ساعة")
        for u in data["users"]:
            if str(u) != str(uid):
                try: bot.send_message(u, f"👑 ┃ واحد بقى ملك الحارس ! ┃\n\n👤 {name} اخترق الحارس ونجح\n💰 اخد {fmt(prize)} نقطة\n⏰ هيبقى ملك لمدة ساعة\n\n😈 الحارس بقى تحت امره")
                except: pass
    except: pass

def hack_king_kb():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("🛡️ طفي / شغل الحارس", callback_data="king_toggle_guard"),
        InlineKeyboardButton("🔇 اكتم حد", callback_data="king_mute"),
        InlineKeyboardButton("🔓 فك حبس حد", callback_data="king_unjail"),
        InlineKeyboardButton("🏦 افتح الخزينة واسحب", callback_data="king_vault"),
        InlineKeyboardButton("⚠️ صفر تحذيراتي", callback_data="king_clear_warns"),
        InlineKeyboardButton("💰 خد جايزة تانية", callback_data="king_bonus"),
        InlineKeyboardButton("👑 لوحة الملك", callback_data="king_panel"),
        InlineKeyboardButton("🔙 رجوع", callback_data="back_home"),
    )
    return kb

def off_text(): return f"🔴 البوت مطفي 🔴\n\n{data.get('off_msg','')}\n\n👑 المعلم : عدي عمرو\n📢 @yuoe80"

def user_kb(uid):
    kb = InlineKeyboardMarkup(row_width=2)
    # لو ملك الحارس - زرار ملك ظاهر
    if is_hack_king(uid):
        kb.add(InlineKeyboardButton(f"👑 ┃ انت ملك الحارس - فاضل {hack_king_left(uid)} دقيقة ┃ 👑", callback_data="king_panel"))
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
    kb.add(InlineKeyboardButton("🔓 ┃ افتح الخزينة ┃ 🔓", callback_data="vault_open"), InlineKeyboardButton("👀 ┃ شوف الخزينة من بره ┃ 👀", callback_data="vault_peek"), InlineKeyboardButton("🔑 ┃ اشتري مفتاح الخزينة - 5000 ┃ 🔑", callback_data="vault_buy_key"), InlineKeyboardButton("🏦 ┃ مستوى الخزينة ┃ 🏦", callback_data="vault_level"), InlineKeyboardButton("🔙 ┃ رجوع ┃ 🔙", callback_data="back_home"))
    return kb
def vault_open_kb():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(InlineKeyboardButton("💰 ┃ اجمالي النقاط ┃ 💰", callback_data="vault_total"), InlineKeyboardButton("👥 ┃ نقاط كل الناس ┃ 👥", callback_data="vault_all"), InlineKeyboardButton("🏆 ┃ اغنى 5 ┃ 🏆", callback_data="vault_top5"), InlineKeyboardButton("💰 ┃ اسحب جايزة الخزينة ┃ 💰", callback_data="vault_claim"), InlineKeyboardButton("🔒 ┃ اقفل الخزينة ┃ 🔒", callback_data="back_home"))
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
        InlineKeyboardButton("👑 ┃ ملك الحارس الحالي ┃ 👑", callback_data="king_info"),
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
        InlineKeyboardButton("💰 حاول تسرق الخزينة", callback_data="hack_try_steal"),
        InlineKeyboardButton("👑 حاول تبقى ملك الحارس", callback_data="hack_try_admin"),
        InlineKeyboardButton("🔙 رجوع", callback_data="back_home"),
    )
    return kb

WELCOME = "╔══════════════════════╗\n   👑  مملكة المعلم V5  👑\n╚══════════════════════╝\n\n🔥  المعلم : عدي عمرو\n💎  اليوزر : @adi_amr\n📢  القناة : @yuoe80\n\n━━━━━━━━━━━━━━━━━━━━\n💬  كلم المعلم مباشر\n📥  نزل اي فيديو - حتى المشفر\n🏷️  مزاد حقيقي - زايد بأي رقم\n🛡️  الحارس بيحمي كل الاقسام\n🏦  الخزينة بتزيد كل ساعة\n👑  اخترق الحارس وابقى ملكه ساعة\n━━━━━━━━━━━━━━━━━━━━\n"
PRISON_WELCOME = "╔══════════════════════╗\n   ⛓️  سجن المعلم  ⛓️\n╚══════════════════════╝\n\n😂  انت اتقفشت !\n━━━━━━━━━━━━━━━━━━━━\n"
RANKS_TEXT = "🏅 رتب المملكة 🏅\n\n👤 عضو جديد - 0\n👤 عضو نشط - 10\n⭐ نشط - 50\n🔥 مميز - 100\n💎 VIP - 200\n👑 أسطورة - 500\n👑 أسطورة الأساطير - 1,000\n🏅 بطل المملكة - 5,000\n⭐ أسطورة - 10,000\n💎 أسطورة ذهبية - 100,000\n👑 ملك الملوك - 10,000,000\n🏆 مليونير - 100,000,000\n💎 ملياردير المملكة - 1,000,000,000\n👑 إمبراطور - 1,000,000,000,000\n🔥 إمبراطور الكون - 1,000,000,000,000,000\n💎 ملك المجرة - 1,000,000,000,000,000,000\n🌌 إله الكون - 1,000,000,000,000,000,000,000\n👑👑 إله المملكة الأعظم - 11,000,000,000,000,000,000,000\n"
HACK_TEXT = """🛡️ قسم اختراق الحارس 🛡️

😈 فاكر نفسك هاكر ؟

نسبة النجاح دلوقتي 40% !

🎁 لو نجحت - هتبقى ملك الحارس لمدة ساعة:
💰 50000 نقطة + جايزة الخزينة
🔑 مفتاح الخزينة
👑 تتحكم في الحارس كله
🛡️ تطفي وتشغل الحارس
🔇 تكتم اي حد
🔓 تفك حبس حد
🏦 تفتح الخزينة وتسحب منها

💀 لو فشلت - 60% :
➖ خصم 10000 نقطة
🔇 كتم 24 ساعة
⛓️ سجن سنة
📢 فضيحة في القناة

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
    except Exception as e:
        print(e)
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
        if is_jailed(uid) and uid != OWNER_ID and not is_hack_king(uid):
            left = jail_remaining(uid); bot.send_message(m.chat.id, PRISON_WELCOME + f"\n\n⛓️ ┃ فاضلك : {left} يوم ┃ ⛓️\n📜 ┃ السبب : {data['jail'][str(uid)]['reason']} ┃", reply_markup=prison_kb(uid)); return
        if uid == OWNER_ID:
            king_txt = "مفيش ملك"
            for ku, k in data.get("hack_king", {}).items():
                try: king_txt = bot.get_chat(int(ku)).first_name + f" - فاضل {hack_king_left(int(ku))} د"
                except: king_txt = ku
            bot.send_message(m.chat.id, f"👑 اهلا يا معلم 👑\n\n📶 {'🟢 شغال' if data['online'] else '🔴 مطفي'}\n🏦 الخزينة : {fmt(total_points())} نقطة\n👥 الناس : {len(data['users'])}\n⛓️ المحبوسين : {len(data['jail'])}\n🛡️ الحارس : {'🟢 شغال' if data.get('guard_on') else '🔴 مطفي'}\n👑 ملك الحارس: {king_txt}\n⚠️ تحذيرات : {len(data['guard_log'])}", reply_markup=admin_kb()); return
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
        if is_jailed(uid) and uid != OWNER_ID and not is_hack_king(uid):
            if d not in ["prison_status","prison_reason","prison_appeal","prison_list","owner"]:
                left = jail_remaining(uid); bot.answer_callback_query(c.id, f"⛓️ انت محبوس ! فاضلك {left} يوم", show_alert=True); bot.send_message(c.message.chat.id, f"⛓️ ┃ انت محبوس ┃ ⛓️\n\n📜 {data['jail'][str(uid)]['reason']}\n⏳ فاضلك : {left} يوم", reply_markup=prison_kb(uid)); return
        if not data["online"] and uid != OWNER_ID: bot.send_message(c.message.chat.id, off_text()); return
        if is_muted(uid) and uid != OWNER_ID and not is_hack_king(uid) and d not in ["owner","prison_status"]:
            bot.send_message(c.message.chat.id, f"🔇 ┃ انت متكتم ┃ 🔇\n⏰ فاضلك {mute_remaining(uid)} دقيقة\n📜 {data['muted'][str(uid)]['reason']}"); return

        # ──── 👑 ملك الحارس ────
        if d == "king_panel":
            if not is_hack_king(uid) and uid != OWNER_ID:
                bot.send_message(c.message.chat.id, "❌ ┃ انت مش ملك الحارس ┃\n\n🛡️ اخترق الحارس الاول عشان تبقى ملكه"); return
            bot.send_message(c.message.chat.id, f"👑 ┃ لوحة ملك الحارس ┃ 👑\n\n⏰ فاضلك: {hack_king_left(uid) if uid != OWNER_ID else 'مالك'} دقيقة\n💎 نقاطك: {fmt(pts(uid))}\n🛡️ الحارس: {'🟢 شغال' if data.get('guard_on') else '🔴 مطفي'}\n🏦 الخزينة: {fmt(data['vault'].get('balance',0))}\n\n👑 انت الملك - اتحكم في كل حاجة", reply_markup=hack_king_kb()); return
        if d == "king_info":
            if not data.get("hack_king"): bot.send_message(c.message.chat.id, "👑 ┃ مفيش ملك للحارس دلوقتي ┃"); return
            txt = "👑 ┃ ملك الحارس ┃ 👑\n\n"
            for ku, k in data["hack_king"].items():
                try: name = bot.get_chat(int(ku)).first_name
                except: name = ku
                txt += f"👑 {name} - فاضل {hack_king_left(int(ku))} دقيقة\n"
            bot.send_message(c.message.chat.id, txt, reply_markup=admin_kb()); return
        if d == "king_toggle_guard" and (is_hack_king(uid) or uid == OWNER_ID):
            data["guard_on"] = not data.get("guard_on", True); save()
            bot.send_message(c.message.chat.id, f"👑 ┃ الملك غير الحارس ┃\n\n🛡️ الحارس بقى {'🟢 شغال' if data['guard_on'] else '🔴 مطفي'}", reply_markup=hack_king_kb()); return
        if d == "king_mute" and (is_hack_king(uid) or uid == OWNER_ID):
            data["mode"][str(uid)] = "king_mute_id"; save(); bot.send_message(c.message.chat.id, "👑 ┃ الملك هيكتم حد ┃\n\n✍️ ابعت ID الشخص اللي هتكتمه"); return
        if d == "king_unjail" and (is_hack_king(uid) or uid == OWNER_ID):
            if not data["jail"]: bot.send_message(c.message.chat.id, "✅ السجن فاضي"); return
            kb = InlineKeyboardMarkup(row_width=1)
            for u in list(data["jail"].keys()):
                try: name = bot.get_chat(int(u)).first_name
                except: name = u
                kb.add(InlineKeyboardButton(f"🔓 فك حبس {name}", callback_data=f"king_unjail_{u}"))
            bot.send_message(c.message.chat.id, "👑 ┃ اختار مين هتفك حبسه ┃", reply_markup=kb); return
        if d.startswith("king_unjail_") and (is_hack_king(uid) or uid == OWNER_ID):
            target = d.split("_")[2]
            if target in data["jail"]: del data["jail"][target]; save()
            try: bot.send_message(int(target), "👑 ┃ ملك الحارس فك حبسك ! ┃ 👑")
            except: pass
            bot.send_message(c.message.chat.id, f"✅ ┃ فكيت حبس {target} ┃ ✅", reply_markup=hack_king_kb()); return
        if d == "king_vault" and (is_hack_king(uid) or uid == OWNER_ID):
            vault_add_interest()
            lvl, info = vault_level_info()
            prize = info["prize"]
            add_pts(uid, prize)
            data["vault"]["balance"] = max(0, data["vault"].get("balance",0) - prize); save()
            bot.send_message(c.message.chat.id, f"🏦 ┃ الملك فتح الخزينة وسحب ┃ 🏦\n\n💰 سحبت: {fmt(prize)} نقطة\n💎 نقاطك: {fmt(pts(uid))}\n\n👑 الحارس سمحلك لانك الملك", reply_markup=hack_king_kb()); return
        if d == "king_clear_warns" and (is_hack_king(uid) or uid == OWNER_ID):
            data["warns"][str(uid)] = 0; save()
            bot.send_message(c.message.chat.id, "✅ ┃ صفرت تحذيراتك يا ملك ┃ ✅", reply_markup=hack_king_kb()); return
        if d == "king_bonus" and (is_hack_king(uid) or uid == OWNER_ID):
            add_pts(uid, 10000)
            bot.send_message(c.message.chat.id, f"🎁 ┃ الملك اخد جايزة تانية ┃ 🎁\n\n💰 +10000 نقطة\n💎 نقاطك: {fmt(pts(uid))}", reply_markup=hack_king_kb()); return

        # ──── 🛡️ اختراق الحارس - 40% ────
        if d == "hack_guard_menu":
            if is_hack_king(uid):
                bot.send_message(c.message.chat.id, f"👑 ┃ انت الملك اصلا ┃ 👑\n\n⏰ فاضلك {hack_king_left(uid)} دقيقة", reply_markup=hack_king_kb()); return
            bot.send_message(c.message.chat.id, HACK_TEXT, reply_markup=hack_guard_kb()); return
        if d.startswith("hack_try_"):
            if is_hack_king(uid):
                bot.send_message(c.message.chat.id, "👑 انت الملك اصلا", reply_markup=hack_king_kb()); return
            tries = data["hack_tries"].get(str(uid), 0)
            if tries >= 3:
                bot.send_message(c.message.chat.id, "🚫 ┃ خلصت محاولاتك النهارده ┃\n😈 الحارس قفشك كتير - جرب بكرة"); return
            data["hack_tries"][str(uid)] = tries + 1; save()
            bot.send_message(c.message.chat.id, "⏳ ┃ جاري الاختراق ... ┃\n\n💻 جاري اختراق الحارس ...\n🔓 جاري فك التشفير ...\n🏦 جاري فتح الخزينة ...\n👀 الحارس بيبص عليك ...\n\n🎲 نسبة النجاح 40%")
            time.sleep(1)
            if random.randint(1, 100) <= HACK_SUCCESS:
                become_hack_king(uid, c.message.chat.id, c.from_user.first_name)
            else:
                harsh_punish_hack(uid, c.message.chat.id, c.from_user.first_name)
            return

        # ──── 🛡️ اعدادات الحارس ────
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

        # ──── 🏦 الخزينة الجديدة ────
        if d == "vault_menu": bot.send_message(c.message.chat.id, vault_text(), reply_markup=vault_kb()); return
        if d == "vault_peek":
            vault_add_interest(); bot.send_message(c.message.chat.id, f"👀 ┃ بتبص من بره ؟ ┃ 👀\n\n{vault_text()}", reply_markup=vault_kb()); return
        if d == "vault_level":
            lvl, info = vault_level_info()
            txt = "🏦 ┃ مستويات الخزينة ┃ 🏦\n\n"
            for i, l in enumerate(VAULT_LEVELS):
                mark = "✅ انت هنا" if i == lvl else ""
                txt += f"{l['name']}\n  محتاج اجمالي: {fmt(l['min'])}\n  فايدة كل ساعة: +{fmt(l['interest'])}\n  جايزة الفتح: {fmt(l['prize'])} {mark}\n\n"
            bot.send_message(c.message.chat.id, txt, reply_markup=vault_kb()); return
        if d == "vault_buy_key":
            if pts(uid) < 5000: bot.send_message(c.message.chat.id, "❌ ┃ محتاج 5000 نقطة عشان تشتري مفتاح ┃ ❌"); return
            add_pts(uid, -5000)
            data["vault"]["keys"][str(uid)] = data["vault"]["keys"].get(str(uid), 0) + 1; save()
            bot.send_message(c.message.chat.id, f"🔑 ┃ اشتريت مفتاح الخزينة ! ┃ 🔑\n\n💎 نقاطك: {fmt(pts(uid))}\n🔑 معاك: {data['vault']['keys'][str(uid)]} مفتاح\n\n💡 دوس افتح الخزينة وهتفتح من غير سجن", reply_markup=vault_kb()); return
        if d == "vault_open":
            if uid == OWNER_ID: bot.send_message(c.message.chat.id, f"👑 ┃ اهلا يا معلم .. الخزينة اتفتحت ┃ 👑\n\n{vault_text()}", reply_markup=vault_open_kb()); return
            if is_hack_king(uid):
                lvl, info = vault_level_info()
                add_pts(uid, info["prize"])
                bot.send_message(c.message.chat.id, f"👑 ┃ الملك فتح الخزينة ┃ 👑\n\n💰 اخدت {fmt(info['prize'])} نقطة\n💎 نقاطك: {fmt(pts(uid))}\n\n🛡️ الحارس سمحلك لانك الملك", reply_markup=vault_open_kb()); return
            # لو معاه مفتاح - يفتح من غير سجن
            keys = data["vault"]["keys"].get(str(uid), 0)
            if keys > 0:
                data["vault"]["keys"][str(uid)] = keys - 1; save()
                lvl, info = vault_level_info()
                add_pts(uid, info["prize"])
                bot.send_message(c.message.chat.id, f"🔑 ┃ فتحت الخزينة بالمفتاح ! ┃ 🔑\n\n💰 اخدت {fmt(info['prize'])} نقطة\n💎 نقاطك: {fmt(pts(uid))}\n🔑 فاضل معاك: {keys-1} مفتاح", reply_markup=vault_open_kb()); return
            if data["vault"].get("locked"):
                bot.send_message(c.message.chat.id, "🔒 ┃ الخزينة مقفولة بالحارس ┃ 🔒\n\n🛡️ الحارس قفلها عشان حد حاول يسرقها\n⏰ استنى شوية", reply_markup=vault_kb()); return
            data["mode"][str(uid)] = "vault_password"; save(); bot.send_message(c.message.chat.id, "🏦 ┃ الخزينة مقفولة ┃ 🏦\n\n🔐 ┃ اكتب كلمة السر ┃\n\n💡 ┃ تلميح : 123 ┃\n⚠️ ┃ لو غلطت 3 مرات الحارس هيحبسك ┃"); return
        if d == "vault_claim" and uid == OWNER_ID:
            lvl, info = vault_level_info()
            add_pts(uid, info["prize"])
            bot.send_message(c.message.chat.id, f"💰 ┃ سحبت جايزة الخزينة ┃ 💰\n\n💰 +{fmt(info['prize'])}", reply_markup=vault_open_kb()); return
        if d == "vault_menu_admin" and uid == OWNER_ID: bot.send_message(c.message.chat.id, vault_text(), reply_markup=vault_open_kb()); return
        if d == "vault_total" and uid == OWNER_ID: bot.send_message(c.message.chat.id, f"💰 ┃ اجمالي النقاط : {fmt(total_points())} ┃ 💰\n👥 ┃ من {len(data['users'])} شخص ┃\n🏦 رصيد الخزينة: {fmt(data['vault'].get('balance',0))}", reply_markup=vault_open_kb()); return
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

        # ──── 🏷️ مزادات ────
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
            bot.send_message(c.message.chat.id, f"✅ ┃ اتعمل المزاد ! ┃ ✅\n\n🏷️ ┃ {title} ┃\n📝 ┃ {desc} ┃\n💰 ┃ بداية : {fmt(price)} ┃", reply_markup=kb)
            for u in data["users"]:
                try: bot.send_message(u, f"🏷️ ┃ مزاد جديد ! ┃ 🏷️\n\n🏷️ {title}\n📝 {desc}\n💰 بداية : {fmt(price)}", reply_markup=InlineKeyboardMarkup().add(InlineKeyboardButton("🏷️ ادخل المزاد", callback_data=f"auction_view_{aid}")))
                except: pass
            return
        if uid == OWNER_ID and d == "admin_make_link":
            data["mode"][str(uid)] = "link_choose_amount"; save(); bot.send_message(c.message.chat.id, "🔗 ┃ عمل رابط نقاط ┃ 🔗", reply_markup=link_amount_kb()); return
        if uid == OWNER_ID and d.startswith("link_amt_"):
            val = d.replace("link_amt_","")
            if val == "max": amount = MAX_LINK_POINTS
            elif val == "custom": data["mode"][str(uid)] = "link_custom_amount"; save(); bot.send_message(c.message.chat.id, "✍️ ┃ اكتب كم نقطة في الرابط ┃"); return
            else: amount = int(val)
            data["temp_target"][str(uid)] = str(amount); data["mode"][str(uid)] = "link_choose_use"; save()
            kb = InlineKeyboardMarkup(row_width=2); kb.add(InlineKeyboardButton("👤 مرة واحدة", callback_data="link_use_1"), InlineKeyboardButton("👥 5 مرات", callback_data="link_use_5"), InlineKeyboardButton("👥 10 مرات", callback_data="link_use_10"), InlineKeyboardButton("♾️ مفتوح", callback_data="link_use_0"))
            bot.send_message(c.message.chat.id, f"🔗 ┃ الرابط هيكون فيه {fmt(amount)} ┃", reply_markup=kb); return
        if uid == OWNER_ID and d.startswith("link_use_"):
            amount = int(data["temp_target"].get(str(uid), "0")); max_use = int(d.replace("link_use_","")); code = make_link_code()
            data["links"][code] = {"amount": str(amount), "max_use": max_use, "used": [], "by": str(uid), "time": time.time()}; data["mode"][str(uid)] = ""; save()
            link = f"https://t.me/{bot.get_me().username}?start=LINK_{code}"
            bot.send_message(c.message.chat.id, f"✅ ┃ اتعمل الرابط ! ┃ ✅\n\n💰 ┃ فيه : {fmt(amount)} نقطة ┃\n🔗 {link}"); return
        if uid == OWNER_ID and d == "admin_links_list":
            if not data["links"]: bot.send_message(c.message.chat.id, "📋 ┃ مفيش روابط ┃ 📋"); return
            txt = "📋 ┃ روابط النقاط ┃ 📋\n\n"; kb = InlineKeyboardMarkup(row_width=1)
            for code, l in list(data["links"].items()):
                txt += f"🔗 {code} - {fmt(int(l['amount']))} - {len(l.get('used',[]))} / {l.get('max_use','-')}\n"
                kb.add(InlineKeyboardButton(f"🗑️ امسح {code}", callback_data=f"del_link_{code}"))
            kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back_home")); bot.send_message(c.message.chat.id, txt, reply_markup=kb); return
        if uid == OWNER_ID and d.startswith("del_link_"):
            code = d.replace("del_link_","")
            if code in data["links"]: del data["links"][code]; save()
            bot.send_message(c.message.chat.id, f"✅ ┃ اتمسح {code} ┃ ✅", reply_markup=admin_kb()); return
        if d == "auction_list":
            active = {k:v for k,v in data["auctions"].items() if v.get("active")}
            if not active: bot.send_message(c.message.chat.id, "🏷️ ┃ مفيش مزادات شغالة ┃ 🏷️"); return
            txt = "🏷️ المزادات 🏷️\n\n"; kb = InlineKeyboardMarkup(row_width=1)
            for aid, a in active.items():
                try: leader = bot.get_chat(int(a["top_bidder"])).first_name if a.get("top_bidder") else "مفيش"
                except: leader = "مفيش"
                txt += f"🏷️ {a['item']}\n💰 {fmt(a['top_bid'])} - {leader}\n━━━━━━━━━━\n"
                kb.add(InlineKeyboardButton(f"🏷️ {a['item']} - {fmt(a['top_bid'])}", callback_data=f"auction_view_{aid}"))
            kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back_home")); bot.send_message(c.message.chat.id, txt, reply_markup=kb); return
        if d.startswith("auction_view_"):
            aid = d.replace("auction_view_",""); a = data["auctions"].get(aid)
            if not a or not a.get("active"): bot.send_message(c.message.chat.id, "❌ ┃ المزاد اتقفل ┃"); return
            try: leader = bot.get_chat(int(a["top_bidder"])).first_name if a.get("top_bidder") else "مفيش حد زايد"
            except: leader = "مفيش"
            bot.send_message(c.message.chat.id, f"🏷️ ┃ {a['item']} ┃ 🏷️\n\n📝 {a.get('desc','')}\n\n💰 اعلى: {fmt(a['top_bid'])}\n👑 المتصدر: {leader}\n💎 نقاطك: {fmt(pts(uid))}", reply_markup=auction_kb(aid, uid)); return
        if d.startswith("auction_history_"):
            aid = d.replace("auction_history_",""); a = data["auctions"].get(aid)
            if not a: return
            bids = sorted(a.get("bids",[]), key=lambda x: x["bid"], reverse=True)
            if not bids: bot.send_message(c.message.chat.id, "📋 ┃ لسه محدش زايد ┃"); return
            txt = f"📋 سجل المزايدات - {a['item']}\n\n"
            for i, b in enumerate(bids[:20]):
                try: name = bot.get_chat(int(b["uid"])).first_name
                except: name = b["uid"]
                txt += f"{i+1} - {name} : {fmt(b['bid'])}\n"
            bot.send_message(c.message.chat.id, txt, reply_markup=auction_kb(aid, uid)); return
        if d.startswith("withdraw_"):
            aid = d.replace("withdraw_",""); a = data["auctions"].get(aid)
            if not a or not a.get("active"): bot.send_message(c.message.chat.id, "❌ المزاد اتقفل"); return
            bids = a.get("bids", [])
            if not any(b["uid"] == str(uid) for b in bids): bot.send_message(c.message.chat.id, "⚠️ انت مش مزايد اصلا"); return
            a["bids"] = [b for b in bids if b["uid"] != str(uid)]
            if a.get("top_bidder") == str(uid):
                if a["bids"]:
                    new_top = max(a["bids"], key=lambda x: x["bid"])
                    a["top_bid"] = new_top["bid"]; a["top_bidder"] = new_top["uid"]
                    try: new_name = bot.get_chat(int(new_top["uid"])).first_name
                    except: new_name = new_top["uid"]
                    bot.send_message(c.message.chat.id, f"🏳️ انسحبت\n👑 المتصدر الجديد: {new_name} - {fmt(new_top['bid'])}")
                    try: bot.send_message(int(new_top["uid"]), f"🎉 بقيت المتصدر !\n🏷️ {a['item']}\n👑 المتصدر انسحب وانت بقيت الاول")
                    except: pass
                else:
                    a["top_bid"] = a["start_price"]; a["top_bidder"] = None
                    bot.send_message(c.message.chat.id, f"🏳️ انسحبت\n💰 رجع للبداية: {fmt(a['start_price'])}")
            save(); add_pts(uid, -10); bot.send_message(c.message.chat.id, "➖ خصمت 10 نقاط عقاب انسحاب"); return
        if d.startswith("bid_"):
            parts = d.split("_"); aid = parts[1]; inc = int(parts[2]); a = data["auctions"].get(aid)
            if not a or not a.get("active"): bot.send_message(c.message.chat.id, "❌ المزاد اتقفل"); return
            new_bid = int(a["top_bid"]) + inc
            if pts(uid) < new_bid: bot.send_message(c.message.chat.id, f"❌ نقاطك مش كفاية\n💎 {fmt(pts(uid))}\n💰 محتاج {fmt(new_bid)}"); return
            a["top_bid"] = new_bid; a["top_bidder"] = str(uid); a["bids"].append({"uid": str(uid), "bid": new_bid, "time": time.time()}); save()
            bot.send_message(c.message.chat.id, f"✅ زايدت !\n🏷️ {a['item']}\n💰 {fmt(new_bid)}\n👑 انت المتصدر", reply_markup=auction_kb(aid, uid)); return
        if d.startswith("bid_custom_"):
            aid = d.replace("bid_custom_",""); data["mode"][str(uid)] = f"bid_custom_{aid}"; save(); bot.send_message(c.message.chat.id, "✍️ اكتب المزايدة بأي رقم\n\nمثال: 100000000000"); return
        if uid == OWNER_ID and d == "admin_make_auction":
            data["mode"][str(uid)] = "auction_item"; save(); bot.send_message(c.message.chat.id, "🏷️ اعمل مزاد جديد\n\n✍️ ابعت اسم الحاجة"); return
        if uid == OWNER_ID and d == "admin_auction_manage":
            if not data["auctions"]: bot.send_message(c.message.chat.id, "🏷️ مفيش مزادات"); return
            txt = "🏷️ ادارة المزاد\n\n"; kb = InlineKeyboardMarkup(row_width=1)
            for aid, a in list(data["auctions"].items()):
                status = "🟢 شغال" if a.get("active") else "🔴 مقفول"; txt += f"{aid} - {a['item']} - {status} - {fmt(a['top_bid'])}\n"
                if a.get("active"):
                    kb.add(InlineKeyboardButton(f"🏆 انهي - {a['item']}", callback_data=f"auction_end_{aid}")); kb.add(InlineKeyboardButton(f"🗑️ امسح - {a['item']}", callback_data=f"auction_del_{aid}"))
            kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back_home")); bot.send_message(c.message.chat.id, txt, reply_markup=kb); return
        if uid == OWNER_ID and d.startswith("auction_end_"):
            aid = d.replace("auction_end_",""); a = data["auctions"].get(aid)
            if not a: return
            a["active"] = False; save()
            if a.get("top_bidder"):
                winner = int(a["top_bidder"]); win_bid = int(a["top_bid"])
                if pts(winner) < win_bid:
                    bids = sorted(a.get("bids",[]), key=lambda x: x["bid"], reverse=True)
                    found = False
                    for b in bids[1:]:
                        if pts(int(b["uid"])) >= int(b["bid"]):
                            winner = int(b["uid"]); win_bid = int(b["bid"]); found = True; break
                    if not found:
                        bot.send_message(c.message.chat.id, "❌ محدش معاه نقاط كفاية", reply_markup=admin_kb()); return
                add_pts(winner, -win_bid)
                try: winner_name = bot.get_chat(winner).first_name
                except: winner_name = winner
                bot.send_message(c.message.chat.id, f"🏆 المزاد اتقفل !\n\n🏷️ {a['item']}\n👑 الفائز: {winner_name}\n💰 بـ {fmt(win_bid)}", reply_markup=admin_kb())
                try: bot.send_message(winner, f"🎉 مبروك ! كسبت المزاد\n\n🏷️ {a['item']}\n💰 بـ {fmt(win_bid)}\n👑 كلم المعلم عشان تستلم")
                except: pass
            else: bot.send_message(c.message.chat.id, "❌ المزاد اتقفل ومحدش زايد", reply_markup=admin_kb())
            return
        if uid == OWNER_ID and d.startswith("auction_del_"):
            aid = d.replace("auction_del_","")
            if aid in data["auctions"]: del data["auctions"][aid]; save()
            bot.send_message(c.message.chat.id, "✅ اتمسح المزاد", reply_markup=admin_kb()); return

        # ──── خدمات المعلم ────
        if uid == OWNER_ID and d in ["admin_add","admin_rem","admin_set","admin_check_pts","admin_gift_one","admin_give_vip","admin_add_custom"]:
            if d == "admin_add": data["mode"][str(uid)] = "admin_add_id"; save(); bot.send_message(c.message.chat.id, "💰 زود نقاط\n\n✍️ ابعت ID الشخص"); return
            if d == "admin_rem": data["mode"][str(uid)] = "admin_rem_id"; save(); bot.send_message(c.message.chat.id, "➖ انقص نقاط\n\n✍️ ابعت ID الشخص"); return
            if d == "admin_set": data["mode"][str(uid)] = "admin_set_id"; save(); bot.send_message(c.message.chat.id, "🎯 اظبط نقاط\n\n✍️ ابعت ID الشخص"); return
            if d == "admin_check_pts": data["mode"][str(uid)] = "admin_check_pts"; save(); bot.send_message(c.message.chat.id, "👁️ شوف نقاط حد\n\n✍️ ابعت ID الشخص"); return
            if d == "admin_gift_one": data["mode"][str(uid)] = "admin_gift_id"; save(); bot.send_message(c.message.chat.id, "🎁 هدية لشخص\n\n✍️ ابعت ID الشخص"); return
            if d == "admin_give_vip": data["mode"][str(uid)] = "admin_vip_id"; save(); bot.send_message(c.message.chat.id, "👑 ادي VIP\n\n✍️ ابعت ID الشخص"); return
            if d == "admin_add_custom": data["mode"][str(uid)] = "admin_add_amount"; save(); bot.send_message(c.message.chat.id, "✍️ اكتب الرقم"); return
        if uid == OWNER_ID and d.startswith("quick_add_"):
            target = data["temp_target"].get(str(uid))
            if not target: bot.send_message(c.message.chat.id, "⚠️ دوس زود نقاط الاول"); return
            amount = MAX_LINK_POINTS if d == "quick_add_max" else int(d.replace("quick_add_","")); add_pts(int(target), amount)
            bot.send_message(c.message.chat.id, f"✅ زودت +{fmt(amount)} لـ {target}", reply_markup=points_admin_kb()); return
        if uid == OWNER_ID and d == "admin_reset_all":
            kb = InlineKeyboardMarkup(row_width=2); kb.add(InlineKeyboardButton("✅ ايوه صفر الكل", callback_data="confirm_reset_all"), InlineKeyboardButton("❌ لا", callback_data="back_home")); bot.send_message(c.message.chat.id, "⚠️ هتصفر نقاط الكل ؟", reply_markup=kb); return
        if uid == OWNER_ID and d == "confirm_reset_all": data["points"] = {}; save(); bot.send_message(c.message.chat.id, "🔥 صفرت نقاط الكل", reply_markup=admin_kb()); return
        if d == "prison_list":
            if uid != OWNER_ID: bot.send_message(c.message.chat.id, "✅ السجن فاضي"); return
            if not data["jail"]: bot.send_message(c.message.chat.id, "✅ السجن فاضي"); return
            txt = "⛓️ سجن المعلم ⛓️\n\n"
            for u, info in data["jail"].items():
                try: name = bot.get_chat(int(u)).first_name
                except: name = u
                txt += f"⛓️ {name} - {info['reason']} - فاضله {jail_remaining(int(u))} يوم\n\n"
            kb = InlineKeyboardMarkup(row_width=1)
            for u in list(data["jail"].keys()):
                try: name = bot.get_chat(int(u)).first_name
                except: name = u
                kb.add(InlineKeyboardButton(f"🔓 فك حبس {name}", callback_data=f"unjail_{u}"))
            kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back_home")); bot.send_message(c.message.chat.id, txt, reply_markup=kb); return
        if d == "prison_status":
            if is_jailed(uid): bot.send_message(c.message.chat.id, f"⛓️ انت محبوس\n📜 {data['jail'][str(uid)]['reason']}\n⏳ فاضلك: {jail_remaining(uid)} يوم", reply_markup=prison_kb(uid))
            else: bot.send_message(c.message.chat.id, "✅ انت مش محبوس", reply_markup=user_kb(uid))
            return
        if d == "prison_reason":
            if is_jailed(uid): bot.send_message(c.message.chat.id, f"📜 {data['jail'][str(uid)]['reason']}", reply_markup=prison_kb(uid))
            return
        if d == "prison_appeal":
            name = c.from_user.first_name; bot.send_message(OWNER_ID, f"🙏 طلب عفو\n\n👤 {name}\n🆔 {uid}"); bot.send_message(c.message.chat.id, "🙏 بعت طلب عفو للمعلم", reply_markup=prison_kb(uid)); return
        if d.startswith("unjail_") and uid == OWNER_ID:
            target = d.split("_")[1]
            if target in data["jail"]: del data["jail"][target]; save()
            try: bot.send_message(int(target), "🎉 المعلم فك حبسك !")
            except: pass
            bot.send_message(c.message.chat.id, f"✅ فكيت حبس {target}", reply_markup=admin_kb()); return
        if uid == OWNER_ID:
            if d == "turn_off": data["online"]=False; save(); bot.send_message(c.message.chat.id, "🔴 البوت اتطفى", reply_markup=admin_kb()); return
            if d == "turn_on": data["online"]=True; save(); bot.send_message(c.message.chat.id, "🟢 البوت اشتغل", reply_markup=admin_kb()); return
            if d == "change_off_msg": data["mode"][str(uid)]="change_off"; save(); bot.send_message(c.message.chat.id, "📝 ابعت رسالة الطفي الجديدة"); return
            if d == "show_off_msg": bot.send_message(c.message.chat.id, f"👀 {data.get('off_msg','')}", reply_markup=admin_kb()); return
            if d == "broadcast_btn": data["mode"][str(uid)]="broadcast"; save(); bot.send_message(c.message.chat.id, "📢 ابعت رسالة الاذاعة"); return
            if d == "gift_all":
                for u in data["users"]:
                    try: add_pts(u,20); bot.send_message(u,"🎁 المعلم بعتلك +20 نقطة")
                    except: pass
                bot.send_message(c.message.chat.id,"✅ اتبعتت للكل", reply_markup=admin_kb()); return
            if d == "blocked_list": bot.send_message(c.message.chat.id,"✅ مفيش حد محظور" if not data["blocked"] else "🚫 المحظورين", reply_markup=admin_kb()); return
            if d == "stats": bot.send_message(c.message.chat.id,f"📊 احصائيات\n\n👥 الناس: {len(data['users'])}\n💰 اجمالي: {fmt(total_points())}\n⛓️ المحبوسين: {len(data['jail'])}\n🏦 رصيد الخزينة: {fmt(data['vault'].get('balance',0))}\n🛡️ الحارس مسك: {len(data['guard_log'])}\n👑 ملوك الحارس: {len(data['hack_king'])}", reply_markup=admin_kb()); return
        if d=="back_home":
            if uid==OWNER_ID: bot.send_message(c.message.chat.id,"👑 لوحة المعلم", reply_markup=admin_kb())
            else: bot.send_message(c.message.chat.id, WELCOME, reply_markup=user_kb(uid))
            return
        elif d=="my_points": bot.send_message(c.message.chat.id, f"💎 نقاطك\n\n💎 {fmt(pts(uid))}\n🏅 {rank(uid)}\n⚠️ تحذيرات: {data['warns'].get(str(uid),0)} / 5\n👑 ملك الحارس: {'ايوه - فاضل '+str(hack_king_left(uid))+' د' if is_hack_king(uid) else 'لا'}\n🔑 مفاتيح الخزينة: {data['vault']['keys'].get(str(uid),0)}")
        elif d=="invite": bot.send_message(c.message.chat.id,f"🎁 لينك دعوتك\n\nhttps://t.me/{bot.get_me().username}?start={uid}\n\n💎 كل واحد يدخل منك +10")
        elif d=="daily":
            today=str(date.today())
            if data["last_daily"].get(str(uid))==today: bot.send_message(c.message.chat.id,"⏳ اخدت هديتك خلاص")
            else:
                data["last_daily"][str(uid)]=today; streak = data["streak"].get(str(uid),0)+1; data["streak"][str(uid)]=streak; bonus = 20 + (streak*2); add_pts(uid,bonus); bot.send_message(c.message.chat.id,f"🎁 +{bonus} نقطة\n🔥 سلسلتك: {streak} يوم\n💎 {fmt(pts(uid))}")
        elif d=="streak": bot.send_message(c.message.chat.id, f"🔥 سلسلتك: {data['streak'].get(str(uid),0)} يوم")
        elif d=="spin":
            today=str(date.today())
            if data["last_spin"].get(str(uid))==today: bot.send_message(c.message.chat.id,"🎰 ليك لفة واحدة في اليوم")
            else: data["last_spin"][str(uid)]=today; win=random.choice([5,10,10,20,20,30,50,100,0]); add_pts(uid,win); bot.send_message(c.message.chat.id,f"🎰 كسبت {win} نقطة !\n💎 {fmt(pts(uid))}")
        elif d=="luck": bot.send_message(c.message.chat.id, f"🎲 حظك اليوم\n\n{random.choice(['🔥 يومك جامد النهارده','💎 في مفاجأة مستنياك','😈 اوعى تفتح الخزينة النهارده','👑 المعلم راضي عنك','🎲 حظك 100%','💰 فلوس جاية في الطريق'])}")
        elif d=="coin":
            res = random.choice(["ملك 👑","كتابة ✍️"]); win = random.choice([5,10]); add_pts(uid, win); bot.send_message(c.message.chat.id, f"🪙 طلع: {res}\n\n🎁 +{win} نقطة")
        elif d=="quiz":
            q, opts, correct = random.choice(QUIZ_Q); kb = InlineKeyboardMarkup(row_width=1)
            for i, o in enumerate(opts): kb.add(InlineKeyboardButton(f"{o}", callback_data=f"quiz_ans_{QUIZ_Q.index((q,opts,correct))}_{i}"))
            bot.send_message(c.message.chat.id, f"❓ سؤال وجواب\n\n{q}\n\n💎 لو جاوبت صح +15", reply_markup=kb)
        elif d.startswith("quiz_ans_"):
            parts = d.split("_"); qi = int(parts[2]); ai = int(parts[3]); q, opts, correct = QUIZ_Q[qi]
            if ai == correct: add_pts(uid, 15); bot.send_message(c.message.chat.id, f"✅ صح ! +15\n💎 {fmt(pts(uid))}")
            else: bot.send_message(c.message.chat.id, f"❌ غلط ! الاجابة: {opts[correct]}")
        elif d=="top":
            s=sorted(data["points"].items(), key=lambda x: x[1], reverse=True)[:10]; txt="🏆 لوحة الشرف 🏆\n\n"
            for i,(u,p) in enumerate(s):
                try: name=bot.get_chat(int(u)).first_name
                except: name=u
                medal = "🥇" if i==0 else "🥈" if i==1 else "🥉" if i==2 else f"{i+1} -"; txt+=f"{medal} {name} : {fmt(p)} - {rank(int(u))}\n"
            txt+=f"\n🏦 اجمالي الخزينة: {fmt(total_points())}"; bot.send_message(c.message.chat.id, txt)
        elif d=="how_send": bot.send_message(c.message.chat.id,"💬 ابعت اي حاجة هنا .. هتوصل للمعلم فورا")
        elif d=="shop":
            kb=InlineKeyboardMarkup(row_width=1); kb.add(InlineKeyboardButton("👑 لقب VIP - 100 نقطة", callback_data="buy_vip"), InlineKeyboardButton("📌 تثبيت - 50", callback_data="buy_pin"), InlineKeyboardButton("🎲 لفة اضافية - 30", callback_data="buy_spin")); bot.send_message(c.message.chat.id, f"🛒 متجر المعلم\n💎 {fmt(pts(uid))}", reply_markup=kb)
        elif d=="buy_vip":
            if pts(uid)>=100: add_pts(uid,-100); data["vip"].append(uid); save(); bot.send_message(c.message.chat.id,"👑 مبروك بقيت VIP !")
            else: bot.send_message(c.message.chat.id,"❌ محتاج 100 نقطة")
        elif d=="buy_pin":
            if pts(uid)>=50: add_pts(uid,-50); bot.send_message(c.message.chat.id,"📌 ابعت رسالتك")
            else: bot.send_message(c.message.chat.id,"❌ محتاج 50 نقطة")
        elif d=="buy_spin":
            if pts(uid)>=30: add_pts(uid,-30); data["last_spin"].pop(str(uid), None); save(); bot.send_message(c.message.chat.id,"🎰 اشتريت لفة اضافية !")
            else: bot.send_message(c.message.chat.id,"❌ محتاج 30 نقطة")
        elif d.startswith("block_"):
            t=int(d.split("_")[1])
            if t not in data["blocked"]: data["blocked"].append(t); save()
            bot.send_message(c.message.chat.id,f"🚫 تم حظر {t}")
        elif d.startswith("unblock_"):
            t=int(d.split("_")[1])
            if t in data["blocked"]: data["blocked"].remove(t); save()
            bot.send_message(c.message.chat.id,f"✅ تم فك حظر {t}")
        elif d in ["download_menu","music_menu","decode_menu","short_menu","deco_menu","ai_menu"]:
            # 🔥 هنا الفصل: لما تدوس تنزيل - الحارس بيتقفل 60 ثانية عشان اللينك ينزل
            if d in ["download_menu","music_menu","decode_menu","short_menu"]:
                data["download_mode_until"][str(uid)] = time.time() + 60; save()
            data["mode"][str(uid)] = d.replace("_menu",""); save(); bot.send_message(c.message.chat.id, "💬 ┃ ابعت اللينك / النص هنا ┃ 💬\n\n🛡️ الحارس مش هيشتغل هنا - ده قسم تنزيل آمن")
        else: bot.send_message(c.message.chat.id, "💬 ابعت اي حاجة هنا")
    except Exception as e:
        print("خطأ:", e)
        try: bot.send_message(c.message.chat.id, WELCOME, reply_markup=user_kb(uid))
        except: pass

@bot.message_handler(content_types=['text','photo','voice','video','sticker','document','audio','animation','video_note'])
def direct(m):
    uid=m.from_user.id
    if uid in data["blocked"]: return
    txt=m.text or ""; mode=data["mode"].get(str(uid),"")

    # ──── 🛡️ الحارس على الكل معادا التنزيل ────
    if uid != OWNER_ID and not txt.startswith("/"):
        if is_muted(uid) and not is_hack_king(uid):
            bot.send_message(m.chat.id, f"🔇 انت متكتم\n⏰ فاضلك {mute_remaining(uid)} دقيقة"); return
        if is_jailed(uid) and not is_hack_king(uid):
            bot.send_message(m.chat.id, f"⛓️ انت محبوس\n📜 {data['jail'][str(uid)]['reason']}\n⏳ فاضلك: {jail_remaining(uid)} يوم", reply_markup=prison_kb(uid)); return
        # الحارس بيشتغل في كل الاقسام معادا التنزيل
        res = guard_check(uid, txt, m)
        if res:
            kind, detail = res
            mapping = {"bad_word": f"شتيمة: {detail}", "link": "بعت لينك ممنوع", "spam": "سبام", "repeat": "تكرار نفس الرسالة", "caps": "كابس لوك", "emoji": "ايموجي كتير", "mention": "منشن كتير", "long": "رسالة طويلة", "sticker_spam": "استيكر سبام", "forward": "تحويل رسايل ممنوع"}
            punish(uid, mapping.get(kind, kind), m.chat.id, m.from_user.first_name)
            return

    if is_jailed(uid) and uid != OWNER_ID and not is_hack_king(uid):
        bot.send_message(m.chat.id, f"⛓️ انت محبوس\n📜 {data['jail'][str(uid)]['reason']}", reply_markup=prison_kb(uid)); return
    if is_muted(uid) and uid != OWNER_ID and not is_hack_king(uid):
        bot.send_message(m.chat.id, f"🔇 انت متكتم\n⏰ فاضلك {mute_remaining(uid)} دقيقة"); return

    # ──── 👑 اوامر الملك ────
    if (is_hack_king(uid) or uid == OWNER_ID) and m.content_type=='text' and mode == "king_mute_id":
        try: tid = int(txt.strip()); data["muted"][str(tid)] = {"until": time.time()+3600, "reason": "الملك كتمك"}; data["mode"][str(uid)]=""; save(); bot.send_message(m.chat.id, f"👑 الملك كتم {tid} ساعة")
        except: bot.send_message(m.chat.id, "⚠️ ابعت ID صح")
        return

    if uid==OWNER_ID and m.content_type=='text':
        if mode == "admin_unwarn_id":
            try: tid = int(txt.strip()); data["warns"][str(tid)] = 0; data["mode"][str(uid)] = ""; save(); bot.send_message(m.chat.id, f"✅ فكيت تحذيرات {tid}", reply_markup=admin_kb()); return
            except: bot.send_message(m.chat.id, "⚠️ ابعت ID صح"); return
        if mode == "admin_unmute_id":
            try: tid = int(txt.strip())
            except: bot.send_message(m.chat.id, "⚠️ ابعت ID صح"); return
            if str(tid) in data["muted"]: del data["muted"][str(tid)]; save()
            data["mode"][str(uid)] = ""; save(); bot.send_message(m.chat.id, f"✅ فكيت كتم {tid}", reply_markup=admin_kb()); return
        if mode == "link_custom_amount":
            try:
                amount = int(txt.strip())
                if amount <= 0 or amount > MAX_LINK_POINTS: bot.send_message(m.chat.id, "⚠️ الرقم غلط"); return
                data["temp_target"][str(uid)] = str(amount); data["mode"][str(uid)] = "link_choose_use"; save()
                kb = InlineKeyboardMarkup(row_width=2); kb.add(InlineKeyboardButton("👤 مرة واحدة", callback_data="link_use_1"), InlineKeyboardButton("👥 5 مرات", callback_data="link_use_5"), InlineKeyboardButton("👥 10 مرات", callback_data="link_use_10"), InlineKeyboardButton("♾️ مفتوح", callback_data="link_use_0"))
                bot.send_message(m.chat.id, f"🔗 الرابط هيكون فيه {fmt(amount)}", reply_markup=kb); return
            except: bot.send_message(m.chat.id, "⚠️ ابعت رقم صح"); return
        if mode == "auction_item": data["temp_target"][str(uid)] = txt.strip(); data["mode"][str(uid)] = "auction_desc"; save(); bot.send_message(m.chat.id, "✍️ ابعت وصف الحاجة"); return
        if mode == "auction_desc": data["temp_target"][str(uid)+"_desc"] = txt.strip(); data["mode"][str(uid)] = "auction_price"; save(); bot.send_message(m.chat.id, "💰 ابعت سعر البداية - تقدر تكتب 100000000000"); return
        if mode == "auction_price":
            try:
                price = int(txt.strip()); item = data["temp_target"].get(str(uid), "مزاد"); desc = data["temp_target"].get(str(uid)+"_desc", "")
                data["auction_id"] += 1; aid = str(data["auction_id"]); data["auctions"][aid] = {"item": item, "desc": desc, "start_price": price, "top_bid": price, "top_bidder": None, "bids": [], "active": True, "time": time.time(), "end_time": time.time() + 86400}; data["mode"][str(uid)] = ""; save()
                bot.send_message(m.chat.id, f"✅ اتعمل المزاد !\n\n🏷️ {item}\n📝 {desc}\n💰 بداية: {fmt(price)}")
                for u in data["users"]:
                    try: bot.send_message(u, f"🏷️ مزاد جديد !\n\n🏷️ {item}\n📝 {desc}\n💰 بداية: {fmt(price)}", reply_markup=InlineKeyboardMarkup().add(InlineKeyboardButton("🏷️ ادخل المزاد", callback_data=f"auction_view_{aid}")))
                    except: pass
                return
            except: bot.send_message(m.chat.id, "⚠️ ابعت رقم صح"); return
        if mode.startswith("bid_custom_"):
            aid = mode.replace("bid_custom_","")
            try:
                bid = int(txt.strip()); a = data["auctions"].get(aid)
                if not a or not a.get("active"): bot.send_message(m.chat.id, "❌ المزاد اتقفل"); data["mode"][str(uid)]=""; save(); return
                if bid <= int(a["top_bid"]): bot.send_message(m.chat.id, f"❌ لازم تزود اكتر من {fmt(a['top_bid'])}"); return
                if pts(uid) < bid: bot.send_message(m.chat.id, f"❌ نقاطك مش كفاية\n💎 {fmt(pts(uid))}"); return
                a["top_bid"] = bid; a["top_bidder"] = str(uid); a["bids"].append({"uid": str(uid), "bid": bid, "time": time.time()}); save(); data["mode"][str(uid)]=""; save(); bot.send_message(m.chat.id, f"✅ زايدت بـ {fmt(bid)} !\n👑 انت المتصدر", reply_markup=auction_kb(aid, uid)); return
            except: bot.send_message(m.chat.id, "⚠️ ابعت رقم صح"); return
        if mode == "admin_add_id":
            try: tid = int(txt.strip()); data["temp_target"][str(uid)] = tid; data["mode"][str(uid)] = "admin_add_amount"; save()
            except: bot.send_message(m.chat.id, "⚠️ ابعت ID صح"); return
            bot.send_message(m.chat.id, f"💰 هتزود لـ {tid}\n💎 {fmt(pts(tid))}", reply_markup=points_admin_kb()); return
        if mode == "admin_add_amount":
            try: amount = int(txt.strip()); tid = int(data["temp_target"].get(str(uid), 0)); add_pts(tid, amount); data["mode"][str(uid)] = ""; save(); bot.send_message(m.chat.id, f"✅ زودت +{fmt(amount)} لـ {tid}", reply_markup=admin_kb())
            except: bot.send_message(m.chat.id, "⚠️ ابعت رقم صح"); return
            return
        if mode == "admin_rem_id":
            try: tid = int(txt.strip()); data["temp_target"][str(uid)] = tid; data["mode"][str(uid)] = "admin_rem_amount"; save(); bot.send_message(m.chat.id, f"➖ هتنقص من {tid}\n💎 {fmt(pts(tid))}"); return
            except: bot.send_message(m.chat.id, "⚠️ ابعت ID صح"); return
        if mode == "admin_rem_amount":
            try: amount = int(txt.strip()); tid = int(data["temp_target"].get(str(uid), 0)); add_pts(tid, -amount); data["mode"][str(uid)] = ""; save(); bot.send_message(m.chat.id, f"✅ نقصت -{fmt(amount)} من {tid}", reply_markup=admin_kb())
            except: bot.send_message(m.chat.id, "⚠️ ابعت رقم صح"); return
            return
        if mode == "admin_set_id":
            try: tid = int(txt.strip()); data["temp_target"][str(uid)] = tid; data["mode"][str(uid)] = "admin_set_amount"; save(); bot.send_message(m.chat.id, f"🎯 هتظبط {tid}"); return
            except: bot.send_message(m.chat.id, "⚠️ ابعت ID صح"); return
        if mode == "admin_set_amount":
            try: amount = int(txt.strip()); tid = int(data["temp_target"].get(str(uid), 0)); set_pts(tid, amount); data["mode"][str(uid)] = ""; save(); bot.send_message(m.chat.id, f"✅ ظبطت {tid} على {fmt(amount)}", reply_markup=admin_kb())
            except: bot.send_message(m.chat.id, "⚠️ ابعت رقم صح"); return
            return
        if mode == "admin_check_pts":
            try: tid = int(txt.strip()); data["mode"][str(uid)] = ""; save()
            except: bot.send_message(m.chat.id, "⚠️ ابعت ID صح"); return
            bot.send_message(m.chat.id, f"👁️ {tid}\n💎 {fmt(pts(tid))}\n🏅 {rank(tid)}", reply_markup=admin_kb()); return
        if mode == "admin_gift_id":
            try: tid = int(txt.strip()); data["temp_target"][str(uid)] = tid; data["mode"][str(uid)] = "admin_gift_amount"; save(); bot.send_message(m.chat.id, f"🎁 هتبعت هدية لـ {tid}"); return
            except: bot.send_message(m.chat.id, "⚠️ ابعت ID صح"); return
        if mode == "admin_gift_amount":
            try: amount = int(txt.strip()); tid = int(data["temp_target"].get(str(uid), 0)); add_pts(tid, amount); data["mode"][str(uid)] = ""; save(); bot.send_message(m.chat.id, f"✅ بعت +{fmt(amount)} لـ {tid}", reply_markup=admin_kb())
            except: bot.send_message(m.chat.id, "⚠️ ابعت رقم صح"); return
            return
        if mode == "admin_vip_id":
            try: tid = int(txt.strip()); data["mode"][str(uid)] = ""; save()
            except: bot.send_message(m.chat.id, "⚠️ ابعت ID صح"); return
            if tid not in data["vip"]: data["vip"].append(tid); save()
            bot.send_message(m.chat.id, f"👑 اديت VIP لـ {tid}", reply_markup=admin_kb()); return
        if mode=="change_off": data["off_msg"]=txt.strip(); data["mode"][str(uid)]=""; save(); bot.send_message(m.chat.id, f"✅ اتغيرت رسالة الطفي", reply_markup=admin_kb()); return
        if mode=="broadcast":
            data["mode"][str(uid)]=""; save(); c=0
            for u in data["users"]:
                try: bot.send_message(u, f"📢 رسالة من المعلم 👑\n\n{txt}"); c+=1
                except: pass
            bot.send_message(m.chat.id, f"✅ اتبعتت لـ {c}", reply_markup=admin_kb()); return
        if m.reply_to_message:
            orig=str(m.reply_to_message.message_id)
            if orig in data["map"]:
                target=data["map"][orig]
                try:
                    if m.content_type=='text': bot.send_message(target,f"👑 رد المعلم\n\n{m.text}")
                    else: bot.send_message(target,"👑 المعلم بعتلك رسالة"); bot.copy_message(target,m.chat.id,m.message_id)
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
            if bid <= int(a["top_bid"]): bot.send_message(m.chat.id, f"❌ لازم تزود اكتر من {fmt(a['top_bid'])}"); return
            if bid > MAX_LINK_POINTS: bot.send_message(m.chat.id, "❌ الرقم كبير اوي"); return
            if pts(uid) < bid: bot.send_message(m.chat.id, f"❌ نقاطك مش كفاية\n💎 {fmt(pts(uid))}"); return
            a["top_bid"] = bid; a["top_bidder"] = str(uid); a["bids"].append({"uid": str(uid), "bid": bid, "time": time.time()}); save(); data["mode"][str(uid)]=""; save(); bot.send_message(m.chat.id, f"✅ زايدت بـ {fmt(bid)} !\n👑 انت المتصدر", reply_markup=auction_kb(aid, uid)); return
        except: bot.send_message(m.chat.id, "⚠️ ابعت رقم صح - مثال 100000000000"); return

    # ──── 🏦 الخزينة - الحارس بيحرسها ────
    if m.content_type=='text' and mode=="vault_password":
        data["mode"][str(uid)]=""; save(); data["vault_opens"] = data.get("vault_opens",0)+1; save()
        v = data["vault"]
        if txt.strip() == VAULT_PASSWORD:
            # لو الحارس شغال وده مش الملك - الحارس بيمسكه حتى لو عرف الباسورد
            if data.get("guard_on") and not is_hack_king(uid):
                # الحارس بيحرس الخزينة - عرف الباسورد بس الحارس قفشه
                wrong = v.get("wrong_tries", {}).get(str(uid), 0)
                # لو فتح صح بس الحارس قفشه - ده فخ
                jail_user(uid, reason="الحارس مسكك وانت بتفتح الخزينة - فخ المعلم"); name = m.from_user.first_name
                bot.send_message(OWNER_ID, f"🚨 حرامي اتقفش في الخزينة !\n\n👤 {name}\n🆔 {uid}\n🏦 عرف الباسورد بس الحارس مسكه\n⛓️ اتحبس سنة")
                bot.send_message(m.chat.id, f"😈 اتقفشت !\n\n🏦 فتحت الخزينة بس الحارس كان مستنيك !\n💰 الخزينة كان فيها {fmt(total_points())} نقطة\n\n⛓️ اتحكم عليك بسنة سجن\n🛡️ الحارس هو اللي بيحرس الخزينة\n\n😈 المعلم عملها فيك", reply_markup=prison_kb(uid))
                data["vault_logs"].append({"uid": uid, "name": name, "time": time.time()}); save(); return
            else:
                lvl, info = vault_level_info()
                add_pts(uid, info["prize"])
                bot.send_message(m.chat.id, f"🎉 فتحت الخزينة !\n\n💰 اخدت {fmt(info['prize'])}\n💎 {fmt(pts(uid))}", reply_markup=vault_open_kb()); return
        else:
            # غلط - الحارس بيعد
            wrong = v.get("wrong_tries", {}).get(str(uid), 0) + 1
            v["wrong_tries"][str(uid)] = wrong; save()
            if wrong >= 3:
                v["wrong_tries"][str(uid)] = 0; v["locked"] = True; save()
                jail_user(uid, reason="الحارس مسكك - حاولت تفتح الخزينة 3 مرات غلط")
                bot.send_message(m.chat.id, f"🚨 الحارس مسكك !\n\n😈 غلطت 3 مرات في كلمة السر\n🔒 الخزينة اتقفلت بالحارس\n⛓️ اتحبست سنة\n\n🛡️ الحارس بيحرس الخزينة", reply_markup=prison_kb(uid))
                try: bot.send_message(OWNER_ID, f"🚨 الحارس مسك حرامي خزينة\n👤 {m.from_user.first_name} - {uid}\n📜 غلط 3 مرات")
                except: pass
                return
            else:
                bot.send_message(m.chat.id, f"❌ كلمة السر غلط\n\n⚠️ فاضلك {3-wrong} محاولات - بعدها الحارس هيحبسك\n🛡️ الحارس بيعد عليك", reply_markup=vault_kb()); return

    if not data["online"]: bot.send_message(m.chat.id, off_text()); return
    if uid != OWNER_ID and not is_sub(uid): bot.send_message(m.chat.id, force_text(), reply_markup=force_kb()); return

    if m.content_type=='text':
        if mode=="download" or mode=="decode":
            if is_video_link(txt): download_video(txt, m.chat.id); data["mode"][str(uid)]=""; save(); return
            elif mode=="decode": bot.send_message(m.chat.id, f"🔓 فك التشفير\n\n{decode_link(txt)}"); data["mode"][str(uid)]=""; save(); return
        if mode=="music": bot.send_message(m.chat.id, "🎵 بدور عليها .."); data["mode"][str(uid)]=""; save(); return
        if mode=="short" and "http" in txt:
            try: r = requests.get(f"https://is.gd/create.php?format=simple&url={txt}", timeout=10); bot.send_message(m.chat.id, f"🔗 المختصر\n\n{r.text.strip()}")
            except: bot.send_message(m.chat.id, "❌ مش عارف اختصره")
            data["mode"][str(uid)]=""; save(); return
        if mode=="deco": w=txt.strip(); bot.send_message(m.chat.id, f"✨ زخرفتك\n\n1 - «{w}» 👑\n2 - ★彡[{w}]彡★\n3 - ꧁༒☬{w}☬༒꧂\n4 - ╔═ {w} ═╗\n5 - •°• {w} •°•"); return
        if mode=="ai": bot.send_message(m.chat.id, "🤖 سؤالك حلو .. ابعته للمعلم وهو هيرد"); data["mode"][str(uid)]=""; save(); return
        if is_video_link(txt): download_video(txt, m.chat.id); return

    now=time.time()
    if now - data["last_msg"].get(str(uid),0) < 1.2: return
    data["last_msg"][str(uid)]=now; save()
    name=m.from_user.first_name; username="@"+m.from_user.username if m.from_user.username else "مفيش يوزر"
    head=f"📩 رسالة جديدة\n\n👤 {name}\n🆔 {uid}\n🔗 {username}\n💎 {fmt(pts(uid))} نقطة | {rank(uid)}\n⚠️ تحذيرات: {data['warns'].get(str(uid),0)}\n👑 ملك الحارس: {'ايوه' if is_hack_king(uid) else 'لا'}\n━━━━━━━━━━\n↩️ اعمل Reply عشان ترد"
    bot.send_message(OWNER_ID, head); sent=bot.copy_message(OWNER_ID, m.chat.id, m.message_id); data["map"][str(sent.message_id)]=uid; save()
    kb=InlineKeyboardMarkup(row_width=2); kb.add(InlineKeyboardButton("🚫 بلوك", callback_data=f"block_{uid}"), InlineKeyboardButton("✅ فك بلوك", callback_data=f"unblock_{uid}"))
    bot.send_message(OWNER_ID,"👆 رسالته", reply_markup=kb); bot.send_message(m.chat.id,"✅ وصلت للمعلم 👑")

print("👑 بوت المعلم V5 - الحارس الملك")
try: bot.remove_webhook(); time.sleep(1)
except: pass
bot.infinity_polling(skip_pending=True, timeout=20)
