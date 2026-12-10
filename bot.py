import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import json, os, time, random, re, requests, base64, urllib.parse
from datetime import date, datetime, timedelta

BOT_TOKEN = os.getenv("BOT_TOKEN")
OWNER_ID = 8188263997
OWNER_USERNAME = "@adi_amr"
FORCE_CHANNEL = "@yuoe80"
FORCE_LINK = "https://t.me/yuoe80"

bot = telebot.TeleBot(BOT_TOKEN)

if os.path.exists("data.json"):
    data = json.load(open("data.json"))
else:
    data = {"users": [], "blocked": [], "last_msg": {}, "map": {}, "online": True, "off_msg": "المعلم اوفلاين دلوقتي .. ارجع بعد شوية 👑", "points": {}, "refs": {}, "last_daily": {}, "last_spin": {}, "vip": [], "mode": {}, "xo": {}, "glitch_used": {}, "boom_count": {}, "last_words": {}, "clicks": {}, "jail": {}, "vault_logs": []}

# لو ملف قديم
if "jail" not in data: data["jail"] = {}
if "vault_logs" not in data: data["vault_logs"] = {}
if "off_msg" not in data: data["off_msg"] = "المعلم اوفلاين دلوقتي"
if "online" not in data: data["online"] = True

VAULT_PASSWORD = "123"
JAIL_DAYS = 365  # سنة سجن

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
    # info = {"until": timestamp, "reason": "...", "start": timestamp}
    if time.time() > info["until"]:
        # خلصت السنة - افراج
        del data["jail"][str(uid)]
        save()
        return False
    return True

