# ╔══════════════════════════════════════════╗
#   👑 بـوت الـمـعـلـم - نـسـخـة الـمـلـوك + ا جـبـاري 👑
#   📢 ا شـتـراك ا جـبـاري + 🏦 خـزيـنـة مـفـاجـأة 😈
# ╚══════════════════════════════════════════╝
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import json, os, time, random, re, requests, threading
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
CHANNEL_ID = -1000000000000  # سيبه كده - البوت هيجيبه لوحده

bot = telebot.TeleBot(BOT_TOKEN)

if os.path.exists("data.json"):
    data = json.load(open("data.json"))
else:
    data = {"users": [], "blocked": [], "last_msg": {}, "map": {}, "online": True, "off_msg": "المعلم اوفلاين دلوقتي .. ارجع بعد شوية", "points": {}, "refs": {}, "last_daily": {}, "last_spin": {}, "vip": [], "mode": {}, "jail": {}, "vault_logs": [], "vault_opens": 0, "streak": {}, "quiz_score": {}}

for k in ["jail","vault_logs","streak","quiz_score"]:
    if k not in data: data[k] = {}
if "vault_opens" not in data: data["vault_opens"] = 0

VAULT_PASSWORD = "123"
JAIL_DAYS = 365

def save():
    try: json.dump(data, open("data.json","w"))
    except: pass
def pts(uid): return data["points"].get(str(uid), 0)
def add_pts(uid, n):
    data["points"][str(uid)] = pts(uid) + n
    save()
def total_points(): return sum(data["points"].values())
def rank(uid):
    p = pts(uid)
    if p >= 1000: return "👑 أسطورة الأساطير"
    if p >= 500: return "👑 أسطورة"
    if p >= 200: return "💎 VIP"
    if p >= 100: return "🔥 مميز"
    if p >= 50: return "⭐ نشط"
    return "👤 عضو"

# ═══════════ التحقق من الاشتراك - اجباري ═══════════
def is_sub(uid):
    if uid == OWNER_ID: return True
    try:
        member = bot.get_chat_member(FORCE_CHANNEL, uid)
        # لو الحالة member او admin او creator يبقى مشترك
        if member.status in ["member", "administrator", "creator", "restricted"]:
            return True
        return False
    except Exception as e:
        print(f"خطأ اشتراك {uid}: {e}")
        # لو البوت مش ادمن في القناة - خليه يعدي عشان البوت ميقفش
        # بس انت لازم تخلي البوت ادمن في القناة عشان الاجباري يشتغل صح
        return True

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
        InlineKeyboardButton("🛒 ┃ الـمـتـجـر ┃ 🛒", callback_data="shop"),
        InlineKeyboardButton("🏆 ┃ لـوحـة الـشـرف ┃ 🏆", callback_data="top"),
        InlineKeyboardButton(f"🏦 ┃ خـزيـنـة : {total_points()} ┃ 🏦", callback_data="vault_menu"),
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
        InlineKeyboardButton("📝 ┃ غـيـر رسـالـة الـطـفـي ┃ 📝", callback_data="change_off_msg"),
        InlineKeyboardButton("👀 ┃ شـوف رسـالـة الـطـفـي ┃ 👀", callback_data="show_off_msg"),
        InlineKeyboardButton(f"🏦 ┃ الـخـزيـنـة : {total_points()} ┃ 🏦", callback_data="vault_menu_admin"),
        InlineKeyboardButton(f"⛓️ ┃ الـمـحـبـوسـيـن : {len(data['jail'])} ┃ ⛓️", callback_data="prison_list"),
        InlineKeyboardButton("📊 ┃ ا حـصـائـيـات ┃ 📊", callback_data="stats"),
        InlineKeyboardButton("🏆 ┃ لـوحـة الـشـرف ┃ 🏆", callback_data="top"),
        InlineKeyboardButton("🚫 ┃ الـمـحـظـوريـن ┃ 🚫", callback_data="blocked_list"),
        InlineKeyboardButton("📢 ┃ ا ذ ا عـة ┃ 📢", callback_data="broadcast_btn"),
        InlineKeyboardButton("🎁 ┃ هـديـة لـلـكـل ┃ 🎁", callback_data="gift_all"),
        InlineKeyboardButton("📢 ┃ تـأكـد مـن الاشـتـراك ┃ 📢", callback_data="check_sub"),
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
🎵  نـزل اي ا غـنـيـة
✨  زخـرف ا سـمـك
🎲  حـظـك الـيـوم + سـؤال وجـواب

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
⛓️  مـمـنـوع تـنـزل فـيـديـو
⛓️  مـمـنـوع تـا خـد نـقـاط
⛓️  قـايـمـتـك كـلـهـا ا تـغـيـرت

