import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import json, os, time, random, re, requests, base64, urllib.parse, threading
from datetime import date, datetime, timedelta
from flask import Flask

# ===== Flask عشان Render ميفصلش =====
app = Flask(__name__)
@app.route('/')
def home():
    return "بوت المعلم شغال 🔥👑"

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

threading.Thread(target=run_flask, daemon=True).start()

# ===== اعدادات البوت =====
BOT_TOKEN = os.getenv("BOT_TOKEN")
OWNER_ID = 8188263997
OWNER_USERNAME = "@adi_amr"
FORCE_CHANNEL = "@yuoe80"
FORCE_LINK = "https://t.me/yuoe80"

bot = telebot.TeleBot(BOT_TOKEN)

if os.path.exists("data.json"):
    data = json.load(open("data.json"))
else:
    data = {"users": [], "blocked": [], "last_msg": {}, "map": {}, "online": True, "off_msg": "المعلم اوفلاين دلوقتي .. ارجع بعد شوية 👑", "points": {}, "refs": {}, "last_daily": {}, "last_spin": {}, "vip": [], "mode": {}, "xo": {}, "glitch_used": {}, "boom_count": {}, "clicks": {}, "jail": {}, "vault_logs": []}

if "jail" not in data: data["jail"] = {}
if "vault_logs" not in data: data["vault_logs"] = []

VAULT_PASSWORD = "123"
JAIL_DAYS = 365

def save(): json.dump(data, open("data.json","w"))
def pts(uid): return data["points"].get(str(uid), 0)
def add_pts(uid, n):
    data["points"][str(uid)] = pts(uid) + n
    save()
def rank(uid):
    p = pts(uid)
    if p >= 1000: return "👑 أسطورة الأساطير"
    if p >= 500: return "👑 أسطورة"
    if p >= 200: return "💎 VIP"
    if p >= 100: return "🔥 مميز"
    if p >= 50: return "⭐ نشط"
    return "👤 عضو"
def is_sub(uid):
    try:
        s = bot.get_chat_member(FORCE_CHANNEL, uid).status
        return s in ["member","administrator","creator"]
    except: return False

# ===== السجن =====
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
    return f"""╔══════════════════╗
   🔴  الـبـوت مـطـفـي  🔴
╚══════════════════╝

{data.get('off_msg','')}

━━━━━━━━━━━━━━━━━━
👑 الـمـعـلـم : عـدي عـمـرو
📢 @yuoe80
"""

def force_kb():
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(InlineKeyboardButton("📢  ا شـتـرك فـي قـنـاة الـمـعـلـم  📢", url=FORCE_LINK),
           InlineKeyboardButton("✅  ا نـا ا شـتـركـت - تـحـقـق  ✅", callback_data="check_sub"))
    return kb

def user_kb(uid):
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("💬  كـلـم الـمـعـلـم  💬", callback_data="how_send"),
        InlineKeyboardButton("📥  تـنـزيـل فـيـديـو  📥", callback_data="download_menu"),
        InlineKeyboardButton("🎵  تـنـزيـل ا غـنـيـة  🎵", callback_data="music_menu"),
        InlineKeyboardButton("🔐  فـك تـشـفـيـر  🔐", callback_data="decode_menu"),
        InlineKeyboardButton("🔗  ا خـتـصـار رابـط  🔗", callback_data="short_menu"),
        InlineKeyboardButton("✨  زخـرفـة  ✨", callback_data="deco_menu"),
        InlineKeyboardButton("🤖  ا سـأل الـذكـاء  🤖", callback_data="ai_menu"),
        InlineKeyboardButton("🐛  طـفـرات سـريـة  🐛", callback_data="glitch_menu"),
        InlineKeyboardButton("🎁  دعـوتـي  🎁", callback_data="invite"),
        InlineKeyboardButton("💎  نـقـاطـي  💎", callback_data="my_points"),
        InlineKeyboardButton("🎁  هـديـة الـيـوم  🎁", callback_data="daily"),
        InlineKeyboardButton("🎰  عـجـلـة الـحـظ  🎰", callback_data="spin"),
        InlineKeyboardButton("🛒  الـمـتـجـر  🛒", callback_data="shop"),
        InlineKeyboardButton("🏆  لـوحـة الـشـرف  🏆", callback_data="top"),
        InlineKeyboardButton("🏦  خـزيـنـة الـنـقـاط  🏦", callback_data="vault_menu"),
        InlineKeyboardButton("⛓️  سـنـة سـجـن  ⛓️", callback_data="prison_list"),
        InlineKeyboardButton("👑  الـمـعـلـم  👑", callback_data="owner"),
        InlineKeyboardButton("📢  الـقـنـاة  📢", url=FORCE_LINK),
    )
    return kb

