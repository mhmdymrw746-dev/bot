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
def home():
    return "بوت عدي النهائي شغال"
threading.Thread(target=lambda: app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 10000)))).start()

links = {}
history = {}
wait_for = {}
users = {}
blocked = set()
talk_to = {}

def is_owner(m):
    return m.from_user.username == OWNER_USERNAME

def main_kb(owner=False):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(
        types.KeyboardButton("💬 اسألني اي حاجة"),
        types.KeyboardButton("💻 اعملي كود"),
        types.KeyboardButton("🎨 ارسم صورة"),
        types.KeyboardButton("🎬 نزل فيديو"),
        types.KeyboardButton("🌍 ترجم"),
        types.KeyboardButton("📝 لخص نص"),
        types.KeyboardButton("😂 نكتة روشة"),
        types.KeyboardButton("🎲 العب معايا"),
        types.KeyboardButton("🧠 سؤال ذكاء"),
    )
    if owner:
        kb.add(types.KeyboardButton("👑 لوحة الاونر"))
        kb.add(types.KeyboardButton("📢 اذاعة للكل"), types.KeyboardButton("📊 احصائيات"))
        kb.add(types.KeyboardButton("💬 كلم الناس"), types.KeyboardButton("🚫 بلوك"))
    kb.add(types.KeyboardButton("🔄 القايمة"))
    return kb

def back_kb(owner=False):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add(types.KeyboardButton("🔙 رجوع"), types.KeyboardButton("🔄 القايمة"))
    return kb

JOKES = [
    "مرة واحد روش دخل على البوت قاله ازيك، البوت قاله ازيك يا معلم",
    "ليه عدي جامد؟ عشان هو الاونر",
    "مرة واحد بيقول لصاحبه انت غبي، قاله لا انا بستخدم بوت عدي",
    "ايه الفرق بين عدي والباقي؟ عدي هو المعلم والباقي تلاميذ",
    "واحد سأل البوت انت ذكي؟ قاله لا انا عدي اللي ذكي",
]

QUESTIONS = [
    ("ايه اللي ليه عين واحدة ومش بيشوف؟", "الابرة"),
    ("ايه اللي بيطلع فوق ومش بينزل؟", "عمرك"),
    ("ايه اللي كل ما تاخد منه يكبر؟", "الحفرة"),
    ("ليه عدي احسن واحد؟", "عشان هو الاونر"),
]

OWNER_JOKES = [
    "ياااا معلم عدي وصل",
    "اهلا يا اونر يا جامد",
    "نورت يا عدي يا روش",
    "ياااه يا معلم، كنت فين كل ده؟",
]

def ask_ai(uid, text, owner=False):
    if uid not in history:
        history[uid] = []
    history[uid].append({"role": "user", "parts": [{"text": text}]})
    history[uid] = history[uid][-12:]
    if owner:
        system = "انت بوت عدي، صاحبك هو الاونر adi_amr. ده معلمك وصاحبك الانتيم. كلمه بطريقة روشة جدا وبتضحك، بالعامية المصرية بتاعة الشارع. قوله يا اونر، يا معلم، يا عدي، يا جامد، يا وحش. هزارك تقيل ودمك خفيف، ردك مختصر ومضحك، مش رسمي خالص."
    else:
        system = "انت بوت عدي، صاحبه هو adi_amr وهو الاونر. كلم المستخدم باحترام، بالعامية المصرية، ردك مختصر ومفيد. لو طلب كود اكتبه كامل."
    try:
        url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key=" + str(GEMINI)
        r = requests.post(url, headers={"Content-Type": "application/json"}, json={"system_instruction": {"parts": [{"text": system}]}, "contents": history[uid]}, timeout=40)
        ans = r.json()["candidates"][0]["content"]["parts"][0]["text"]
        history[uid].append({"role": "model", "parts": [{"text": ans}]})
        return ans
    except:
        if owner:
            return "ايه يا معلم، جيميناي فصل جرب تاني يا وحش"
        return "معلش جيميناي فصل، جرب تاني"