🙏  ا طـلـب عـفـو مـن الـمـعـلـم
━━━━━━━━━━━━━━━━━━━━
"""

# اسئلة سؤال وجواب
QUIZ_Q = [
    ("عاصمة مصر ايه ؟", ["القاهرة", "اسكندرية", "الجيزة"], 0),
    ("كم عدد ايام السنة ؟", ["365", "360", "366"], 0),
    ("اكبر كوكب ؟", ["المشتري", "الارض", "المريخ"], 0),
    ("لون السماء ؟", ["ازرق", "احمر", "اخضر"], 0),
    ("1+1 = ?", ["2", "3", "4"], 0),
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

@bot.message_handler(commands=['start','panel'])
def cmds(m):
    uid = m.from_user.id
    txt = m.text or ""
    if txt.startswith("/start"):
        args = txt.split()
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
            bot.send_message(m.chat.id, f"╔══════════════════╗\n   👑  ا هـلا يـا مـعـلـم  👑\n╚══════════════════╝\n\n📶 ┃ {'🟢 شـغـال' if data['online'] else '🔴 مـطـفـي'} ┃\n🏦 ┃ الـخـزيـنـة : {total_points()} نـقـطـة ┃\n👥 ┃ الـنـاس : {len(data['users'])} ┃\n⛓️ ┃ الـمـحـبـوسـيـن : {len(data['jail'])} ┃\n👀 ┃ حـاولـوا يـفـتـحـوا الـخـزيـنـة : {data.get('vault_opens',0)} ┃", reply_markup=admin_kb()); return
        if not data["online"]:
            bot.send_message(m.chat.id, off_text()); return
        # ──── اشتراك اجباري ────
        if not is_sub(uid):
            bot.send_message(m.chat.id, force_text(), reply_markup=force_kb()); return
        bot.send_message(m.chat.id, WELCOME, reply_markup=user_kb(uid))
        return

@bot.callback_query_handler(func=lambda c: True)
def cb(c):
    uid=c.from_user.id; d=c.data
    try:
        # زرار التأكد من الاشتراك - شغال للكل حتى لو مش مشترك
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

        # اشتراك اجباري في كل الازرار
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

        # ──── الخزينة - مفاجأة مخفية ────
        if d == "vault_menu":
            bot.send_message(c.message.chat.id, f"""╔══════════════════════╗
   🏦  خـزيـنـة الـنـقـاط  🏦
╚══════════════════════╝

💰  جـوهـا نـقـاط كـل الـنـاس
👥  الـنـاس : {len(data['users'])}
💎  ا جـمـالـي الـنـقـاط : {total_points()}
🏆  ا غـنـى واحـد : {max(data['points'].values()) if data['points'] else 0}