def prison_kb(uid):
    kb = InlineKeyboardMarkup(row_width=1)
    left = jail_remaining(uid)
    kb.add(
        InlineKeyboardButton(f"⛓️  فـاضـلـك {left} يـوم فـي الـسـجـن  ⛓️", callback_data="prison_status"),
        InlineKeyboardButton("📜  لـيـه ا تـحـبـسـت ؟  📜", callback_data="prison_reason"),
        InlineKeyboardButton("🙏  ا طـلـب عـفـو مـن الـمـعـلـم  🙏", callback_data="prison_appeal"),
        InlineKeyboardButton("🏦  الـخـزيـنـة - مـمـنـوعـة  🚫", callback_data="vault_menu"),
        InlineKeyboardButton("⛓️  الـمـحـبـوسـيـن  ⛓️", callback_data="prison_list"),
        InlineKeyboardButton("👑  الـمـعـلـم  👑", callback_data="owner"),
    )
    return kb

def vault_kb():
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(
        InlineKeyboardButton("🔓  ا فـتـح الـخـزيـنـة  🔓", callback_data="vault_open"),
        InlineKeyboardButton("👀  شـوف الـخـزيـنـة مـن بـره  👀", callback_data="vault_peek"),
        InlineKeyboardButton("🔙  رجـوع  🔙", callback_data="back_home"),
    )
    return kb

def vault_open_kb():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("💰  ا جـمـالـي الـنـقـاط  💰", callback_data="vault_total"),
        InlineKeyboardButton("👥  نـقـاط كـل الـنـاس  👥", callback_data="vault_all"),
        InlineKeyboardButton("🏆  ا غـنـى 5  🏆", callback_data="vault_top5"),
        InlineKeyboardButton("🔙  ا قـفـل الـخـزيـنـة  🔒", callback_data="back_home"),
    )
    return kb

def admin_kb():
    kb = InlineKeyboardMarkup(row_width=2)
    if data["online"]:
        kb.add(InlineKeyboardButton("🔴  طـفـي الـبـوت  🔴", callback_data="turn_off"))
    else:
        kb.add(InlineKeyboardButton("🟢  شـغـل الـبـوت  🟢", callback_data="turn_on"))
    kb.add(
        InlineKeyboardButton("📝  غـيـر رسـالـة الـطـفـي  📝", callback_data="change_off_msg"),
        InlineKeyboardButton("👀  شـوف رسـالـة الـطـفـي  👀", callback_data="show_off_msg"),
        InlineKeyboardButton("🏦  ا فـتـح الـخـزيـنـة  🏦", callback_data="vault_menu_admin"),
        InlineKeyboardButton("⛓️  سـنـة سـجـن  ⛓️", callback_data="prison_list"),
        InlineKeyboardButton("📊  ا حـصـائـيـات  📊", callback_data="stats"),
        InlineKeyboardButton("🏆  لـوحـة الـشـرف  🏆", callback_data="top"),
        InlineKeyboardButton("🚫  الـمـحـظـوريـن  🚫", callback_data="blocked_list"),
        InlineKeyboardButton("📢  ا ذ ا عـة  📢", callback_data="broadcast_btn"),
        InlineKeyboardButton("🎁  هـديـة لـلـكـل  🎁", callback_data="gift_all"),
        InlineKeyboardButton("🐛  طـفـرة لـلـكـل +100  🐛", callback_data="glitch_all"),
    )
    return kb

WELCOME = """╔══════════════════╗
   👑  مـمـلـكـة الـمـعـلـم  👑
╚══════════════════╝

🔥  الـمـعـلـم : عـدي عـمـرو
💎  الـيـوزر : @adi_amr
📢  الـقـنـاة : @yuoe80

━━━━━━━━━━━━━━━━━━
💬  كـلـم الـمـعـلـم مـبـاشـر
📥  نـزل اي فـيـديـو - حـتـى الـمـشـفـر
🏦  خـزيـنـة الـنـقـاط - ا وعـى تـفـتـحـهـا !
⛓️  الـلـي يـفـتـحـهـا غـيـر الـمـعـلـم سـنـة سـجـن
🐛  فـي طـفـرات سـريـة بـتـزود نـقـاطـك !
"""