def jail_remaining(uid):
    info = data["jail"].get(str(uid))
    if not info: return 0
    left = info["until"] - time.time()
    return max(0, int(left // 86400))  # بالايام

def jail_user(uid, reason="فتح الخزينة"):
    now = time.time()
    data["jail"][str(uid)] = {
        "until": now + (JAIL_DAYS * 86400),
        "start": now,
        "reason": reason,
        "days": JAIL_DAYS
    }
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

# ===== كيبوردات =====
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
        # ===== الخزينة والسجن =====
        InlineKeyboardButton("🏦  خـزيـنـة الـنـقـاط  🏦", callback_data="vault_menu"),
        InlineKeyboardButton("⛓️  سـنـة سـجـن - الـمـحـبـوسـيـن  ⛓️", callback_data="prison_list"),
        InlineKeyboardButton("👑  الـمـعـلـم  👑", callback_data="owner"),
        InlineKeyboardButton("📢  الـقـنـاة  📢", url=FORCE_LINK),
    )
    return kb

def prison_kb(uid):
    # قايمة السجن - اللي بتظهر للمحبوس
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
    # جوه الخزينة - للمعلم بس
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("💰  ا جـمـالـي الـنـقـاط  💰", callback_data="vault_total"),
        InlineKeyboardButton("👥  نـقـاط كـل الـنـاس  👥", callback_data="vault_all"),
        InlineKeyboardButton("🏆  ا غـنـى 5  🏆", callback_data="vault_top5"),
        InlineKeyboardButton("⛓️  ا حـبـس الـلـي فـتـحـهـا  ⛓️", callback_data="vault_jail_last"),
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
        InlineKeyboardButton("⛓️  سـنـة سـجـن - فـك حـبـس  ⛓️", callback_data="prison_list"),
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
⛓️  مـمـنـوع تـكـلـم الـمـعـلـم
⛓️  قـايـمـتـك كـلـهـا ا تـغـيـرت

🙏  ا طـلـب عـفـو مـن الـمـعـلـم
👑  هـو الـوحـيـد الـلـي يـفـك حـبـسـك
"""

@bot.message_handler(commands=['start','panel'])
def cmds(m):
    uid = m.from_user.id
    txt = m.text or ""
    if txt.startswith("/start"):
        args = txt.split()
        if len(args)>1 and args[1].isdigit() and int(args[1])!=uid and str(uid) not in data.get("refs",{}):
            data["refs"][str(uid)]=args[1]
            data["points"][args[1]] = data["points"].get(args[1],0)+10
            try: bot.send_message(int(args[1]), f"🎉 **واحد دخل من دعوتك ! +10 نقاط**")
            except: pass
        if uid not in data["users"]: data["users"].append(uid); save()
        if uid in data["blocked"]: bot.send_message(m.chat.id,"🚫 **انـت مـحـظـور**"); return

        # ===== لو محبوس - قايمة السجن =====
        if is_jailed(uid) and uid != OWNER_ID:
            left = jail_remaining(uid)
            bot.send_message(m.chat.id, PRISON_WELCOME + f"\n\n⛓️ **فـاضـلـك : {left} يـوم**\n📜 **السبب : {data['jail'][str(uid)]['reason']}**", reply_markup=prison_kb(uid))
            return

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

    # ===== لو محبوس - امنع كل حاجة =====
    if is_jailed(uid) and uid != OWNER_ID:
        # اسمحله بس بازرار السجن
        if d in ["prison_status","prison_reason","prison_appeal","prison_list","vault_menu","owner"]:
            pass
        else:
            left = jail_remaining(uid)
            bot.answer_callback_query(c.id, f"⛓️ انت محبوس ! فاضلك {left} يوم", show_alert=True)
            bot.send_message(c.message.chat.id, f"⛓️ **ا نـت مـحـبـوس سـنـة سـجـن !**\n\n📜 **السبب : {data['jail'][str(uid)]['reason']}**\n⏳ **فاضلك : {left} يوم**\n\n🙏 **دوس على ( اطلب عفو من المعلم )**", reply_markup=prison_kb(uid))
            return

    if not data["online"] and uid != OWNER_ID:
        bot.answer_callback_query(c.id, "🔴 البوت مطفي", show_alert=True)
        bot.send_message(c.message.chat.id, off_text()); return

    # ===== الخزينة =====
    if d == "vault_menu":
        bot.send_message(c.message.chat.id, f"""╔══════════════════╗
   🏦  خـزيـنـة الـنـقـاط  🏦
╚══════════════════╝

💰 **جـوهـا نـقـاط كـل الـنـاس**
👥 **الناس : {len(data['users'])}**
💎 **اجمالي النقاط : {sum(data['points'].values())}**

━━━━━━━━━━━━━━━━━━
🔐 **الخزينة مقفولة بقفل**
✍️ **عشان تفتحها .. دوس ( افتح الخزينة ) واكتب كلمة السر**

⚠️ **تحذير من المعلم :**
**اللي يفتحها غير المعلم .. سنة سجن ⛓️**
""", reply_markup=vault_kb()); return

    if d == "vault_peek":
        bot.send_message(c.message.chat.id, f"👀 **بـتـبـص مـن بـره ؟**\n\n🏦 **الخزينة شكلها مليانة**\n💰 **اجمالي : {sum(data['points'].values())} نقطة**\n\n😂 **عايز تفتحها ؟ دوس افتح الخزينة**\n⚠️ **بس افتكر .. سنة سجن لو مش انت المعلم**", reply_markup=vault_kb()); return

    if d == "vault_open":
        # لو المعلم - افتح على طول
        if uid == OWNER_ID:
            bot.send_message(c.message.chat.id, f"👑 **ا هـلا يـا مـعـلـم .. الخزينة اتفتحت ليك**\n\n💰 **اجمالي : {sum(data['points'].values())} نقطة**\n👥 **الناس : {len(data['users'])}**", reply_markup=vault_open_kb())
            return
        # لو حد عادي - اطلب كلمة السر
        data["mode"][str(uid)] = "vault_password"; save()
        bot.send_message(c.message.chat.id, """🏦 **الـخـزيـنـة مـقـفـولـة**

🔐 **ا كـتـب كـلـمـة الـسـر**

💡 **تلميح : كلمة السر 123**

⚠️ **لو كتبتها وانت مش المعلم .. هتتحبس سنة سجن ⛓️**
"""); return

    if d == "vault_menu_admin" and uid == OWNER_ID:
        bot.send_message(c.message.chat.id, f"🏦 **خـزيـنـة الـمـعـلـم**\n\n💰 اجمالي : {sum(data['points'].values())}\n👥 الناس : {len(data['users'])}\n⛓️ المحبوسين : {len(data['jail'])}", reply_markup=vault_open_kb()); return

    if d == "vault_total" and uid == OWNER_ID:
        bot.send_message(c.message.chat.id, f"💰 **ا جـمـالـي الـنـقـاط : {sum(data['points'].values())}**\n👥 الناس : {len(data['users'])}\n📊 متوسط : {sum(data['points'].values())//max(1,len(data['users']))}", reply_markup=vault_open_kb()); return

    if d == "vault_all" and uid == OWNER_ID:
        s = sorted(data["points"].items(), key=lambda x: x[1], reverse=True)
        txt = "🏦 **نـقـاط كـل الـنـاس**\n\n"
        for u,p in s[:30]:
            try: name = bot.get_chat(int(u)).first_name
            except: name = u
            jailed = " ⛓️ محبوس" if str(u) in data["jail"] else ""
            txt += f"• {name} - **{p}**{jailed}\n"
        bot.send_message(c.message.chat.id, txt, parse_mode="Markdown", reply_markup=vault_open_kb()); return

    if d == "vault_top5" and uid == OWNER_ID:
        s = sorted(data["points"].items(), key=lambda x: x[1], reverse=True)[:5]
        txt = "🏆 **ا غـنـى 5 فـي الـخـزيـنـة**\n\n"
        for i,(u,p) in enumerate(s):
            try: name = bot.get_chat(int(u)).first_name
            except: name = u
            txt += f"{i+1} - {name} - **{p}**\n"
        bot.send_message(c.message.chat.id, txt, parse_mode="Markdown", reply_markup=vault_open_kb()); return

    # ===== السجن - القايمة =====
    if d == "prison_list":
        if not data["jail"]:
            bot.send_message(c.message.chat.id, "✅ **السجن فاضي .. مفيش حد محبوس**\n\n😂 **الخزينة لسه محدش فتحها**")
            return
        txt = "╔══════════════════╗\n   ⛓️  سـجـن الـمـعـلـم - سـنـة سـجـن  ⛓️\n╚══════════════════╝\n\n"
        for u, info in data["jail"].items():
            try: name = bot.get_chat(int(u)).first_name
            except: name = u
            left = jail_remaining(int(u))
            txt += f"⛓️ **{name}**\n   🆔 `{u}`\n   📜 {info['reason']}\n   ⏳ فاضله {left} يوم\n\n"
        # لو المعلم - زرار فك حبس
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
            left = jail_remaining(uid)
            bot.send_message(c.message.chat.id, f"⛓️ **ا نـت مـحـبـوس**\n\n📜 السبب : {data['jail'][str(uid)]['reason']}\n⏳ فاضلك : {left} يوم\n📅 هتخرج بعد سنة\n\n🙏 اطلب عفو من المعلم", reply_markup=prison_kb(uid))
        else:
            bot.send_message(c.message.chat.id, "✅ انت مش محبوس", reply_markup=user_kb(uid))
        return
    if d == "prison_reason":
        if is_jailed(uid):
            bot.send_message(c.message.chat.id, f"📜 **ا تـحـبـسـت لـيـه ؟**\n\n{data['jail'][str(uid)]['reason']}\n\n😂 **عشان فتحت الخزينة وانت مش المعلم**\n\nالخزينة دي بتاعة المعلم بس 👑", reply_markup=prison_kb(uid))
        return
    if d == "prison_appeal":
        # ابعت للمعلم طلب عفو
        name = c.from_user.first_name
        bot.send_message(OWNER_ID, f"🙏 **طـلـب عـفـو**\n\n👤 {name}\n🆔 `{uid}`\n📜 {data['jail'].get(str(uid),{}).get('reason','')}\n\n⛓️ **عايز تفك حبسه ؟ دوس على ( سنة سجن ) وشوف قايمة المحبوسين**")
        bot.send_message(c.message.chat.id, "🙏 **بـعـت طـلـب عـفـو لـلـمـعـلـم**\n\n⏳ **استنى .. هو اللي يقرر**\n👑 **لو وافق هيفك حبسك**", reply_markup=prison_kb(uid))
        return
    if d.startswith("unjail_") and uid == OWNER_ID:
        target = d.split("_")[1]
        if target in data["jail"]:
            del data["jail"][target]; save()
            try:
                bot.send_message(int(target), "🎉 **الـمـعـلـم فـك حـبـسـك !**\n\n👑 **انت حر دلوقتي**\n⚠️ **متفتحش الخزينة تاني 😂**")
            except: pass
            bot.send_message(c.message.chat.id, f"✅ **فكيت حبس `{target}`**", reply_markup=admin_kb())
        return

    # ===== ازرار المعلم العادية =====
    if uid == OWNER_ID:
        if d == "turn_off":
            data["online"]=False; save()
            bot.send_message(c.message.chat.id, f"🔴 **البوت اتطفى**\n\n📝 {data.get('off_msg','')}", reply_markup=admin_kb()); return
        if d == "turn_on":
            data["online"]=True; save()
            bot.send_message(c.message.chat.id, "🟢 **البوت اشتغل تاني 🔥**", reply_markup=admin_kb()); return
        if d == "change_off_msg":
            data["mode"][str(uid)]="change_off"; save()
            bot.send_message(c.message.chat.id, f"📝 **رسالة الطفي الحالية :**\n{data.get('off_msg','')}\n\n✍️ **ابعت الجديدة**"); return
        if d == "show_off_msg":
            bot.send_message(c.message.chat.id, f"👀 **رسالة الطفي :**\n{data.get('off_msg','')}", reply_markup=admin_kb()); return
        if d == "broadcast_btn":
            data["mode"][str(uid)]="broadcast"; save()
            bot.send_message(c.message.chat.id, "📢 **ابعت الرسالة اللي عايز تبعتها للكل**"); return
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
        if d == "blocked_list":
            bot.send_message(c.message.chat.id,"✅ مفيش حد محظور" if not data["blocked"] else "🚫 المحظورين", reply_markup=admin_kb()); return
        if d == "stats":
            bot.send_message(c.message.chat.id,f"📊 **ا حـصـائـيـات**\n\n👥 {len(data['users'])}\n💰 {sum(data['points'].values())}\n⛓️ {len(data['jail'])} محبوس\n📶 {'🟢 شغال' if data['online'] else '🔴 مطفي'}", reply_markup=admin_kb()); return

    if d=="check_sub":
        if is_sub(uid): bot.send_message(c.message.chat.id,"✅ **ا شـتـركـت .. ا هـلا بـيـك 🔥**"); bot.send_message(c.message.chat.id, WELCOME, reply_markup=user_kb(uid), parse_mode="Markdown")
        else: bot.answer_callback_query(c.id,"❌ لسه مش مشترك", show_alert=True)
        return
    if uid!=OWNER_ID and not is_sub(uid): bot.send_message(c.message.chat.id,"⚠️ **ا شـتـرك ا لا ول**", reply_markup=force_kb()); return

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
        if data["last_daily"].get(str(uid))==today: bot.send_message(c.message.chat.id,"⏳ **ا خـدت هـديـتـك**")
        else: data["last_daily"][str(uid)]=today; add_pts(uid,20); bot.send_message(c.message.chat.id,f"🎁 **+20 نـقـطـة**")
    elif d=="spin":
        today=str(date.today())
        if data["last_spin"].get(str(uid))==today: bot.send_message(c.message.chat.id,"🎰 **لـيـك لـفـة واحـدة**")
        else:
            data["last_spin"][str(uid)]=today; win=random.choice([5,10,10,20,20,30,50,100,0]); add_pts(uid,win); bot.send_message(c.message.chat.id,f"🎰 **كـسـبـت {win} نـقـطـة !**")
    elif d=="top":
        s=sorted(data["points"].items(), key=lambda x: x[1], reverse=True)[:10]
        if not s: bot.send_message(c.message.chat.id,"🏆 لـسـه مـفـيـش حـد")
        else:
            txt="🏆 **لـوحـة الـشـرف**\n\n"
            for i,(u,p) in enumerate(s):
                try: name=bot.get_chat(int(u)).first_name
                except: name=u
                txt+=f"{i+1} - {name} - **{p}**\n"
            bot.send_message(c.message.chat.id, txt, parse_mode="Markdown")
    elif d=="how_send": bot.send_message(c.message.chat.id,"💬 **ا بـعـت اي حـاجـة هـنـا .. هـتـوصـل لـلـمـعـلـم فـورا**")
    elif d.startswith("block_"):
        t=int(d.split("_")[1])
        if t not in data["blocked"]: data["blocked"].append(t); save()
        bot.send_message(c.message.chat.id,f"🚫 تم حظر `{t}`")
    elif d.startswith("unblock_"):
        t=int(d.split("_")[1])
        if t in data["blocked"]: data["blocked"].remove(t); save()
        bot.send_message(c.message.chat.id,f"✅ تم فك حظر `{t}`")
    else:
        bot.send_message(c.message.chat.id, "💬 **ا بـعـت اي حـاجـة هـنـا**")

@bot.message_handler(content_types=['text','photo','voice','video','sticker','document','audio','animation','video_note'])
def direct(m):
    uid=m.from_user.id
    if uid in data["blocked"]: return
    txt=m.text or ""
    mode=data["mode"].get(str(uid),"")

    # ===== لو محبوس - امنع اي رسالة =====
    if is_jailed(uid) and uid != OWNER_ID:
        # لو بيطلب عفو - سيبه يبعت
        if mode == "prison_appeal_text":
            bot.send_message(OWNER_ID, f"🙏 **رسالة من السجين**\n\n👤 {m.from_user.first_name}\n🆔 `{uid}`\n\n{txt}")
            bot.send_message(m.chat.id, "🙏 **وصلت رسالتك للمعلم .. استنى العفو**", reply_markup=prison_kb(uid))
            data["mode"][str(uid)]=""; save()
            return
        bot.send_message(m.chat.id, f"⛓️ **ا نـت مـحـبـوس سـنـة سـجـن !**\n\n📜 {data['jail'][str(uid)]['reason']}\n⏳ فاضلك : {jail_remaining(uid)} يوم\n\n🙏 **دوس على ( اطلب عفو من المعلم )**", reply_markup=prison_kb(uid))
        return

    # ===== المعلم =====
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

    # ===== كلمة سر الخزينة =====
    if m.content_type=='text' and mode=="vault_password":
        data["mode"][str(uid)]=""; save()
        # المعلم مستحيل يوصل هنا لانه بيفتح على طول
        if txt.strip() == VAULT_PASSWORD:
            # اتقفش ! - حبس سنة
            jail_user(uid, reason="فتح خزينة النقاط من غير إذن المعلم 🏦")
            name = m.from_user.first_name
            username = "@"+m.from_user.username if m.from_user.username else "مفيش يوزر"
            # ابعت للمعلم
            bot.send_message(OWNER_ID, f"🚨 **حـرامـي ا تـقـفـش !**\n\n👤 {name}\n🆔 `{uid}`\n🔗 {username}\n\n🏦 **فتح الخزينة بكلمة السر 123**\n⛓️ **اتحبس سنة سجن تلقائي**\n\n👇 دوس على ( سنة سجن ) عشان تفك حبسه او تسيبه")
            # ابعت للمحبوس قايمة السجن
            bot.send_message(m.chat.id, f"""╔══════════════════╗
   ⛓️  ا تـقـفـشـت !  ⛓️
╚══════════════════╝

😂 **فـكـرت نـفـسـك الـمـعـلـم ؟**

🏦 **فتحت الخزينة بكلمة السر 123**
⛓️ **ا تـحـكـم عـلـيـك بـسـنـة سـجـن**

━━━━━━━━━━━━━━━━━━
📜 **السبب : فتح الخزينة من غير إذن**
⏳ **فاضلك : 365 يوم**
👑 **المعلم بس اللي يفك حبسك**

🙏 **اطلب عفو من المعلم**
""", reply_markup=prison_kb(uid))
            # سجل في اللوج
            data["vault_logs"].append({"uid": uid, "name": name, "time": time.time()})
            save()
            return
        else:
            bot.send_message(m.chat.id, f"❌ **كـلـمـة الـسـر غـلـط**\n\n🔐 **حاول تاني .. او متلعبش في الخزينة**\n\n⚠️ **لو كتبت الصح وانت مش المعلم .. سنة سجن**", reply_markup=vault_kb())
            return

    if not data["online"]:
        bot.send_message(m.chat.id, off_text()); return
    if not is_sub(uid):
        bot.send_message(m.chat.id,"⚠️ **ا شـتـرك فـي الـقـنـاة ا لا ول**", reply_markup=force_kb()); return

    # تواصل عادي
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

print("بوت المعلم + خزينة + سنة سجن شغال 🔥")
bot.infinity_polling()
