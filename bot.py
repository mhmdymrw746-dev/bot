import os, random, requests, concurrent.futures, io, time
from datetime import datetime, date
from flask import Flask, request
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters

TOKEN_BOT = os.getenv("TOKEN_BOT")
OWNER_ID = 8188263997
OWNER_USERNAME = "adi_amr"
CHANNEL_USERNAME = "yuoe80"
CHANNEL_LINK = f"https://t.me/{CHANNEL_USERNAME}"

app_flask = Flask(__name__)
users_db = set()
broadcast_mode = set()
user_points = {}  # نقاط
user_last_daily = {}  # هدية يومية
user_referrals = {}  # دعوات

SOURCES_HTTP = [
    "https://api.proxyscrape.com/v2/?request=getproxies&protocol=http&timeout=5000&country=all&ssl=all&anonymity=all",
    "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
    "https://raw.githubusercontent.com/clarketm/proxy-list/master/proxy-list-raw.txt",
    "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/http.txt",
    "https://raw.githubusercontent.com/jetkai/proxy-list/main/online-proxies/txt/proxies-http.txt",
    "https://raw.githubusercontent.com/mmpx12/proxy-list/master/http.txt",
    "https://raw.githubusercontent.com/roosterkid/openproxylist/main/HTTPS_RAW.txt",
    "https://raw.githubusercontent.com/ErcinDedeoglu/proxies/main/proxies/http.txt",
    "https://raw.githubusercontent.com/Anonym0usWork1221/Free-Proxies/main/proxy_files/http_proxies.txt",
]
SOURCES_SOCKS5 = [
    "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks5.txt",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks5.txt",
    "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/socks5.txt",
    "https://api.proxyscrape.com/v2/?request=getproxies&protocol=socks5&timeout=10000&country=all",
]
SOURCES_SOCKS4 = [
    "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks4.txt",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks4.txt",
]
SOURCES_VIP = [
    "https://api.proxyscrape.com/v2/?request=getproxies&protocol=http&timeout=1000&country=all&ssl=yes&anonymity=elite",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
]

def is_owner_user(user):
    if user.id == OWNER_ID: return True
    if user.username and user.username.lower() == OWNER_USERNAME.lower(): return True
    return False

def get_rank(points):
    if points >= 100: return "👑 اسطورة"
    if points >= 50: return "💎 VIP"
    if points >= 20: return "🔥 محترف"
    if points >= 10: return "⭐ نشيط"
    return "🌱 جديد"

async def is_subscribed(context, user_id):
    try:
        m = await context.bot.get_chat_member(f"@{CHANNEL_USERNAME}", user_id)
        return m.status in ["member", "administrator", "creator"]
    except: return True

def subscribe_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 اشترك في القناة | @yuoe80", url=CHANNEL_LINK)],
        [InlineKeyboardButton("✅ انا اشتركت - تحقق", callback_data="check_sub")],
    ])

def main_kb(is_owner=False, uid=0):
    pts = user_points.get(uid, 0)
    kb = [
        [InlineKeyboardButton(f"╭ 🔥 بروكسي سريع ✅ | نقاطك: {pts} 🪙", callback_data="fast")],
        [InlineKeyboardButton("├ 💎 بروكسي VIP اسطوري", callback_data="vip")],
        [InlineKeyboardButton("├ 📦 10 HTTP", callback_data="bulk_http"), InlineKeyboardButton("⚡ SOCKS5", callback_data="bulk_socks5")],
        [InlineKeyboardButton("├ 🔌 SOCKS4", callback_data="bulk_socks4"), InlineKeyboardButton("🚀 MTProto", callback_data="mtproto")],
        [InlineKeyboardButton("├ 🌍 حسب الدولة", callback_data="countries"), InlineKeyboardButton("📡 اختبار السرعة", callback_data="speed")],
        [InlineKeyboardButton("├ 💾 حفظ 100", callback_data="save_100"), InlineKeyboardButton("💾 حفظ 500", callback_data="save_500")],
        [InlineKeyboardButton("├ 🎁 هديتي اليومية", callback_data="daily"), InlineKeyboardButton("👥 دعوة واكسب", callback_data="invite")],
        [InlineKeyboardButton("├ 🏆 المتصدرين", callback_data="leaderboard"), InlineKeyboardButton("📊 احصائيات", callback_data="stats")],
        [InlineKeyboardButton("╰ ♻️ تحديث", callback_data="refresh")],
    ]
    if is_owner:
        kb.append([InlineKeyboardButton("👑 لوحة الاونر @adi_amr", callback_data="owner_panel")])
    return InlineKeyboardMarkup(kb)