PRISON_WELCOME = """╔══════════════════╗
   ⛓️  سـجـن الـمـعـلـم  ⛓️
╚══════════════════╝

😂  ا نـت مـحـبـوس سـنـة !

━━━━━━━━━━━━━━━━━━
⛓️  مـمـنـوع تـنـزل فـيـديـو
⛓️  مـمـنـوع تـا خـد نـقـاط
⛓️  قـايـمـتـك كـلـهـا ا تـغـيـرت

🙏  ا طـلـب عـفـو مـن الـمـعـلـم
"""

# ===== دوال مساعدة =====
def decode_link(text):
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
def shorten(url):
    try:
        r = requests.get(f"https://is.gd/create.php?format=simple&url={url}", timeout=10)
        if "http" in r.text: return r.text.strip()
    except: pass
    return None
def download_video(raw, chat_id, only_audio=False):
    bot.send_message(chat_id, "🔐 **بـفـك تـشـفـيـر الـلـيـنـك ..**")
    decoded = decode_link(raw)
    bot.send_message(chat_id, "⏳ **جـاري الـتـنـزيـل ..** 🔥")
    try:
        import yt_dlp
        opts = {'format': 'bestaudio/best' if only_audio else 'mp4/best/best','outtmpl': 'dl_%(id)s.%(ext)s', 'quiet': True, 'no_warnings': True, 'max_filesize': 50*1024*1024, 'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3'}] if only_audio else []}
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(decoded, download=True)
            fn = ydl.prepare_filename(info)
            if only_audio: fn = os.path.splitext(fn)[0] + ".mp3"
            title = info.get('title','')[:80]
            with open(fn,'rb') as f:
                if only_audio: bot.send_audio(chat_id, f, caption=f"🎵 **{title}**\n\n📥 بوت المعلم 👑 @yuoe80")
                else: bot.send_video(chat_id, f, caption=f"🎬 **{title}**\n\n📥 بوت المعلم 👑 @yuoe80")
            os.remove(fn); add_pts(chat_id, 2); return True
    except:
        bot.send_message(chat_id, f"⚠️ **مـش قـدرت انـزلـه**\n\n🔗 `{decoded}`"); return False
def download_music(name, chat_id):
    bot.send_message(chat_id, f"🎵 **بـدور عـلـى : {name} ..**")
    try:
        import yt_dlp
        opts = {'format':'bestaudio/best','outtmpl':'music_%(id)s.%(ext)s','quiet':True,'no_warnings':True,'default_search':'ytsearch1','postprocessors':[{'key':'FFmpegExtractAudio','preferredcodec':'mp3'}]}
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(name, download=True)
            if 'entries' in info: info = info['entries'][0]
            fn = ydl.prepare_filename(info); fn = os.path.splitext(fn)[0]+".mp3"
            with open(fn,'rb') as f: bot.send_audio(chat_id, f, caption=f"🎵 **{info.get('title','')}**\n\n📥 بوت المعلم 👑 @yuoe80")
            os.remove(fn); add_pts(chat_id, 3)
    except: bot.send_message(chat_id, "❌ مش لقيت الاغنية .. جرب اسم تاني")