@bot.message_handler(commands=['start'])
def start(m):
    users[m.chat.id] = m.from_user.username or str(m.chat.id)
    wait_for.pop(m.from_user.id, None)
    if m.from_user.id in blocked:
        bot.send_message(m.chat.id, "انت متبلك يا صاحبي")
        return
    if is_owner(m):
        joke = random.choice(OWNER_JOKES)
        bot.send_message(m.chat.id, joke + "\n\nنورت يا عدي @adi_amr\nدوس على اي زرار تحت يا معلم", reply_markup=main_kb(True))
    else:
        bot.send_message(m.chat.id, "أهلا بيك انا بوت عدي @adi_amr\nدوس على اي زرار تحت", reply_markup=main_kb(False))

@bot.message_handler(func=lambda m: m.text in ["🔄 القايمة", "🔙 رجوع"])
def back(m):
    wait_for.pop(m.from_user.id, None)
    talk_to.pop(m.from_user.id, None)
    if is_owner(m):
        bot.send_message(m.chat.id, "اختار يا معلم", reply_markup=main_kb(True))
    else:
        bot.send_message(m.chat.id, "اختار", reply_markup=main_kb(False))

@bot.message_handler(func=lambda m: m.text == "👑 لوحة الاونر")
def owner_panel(m):
    if not is_owner(m):
        bot.send_message(m.chat.id, "ده للاونر بس @adi_amr")
        return
    bot.send_message(m.chat.id, "لوحة الاونر يا معلم\nعايز تعمل ايه يا وحش؟", reply_markup=main_kb(True))

@bot.message_handler(func=lambda m: m.text == "📊 احصائيات")
def stats(m):
    if not is_owner(m):
        return
    txt = "احصائيات يا معلم:\n"
    txt += "المستخدمين: " + str(len(users)) + "\n"
    txt += "الاونر: @adi_amr يا جامد\n"
    txt += "المتبلكين: " + str(len(blocked))
    bot.send_message(m.chat.id, txt, reply_markup=main_kb(True))

@bot.message_handler(func=lambda m: m.text == "📢 اذاعة للكل")
def broadcast_btn(m):
    if not is_owner(m):
        return
    wait_for[m.from_user.id] = "broadcast"
    bot.send_message(m.chat.id, "اكتب الرسالة اللي عايز تروش بيها على الكل يا معلم", reply_markup=back_kb(True))

@bot.message_handler(func=lambda m: m.text == "💬 كلم الناس")
def talk_list(m):
    if not is_owner(m):
        return
    if len(users) <= 1:
        bot.send_message(m.chat.id, "لسه مفيش حد كلم البوت غيرك يا معلم", reply_markup=main_kb(True))
        return
    txt = "اختار مين عايز تكلمه يا معلم:\n\n"
    for cid, uname in users.items():
        if uname == OWNER_USERNAME:
            continue
        txt += "@" + str(uname) + " | ID: " + str(cid) + "\n"
    txt += "\nابعت ID الشخص اللي عايز تكلمه"
    wait_for[m.from_user.id] = "talk_select"
    bot.send_message(m.chat.id, txt, reply_markup=back_kb(True))

@bot.message_handler(func=lambda m: m.text == "🚫 بلوك")
def block_btn(m):
    if not is_owner(m):
        return
    txt = "ابعت ID الشخص اللي عايز تبلكه\n\n"
    for cid, uname in users.items():
        if uname == OWNER_USERNAME:
            continue
        txt += "@" + str(uname) + " | ID: " + str(cid) + "\n"
    wait_for[m.from_user.id] = "block_select"
    bot.send_message(m.chat.id, txt, reply_markup=back_kb(True))

@bot.message_handler(func=lambda m: m.text == "💬 اسألني اي حاجة")
def ask_btn(m):
    wait_for[m.from_user.id] = "ask"
    if is_owner(m):
        bot.send_message(m.chat.id, "اسأل يا معلم، انا سامعك", reply_markup=back_kb(True))
    else:
        bot.send_message(m.chat.id, "ابعت سؤالك", reply_markup=back_kb(False))

@bot.message_handler(func=lambda m: m.text == "💻 اعملي كود")
def code_btn(m):
    wait_for[m.from_user.id] = "code"
    if is_owner(m):
        bot.send_message(m.chat.id, "عايز كود ايه يا وحش؟", reply_markup=back_kb(True))
    else:
        bot.send_message(m.chat.id, "عايز كود ايه؟", reply_markup=back_kb(False))

@bot.message_handler(func=lambda m: m.text == "🎨 ارسم صورة")
def draw_btn(m):
    wait_for[m.from_user.id] = "draw"
    if is_owner(m):
        bot.send_message(m.chat.id, "عايز ارسملك ايه يا فنان؟", reply_markup=back_kb(True))
    else:
        bot.send_message(m.chat.id, "عايز ارسملك ايه؟", reply_markup=back_kb(False))

