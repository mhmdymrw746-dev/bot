import os, re, requests, time, traceback
import telebot
from flask import Flask
from threading import Thread
import yt_dlp
from urllib.parse import unquote
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

TOKEN = os.environ.get("TOKEN_BOT", "").strip()
if not TOKEN:
    TOKEN = os.environ.get("TOKEN", "").strip()
if not TOKEN:
    raise SystemExit("حط TOKEN_BOT في Render")

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

CHANNEL = "@yuoe80"
# ===== التوثيق هنا في نفس القناة =====
LOG_CHANNEL = "@yuoe80"
OWNER = "TRAN_5"
BOT_OFF = False
waiting = {}

BANNED_FILE = "banned.txt"
banned = set()
if os.path.exists(BANNED_FILE):
    with open(BANNED_FILE, "r") as f:
        banned = set(line.strip() for line in f if line.strip())

def save_banned():
    with open(BANNED_FILE, "w") as f:
        for uid in banned:
            f.write(str(uid) + "\n")

def log_to_channel(text):
    try:
        bot.send_message(LOG_CHANNEL, text, parse_mode="Markdown", disable_web_page_preview=True)
    except Exception as e:
        print(f"Log failed: {e}")
    print(f"LOG: {text}")

BANNED_MSG = (
    "🚫 **انت اتحظرت من البوت**\n\n"
    "❓ **ليه اتحظرت؟**\n"
    "عشان انت طلعت من القناة بتاعتنا @yuoe80\n"
    "والقانون بتاع البوت بيقول:\n"
    "اللي يطلع من القناة = حظر للأبد\n"
    "حتى لو رجعت اشتركت تاني، هتفضل محظور\n\n"
    "🔓 **ازاي تفك الحظر؟**\n"
    "1- دوس على زرار كلم الدعم تحت 👇\n"
    "2- ابعتله: انك اتحظرت + الايدي بتاعك + اسكرين انك اشتركت تاني\n"
    "3- استنى الأونر يرد عليك\n\n"
    "⚠️ متحاولش تبعت لينكات، مش هتشتغل طول ما انت محظور\n"
    "الدعم: @TRAN_5"
)

@app.route('/')
def home():
    return "Bot is Live"

def is_owner(m):
    return m.from_user.username == OWNER

def is_subscribed(user_id):
    try:
        member = bot.get_chat_member(CHANNEL, user_id)
        return member.status in ['member', 'administrator', 'creator']
    except:
        return False

def sub_keyboard():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("📢 1- اشترك في القناة الأول", url="https://t.me/yuoe80"))
    kb.add(InlineKeyboardButton("✅ 2- تحقق اني اشتركت", callback_data="check_sub"))
    kb.add(InlineKeyboardButton("🆘 الدعم", url="https://t.me/TRAN_5"))
    return kb

def main_keyboard(is_owner_user=False):
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("📢 قناتنا", url="https://t.me/yuoe80"))
    kb.add(InlineKeyboardButton("🆘 الدعم", url="https://t.me/TRAN_5"))
    kb.add(InlineKeyboardButton("📥 ازاي احمل؟", callback_data="how"))
    if is_owner_user:
        kb.add(InlineKeyboardButton("👑 لوحة الأونر", callback_data="owner_panel"))
    return kb

def banned_keyboard():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("🔓 اطلب فك الحظر - كلم الدعم", url="https://t.me/TRAN_5"))
    kb.add(InlineKeyboardButton("📢 اشترك في القناة تاني", url="https://t.me/yuoe80"))
    return kb