@bot.message_handler(commands=['start','panel'])
def cmds(m):
    uid = m.from_user.id
    txt = m.text or ""
    if txt.startswith("/start"):
        args = txt.split()
        if len(args)>1 and args[1].isdigit() and int(args[1])!=uid and str(uid) not in data.get("refs",{}):
            data["refs"][str(uid)]=args[1]; data["points"][args[1]] = data["points"].get(args[1],0)+10
            try: bot.send_message(int(args[1]), f"🎉 **واحد دخل من دعوتك ! +10 نقاط**")
            except: pass
        if uid not in data["users"]: data["users"].append(uid); save()
        if uid in data["blocked"]: bot.send_message(m.chat.id,"🚫 **انـت مـحـظـور**"); return
        if is_jailed(uid) and uid != OWNER_ID:
            left = jail_remaining(uid)
            bot.send_message(m.chat.id, PRISON_WELCOME + f"\n\n⛓️ **فـاضـلـك : {left} يـوم**\n📜 **السبب : {data['jail'][str(uid)]['reason']}**", reply_markup=prison_kb(uid)); return
        if uid == OWNER_ID:
            bot.send_message(m.chat.id, f"👑 **ا هـلا يـا مـعـلـم**\n\n📶 {'🟢 شغال' if data['online'] else '🔴 مطفي'}\n🏦 الخزينة : {sum(data['points'].values())} نقطة\n⛓️ المحبوسين : {len(data['jail'])}\n👥 الناس : {len(data['users'])}", reply_markup=admin_kb(), parse_mode="Markdown"); return
        if not data["online"]:
            bot.send_message(m.chat.id, off_text()); return
        if not is_sub(uid):
            bot.send_message(m.chat.id, "⚠️ **ا شـتـرك فـي قـنـاة الـمـعـلـم ا لا ول**\n📢 @yuoe80", reply_markup=force_kb(), parse_mode="Markdown"); return
        bot.send_message(m.chat.id, WELCOME, reply_markup=user_kb(uid), parse_mode="Markdown")
        return