def owner_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 اذاعة للكل", callback_data="broadcast")],
        [InlineKeyboardButton("👥 المستخدمين", callback_data="users_count")],
        [InlineKeyboardButton("🎁 ادي نقاط للكل", callback_data="give_all")],
        [InlineKeyboardButton("📊 احصائيات", callback_data="stats")],
        [InlineKeyboardButton("⬅️ رجوع", callback_data="back")],
    ])

def countries_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🇪🇬 مصر", callback_data="country_EG"), InlineKeyboardButton("🇸🇦 السعودية", callback_data="country_SA")],
        [InlineKeyboardButton("🇦🇪 الامارات", callback_data="country_AE"), InlineKeyboardButton("🇺🇸 امريكا", callback_data="country_US")],
        [InlineKeyboardButton("🇩🇪 المانيا", callback_data="country_DE"), InlineKeyboardButton("🇬🇧 بريطانيا", callback_data="country_GB")],
        [InlineKeyboardButton("🇫🇷 فرنسا", callback_data="country_FR"), InlineKeyboardButton("🇹🇷 تركيا", callback_data="country_TR")],
        [InlineKeyboardButton("⬅️ رجوع", callback_data="back")],
    ])

def back_kb():
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔄 هات تاني", callback_data="fast")],[InlineKeyboardButton("⬅️ رجوع", callback_data="back")]])

def fetch_all(sources):
    all_p=[]
    for url in sources:
        try:
            r=requests.get(url, timeout=8)
            for line in r.text.strip().splitlines():
                line=line.strip().split()[0] if " " in line.strip() else line.strip()
                if ":" in line and len(line)<25 and line.count(".")==3: all_p.append(line)
        except: continue
    return list(set(all_p))

def check_proxy_speed(proxy):
    try:
        start_t=time.time()
        proxies={"http":f"http://{proxy}","https":f"http://{proxy}"}
        r=requests.get("http://httpbin.org/ip", proxies=proxies, timeout=4)
        if r.status_code==200:
            ms=int((time.time()-start_t)*1000)
            return (proxy, ms)
    except: return None
    return None

def get_fast_speed(sources, count=5):
    proxies=fetch_all(sources); random.shuffle(proxies)
    with concurrent.futures.ThreadPoolExecutor(max_workers=15) as ex:
        results=list(ex.map(check_proxy_speed, proxies[:25]))
    fast=[x for x in results if x]
    fast.sort(key=lambda x: x[1])
    return fast[:count] if fast else [(p,999) for p in proxies[:count]]