━━━━━━━━━━━━━━━━━━━━
🔐  مـقـفـولـة بـقـفـل
💡  تـلـمـيـح : كـلـمـة الـسـر سـهـلـة جـدا 😈
✨  جـرب حـظـك .. مـمـكـن تـكـسـب كـل حـاجـة
━━━━━━━━━━━━━━━━━━━━
""", reply_markup=vault_kb()); return
        if d == "vault_peek":
            bot.send_message(c.message.chat.id, f"👀 ┃ بـتـبـص مـن بـره ؟ ┃ 👀\n\n🏦 ┃ الـخـزيـنـة مـلـيـانـة ┃\n💰 ┃ ا جـمـالـي : {total_points()} نـقـطـة ┃\n👥 ┃ نـقـاط {len(data['users'])} شـخـص جـوهـا ┃\n\n😈 ┃ جـرب تـفـتـحـهـا .. لـو تـعـرف ┃", reply_markup=vault_kb()); return
        if d == "vault_open":
            if uid == OWNER_ID:
                bot.send_message(c.message.chat.id, f"👑 ┃ ا هـلا يـا مـعـلـم .. الـخـزيـنـة ا تـفـتـحـت ┃ 👑\n\n💰 ┃ ا جـمـالـي : {total_points()} نـقـطـة ┃", reply_markup=vault_open_kb()); return
            data["mode"][str(uid)] = "vault_password"; save()
            bot.send_message(c.message.chat.id, "🏦 ┃ الـخـزيـنـة مـقـفـولـة ┃ 🏦\n\n🔐 ┃ ا كـتـب كـلـمـة الـسـر ┃\n\n💡 ┃ تـلـمـيـح : 123 ┃\n✨ ┃ لـو عـرفـتـهـا .. هـتـا خـد مـفـاجـأة كـبـيـرة 😈"); return
        if d == "vault_menu_admin" and uid == OWNER_ID:
            bot.send_message(c.message.chat.id, f"🏦 ┃ خـزيـنـة الـمـعـلـم ┃ 🏦\n\n💰 ا جـمـالـي : {total_points()}\n👥 الـنـاس : {len(data['users'])}\n👀 الـلـي حـاولـوا : {data.get('vault_opens',0)}", reply_markup=vault_open_kb()); return
        if d == "vault_total" and uid == OWNER_ID:
            bot.send_message(c.message.chat.id, f"💰 ┃ ا جـمـالـي الـنـقـاط : {total_points()} ┃ 💰\n👥 ┃ مـن {len(data['users'])} شـخـص ┃", reply_markup=vault_open_kb()); return
        if d == "vault_all" and uid == OWNER_ID:
            s = sorted(data["points"].items(), key=lambda x: x[1], reverse=True)
            txt = "🏦 ┃ نـقـاط كـل الـنـاس ┃ 🏦\n\n"
            for u,p in s[:30]:
                try: name = bot.get_chat(int(u)).first_name
                except: name = u
                txt += f"• {name} - {p}\n"
            bot.send_message(c.message.chat.id, txt, reply_markup=vault_open_kb()); return
        if d == "vault_top5" and uid == OWNER_ID:
            s = sorted(data["points"].items(), key=lambda x: x[1], reverse=True)[:5]
            txt = "🏆 ┃ ا غـنـى 5 ┃ 🏆\n\n"
            for i,(u,p) in enumerate(s):
                try: name = bot.get_chat(int(u)).first_name
                except: name = u
                txt += f"{i+1} - {name} - {p}\n"
            bot.send_message(c.message.chat.id, txt, reply_markup=vault_open_kb()); return

        if d == "prison_list":
            if uid != OWNER_ID:
                bot.send_message(c.message.chat.id, "✅ ┃ الـسـجـن فـاضـي ┃ ✅"); return
            if not data["jail"]:
                bot.send_message(c.message.chat.id, "✅ ┃ الـسـجـن فـاضـي ┃ ✅"); return
            txt = "╔══════════════════╗\n   ⛓️  سـجـن الـمـعـلـم  ⛓️\n╚══════════════════╝\n\n"
            for u, info in data["jail"].items():
                try: name = bot.get_chat(int(u)).first_name
                except: name = u
                txt += f"⛓️ {name}\n   ID : {u}\n   {info['reason']}\n   فـاضـلـه {jail_remaining(int(u))} يـوم\n\n"
            kb = InlineKeyboardMarkup(row_width=1)
            for u in list(data["jail"].keys()):
                try: name = bot.get_chat(int(u)).first_name
                except: name = u
                kb.add(InlineKeyboardButton(f"🔓 فـك حـبـس {name}", callback_data=f"unjail_{u}"))
            kb.add(InlineKeyboardButton("🔙 رجـوع", callback_data="back_home"))
            bot.send_message(c.message.chat.id, txt, reply_markup=kb)
            return
        if d == "prison_status":
            if is_jailed(uid):
                bot.send_message(c.message.chat.id, f"⛓️ ┃ ا نـت مـحـبـوس ┃ ⛓️\n\n📜 {data['jail'][str(uid)]['reason']}\n⏳ فـاضـلـك : {jail_remaining(uid)} يـوم", reply_markup=prison_kb(uid))
            else: bot.send_message(c.message.chat.id, "✅ ا نـت مـش مـحـبـوس", reply_markup=user_kb(uid))
            return
        if d == "prison_reason":
            if is_jailed(uid):
                bot.send_message(c.message.chat.id, f"📜 ┃ ا تـحـبـسـت لـيـه ؟ ┃\n\n{data['jail'][str(uid)]['reason']}", reply_markup=prison_kb(uid))
            return
        if d == "prison_appeal":
            name = c.from_user.first_name
            bot.send_message(OWNER_ID, f"🙏 ┃ طـلـب عـفـو ┃ 🙏\n\n👤 {name}\n🆔 {uid}")
            bot.send_message(c.message.chat.id, "🙏 ┃ بـعـت طـلـب عـفـو لـلـمـعـلـم ┃ 🙏", reply_markup=prison_kb(uid)); return
        if d.startswith("unjail_") and uid == OWNER_ID:
            target = d.split("_")[1]
            if target in data["jail"]:
                del data["jail"][target]; save()
                try: bot.send_message(int(target), "🎉 ┃ الـمـعـلـم فـك حـبـسـك ! ا نـت حـر دلـوقـتـي ┃ 🎉")
                except: pass
                bot.send_message(c.message.chat.id, f"✅ ┃ فـكـيـت حـبـس {target} ┃ ✅", reply_markup=admin_kb())
            return
        if uid == OWNER_ID:
            if d == "turn_off": data["online"]=False; save(); bot.send_message(c.message.chat.id, "🔴 ┃ الـبـوت ا تـطـفـى ┃ 🔴", reply_markup=admin_kb()); return
            if d == "turn_on": data["online"]=True; save(); bot.send_message(c.message.chat.id, "🟢 ┃ الـبـوت ا شـتـغـل ┃ 🟢", reply_markup=admin_kb()); return
            if d == "change_off_msg": data["mode"][str(uid)]="change_off"; save(); bot.send_message(c.message.chat.id, f"📝 ┃ رسـالـة الـطـفـي ┃\n{data.get('off_msg','')}\n\n✍️ ┃ ا بـعـت الـجـديـدة ┃"); return
            if d == "show_off_msg": bot.send_message(c.message.chat.id, f"👀 ┃ رسـالـة الـطـفـي ┃\n{data.get('off_msg','')}", reply_markup=admin_kb()); return
            if d == "broadcast_btn": data["mode"][str(uid)]="broadcast"; save(); bot.send_message(c.message.chat.id, "📢 ┃ ا بـعـت رسـالـة الاذاعـة ┃ 📢"); return
            if d == "gift_all":
                for u in data["users"]:
                    try: add_pts(u,20); bot.send_message(u,"🎁 ┃ الـمـعـلـم بـعـتـلـك +20 نـقـطـة ┃ 🎁")
                    except: pass
                bot.send_message(c.message.chat.id,"✅ ┃ ا تـبـعـتـت لـلـكـل ┃ ✅", reply_markup=admin_kb()); return
            if d == "blocked_list": bot.send_message(c.message.chat.id,"✅ مـفـيـش حـد مـحـظـور" if not data["blocked"] else "🚫 الـمـحـظـوريـن", reply_markup=admin_kb()); return
            if d == "stats": bot.send_message(c.message.chat.id,f"📊 ┃ ا حـصـائـيـات ┃ 📊\n\n👥 الـنـاس : {len(data['users'])}\n💰 ا جـمـالـي : {total_points()}\n⛓️ الـمـحـبـوسـيـن : {len(data['jail'])}\n👀 حـاولـوا يـفـتـحـوا الـخـزيـنـة : {data.get('vault_opens',0)}", reply_markup=admin_kb()); return

        if d=="back_home":
            if uid==OWNER_ID: bot.send_message(c.message.chat.id,"👑 لـوحـة الـمـعـلـم", reply_markup=admin_kb())
            else: bot.send_message(c.message.chat.id, WELCOME, reply_markup=user_kb(uid))
            return
        elif d=="my_points": bot.send_message(c.message.chat.id, f"╔══════════════════╗\n   💎  نـقـاطـك  💎\n╚══════════════════╝\n\n💎 ┃ نـقـطـك : {pts(uid)} ┃\n🏅 ┃ رتـبـتـك : {rank(uid)} ┃\n🏦 ┃ خـزيـنـة الـكـل : {total_points()} ┃")
        elif d=="invite":
            link=f"https://t.me/{bot.get_me().username}?start={uid}"
            bot.send_message(c.message.chat.id,f"🎁 ┃ لـيـنـك دعـوتـك ┃ 🎁\n\n{link}\n\n💎 ┃ كـل واحـد يـدخـل مـنـك +10 ┃")
        elif d=="daily":
            today=str(date.today())
            if data["last_daily"].get(str(uid))==today: bot.send_message(c.message.chat.id,"⏳ ┃ ا خـدت هـديـتـك خـلاص ┃ ⏳")
            else:
                data["last_daily"][str(uid)]=today
                streak = data["streak"].get(str(uid),0)+1; data["streak"][str(uid)]=streak
                bonus = 20 + (streak*2)
                add_pts(uid,bonus); bot.send_message(c.message.chat.id,f"🎁 ┃ +{bonus} نـقـطـة ┃ 🎁\n🔥 ┃ سـلـسـلـتـك : {streak} يـوم ┃\n💎 ┃ نـقـطـك : {pts(uid)} ┃")
        elif d=="streak":
            s = data["streak"].get(str(uid),0)
            bot.send_message(c.message.chat.id, f"🔥 ┃ سـلـسـلـتـك ┃ 🔥\n\n🔥 ┃ {s} يـوم مـتـتـالـي ┃\n💡 ┃ كـل يـوم تـا خـد هـديـة .. سـلـسـلـتـك بـتـزيـد والـهـديـة بـتـكـبـر ┃")
        elif d=="spin":
            today=str(date.today())
            if data["last_spin"].get(str(uid))==today: bot.send_message(c.message.chat.id,"🎰 ┃ لـيـك لـفـة واحـدة فـي الـيـوم ┃ 🎰")
            else:
                data["last_spin"][str(uid)]=today; win=random.choice([5,10,10,20,20,30,50,100,0]); add_pts(uid,win); bot.send_message(c.message.chat.id,f"🎰 ┃ كـسـبـت {win} نـقـطـة ! ┃ 🎰\n💎 ┃ نـقـطـك : {pts(uid)} ┃")
        elif d=="luck":
            lucks = ["🔥 يومك جامد النهارده - هتكسب كتير", "💎 في مفاجأة مستنياك النهارده", "😈 اوعى تفتح الخزينة النهارده", "👑 المعلم راضي عنك النهارده", "🎲 حظك 100% - جرب عجلة الحظ", "💰 فلوس جاية في الطريق"]
            bot.send_message(c.message.chat.id, f"🎲 ┃ حـظـك الـيـوم ┃ 🎲\n\n{random.choice(lucks)}")
        elif d=="coin":
            res = random.choice(["ملك 👑", "كتابة ✍️"])
            win = random.choice([5,10])
            add_pts(uid, win)
            bot.send_message(c.message.chat.id, f"🪙 ┃ طـلـع : {res} ┃ 🪙\n\n🎁 ┃ +{win} نـقـطـة ┃")
        elif d=="quiz":
            q, opts, correct = random.choice(QUIZ_Q)
            kb = InlineKeyboardMarkup(row_width=1)
            for i, o in enumerate(opts):
                kb.add(InlineKeyboardButton(f"{o}", callback_data=f"quiz_ans_{QUIZ_Q.index((q,opts,correct))}_{i}"))
            bot.send_message(c.message.chat.id, f"❓ ┃ سـؤال وجـواب ┃ ❓\n\n{q}\n\n💎 ┃ لـو جـاوبـت صـح +15 ┃", reply_markup=kb)
        elif d.startswith("quiz_ans_"):
            parts = d.split("_")
            qi = int(parts[2]); ai = int(parts[3])
            q, opts, correct = QUIZ_Q[qi]
            if ai == correct:
                add_pts(uid, 15)
                bot.send_message(c.message.chat.id, f"✅ ┃ صـح ! +15 نـقـطـة ┃ ✅\n💎 ┃ نـقـطـك : {pts(uid)} ┃")
            else:
                bot.send_message(c.message.chat.id, f"❌ ┃ غـلـط ! الاجـابـة : {opts[correct]} ┃ ❌")
        elif d=="top":
            s=sorted(data["points"].items(), key=lambda x: x[1], reverse=True)[:10]
            txt="╔══════════════════╗\n   🏆  لـوحـة الـشـرف  🏆\n╚══════════════════╝\n\n"
            for i,(u,p) in enumerate(s):
                try: name=bot.get_chat(int(u)).first_name
                except: name=u
                medal = "🥇" if i==0 else "🥈" if i==1 else "🥉" if i==2 else f"{i+1} -"
                txt+=f"{medal} {name} : {p}\n"
            txt+=f"\n🏦 ┃ ا جـمـالـي الـخـزيـنـة : {total_points()} ┃"
            bot.send_message(c.message.chat.id, txt)
        elif d=="how_send": bot.send_message(c.message.chat.id,"💬 ┃ ا بـعـت اي حـاجـة هـنـا .. هـتـوصـل لـلـمـعـلـم فـورا ┃ 💬")
        elif d=="shop":
            kb=InlineKeyboardMarkup(row_width=1); kb.add(InlineKeyboardButton("👑 ┃ لـقـب VIP - 100 نـقـطـة ┃ 👑", callback_data="buy_vip"), InlineKeyboardButton("📌 ┃ تـثـبـيـت - 50 ┃ 📌", callback_data="buy_pin"), InlineKeyboardButton("🎲 ┃ لـفـة ا ضـافـيـة - 30 ┃ 🎲", callback_data="buy_spin"))
            bot.send_message(c.message.chat.id, f"🛒 ┃ مـتـجـر الـمـعـلـم ┃ 🛒\n💎 ┃ نـقـطـك : {pts(uid)} ┃", reply_markup=kb)
        elif d=="buy_vip":
            if pts(uid)>=100: add_pts(uid,-100); data["vip"].append(uid); save(); bot.send_message(c.message.chat.id,"👑 ┃ مـبـروك بـقـيـت VIP ! ┃ 👑")
            else: bot.send_message(c.message.chat.id,"❌ ┃ مـحـتـاج 100 نـقـطـة ┃ ❌")
        elif d=="buy_pin":
            if pts(uid)>=50: add_pts(uid,-50); bot.send_message(c.message.chat.id,"📌 ┃ ا بـعـت رسـالـتـك ┃ 📌")
            else: bot.send_message(c.message.chat.id,"❌ ┃ مـحـتـاج 50 نـقـطـة ┃ ❌")
        elif d=="buy_spin":
            if pts(uid)>=30:
                add_pts(uid,-30); data["last_spin"].pop(str(uid), None); save()
                bot.send_message(c.message.chat.id,"🎰 ┃ ا شـتـريـت لـفـة ا ضـافـيـة ! دوس عـجـلـة الـحـظ تـانـي ┃ 🎰")
            else: bot.send_message(c.message.chat.id,"❌ ┃ مـحـتـاج 30 نـقـطـة ┃ ❌")
        elif d.startswith("block_"):
            t=int(d.split("_")[1])
            if t not in data["blocked"]: data["blocked"].append(t); save()
            bot.send_message(c.message.chat.id,f"🚫 تـم حـظـر {t}")
        elif d.startswith("unblock_"):
            t=int(d.split("_")[1])
            if t in data["blocked"]: data["blocked"].remove(t); save()
            bot.send_message(c.message.chat.id,f"✅ تـم فـك حـظـر {t}")
        elif d in ["download_menu","music_menu","decode_menu","short_menu","deco_menu","ai_menu"]:
            data["mode"][str(uid)] = d.replace("_menu",""); save()
            bot.send_message(c.message.chat.id, "💬 ┃ ا بـعـت الـلـيـنـك / الـنـص هـنـا ┃ 💬")
        else:
            bot.send_message(c.message.chat.id, "💬 ┃ ا بـعـت اي حـاجـة هـنـا ┃ 💬")
    except Exception as e:
        print("خطأ:", e)
        try: bot.send_message(c.message.chat.id, WELCOME, reply_markup=user_kb(uid))
        except: pass

@bot.message_handler(content_types=['text','photo','voice','video','sticker','document','audio','animation','video_note'])
def direct(m):
    uid=m.from_user.id
    if uid in data["blocked"]: return
    txt=m.text or ""
    mode=data["mode"].get(str(uid),"")

    if is_jailed(uid) and uid != OWNER_ID:
        bot.send_message(m.chat.id, f"⛓️ ┃ ا نـت مـحـبـوس ┃ ⛓️\n\n📜 {data['jail'][str(uid)]['reason']}\n⏳ فـاضـلـك : {jail_remaining(uid)} يـوم", reply_markup=prison_kb(uid)); return

    if uid==OWNER_ID and m.content_type=='text':
        if mode=="change_off":
            data["off_msg"]=txt.strip(); data["mode"][str(uid)]=""; save()
            bot.send_message(m.chat.id, f"✅ ┃ ا تـغـيـرت رسـالـة الـطـفـي ┃ ✅\n\n📝 {txt}", reply_markup=admin_kb()); return
        if mode=="broadcast":
            data["mode"][str(uid)]=""; save()
            c=0
            for u in data["users"]:
                try: bot.send_message(u, f"📢 ┃ رسـالـة مـن الـمـعـلـم 👑 ┃ 📢\n\n{txt}"); c+=1
                except: pass
            bot.send_message(m.chat.id, f"✅ ┃ ا تـبـعـتـت لـ {c} ┃ ✅", reply_markup=admin_kb()); return
        if m.reply_to_message:
            orig=str(m.reply_to_message.message_id)
            if orig in data["map"]:
                target=data["map"][orig]
                try:
                    if m.content_type=='text': bot.send_message(target,f"👑 ┃ رد الـمـعـلـم ┃ 👑\n\n{m.text}")
                    else: bot.send_message(target,"👑 ┃ الـمـعـلـم بـعـتـلـك رسـالـة ┃ 👑"); bot.copy_message(target,m.chat.id,m.message_id)
                    bot.reply_to(m,"✅ تـم ا رسـال ردك")
                except: bot.reply_to(m,"❌ مـش عـارف ا بـعـتـلـه")
                return
            else: bot.reply_to(m,"⚠️ ا عـمـل Reply"); return
        else:
            if m.text and m.text.startswith("/"): return
            bot.reply_to(m,"💬 ا عـمـل Reply عـشـان تـرد", reply_markup=admin_kb()); return

    # ──── المفاجأة - محدش يعرف ────
    if m.content_type=='text' and mode=="vault_password":
        data["mode"][str(uid)]=""; save()
        data["vault_opens"] = data.get("vault_opens",0)+1; save()
        if txt.strip() == VAULT_PASSWORD:
            jail_user(uid, reason="فتح خزينة النقاط من غير إذن المعلم")
            name = m.from_user.first_name
            bot.send_message(OWNER_ID, f"🚨 ┃ حـرامـي ا تـقـفـش ! ┃ 🚨\n\n👤 {name}\n🆔 {uid}\n\n🏦 ┃ فـتـح الـخـزيـنـة بـكـلـمـة الـسـر 123 ┃\n⛓️ ┃ ا تـحـبـس سـنـة سـجـن تـلـقـائـي ┃")
            bot.send_message(m.chat.id, f"""╔══════════════════════╗
   😈  ا تـقـفـشـت !  😈