@bot.callback_query_handler(func=lambda c: True)
def cb(c):
    uid=c.from_user.id; d=c.data
    if is_jailed(uid) and uid != OWNER_ID:
        if d in ["prison_status","prison_reason","prison_appeal","prison_list","vault_menu","owner"]:
            pass
        else:
            left = jail_remaining(uid)
            bot.answer_callback_query(c.id, f"⛓️ انت محبوس ! فاضلك {left} يوم", show_alert=True)
            bot.send_message(c.message.chat.id, f"⛓️ **ا نـت مـحـبـوس سـنـة سـجـن !**\n\n📜 {data['jail'][str(uid)]['reason']}\n⏳ فاضلك : {left} يوم", reply_markup=prison_kb(uid)); return
    if not data["online"] and uid != OWNER_ID:
        bot.send_message(c.message.chat.id, off_text()); return
    # الخزينة
    if d == "vault_menu":
        bot.send_message(c.message.chat.id, f"""╔══════════════════╗
   🏦  خـزيـنـة الـنـقـاط  🏦
╚══════════════════╝

💰 **جـوهـا نـقـاط كـل الـنـاس**
👥 **الناس : {len(data['users'])}**
💎 **اجمالي : {sum(data['points'].values())}**

🔐 **مقفولة بقفل - كلمة السر 123**
⚠️ **اللي يفتحها غير المعلم .. سنة سجن ⛓️**
""", reply_markup=vault_kb()); return
    if d == "vault_peek":
        bot.send_message(c.message.chat.id, f"👀 **بـتـبـص مـن بـره ؟**\n\n🏦 **الخزينة مليانة**\n💰 **اجمالي : {sum(data['points'].values())} نقطة**", reply_markup=vault_kb()); return
    if d == "vault_open":
        if uid == OWNER_ID:
            bot.send_message(c.message.chat.id, f"👑 **اهلا يا معلم .. الخزينة اتفتحت**\n\n💰 **اجمالي : {sum(data['points'].values())} نقطة**", reply_markup=vault_open_kb()); return
        data["mode"][str(uid)] = "vault_password"; save()
        bot.send_message(c.message.chat.id, "🏦 **الـخـزيـنـة مـقـفـولـة**\n\n🔐 **ا كـتـب كـلـمـة الـسـر**\n\n💡 **تلميح : 123**\n\n⚠️ **لو كتبتها وانت مش المعلم .. سنة سجن**"); return
    if d == "vault_menu_admin" and uid == OWNER_ID:
        bot.send_message(c.message.chat.id, f"🏦 **خـزيـنـة الـمـعـلـم**\n\n💰 اجمالي : {sum(data['points'].values())}\n👥 الناس : {len(data['users'])}", reply_markup=vault_open_kb()); return
    if d == "vault_total" and uid == OWNER_ID:
        bot.send_message(c.message.chat.id, f"💰 **ا جـمـالـي : {sum(data['points'].values())}**", reply_markup=vault_open_kb()); return
    if d == "vault_all" and uid == OWNER_ID:
        s = sorted(data["points"].items(), key=lambda x: x[1], reverse=True)
        txt = "🏦 **نـقـاط كـل الـنـاس**\n\n"
        for u,p in s[:30]:
            try: name = bot.get_chat(int(u)).first_name
            except: name = u
            txt += f"• {name} - **{p}**\n"
        bot.send_message(c.message.chat.id, txt, parse_mode="Markdown", reply_markup=vault_open_kb()); return
    if d == "vault_top5" and uid == OWNER_ID:
        s = sorted(data["points"].items(), key=lambda x: x[1], reverse=True)[:5]
        txt = "🏆 **ا غـنـى 5**\n\n"
        for i,(u,p) in enumerate(s):
            try: name = bot.get_chat(int(u)).first_name
            except: name = u
            txt += f"{i+1} - {name} - **{p}**\n"
        bot.send_message(c.message.chat.id, txt, parse_mode="Markdown", reply_markup=vault_open_kb()); return
    # السجن
    if d == "prison_list":
        if not data["jail"]:
            bot.send_message(c.message.chat.id, "✅ **السجن فاضي .. مفيش حد محبوس**"); return
        txt = "╔══════════════════╗\n   ⛓️  سـجـن الـمـعـلـم  ⛓️\n╚══════════════════╝\n\n"
        for u, info in data["jail"].items():
            try: name = bot.get_chat(int(u)).first_name
            except: name = u
            txt += f"⛓️ **{name}**\n   🆔 `{u}`\n   📜 {info['reason']}\n   ⏳ فاضله {jail_remaining(int(u))} يوم\n\n"
        if uid == OWNER_ID:
            kb = InlineKeyboardMarkup(row_width=1)
            for u in list(data["jail"].keys()):
                try: name = bot.get_chat(int(u)).first_name
                except: name = u
                kb.add(InlineKeyboardButton(f"🔓 فك حبس {name}", callback_data=f"unjail_{u}"))
            kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back_home"))
            bot.send_message(c.message.chat.id, txt, reply_markup=kb, parse_mode="Markdown")
        else:
            bot.send_message(c.message.chat.id, txt, parse_mode="Markdown")
        return
    if d == "prison_status":
        if is_jailed(uid):
            bot.send_message(c.message.chat.id, f"⛓️ **انت محبوس**\n\n📜 {data['jail'][str(uid)]['reason']}\n⏳ فاضلك : {jail_remaining(uid)} يوم", reply_markup=prison_kb(uid))
        else: bot.send_message(c.message.chat.id, "✅ انت مش محبوس", reply_markup=user_kb(uid))
        return
    if d == "prison_reason":
        if is_jailed(uid):
            bot.send_message(c.message.chat.id, f"📜 **ا تـحـبـسـت لـيـه ؟**\n\n{data['jail'][str(uid)]['reason']}", reply_markup=prison_kb(uid))
        return
    if d == "prison_appeal":
        name = c.from_user.first_name
        bot.send_message(OWNER_ID, f"🙏 **طـلـب عـفـو**\n\n👤 {name}\n🆔 `{uid}`\n📜 {data['jail'].get(str(uid),{}).get('reason','')}")
        bot.send_message(c.message.chat.id, "🙏 **بـعـت طـلـب عـفـو لـلـمـعـلـم**", reply_markup=prison_kb(uid)); return
    if d.startswith("unjail_") and uid == OWNER_ID:
        target = d.split("_")[1]
        if target in data["jail"]:
            del data["jail"][target]; save()
            try: bot.send_message(int(target), "🎉 **المعلم فك حبسك ! انت حر دلوقتي**")
            except: pass
            bot.send_message(c.message.chat.id, f"✅ **فكيت حبس `{target}`**", reply_markup=admin_kb())
        return
    # ازرار المعلم
    if uid == OWNER_ID:
        if d == "turn_off": data["online"]=False; save(); bot.send_message(c.message.chat.id, f"🔴 **البوت اتطفى**\n\n📝 {data.get('off_msg','')}", reply_markup=admin_kb()); return
        if d == "turn_on": data["online"]=True; save(); bot.send_message(c.message.chat.id, "🟢 **البوت اشتغل**", reply_markup=admin_kb()); return
        if d == "change_off_msg": data["mode"][str(uid)]="change_off"; save(); bot.send_message(c.message.chat.id, f"📝 **رسالة الطفي :**\n{data.get('off_msg','')}\n\n✍️ **ابعت الجديدة**"); return
        if d == "show_off_msg": bot.send_message(c.message.chat.id, f"👀 **رسالة الطفي :**\n{data.get('off_msg','')}", reply_markup=admin_kb()); return
        if d == "broadcast_btn": data["mode"][str(uid)]="broadcast"; save(); bot.send_message(c.message.chat.id, "📢 **ابعت رسالة الاذاعة**"); return
        if d == "gift_all":
            for u in data["users"]:
                try: add_pts(u,20); bot.send_message(u,"🎁 **المعلم بعتلك +20 نقطة**")
                except: pass
            bot.send_message(c.message.chat.id,"✅ اتبعتت للكل", reply_markup=admin_kb()); return
        if d == "glitch_all":
            for u in data["users"]:
                try: add_pts(u,100); bot.send_message(u,"🐛 **طفرة للكل +100**")
                except: pass
            bot.send_message(c.message.chat.id,"✅ طفرة اتبعتت للكل", reply_markup=admin_kb()); return
        if d == "blocked_list": bot.send_message(c.message.chat.id,"✅ مفيش حد محظور" if not data["blocked"] else "🚫 المحظورين", reply_markup=admin_kb()); return
        if d == "stats": bot.send_message(c.message.chat.id,f"📊 **احصائيات**\n\n👥 {len(data['users'])}\n💰 {sum(data['points'].values())}\n⛓️ {len(data['jail'])} محبوس", reply_markup=admin_kb()); return
    if d=="check_sub":
        if is_sub(uid): bot.send_message(c.message.chat.id,"✅ **اشتركت .. اهلا بيك 🔥**"); bot.send_message(c.message.chat.id, WELCOME, reply_markup=user_kb(uid), parse_mode="Markdown")
        else: bot.answer_callback_query(c.id,"❌ لسه مش مشترك", show_alert=True)
        return
    if uid!=OWNER_ID and not is_sub(uid): bot.send_message(c.message.chat.id,"⚠️ **اشترك الاول**", reply_markup=force_kb()); return
    if d=="back_home":
        if uid==OWNER_ID: bot.send_message(c.message.chat.id,"👑 لوحة المعلم", reply_markup=admin_kb())
        else: bot.send_message(c.message.chat.id, WELCOME, reply_markup=user_kb(uid), parse_mode="Markdown")
        return
    elif d=="my_points": bot.send_message(c.message.chat.id, f"💎 **نـقـطـك : {pts(uid)}**\n🏅 **رتـبـتـك : {rank(uid)}**")
    elif d=="owner": bot.send_message(c.message.chat.id,f"👑 **الـمـعـلـم : عـدي عـمـرو**\n💎 {OWNER_USERNAME}\n📢 {FORCE_LINK}")
    elif d=="invite":
        link=f"https://t.me/{bot.get_me().username}?start={uid}"
        bot.send_message(c.message.chat.id,f"🎁 **لـيـنـك دعـوتـك :**\n`{link}`", parse_mode="Markdown")
    elif d=="daily":
        today=str(date.today())
        if data["last_daily"].get(str(uid))==today: bot.send_message(c.message.chat.id,"⏳ **اخدت هديتك**")
        else: data["last_daily"][str(uid)]=today; add_pts(uid,20); bot.send_message(c.message.chat.id,f"🎁 **+20 نقطة**")
    elif d=="spin":
        today=str(date.today())
        if data["last_spin"].get(str(uid))==today: bot.send_message(c.message.chat.id,"🎰 **ليك لفة واحدة**")
        else:
            data["last_spin"][str(uid)]=today; win=random.choice([5,10,10,20,20,30,50,100,0]); add_pts(uid,win); bot.send_message(c.message.chat.id,f"🎰 **كـسـبـت {win} نقطة !**")
    elif d=="top":
        s=sorted(data["points"].items(), key=lambda x: x[1], reverse=True)[:10]
        txt="🏆 **لوحة الشرف**\n\n"
        for i,(u,p) in enumerate(s):
            try: name=bot.get_chat(int(u)).first_name
            except: name=u
            txt+=f"{i+1} - {name} - **{p}**\n"
        bot.send_message(c.message.chat.id, txt, parse_mode="Markdown")
    elif d=="how_send": bot.send_message(c.message.chat.id,"💬 **ابعت اي حاجة هنا .. هتوصل للمعلم فورا**")
    elif d=="shop":
        kb=InlineKeyboardMarkup(row_width=1); kb.add(InlineKeyboardButton("👑 لقب VIP - 100 نقطة", callback_data="buy_vip"), InlineKeyboardButton("📌 تثبيت رسالة - 50", callback_data="buy_pin"))
        bot.send_message(c.message.chat.id, f"🛒 **متجر المعلم**\n💎 نقطك : {pts(uid)}", reply_markup=kb)
    elif d=="buy_vip":
        if pts(uid)>=100: add_pts(uid,-100); data["vip"].append(uid); save(); bot.send_message(c.message.chat.id,"👑 **مبروك بقيت VIP !**")
        else: bot.send_message(c.message.chat.id,"❌ محتاج 100 نقطة")
    elif d=="buy_pin":
        if pts(uid)>=50: add_pts(uid,-50); bot.send_message(c.message.chat.id,"📌 **ابعت رسالتك**")
        else: bot.send_message(c.message.chat.id,"❌ محتاج 50 نقطة")
    elif d.startswith("block_"):
        t=int(d.split("_")[1])
        if t not in data["blocked"]: data["blocked"].append(t); save()
        bot.send_message(c.message.chat.id,f"🚫 تم حظر `{t}`")
    elif d.startswith("unblock_"):
        t=int(d.split("_")[1])
        if t in data["blocked"]: data["blocked"].remove(t); save()
        bot.send_message(c.message.chat.id,f"✅ تم فك حظر `{t}`")
    elif d in ["download_menu","music_menu","decode_menu","short_menu","deco_menu","ai_menu"]:
        # خلي المود يتحدد من الزرار
        data["mode"][str(uid)] = d.replace("_menu",""); save()
        bot.send_message(c.message.chat.id, "💬 **ا بـعـت الـلـيـنـك / الـنـص هـنـا**")
    else:
        bot.send_message(c.message.chat.id, "💬 **ا بـعـت اي حـاجـة هـنـا**")

