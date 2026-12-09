import os, threading, subprocess, uuid, requests, random
from flask import Flask
import telebot
from telebot import types

TOKEN = os.environ.get("BOT_TOKEN")
GEMINI = os.environ.get("GEMINI_API_KEY")
bot = telebot.TeleBot(TOKEN)

OWNER_USERNAME = "adi_amr"

app = Flask(__name__)
@app.route('/')
def home(): return "بوت عدي الروش شغال ✅"
threading.Thread(target=lambda: app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 10000)))).start()

links = {}
history = {}
wait_for = {}
users = set()

def is_owner(m): return m.from_user.username == OWNER_USERNAME

# ===== زرارير ثابتة تحت =====
def main_kb(owner=False):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(
        types.KeyboardButton("💬 اسألني اي حاجة"),
        types.KeyboardButton("💻 اعملي كود"),
        types.KeyboardButton("🎨 ارسم صورة"),
        types.KeyboardButton("🎬 نزل فيديو"),
        types.KeyboardButton("🌍 ترجم"),
        types.KeyboardButton("📝 لخص نص"),
    )
    if owner:
        kb.add(types.KeyboardButton("👑 لوحة الاونر"))
        kb.add(types.KeyboardButton("📢 اذاعة للكل"), types.KeyboardButton("📊 احصائيات"))
    kb.add(types.KeyboardButton("🔄 القايمة"))
    return kb

def back_kb(owner=False):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add(types.KeyboardButton("🔙 رجوع"), types.KeyboardButton("🔄 القايمة"))
    return kb

# ===== ردود روشة للاونر =====
OWNER_JOKES = [
    "ياااا معلم عدي وصل 🔥👑",
    "اهلا يا اونر يا جامد 😎",
    "نورت يا عدي يا روش 💪",
    "ياااه يا معلم، كنت فين كل ده؟ 😂",
]

def ask_ai(uid, text, owner=False):
    if uid not in history: history[uid] = []
    history[uid].append({"role": "user", "parts": [{"text": text}]})
    history[uid] = history[uid][-12:]
    
    if owner:
        system = """انت بوت عدي، صاحبك هو الاونر @adi_amr.
        ده معلمك وصاحبك الانتيم.
        كلمه بطريقة روشة جدا وبتضحك، بالعامية المصرية بتاعة الشارع.
        قوله يا اونر، يا معلم، يا عدي، يا جامد، يا وحش.
        هزارك تقيل ودمك خفيف، روش وبتتريق هزار.
        مثال: لو قال ازيك قوله 'ازيك يا معلم، ايه يا وحش عامل ايه؟ كنت فين يا نجم؟'
        لو طلب كود قوله 'عيوني يا معلم، خد الكود الروش ده' واكتبه كامل.
        ردك مختصر ومضحك، مش رسمي خالص.
        حط ايموجي كتير 🔥😂👑"""
    else:
        system = "انت بوت عدي، صاحبه هو @adi_amr وهو الاونر. كلم المستخدم باحترام، بالعامية المصرية، ردك مختصر ومفيد. لو طلب كود اكتبه كامل."
    
    try:
        r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI}",
            headers={"Content-Type": "application/json"},
            json={"system_instruction": {"parts": [{"text": system}]},
                  "contents": history[uid]}, timeout=40)
        ans = r.json()["candidates"][0]["content"]["parts"][0]["text"]
        history[uid].append({"role": "model", "parts": [{"text": ans}]})
        return ans
    except:
        if owner: return "ايه يا معلم، جيميناي فصل 😂 جرب تاني يا وحش"
        return "معلش جيميناي فصل، جرب تاني"

@bot.message_handler(commands=['start'])
def start(m):
    users.add(m.chat.id)
    wait_for.pop(m.from_user.id, None)
    if is_owner(m):
        joke = random.choice(OWNER_JOKES)
        bot.send_message(m.chat.id, f"{joke}\n\nنورت يا عدي @adi_amr 👑\nدوس على اي زرار تحت يا معلم 👇", reply_markup=main_kb(True))
    else:
        bot.send_message(m.chat.id, "أهلا بيك 🔥 انا بوت عدي @adi_amr\nدوس على اي زرار تحت 👇", reply_markup=main_kb(False))

@bot.message_handler(func=lambda m: m.text in ["🔄 القايمة", "🔙 رجوع"])
def back(m):
    wait_for.pop(m.from_user.id, None)
    if is_owner(m):
        bot.send_message(m.chat.id, "اختار يا معلم 👇😎", reply_markup=main_kb(True))
    else:
        bot.send_message(m.chat.id, "اختار 👇", reply_markup=main_kb(False))

@bot.message_handler(func=lambda m: m.text == "👑 لوحة الاونر")
def owner_panel(m):
    if not is_owner(m):
        bot.send_message(m.chat.id, "ده للاونر بس 👑 @adi_amr"); return
    bot.send_message(m.chat.id, "لوحة الاونر يا معلم 👑🔥\nعايز تعمل ايه يا وحش؟", reply_markup=main_kb(True))

@bot.message_handler(func=lambda m: m.text == "📊 احصائيات")
def stats(m):
    if not is_owner(m): return
    bot.send_message(m.chat.id, f"📊 احصائيات يا معلم:\n👥 المستخدمين: {len(users)}\n👑 الاونر: @adi_amr يا جامد 😎", reply_markup=main_kb(True))