WELCOME = """
╔════════════════════╗
   👑 **NIDA PROXY DELUXE**
╚════════════════════╝

✦ **اقوى بوت بروكسي في تليجرام** ✦

┏━━━━━━━━━━━━━━━━┓
┃ 🔥 سريع + سرعة بالـ ms
┃ 💎 VIP Elite
┃ 🎁 هدية كل يوم
┃ 🪙 نظام نقاط
┃ 👥 دعوة واكسب
┗━━━━━━━━━━━━━━━━┛

📢 **قناتنا:** @yuoe80
👑 **الاونر:** @adi_amr
🏆 **رتبتك:** {rank}
🪙 **نقاطك:** {pts}
⏰ **الساعة:** {time}
👤 **انت:** {name}
{owner_tag}

اختار وادلع 👇
"""

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid=update.message.from_user.id
    users_db.add(uid)
    user_points.setdefault(uid, 0)
    # نظام الدعوات - لو جاي من لينك حد
    args = context.args
    if args and args[0].isdigit():
        inviter=int(args[0])
        if inviter!=uid and inviter in users_db:
            user_points[inviter]=user_points.get(inviter,0)+5
            user_referrals[inviter]=user_referrals.get(inviter,0)+1
            try: await context.bot.send_message(inviter, f"🎉 حد دخل من لينكك!\n+5 نقاط 🪙\nنقاطك دلوقتي: {user_points[inviter]}")
            except: pass
    is_owner=is_owner_user(update.message.from_user)
    if not await is_subscribed(context, uid) and not is_owner:
        await update.message.reply_text("🔒 **اشترك الاول**\n\n📢 @yuoe80", reply_markup=subscribe_kb()); return
    owner_tag="\n👑 **انت الاونر يا عدي**" if is_owner else ""
    await update.message.reply_text(WELCOME.format(rank=get_rank(user_points.get(uid,0)), pts=user_points.get(uid,0), time=datetime.now().strftime("%H:%M"), name=update.message.from_user.first_name, owner_tag=owner_tag), reply_markup=main_kb(is_owner, uid), parse_mode="Markdown")

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q=update.callback_query; uid=q.from_user.id; data=q.data; is_owner=is_owner_user(q.from_user)
    users_db.add(uid); user_points.setdefault(uid,0)
    if data=="check_sub":
        if await is_subscribed(context, uid) or is_owner:
            await q.edit_message_text(WELCOME.format(rank=get_rank(user_points.get(uid,0)), pts=user_points.get(uid,0), time=datetime.now().strftime("%H:%M"), name=q.from_user.first_name, owner_tag=""), reply_markup=main_kb(is_owner, uid), parse_mode="Markdown")
        else: await q.answer("لسه مشتركتش ❌", show_alert=True)
        return
    if not await is_subscribed(context, uid) and not is_owner:
        await q.edit_message_text("🔒 اشترك الاول @yuoe80", reply_markup=subscribe_kb()); return

    # --- هدية يومية ---
    if data=="daily":
        today=str(date.today())
        if user_last_daily.get(uid)==today:
            await q.answer("خدت هديتك النهاردة، تعالى بكرا 🎁", show_alert=True); return
        user_last_daily[uid]=today
        user_points[uid]+=10
        fast=get_fast_speed(SOURCES_HTTP, 3)
        p=fast[0][0] if fast else "مفيش"
        await q.edit_message_text(f"🎁 **هديتك اليومية يا بطل!**\n\n🪙 +10 نقاط\n🏆 رتبتك: {get_rank(user_points[uid])}\n\n💎 **بروكسي هدية:**\n`{p}`\n\nتعالى بكرا خد هدية تاني 🔥", reply_markup=back_kb(), parse_mode="Markdown"); return
    if data=="invite":
        bot_username=(await context.bot.get_me()).username
        link=f"https://t.me/{bot_username}?start={uid}"
        await q.edit_message_text(f"👥 **دعوة واكسب**\n\n🔗 لينكك:\n`{link}`\n\nكل واحد يدخل من لينكك تاخد **+5 نقاط**\n👥 دعيت: `{user_referrals.get(uid,0)}` واحد\n🪙 نقاطك: `{user_points.get(uid,0)}`\n\nابعت اللينك لصحابك 🔥", reply_markup=back_kb(), parse_mode="Markdown"); return
    if data=="leaderboard":
        top=sorted(user_points.items(), key=lambda x: x[1], reverse=True)[:10]
        txt="🏆 **المتصدرين:**\n\n"
        medals=["🥇","🥈","🥉","4️⃣","5️⃣","6️⃣","7️⃣","8️⃣","9️⃣","🔟"]
        for i,(u,pts) in enumerate(top):
            txt+=f"{medals[i]} `{u}` - {pts} 🪙 - {get_rank(pts)}\n"
        if not top: txt+="لسه مفيش حد، كن انت الاول 🔥"
        await q.edit_message_text(txt, reply_markup=back_kb(), parse_mode="Markdown"); return
    if data=="speed":
        await q.answer("بقيس السرعة... ⏳")
        fast=get_fast_speed(SOURCES_HTTP, 5)
        txt="📡 **اختبار السرعة - اسرع 5:**\n\n"
        for p,ms in fast:
            emoji="🟢" if ms<500 else "🟡" if ms<1000 else "🔴"
            txt+=f"{emoji} `{p}` - {ms}ms\n"
        user_points[uid]+=1
        await q.edit_message_text(txt+f"\n🪙 +1 نقطة لانك جربت", reply_markup=back_kb(), parse_mode="Markdown"); return
    if data=="vip":
        await q.answer("بجيب VIP... ⏳")
        fast=get_fast_speed(SOURCES_VIP, 3)
        p,ms=fast[0] if fast else ("مفيش",0)
        await q.edit_message_text(f"💎 **بروكسي VIP Elite**\n\n┌ IP: `{p.split(':')[0] if ':' in p else p}`\n├ Port: `{p.split(':')[1] if ':' in p else ''}`\n├ السرعة: `{ms}ms`\n└ النوع: `Elite - مخفي 100%`\n\nده بروكسي نضيف محدش يعرف انك بروكسي 🔥", reply_markup=back_kb(), parse_mode="Markdown"); return

    # اونر
    if data=="owner_panel":
        if not is_owner: await q.answer("للاونر بس 👑", show_alert=True); return
        await q.edit_message_text(f"👑 **لوحة الاونر**\n\n👤 @{OWNER_USERNAME}\n🆔 `{OWNER_ID}`\n👥 المستخدمين: `{len(users_db)}`\n🪙 اجمالي النقاط: `{sum(user_points.values())}`\n📢 @yuoe80", reply_markup=owner_kb(), parse_mode="Markdown"); return
    if data=="broadcast":
        if not is_owner: return
        broadcast_mode.add(uid)
        await q.edit_message_text("📢 **ابعت الرسالة اللي هتروح للكل**", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ الغاء", callback_data="back")]])); return
    if data=="users_count":
        if not is_owner: return
        await q.edit_message_text(f"👥 **المستخدمين:** `{len(users_db)}`\n🪙 النقاط: `{sum(user_points.values())}`", reply_markup=owner_kb(), parse_mode="Markdown"); return
    if data=="give_all":
        if not is_owner: return
        for u in users_db: user_points[u]=user_points.get(u,0)+10
        await q.answer("اديت 10 نقاط للكل 🎁"); await q.edit_message_text("✅ اديت 10 نقاط لكل المستخدمين", reply_markup=owner_kb()); return
    if data=="back":
        await q.edit_message_text(WELCOME.format(rank=get_rank(user_points.get(uid,0)), pts=user_points.get(uid,0), time=datetime.now().strftime("%H:%M"), name=q.from_user.first_name, owner_tag="👑 **انت الاونر**" if is_owner else ""), reply_markup=main_kb(is_owner, uid), parse_mode="Markdown"); return
    if data=="countries":
        await q.edit_message_text("🌍 **اختار الدولة:**", reply_markup=countries_kb()); return
    if data=="refresh":
        await q.answer("تم التحديث ✅")
        await q.edit_message_text(WELCOME.format(rank=get_rank(user_points.get(uid,0)), pts=user_points.get(uid,0), time=datetime.now().strftime("%H:%M"), name=q.from_user.first_name, owner_tag=""), reply_markup=main_kb(is_owner, uid), parse_mode="Markdown"); return
    if data=="stats":
        h=len(fetch_all(SOURCES_HTTP)); s=len(fetch_all(SOURCES_SOCKS5))
        await q.edit_message_text(f"📊 **الاحصائيات**\n\n🔥 HTTP: `{h}`\n⚡ SOCKS5: `{s}`\n👥 المستخدمين: `{len(users_db)}`\n🪙 نقاطك: `{user_points.get(uid,0)}`\n📢 @yuoe80\n👑 @adi_amr", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ رجوع", callback_data="back")]]), parse_mode="Markdown"); return
    if data=="mtproto":
        host,port,secret=random.choice([("142.93.154.15","443","ee00000000000000000000000000000000000000000000000000000000000000"),("91.108.56.100","443","ee32b920a1a9c8e4d1a5a1b8b5b2b3b4b5b6b7b8b9babbbcbdbebf000000")])
        link=f"https://t.me/proxy?server={host}&port={port}&secret={secret}"
        kb=InlineKeyboardMarkup([[InlineKeyboardButton("🔗 اتصل", url=link)],[InlineKeyboardButton("🔄 تاني", callback_data="mtproto")],[InlineKeyboardButton("⬅️ رجوع", callback_data="back")]])
        await q.edit_message_text(f"🚀 **MTProto**\n\nServer: `{host}`\nPort: `{port}`", reply_markup=kb, parse_mode="Markdown"); return
    if data.startswith("save_"):
        count=100 if data=="save_100" else 500
        await q.answer("بحفظ... ⏳")
        proxies=fetch_all(SOURCES_HTTP)[:count]
        txt=f"# NIDA PROXY DELUXE - {len(proxies)} Proxy\n# Channel: @yuoe80\n# Owner: @adi_amr\n# Date: {datetime.now()}\n\n"+"\n".join(proxies)
        file=io.BytesIO(txt.encode()); file.name=f"proxies_{count}.txt"
        await context.bot.send_document(chat_id=q.message.chat_id, document=file, caption=f"💾 **{len(proxies)} بروكسي**\n📢 @yuoe80", reply_markup=main_kb(is_owner, uid), parse_mode="Markdown"); return

    await q.answer("بلم... ⏳")
    user_points[uid]=user_points.get(uid,0)+1
    if data=="fast":
        fast=get_fast_speed(SOURCES_HTTP, 3); p,ms=fast[0] if fast else ("مفيش",0)
        await q.edit_message_text(f"✅ **بروكسي شغال**\n\n┌ IP: `{p.split(':')[0] if ':' in p else p}`\n├ Port: `{p.split(':')[1] if ':' in p else ''}`\n├ السرعة: `{ms}ms`\n└ 🪙 +1 نقطة\n\n📢 @yuoe80", reply_markup=back_kb(), parse_mode="Markdown"); return
    if data=="bulk_http":
        fast=get_fast_speed(SOURCES_HTTP, 10); txt="📦 **10 HTTP:**\n\n"+"\n".join([f"├ `{p}` - {ms}ms ✅" for p,ms in fast]); await q.edit_message_text(txt, reply_markup=back_kb(), parse_mode="Markdown"); return
    if data=="bulk_socks5":
        fast=get_fast_speed(SOURCES_SOCKS5, 10); txt="⚡ **10 SOCKS5:**\n\n"+"\n".join([f"├ `{p}` - {ms}ms ✅" for p,ms in fast]); await q.edit_message_text(txt, reply_markup=back_kb(), parse_mode="Markdown"); return
    if data=="bulk_socks4":
        fast=get_fast_speed(SOURCES_SOCKS4, 10); txt="🔌 **10 SOCKS4:**\n\n"+"\n".join([f"├ `{p}` - {ms}ms ✅" for p,ms in fast]); await q.edit_message_text(txt, reply_markup=back_kb(), parse_mode="Markdown"); return
    if data.startswith("country_"):
        country=data.replace("country_","")
        url=f"https://api.proxyscrape.com/v2/?request=getproxies&protocol=http&timeout=5000&country={country}&ssl=all&anonymity=all"
        try:
            r=requests.get(url, timeout=10); proxies=[l.strip() for l in r.text.splitlines() if ":" in l][:8]
            txt=f"🌍 **{country}:**\n\n"+"\n".join([f"├ `{p}`" for p in proxies]); await q.edit_message_text(txt, reply_markup=back_kb(), parse_mode="Markdown")
        except: await q.edit_message_text("حاول تاني", reply_markup=back_kb()); return

async def handle_msg(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid=update.message.from_user.id; users_db.add(uid)
    if is_owner_user(update.message.from_user) and uid in broadcast_mode:
        broadcast_mode.remove(uid); sent=0
        for user_id in list(users_db):
            try: await context.bot.copy_message(chat_id=user_id, from_chat_id=uid, message_id=update.message.message_id); sent+=1
            except: pass
        await update.message.reply_text(f"✅ **اذاعة تمت** - وصلت لـ `{sent}`", parse_mode="Markdown", reply_markup=main_kb(True, uid)); return
    text=update.message.text.strip() if update.message.text else ""
    if ":" in text and len(text)<25:
        await update.message.reply_text("🔍 بفحصه... ⏳")
        res=check_proxy_speed(text)
        if res: await update.message.reply_text(f"✅ شغال\n`{text}`\n⚡ السرعة: `{res[1]}ms`", parse_mode="Markdown", reply_markup=main_kb(is_owner_user(update.message.from_user), uid))
        else: await update.message.reply_text(f"❌ بايظ\n`{text}`", parse_mode="Markdown", reply_markup=main_kb(is_owner_user(update.message.from_user), uid))

application=Application.builder().token(TOKEN_BOT).build()
application.add_handler(CommandHandler("start", start))
application.add_handler(CallbackQueryHandler(button))
application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_msg))

@app_flask.route('/')
def home(): return "NIDA PROXY DELUXE شغال ✅ @yuoe80 Owner: @adi_amr"
@app_flask.route('/webhook', methods=['POST'])
async def webhook():
    update=Update.de_json(request.get_json(force=True), application.bot)
    await application.process_update(update); return "ok"

if __name__=='__main__': app_flask.run(host="0.0.0.0", port=int(os.environ.get("PORT",5000)))