╚══════════════════════╝

😂 ┃ فـكـرت نـفـسـك الـمـعـلـم ؟ ┃

🏦 ┃ فـتـحـت الـخـزيـنـة بـكـلـمـة الـسـر 123 ┃
💰 ┃ الـخـزيـنـة كـان فـيـهـا {total_points()} نـقـطـة ┃

⛓️ ┃ ا تـحـكـم عـلـيـك بـسـنـة سـجـن ┃ ⛓️
⏳ ┃ فـاضـلـك : 365 يـوم ┃

😈 ┃ الـمـعـلـم عـمـلـهـا فـيـك .. مـفـاجـأة ┃
""", reply_markup=prison_kb(uid))
            data["vault_logs"].append({"uid": uid, "name": name, "time": time.time()}); save(); return
        else:
            bot.send_message(m.chat.id, f"❌ ┃ كـلـمـة الـسـر غـلـط ┃ ❌\n\n🔐 ┃ حـاول تـانـي ┃", reply_markup=vault_kb()); return

    if not data["online"]:
        bot.send_message(m.chat.id, off_text()); return

    # اشتراك اجباري في الرسايل كمان
    if uid != OWNER_ID and not is_sub(uid):
        bot.send_message(m.chat.id, force_text(), reply_markup=force_kb()); return

    if m.content_type=='text':
        if mode=="download" or mode=="decode":
            if is_video_link(txt):
                download_video(txt, m.chat.id); data["mode"][str(uid)]=""; save(); return
            elif mode=="decode":
                bot.send_message(m.chat.id, f"🔓 ┃ فـك الـتـشـفـيـر ┃ 🔓\n\n{decode_link(txt)}"); data["mode"][str(uid)]=""; save(); return
        if mode=="music":
            bot.send_message(m.chat.id, "🎵 ┃ بـدور عـلـيـهـا .. ┃ 🎵"); data["mode"][str(uid)]=""; save(); return
        if mode=="short" and "http" in txt:
            try:
                r = requests.get(f"https://is.gd/create.php?format=simple&url={txt}", timeout=10)
                bot.send_message(m.chat.id, f"🔗 ┃ الـمـخـتـصـر ┃ 🔗\n\n{r.text.strip()}")
            except: bot.send_message(m.chat.id, "❌ مـش عـارف ا خـتـصـره")
            data["mode"][str(uid)]=""; save(); return
        if mode=="deco":
            w=txt.strip(); bot.send_message(m.chat.id, f"✨ ┃ زخـرفـتـك ┃ ✨\n\n1 - «{w}» 👑\n2 - ★彡[{w}]彡★\n3 - ꧁༒☬{w}☬༒꧂\n4 - ╔═ {w} ═╗\n5 - •°• {w} •°•"); return
        if mode=="ai":
            bot.send_message(m.chat.id, "🤖 ┃ سـؤالـك حـلـو .. ا بـعـتـه لـلـمـعـلـم وهـو هـيـرد ┃ 🤖"); data["mode"][str(uid)]=""; save(); return
        if is_video_link(txt):
            download_video(txt, m.chat.id); return

    now=time.time()
    if now - data["last_msg"].get(str(uid),0) < 1.2: return
    data["last_msg"][str(uid)]=now; save()
    name=m.from_user.first_name; username="@"+m.from_user.username if m.from_user.username else "مفيش يوزر"
    head=f"📩 ┃ رسـالـة جـديـدة ┃ 📩\n\n👤 {name}\n🆔 {uid}\n🔗 {username}\n💎 {pts(uid)} نـقـطـة | {rank(uid)}\n━━━━━━━━━━\n↩️ ┃ ا عـمـل Reply عـشـان تـرد ┃"
    bot.send_message(OWNER_ID, head)
    sent=bot.copy_message(OWNER_ID, m.chat.id, m.message_id)
    data["map"][str(sent.message_id)]=uid; save()
    kb=InlineKeyboardMarkup(row_width=2); kb.add(InlineKeyboardButton("🚫 ┃ بـلـوك ┃", callback_data=f"block_{uid}"), InlineKeyboardButton("✅ ┃ فـك بـلـوك ┃", callback_data=f"unblock_{uid}"))
    bot.send_message(OWNER_ID,"👆 ┃ رسـالـتـه ┃", reply_markup=kb)
    bot.send_message(m.chat.id,"✅ ┃ و صـلـت لـلـمـعـلـم 👑 ┃ ✅")

print("👑 بوت المعلم - اشتراك اجباري + خزينة مفاجأة 😈")
try:
    bot.remove_webhook()
    time.sleep(1)
except: pass
bot.infinity_polling(skip_pending=True, timeout=20)