@bot.message_handler(func=lambda m: m.text == "🎬 نزل فيديو")
def dl_btn(m):
    wait_for[m.from_user.id] = "dl"
    bot.send_message(m.chat.id, "ابعت لينك الفيديو\nتيك توك / انستا / يوتيوب", reply_markup=back_kb(is_owner(m)))

@bot.message_handler(func=lambda m: m.text == "🌍 ترجم")
def trans_btn(m):
    wait_for[m.from_user.id] = "translate"
    bot.send_message(m.chat.id, "ابعت الكلام اللي عايز تترجمه", reply_markup=back_kb(is_owner(m)))

@bot.message_handler(func=lambda m: m.text == "📝 لخص نص")
def sum_btn(m):
    wait_for[m.from_user.id] = "summary"
    bot.send_message(m.chat.id, "ابعت النص الطويل", reply_markup=back_kb(is_owner(m)))

@bot.message_handler(func=lambda m: m.text == "😂 نكتة روشة")
def joke_btn(m):
    bot.send_message(m.chat.id, random.choice(JOKES), reply_markup=main_kb(is_owner(m)))

@bot.message_handler(func=lambda m: m.text == "🎲 العب معايا")
def game_btn(m):
    n = random.randint(1, 6)
    if n == 6:
        if is_owner(m):
            bot.send_message(m.chat.id, "طلعلك 6 يا معلم، انت محظوظ", reply_markup=main_kb(True))
        else:
            bot.send_message(m.chat.id, "طلعلك 6، محظوظ", reply_markup=main_kb(False))
    else:
        if is_owner(m):
            bot.send_message(m.chat.id, "طلعلك " + str(n) + " يا معلم، حاول تاني", reply_markup=main_kb(True))
        else:
            bot.send_message(m.chat.id, "طلعلك " + str(n), reply_markup=main_kb(False))

@bot.message_handler(func=lambda m: m.text == "🧠 سؤال ذكاء")
def quiz_btn(m):
    q, a = random.choice(QUESTIONS)
    wait_for[m.from_user.id] = "quiz_" + a
    bot.send_message(m.chat.id, "يلا يا معلم:\n\n" + q, reply_markup=back_kb(is_owner(m)))

@bot.message_handler(func=lambda m: m.text and "http" in m.text)
def get_link(m):
    uid = str(uuid.uuid4())[:8]
    links[uid] = m.text.strip()
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(types.InlineKeyboardButton("فيديو", callback_data="video_" + uid), types.InlineKeyboardButton("صوت MP3", callback_data="audio_" + uid))
    bot.reply_to(m, "لقيت اللينك يا معلم، اختار", reply_markup=markup)