@bot.message_handler(func=lambda m: m.text == "📢 اذاعة للكل")
def broadcast_btn(m):
    if not is_owner(m): return
    wait_for[m.from_user.id] = "broadcast"
    bot.send_message(m.chat.id, "اكتب الرسالة اللي عايز تروش بيها على الكل يا معلم 📢😂", reply_markup=back_kb(True))

@bot.message_handler(func=lambda m: m.text == "💬 اسألني اي حاجة")
def ask_btn(m):
    wait_for[m.from_user.id] = "ask"
    msg = "اسأل يا معلم، انا سامعك 😎" if is_owner(m) else "ابعت سؤالك 💬"
    bot.send_message(m.chat.id, msg, reply_markup=back_kb(is_owner(m)))

@bot.message_handler(func=lambda m: m.text == "💻 اعملي كود")
def code_btn(m):
    wait_for[m.from_user.id] = "code"
    msg = "عايز كود ايه يا وحش؟ 💻🔥" if is_owner(m) else "عايز كود ايه؟ 💻"
    bot.send_message(m.chat.id, msg, reply_markup=back_kb(is_owner(m)))

@bot.message_handler(func=lambda m: m.text == "🎨 ارسم صورة")
def draw_btn(m):
    wait_for[m.from_user.id] = "draw"
    msg = "عايز ارسملك ايه يا فنان؟ 🎨😂" if is_owner(m) else "عايز ارسملك ايه؟ 🎨"
    bot.send_message(m.chat.id, msg, reply_markup=back_kb(is_owner(m)))

@bot.message_handler(func=lambda m: m.text == "🎬 نزل فيديو")
def dl_btn(m):
    wait_for[m.from_user.id] = "dl"
    bot.send_message(m.chat.id, "ابعت لينك الفيديو 🎬\nتيك توك / انستا / يوتيوب", reply_markup=back_kb(is_owner(m)))

@bot.message_handler(func=lambda m: m.text == "🌍 ترجم")
def trans_btn(m):
    wait_for[m.from_user.id] = "translate"
    bot.send_message(m.chat.id, "ابعت الكلام اللي عايز تترجمه 🌍", reply_markup=back_kb(is_owner(m)))

@bot.message_handler(func=lambda m: m.text == "📝 لخص نص")
def sum_btn(m):
    wait_for[m.from_user.id] = "summary"
    bot.send_message(m.chat.id, "ابعت النص الطويل 📝", reply_markup=back_kb(is_owner(m)))

@bot.message_handler(func=lambda m: m.text and "http" in m.text)
def get_link(m):
    uid = str(uuid.uuid4())[:8]
    links[uid] = m.text.strip()
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(types.InlineKeyboardButton("🎬 فيديو", callback_data=f"video_{uid}"),
               types.InlineKeyboardButton("🎵 صوت MP3", callback_data=f"audio_{uid}"))
    bot.reply_to(m, "لقيت اللينك يا معلم، اختار 👇" if is_owner(m) else "لقيت اللينك، اختار 👇", reply_markup=markup)

@bot.message_handler(func=lambda m: True)
def chat(m):
    uid = m.from_user.id
    users.add(m.chat.id)
    owner = is_owner(m)
    mode = wait_for.get(uid, "ask")
    if mode == "broadcast":
        if not owner: return
        count = 0
        for chat_id in list(users):
            try: bot.send_message(chat_id, f"📢 رسالة من الاونر @adi_amr:\n\n{m.text}"); count += 1
            except: pass
        bot.send_message(m.chat.id, f"تم يا معلم 👑 روشت على {count} واحد 😂", reply_markup=main_kb(True))
        wait_for.pop(uid, None); return
    if mode == "draw":
        prompt = m.text.strip()
        bot.send_chat_action(m.chat.id, 'upload_photo')
        url = f"https://image.pollinations.ai/prompt/{requests.utils.quote(prompt)}?width=1024&height=1024&seed={uuid.uuid4().hex[:6]}&nologo=true"
        cap = f"خلصت يا معلم 🎨🔥\n{prompt}" if owner else f"خلصت 🎨\n{prompt}"
        bot.send_photo(m.chat.id, url, caption=cap, reply_markup=main_kb(owner))
        wait_for.pop(uid, None); return
    if mode == "code": q = f"اعملي كود: {m.text}، اكتبه كامل واشرحه ببساطة بالعامية المصرية الروشة"
    elif mode == "translate": q = f"ترجم النص ده للعربي والانجليزي: {m.text}"
    elif mode == "summary": q = f"لخص النص ده ببساطة في نقاط: {m.text}"
    elif mode == "dl":
        bot.send_message(m.chat.id, "ده مش لينك يا معلم، ابعت لينك فيديو 😂" if owner else "ده مش لينك، ابعت لينك فيديو", reply_markup=main_kb(owner)); return
    else: q = m.text
    bot.send_chat_action(m.chat.id, 'typing')
    ans = ask_ai(uid, q, owner=owner)
    for i in range(0, len(ans), 4000):
        bot.send_message(m.chat.id, ans[i:i+4000