def owner_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(InlineKeyboardButton("🚫 حظر حد", callback_data="owner_ban"), InlineKeyboardButton("✅ فك حظر", callback_data="owner_unban"))
    kb.add(InlineKeyboardButton("📋 قايمة المحظورين", callback_data="owner_list"), InlineKeyboardButton("📊 الاحصائيات", callback_data="owner_stats"))
    if BOT_OFF:
        kb.add(InlineKeyboardButton("🟢 تشغيل البوت", callback_data="owner_on"))
    else:
        kb.add(InlineKeyboardButton("🔴 اطفي البوت", callback_data="owner_off"))
    kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back_main"))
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

        if new == 'member' and user_id in banned:
            log_to_channel(f"⚠️ **محظور رجع اشترك**\n\n👤 الاسم: {full_name}\n🔗 اليوزر: {user_name}\n🆔 الايدي: `{user_id}`\n📝 الحالة: لسه محظور ومش هيعرف يستخدم البوت")
            try:
                bot.send_message(int(user_id), BANNED_MSG + f"\n\n🆔 الايدي بتاعك: `{user_id}`", reply_markup=banned_keyboard(), parse_mode="Markdown")
            except: pass
            return

        if update.new_chat_member.user.username == OWNER:
            return
        if old in ['member', 'administrator', 'creator'] and new in ['left', 'kicked']:
            banned.add(user_id)
            save_banned()
            # 1- وثق في قناة yuoe80
            log_to_channel(
                f"🚫 **واحد اتحظر**\n\n"
                f"👤 الاسم: {full_name}\n"
                f"🔗 اليوزر: {user_name}\n"
                f"🆔 الايدي: `{user_id}`\n"
                f"❓ السبب: طلع من القناة @yuoe80\n"
                f"⏰ الحالة: حظر للأبد\n"
                f"📊 عدد المحظورين دلوقتي: {len(banned)}"
            )
            # 2- ابعتله هو رسالة الحظر
            try:
                bot.send_message(int(user_id), BANNED_MSG + f"\n\n🆔 الايدي بتاعك: `{user_id}`\nابعته للدعم لما تكلمه", reply_markup=banned_keyboard(), parse_mode="Markdown")
                log_to_channel(f"✅ تم ارسال رسالة الحظر لـ {user_name} `{user_id}`")
            except Exception as e:
                log_to_channel(f"❌ مقدرتش ابعت رسالة الحظر لـ {user_name} `{user_id}`\nالسبب: هو عامل بلوك للبوت أو مقفل الخاص")
    except Exception as e:
        print(f"chat_member error: {e}")
        traceback.print_exc()

@bot.message_handler(commands=['start'])
def start(m):
    try:
        if BOT_OFF and not is_owner(m):
            bot.reply_to(m, "🔴 البوت مطفي دلوقتي")
            return
        uid = str(m.from_user.id)
        if uid in banned:
            bot.reply_to(m, BANNED_MSG + f"\n\n🆔 الايدي بتاعك: `{uid}`", reply_markup=banned_keyboard(), parse_mode="Markdown")
            return
        if not is_subscribed(m.from_user.id):
            bot.reply_to(m, "👋 أهلاً بيك في بوت التحميل\n\n🔒 **عشان تستخدم البوت لازم تشترك في القناة الأول**\n\n1- دوس على زرار اشترك في القناة\n2- اشترك\n3- ارجع هنا ودوس تحقق اني اشتركت\n\nمش هتعرف تحمل غير لما تشترك 👇", reply_markup=sub_keyboard(), parse_mode="Markdown")
            return
        bot.reply_to(m, "أهلاً بيك 🔥\n**بوت تنزيل جميع الفيديوهات برابط**\n\nابعت أي لينك وهحملهولك:\n✅ تيك توك - انستا - يوتيوب - فيس - تويتر\n✅ حتى لو رابط مختصر أو مشفر\n\n⚠️ لو طلعت من القناة هتتحظر للأبد", reply_markup=main_keyboard(is_owner(m)), parse_mode="Markdown")
    except Exception as e:
        print(f"start error: {e}")

@bot.message_handler(commands=['admin', 'owner', 'panel'])
def admin_cmd(m):
    if not is_owner(m):
        bot.reply_to(m, "مش ليك 😅")
        return
    bot.reply_to(m, "👑 **لوحة الأونر**", reply_markup=owner_keyboard(), parse_mode="Markdown")