@bot.message_handler(func=lambda m: True)
def chat(m):
    uid = m.from_user.id
    users[m.chat.id] = m.from_user.username or str(m.chat.id)
    if uid in blocked:
        bot.send_message(m.chat.id, "انت متبلك يا صاحبي")
        return
    owner = is_owner(m)
    mode = wait_for.get(uid, "ask")

    if mode == "talk_select":
        try:
            target = int(m.text.strip())
            talk_to[uid] = target
            wait_for[uid] = "talk_send"
            bot.send_message(m.chat.id, "تمام يا معلم، اكتب الرسالة اللي عايز تبعتها", reply_markup=back_kb(True))
        except:
            bot.send_message(m.chat.id, "ابعت ID صح يا معلم", reply_markup=back_kb(True))
        return

    if mode == "talk_send":
        target = talk_to.get(uid)
        if target:
            try:
                bot.send_message(target, "رسالة من الاونر @adi_amr:\n\n" + m.text)
                bot.send_message(m.chat.id, "تم يا معلم، وصلتله", reply_markup=main_kb(True))
            except:
                bot.send_message(m.chat.id, "مش عارف اوصله يا معلم", reply_markup=main_kb(True))
        wait_for.pop(uid, None)
        talk_to.pop(uid, None)
        return

    if mode == "block_select":
        try:
            target = int(m.text.strip())
            blocked.add(target)
            bot.send_message(m.chat.id, "تم يا معلم، بلكته", reply_markup=main_kb(True))
        except:
            bot.send_message(m.chat.id, "ابعت ID صح يا معلم", reply_markup=back_kb(True))
        wait_for.pop(uid, None)
        return

    if mode == "broadcast":
        if not owner:
            return
        count = 0
        for chat_id in list(users.keys()):
            try:
                bot.send_message(chat_id, "رسالة من الاونر @adi_amr:\n\n" + m.text)
                count += 1
            except:
                pass
        bot.send_message(m.chat.id, "تم يا معلم روشت على " + str(count) + " واحد", reply_markup=main_kb(True))
        wait_for.pop(uid, None)
        return

    if isinstance(mode, str) and mode.startswith("quiz_"):
        correct = mode.replace("quiz_", "")
        if correct in m.text:
            if owner:
                bot.send_message(m.chat.id, "صح يا معلم، انت ذكي", reply_markup=main_kb(True))
            else:
                bot.send_message(m.chat.id, "صح، انت ذكي", reply_markup=main_kb(False))
        else:
            if owner:
                bot.send_message(m.chat.id, "غلط يا معلم الاجابة: " + correct, reply_markup=main_kb(True))
            else:
                bot.send_message(m.chat.id, "غلط، الاجابة: " + correct, reply_markup=main_kb(False))
        wait_for.pop(uid, None)
        return

    if mode == "draw":
        prompt = m.text.strip()
        bot.send_chat_action(m.chat.id, 'upload_photo')
        url = "https://image.pollinations.ai/prompt/" + requests.utils.quote(prompt) + "?width=1024&height=1024&seed=" + uuid.uuid4().hex[:6] + "&nologo=true"
        if owner:
            cap = "خلصت يا معلم\n" + prompt
        else:
            cap = "خلصت\n" + prompt
        bot.send_photo(m.chat.id, url, caption=cap, reply_markup=main_kb(owner))
        wait_for.pop(uid, None)
        return

    if mode == "code":
        q = "اعملي كود: " + m.text + "، اكتبه كامل واشرحه ببساطة بالعامية المصرية الروشة"
    elif mode == "translate":
        q = "ترجم النص ده للعربي والانجليزي: " + m.text
    elif mode == "summary":
        q = "لخص النص ده ببساطة في نقاط: " + m.text
    elif mode == "dl":
        if owner:
            bot.send_message(m.chat.id, "ده مش لينك يا معلم، ابعت لينك فيديو", reply_markup=main_kb(True))
        else:
            bot.send_message(m.chat.id, "ده مش لينك، ابعت لينك فيديو", reply_markup=main_kb(False))
        return
    else:
        q = m.text

    bot.send_chat_action(m.chat.id, 'typing')
    ans = ask_ai(uid, q, owner=owner)
    for i in range(0, len(ans), 4000):
        chunk = ans[i:i+4000]
        bot.send_message(m.chat.id, chunk)
    if owner:
        bot.send_message(m.chat.id, "عايز حاجة تاني يا معلم؟ دوس على زرار", reply_markup=main_kb(True))
    else:
        bot.send_message(m.chat.id, "عايز حاجة تاني؟ دوس على زرار", reply_markup=main_kb(False))
    wait_for.pop(uid, None)

@bot.callback_query_handler(func=lambda c: c.data.startswith("video_") or c.data.startswith("audio_"))
def handle_dl(c):
    typ, uid = c.data.split("_")
    url = links.get(uid)
    if not url:
        return
    bot.edit_message_text("بنحمل يا معلم...", c.message.chat.id, c.message.message_id)
    out = "/tmp/" + uid + (".mp3" if typ == "audio" else ".mp4")
    try:
        if typ == "audio":
            subprocess.run(["yt-dlp", "-x", "--audio-format", "mp3", "-o", out, url], check=True, timeout=180)
            with open(out, 'rb') as f:
                bot.send_audio(c.message.chat.id, f, caption="خلص يا معلم")
        else:
            subprocess.run(["yt-dlp", "-f", "mp4/best/best", "-o", out, url], check=True, timeout=180)
            with open(out, 'rb') as f:
                bot.send_video(c.message.chat.id, f, caption="خلص يا معلم")
        bot.delete_message(c.message.chat.id, c.message.message_id)
    except:
        bot.edit_message_text("مش عارف احمله يا معلم", c.message.chat.id, c.message.message_id)

print("بوت عدي النهائي شغال...")
bot.infinity_polling()