@bot.message_handler(content_types=['text','photo','voice','video','sticker','document','audio','animation','video_note'])
def direct(m):
    uid=m.from_user.id
    if uid in data["blocked"]: return
    txt=m.text or ""
    mode=data["mode"].get(str(uid),"")

    if is_jailed(uid) and uid != OWNER_ID:
        bot.send_message(m.chat.id, f"⛓️ **ا نـت مـحـبـوس سـنـة سـجـن !**\n\n📜 {data['jail'][str(uid)]['reason']}\n⏳ فاضلك : {jail_remaining(uid)} يوم", reply_markup=prison_kb(uid)); return

    if uid==OWNER_ID and m.content_type=='text':
        if mode=="change_off":
            data["off_msg"]=txt.strip(); data["mode"][str(uid)]=""; save()
            bot.send_message(m.chat.id, f"✅ **اتغيرت رسالة الطفي**\n\n📝 {txt}", reply_markup=admin_kb()); return
        if mode=="broadcast":
            data["mode"][str(uid)]=""; save()
            c=0
            for u in data["users"]:
                try:
                    if is_sub(u): bot.send_message(u, f"📢 **رسالة من المعلم 👑**\n\n{txt}"); c+=1
                except: pass
            bot.send_message(m.chat.id, f"✅ اتبعتت لـ {c}", reply_markup=admin_kb()); return
        if m.reply_to_message:
            orig=str(m.reply_to_message.message_id)
            if orig in data["map"]:
                target=data["map"][orig]
                try:
                    if m.content_type=='text': bot.send_message(target,f"👑 **رد المعلم :**\n\n{m.text}")
                    else: bot.send_message(target,"👑 **المعلم بعتلك رسالة :**"); bot.copy_message(target,m.chat.id,m.message_id)
                    bot.reply_to(m,"✅ تم ارسال ردك")
                except: bot.reply_to(m,"❌ مش عارف ابعتله")
                return
            else: bot.reply_to(m,"⚠️ اعمل Reply"); return
        else:
            if m.text and m.text.startswith("/"): return
            bot.reply_to(m,"💬 اعمل Reply عشان ترد", reply_markup=admin_kb()); return

    # كلمة سر الخزينة
    if m.content_type=='text' and mode=="vault_password":
        data["mode"][str(uid)]=""; save()
        if txt.strip() == VAULT_PASSWORD:
            jail_user(uid, reason="فتح خزينة النقاط من غير إذن المعلم 🏦")
            name = m.from_user.first_name
            bot.send_message(OWNER_ID, f"🚨 **حـرامـي ا تـقـفـش !**\n\n👤 {name}\n🆔 `{uid}`\n\n🏦 **فتح الخزينة بكلمة السر 123**\n⛓️ **اتحبس سنة سجن تلقائي**")
            bot.send_message(m.chat.id, f"""╔══════════════════╗
   ⛓️  ا تـقـفـشـت !  ⛓️
╚══════════════════╝

😂 **فـكـرت نـفـسـك الـمـعـلـم ؟**

🏦 **فتحت الخزينة بكلمة السر 123**
⛓️ **ا تـحـكـم عـلـيـك بـسـنـة سـجـن**
⏳ **فاضلك : 365 يوم**
""", reply_markup=prison_kb(uid))
            data["vault_logs"].append({"uid": uid, "name": name, "time": time.time()}); save(); return
        else:
            bot.send_message(m.chat.id, f"❌ **كـلـمـة الـسـر غـلـط**\n\n🔐 **حاول تاني**", reply_markup=vault_kb()); return

    if not data["online"]:
        bot.send_message(m.chat.id, off_text()); return
    if not is_sub(uid):
        bot.send_message(m.chat.id,"⚠️ **اشترك في القناة الاول**", reply_markup=force_kb()); return

    # اقسام عادية
    if m.content_type=='text':
        if mode=="download" or mode=="decode":
            if is_video_link(txt):
                download_video(txt, m.chat.id); data["mode"][str(uid)]=""; save(); return
            elif mode=="decode":
                bot.send_message(m.chat.id, f"🔓 **فك التشفير :**\n`{decode_link(txt)}`", parse_mode="Markdown"); data["mode"][str(uid)]=""; save(); return
        if mode=="music":
            download_music(txt, m.chat.id); data["mode"][str(uid)]=""; save(); return
        if mode=="short" and "http" in txt:
            s=shorten(txt); bot.send_message(m.chat.id, f"🔗 **المختصر :**\n`{s}`" if s else "❌ مش عارف اختصره", parse_mode="Markdown"); data["mode"][str(uid)]=""; save(); return
        if mode=="deco":
            w=txt.strip(); bot.send_message(m.chat.id, f"✨ **زخرفتك :**\n\n1️⃣ `«{w}» 👑`\n2️⃣ `★彡[{w}]彡★`\n3️⃣ `꧁༒☬{w}☬༒꧂`", parse_mode="Markdown"); return
        if mode=="ai":
            bot.send_message(m.chat.id, f"🤖 **الذكاء :**\n\nسؤالك حلو .. ابعته للمعلم وهو هيرد 👑"); data["mode"][str(uid)]=""; save(); return
        # لو بعت لينك فيديو من غير زرار
        if is_video_link(txt):
            download_video(txt, m.chat.id); return

    now=time.time()
    if now - data["last_msg"].get(str(uid),0) < 1.2: return
    data["last_msg"][str(uid)]=now; save()
    name=m.from_user.first_name; username="@"+m.from_user.username if m.from_user.username else "مفيش يوزر"
    head=f"📩 **ر سـالـة جـديـدة**\n\n👤 {name}\n🆔 `{uid}`\n🔗 {username}\n💎 {pts(uid)} نقطة | {rank(uid)}\n━━━━━━━━━━\n↩️ **ا عـمـل Reply عـشـان تـرد**"
    bot.send_message(OWNER_ID, head, parse_mode="Markdown")
    sent=bot.copy_message(OWNER_ID, m.chat.id, m.message_id)
    data["map"][str(sent.message_id)]=uid; save()
    kb=InlineKeyboardMarkup(row_width=2); kb.add(InlineKeyboardButton("🚫 بـلـوك", callback_data=f"block_{uid}"), InlineKeyboardButton("✅ فـك بـلـوك", callback_data=f"unblock_{uid}"))
    bot.send_message(OWNER_ID,"👆 رسـالـتـه", reply_markup=kb)
    bot.send_message(m.chat.id,"✅ **و صـلـت لـلـمـعـلـم 👑**")

print("بوت المعلم + خزينة + سنة سجن شغال على Render 🔥")
try:
    bot.remove_webhook()
    time.sleep(1)
except: pass
bot.infinity_polling(skip_pending=True, timeout=20)