@bot.callback_query_handler(func=lambda c: True)
def callbacks(c):
    global BOT_OFF
    try:
        data = c.data
        uid = str(c.from_user.id)
        chat_id = c.message.chat.id
        msg_id = c.message.message_id
        if data == "check_sub":
            if uid in banned:
                bot.send_message(chat_id, BANNED_MSG + f"\n\n🆔 الايدي بتاعك: `{uid}`", reply_markup=banned_keyboard(), parse_mode="Markdown")
                return
            if is_subscribed(c.from_user.id):
                bot.edit_message_text("✅ **تم التحقق، انت اشتركت**\n\nدلوقتي ابعت لينك أي فيديو وانا احملهولك 🔥", chat_id, msg_id, reply_markup=main_keyboard(c.from_user.username == OWNER), parse_mode="Markdown")
            else:
                bot.answer_callback_query(c.id, "❌ انت لسه مشتركتش! اشترك الأول وبعدين دوس تحقق", show_alert=True)
                bot.send_message(chat_id, "❌ **لسه مشتركتش في القناة**\n\nدوس على الزرار الأول واشترك، وبعدين دوس تحقق 👇", reply_markup=sub_keyboard(), parse_mode="Markdown")
            return
        if data == "how":
            bot.edit_message_text("📥 **ازاي تحمل؟**\n\n1- انسخ لينك الفيديو\n2- ابعته هنا\n3- استنى وهيوصلك", chat_id, msg_id, reply_markup=main_keyboard(c.from_user.username == OWNER), parse_mode="Markdown")
            return
        if data == "back_main":
            bot.edit_message_text("أهلاً بيك 🔥\nابعت لينك الفيديو وانا احملهولك", chat_id, msg_id, reply_markup=main_keyboard(c.from_user.username == OWNER))
            return
        if data == "owner_panel":
            if c.from_user.username != OWNER:
                bot.answer_callback_query(c.id, "مش ليك 😅", show_alert=True); return
            bot.edit_message_text("👑 **لوحة الأونر**", chat_id, msg_id, reply_markup=owner_keyboard(), parse_mode="Markdown")
            return
        if data == "owner_ban":
            if c.from_user.username != OWNER: return
            waiting[c.from_user.id] = "ban"
            kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء", callback_data="owner_panel"))
            bot.edit_message_text("🚫 **حظر حد**\n\nابعت ايدي الشخص أو اعمله فوروارد", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        if data == "owner_unban":
            if c.from_user.username != OWNER: return
            waiting[c.from_user.id] = "unban"
            kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء", callback_data="owner_panel"))
            bot.edit_message_text("✅ **فك حظر**\n\nابعت ايدي الشخص", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        if data == "owner_list":
            if c.from_user.username != OWNER: return
            txt = "مفيش حد محظور ✅" if not banned else "📋 **المحظورين:**\n\n" + "\n".join([f"`{x}`" for x in list(banned)[:30]])
            kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="owner_panel"))
            bot.edit_message_text(txt, chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        if data == "owner_stats":
            if c.from_user.username != OWNER: return
            status = "🔴 مطفي" if BOT_OFF else "🟢 شغال"
            kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="owner_panel"))
            bot.edit_message_text(f"📊 **احصائيات**\n\nحالة البوت: {status}\nعدد المحظورين: {len(banned)}", chat_id, msg_id, reply_markup=kb, parse_mode="Markdown")
            return
        if data == "owner_off":
            if c.from_user.username != OWNER: return
            BOT_OFF = True
            log_to_channel(f"🔴 **البوت اتطفى**\nبواسطة الأونر @{c.from_user.username}")
            bot.edit_message_text("🔴 **البوت اتطفى**", chat_id, msg_id, reply_markup=owner_keyboard(), parse_mode="Markdown")
            return
        if data == "owner_on":
            if c.from_user.username != OWNER: return
            BOT_OFF = False
            log_to_channel(f"🟢 **البوت اشتغل تاني**\nبواسطة الأونر @{c.from_user.username}")
            bot.edit_message_text("🟢 **البوت اشتغل تاني**", chat_id, msg_id, reply_markup=owner_keyboard(), parse_mode="Markdown")
            return
    except Exception as e:
        print(f"callback error: {e}")

@bot.message_handler(func=lambda m: m.text and ("http" in m.text or "tiktok" in m.text or "instagram" in m.text or "youtu" in m.text or "facebook" in m.text or "fb.watch" in m.text or "bit.ly" in m.text or "t.co" in m.text))
def download(m):
    try:
        if m.from_user.id in waiting: return
        if BOT_OFF and not is_owner(m):
            bot.reply_to(m, "🔴 البوت مطفي دلوقتي")
            return
        uid = str(m.from_user.id)
        if uid in banned:
            bot.reply_to(m, BANNED_MSG + f"\n\n🆔 الايدي بتاعك: `{uid}`", reply_markup=banned_keyboard(), parse_mode="Markdown")
            return
        if not is_subscribed(m.from_user.id):
            bot.reply_to(m, "🔒 **لازم تشترك الأول عشان تحمل**\n\nاشترك وبعدين دوس تحقق 👇", reply_markup=sub_keyboard(), parse_mode="Markdown")
            return
        url = fix_url(m.text.strip())
        msg = bot.reply_to(m, "⏳ بحمل الفيديو...")
        try:
            opts = {'format': 'best[filesize<50M]/best', 'outtmpl': 'video.%(ext)s', 'quiet': True, 'noplaylist': True}
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
                filename = ydl.prepare_filename(info)
            with open(filename, 'rb') as f:
                bot.send_video(m.chat.id, f, caption="تم التحميل ✅ @yuoe80")
            os.remove(filename)
            bot.delete_message(m.chat.id, msg.message_id)
        except:
            try:
                opts2 = {'format': 'best', 'outtmpl': 'file.%(ext)s', 'quiet': True, 'noplaylist': True}
                with yt_dlp.YoutubeDL(opts2) as ydl:
                    info = ydl.extract_info(url, download=True)
                    filename = ydl.prepare_filename(info)
                with open(filename, 'rb') as f:
                    if filename.endswith(('.jpg', '.png', '.webp')):
                        bot.send_photo(m.chat.id, f, caption="تم التحميل ✅")
                    else:
                        bot.send_document(m.chat.id, f, caption="تم التحميل ✅")
                os.remove(filename)
                bot.delete_message(m.chat.id, msg.message_id)
            except:
                bot.edit_message_text("❌ مش عارف أحمل اللينك ده، جرب لينك تاني أو كلم الدعم", m.chat.id, msg.message_id, reply_markup=main_keyboard(is_owner(m)))
    except Exception as e:
        print(f"download error: {e}")

@bot.message_handler(func=lambda m: True)
def other(m):
    try:
        if m.from_user.id in waiting:
            action = waiting.pop(m.from_user.id)
            target_id = None
            target_name = ""
            if m.forward_from:
                target_id = str(m.forward_from.id)
                target_name = f"@{m.forward_from.username}" if m.forward_from.username else m.forward_from.first_name
            else:
                nums = re.findall(r'\d+', m.text or "")
                if nums: target_id = nums[0]
            if not target_id:
                bot.reply_to(m, "❌ ابعت ايدي صح أو فوروارد", reply_markup=owner_keyboard())
                return
            if action == "ban":
                banned.add(target_id); save_banned()
                log_to_channel(f"🚫 **حظر يدوي من الأونر**\n\n🔗 اليوزر: {target_name}\n🆔 الايدي: `{target_id}`\n👑 بواسطة: @{m.from_user.username}")
                kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("✅ فك حظره", callback_data="owner_unban")); kb.add(InlineKeyboardButton("🔙 لوحة الأونر", callback_data="owner_panel"))
                bot.reply_to(m, f"🚫 تم حظر `{target_id}`", reply_markup=kb, parse_mode="Markdown")
                try: bot.send_message(int(target_id), BANNED_MSG + f"\n\n🆔 الايدي بتاعك: `{target_id}`", reply_markup=banned_keyboard(), parse_mode="Markdown")
                except: pass
            else:
                if target_id in banned:
                    banned.remove(target_id); save_banned()
                    log_to_channel(f"✅ **فك حظر**\n\n🆔 الايدي: `{target_id}`\n👑 بواسطة: @{m.from_user.username}")
                    bot.reply_to(m, f"✅ فكيت الحظر عن `{target_id}`", reply_markup=owner_keyboard(), parse_mode="Markdown")
                    try: bot.send_message(int(target_id), "✅ اتفك عنك الحظر، ارجع اشترك وابعت /start")
                    except: pass
                else:
                    bot.reply_to(m, "مش محظور اصلا", reply_markup=owner_keyboard())
            return
        if BOT_OFF and not is_owner(m):
            bot.reply_to(m, "🔴 البوت مطفي دلوقتي.")
            return
        uid = str(m.from_user.id)
        if uid in banned:
            bot.reply_to(m, BANNED_MSG + f"\n\n🆔 الايدي بتاعك: `{uid}`", reply_markup=banned_keyboard(), parse_mode="Markdown")
            return
        if not is_subscribed(m.from_user.id):
            bot.reply_to(m, "🔒 **لازم تشترك الأول**\n\nاشترك وبعدين دوس تحقق 👇", reply_markup=sub_keyboard(), parse_mode="Markdown")
            return
        bot.reply_to(m, "ابعت لينك فيديو بس 🔗", reply_markup=main_keyboard(is_owner(m)))
    except Exception as e:
        print(f"other error: {e}")

def run_bot():
    while True:
        try:
            print("Bot polling started...")
            bot.infinity_polling(allowed_updates=["message", "callback_query", "chat_member", "my_chat_member"], timeout=60, long_polling_timeout=60)
        except Exception as e:
            print(f"Polling stopped, restarting in 5 sec: {e}")
            traceback.print_exc()
            time.sleep(5)

Thread(target=run_bot).start()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
