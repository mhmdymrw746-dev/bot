import os, telebot, time, threading
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

TOKEN = os.environ.get("TOKEN")
bot = telebot.TeleBot(TOKEN)

# ===== الاونر والقناة - بتاعتك =====
OWNER_ID = 8188263997
CHANNEL_ID = "@yuoe80"
CHANNEL_LINK = "https://t.me/yuoe80"

# ===== CORE =====
pressure = 0
heat = 30
online_users = set()
maintenance_until = 0
coins = {}
inventory = {}
black_market_open = False
user_listings = []
pending_sell = {}
banned = set()

MAINTENANCE_TIME = 5 * 60
CRASH_USERS = 5

MARKET = [
    ("🔫 سلاح نادر", 100),
    ("🛡️ درع اسطوري", 150),
    ("💎 جوهرة", 200),
    ("🚗 عربية سباق", 500),
    ("🏠 فيلا", 1000),
]
BLACK_MARKET = [
    ("☠️ سلاح محظور", 300),
    ("👻 قناع مخفي", 400),
    ("💣 قنبلة ضغط", 250),
    ("🔑 مفتاح السوق الاسود", 800),
    ("🧪 مصل تبريد", 150),
]

def is_subscribed(uid):
    try:
        m = bot.get_chat_member(CHANNEL_ID, uid)
        return m.status in ["member", "administrator", "creator"]
    except:
        return False

def check_sub(uid):
    if uid == OWNER_ID: return True
    if uid in banned: return False
    return is_subscribed(uid)

def sub_kb():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("📢 اشترك في القناة @yuoe80", url=CHANNEL_LINK))
    kb.add(InlineKeyboardButton("✅ تحققت، دخلني", callback_data="check_sub"))
    return kb

def is_maintenance(): return time.time() < maintenance_until
def status_text():
    return f"""
👥 اونلاين: {len(online_users)} / {CRASH_USERS}
🌡️ الحرارة: {heat}° {'🟢' if heat<50 else '🟡' if heat<80 else '🔴'}
🔥 الضغط: {pressure}% {'🟢' if pressure<40 else '🟡' if pressure<70 else '🔴 هيقع!'}
{'🌑 السوق الاسود مفتوح!' if black_market_open else '🌑 السوق الاسود مقفول'}
🏪 عروض الناس: {len(user_listings)} عرض
"""

def add_pressure(a):
    global pressure
    if heat >= 80: a += 10
    if black_market_open: a += 5
    pressure += a
    check_crash()
def add_heat(a):
    global heat
    heat = min(100, heat + a)
    if heat >= 60: open_black()
    check_crash()
def check_crash():
    if pressure >= 100 or heat >= 100 or len(online_users) >= CRASH_USERS:
        start_maintenance()
def open_black():
    global black_market_open
    if not black_market_open:
        black_market_open = True
        for uid in list(online_users):
            try: bot.send_message(uid, "🌑 السوق الاسود فتح!")
            except: pass
def start_maintenance():
    global maintenance_until
    if is_maintenance(): return
    maintenance_until = time.time() + MAINTENANCE_TIME
    for uid in list(online_users):
        try: bot.send_message(uid, f"💥 السيستم وقع!\n🌡️ {heat}° - 🔥 {pressure}%\n🛠️ صيانة 5 دقايق")
        except: pass
    threading.Timer(MAINTENANCE_TIME, end_maintenance).start()
def end_maintenance():
    global pressure, heat, black_market_open, online_users
    pressure=0; heat=30; black_market_open=False
    for uid in list(online_users):
        coins[uid]=coins.get(uid,0)+10
        try: bot.send_message(uid, "✅ رجعت! +10 كوين تعويض")
        except: pass
    online_users.clear()

def main_menu():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("🛒 السوق العادي", callback_data="market"))
    kb.add(InlineKeyboardButton("🌑 السوق الاسود", callback_data="black"))
    kb.add(InlineKeyboardButton("📦 اعرض حاجتك", callback_data="sell_start"))
    kb.add(InlineKeyboardButton("🏪 سوق الناس - قديم وجديد", callback_data="people_market"))
    kb.add(InlineKeyboardButton("🎒 شنطتي", callback_data="bag"))
    kb.add(InlineKeyboardButton("💰 رصيدي", callback_data="balance"))
    kb.add(InlineKeyboardButton("📊 حالة السيستم", callback_data="status"))
    return kb

def market_kb(is_black=False):
    kb = InlineKeyboardMarkup()
    items = BLACK_MARKET if is_black else MARKET
    for i,(n,p) in enumerate(items):
        kb.add(InlineKeyboardButton(f"{n} - {p} 🪙", callback_data=f"buy_{'b' if is_black else 'm'}_{i}"))
    kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back"))
    return kb

# ===== اوامر الاونر =====
@bot.message_handler(commands=['owner', 'admin'])
def owner_panel(m):
    if m.chat.id != OWNER_ID:
        return bot.send_message(m.chat.id, "❌ انت مش الاونر!")
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("📊 احصائيات", callback_data="owner_stats"))
    kb.add(InlineKeyboardButton("📢 اذاعة", callback_data="owner_broadcast"))
    kb.add(InlineKeyboardButton("🛠️ صيانة يدوي", callback_data="owner_maint"))
    kb.add(InlineKeyboardButton("❄️ تبريد فوري", callback_data="owner_cool"))
    kb.add(InlineKeyboardButton("💣 تفجير السيستم", callback_data="owner_crash"))
    bot.send_message(m.chat.id, f"👑 لوحة الاونر - 8188263997\n{status_text()}", reply_markup=kb)

@bot.message_handler(commands=['addcoins'])
def addcoins_cmd(m):
    if m.chat.id != OWNER_ID: return
    try:
        _, uid, amount = m.text.split()
        coins[int(uid)] = coins.get(int(uid),0) + int(amount)
        bot.send_message(m.chat.id, f"✅ ضفت {amount} لـ {uid}")
        bot.send_message(int(uid), f"👑 الاونر بعتلك {amount} 🪙")
    except: bot.send_message(m.chat.id, "استخدم: /addcoins [ايدي] [مبلغ]")

@bot.message_handler(commands=['ban'])
def ban_cmd(m):
    if m.chat.id != OWNER_ID: return
    try:
        uid = int(m.text.split()[1]); banned.add(uid)
        bot.send_message(m.chat.id, f"✅ بانت {uid}")
    except: bot.send_message(m.chat.id, "استخدم: /ban [ايدي]")

@bot.message_handler(commands=['unban'])
def unban_cmd(m):
    if m.chat.id != OWNER_ID: return
    try:
        uid = int(m.text.split()[1]); banned.discard(uid)
        bot.send_message(m.chat.id, f"✅ فكيت بان {uid}")
    except: bot.send_message(m.chat.id, "استخدم: /unban [ايدي]")

@bot.message_handler(commands=['broadcast'])
def broadcast_cmd(m):
    if m.chat.id != OWNER_ID: return
    text = m.text.replace("/broadcast", "").strip()
    if not text: return bot.send_message(m.chat.id, "اكتب: /broadcast رسالتك")
    for uid in list(online_users):
        try: bot.send_message(uid, f"📢 من الاونر:\n{text}")
        except: pass
    bot.send_message(m.chat.id, "✅ اتبعتت")

@bot.message_handler(commands=['start'])
def start(m):
    uid = m.chat.id
    if uid in banned:
        return bot.send_message(uid, "🚫 انت مبند من الاونر!")
    if not check_sub(uid):
        return bot.send_message(uid, "🚫 لازم تشترك في القناة الاول عشان تدخل المدينة!\n\n📢 قناتنا: @yuoe80\nاشترك وبعدين دوس تحققت", reply_markup=sub_kb())
    if is_maintenance():
        left = int(maintenance_until - time.time())
        return bot.send_message(uid, f"🚧 صيانة فاضل {left//60}:{left%60:02d}")
    online_users.add(uid)
    coins.setdefault(uid, 500)
    inventory.setdefault(uid, [])
    add_heat(15); add_pressure(20)
    if is_maintenance(): return
    bot.send_message(uid, f"اهلا بيك في المدينة 🔥\n{status_text()}", reply_markup=main_menu())

@bot.callback_query_handler(func=lambda c: True)
def handle(c):
    uid = c.message.chat.id
    if c.data == "owner_stats":
        if uid != OWNER_ID: return
        return bot.send_message(uid, f"📊 احصائيات الاونر:\n{status_text()}\n👥 اونلاين: {list(online_users)}\n🚫 مبندين: {len(banned)}\n🏪 عروض: {len(user_listings)}")
    if c.data == "owner_maint":
        if uid != OWNER_ID: return
        start_maintenance(); return bot.send_message(uid, "🛠️ دخلت صيانة يدوي")
    if c.data == "owner_cool":
        global heat, pressure
        if uid != OWNER_ID: return
        heat=30; pressure=0; return bot.send_message(uid, "❄️ بردت السيستم فوري")
    if c.data == "owner_crash":
        if uid != OWNER_ID: return
        pressure=100; check_crash(); return bot.send_message(uid, "💣 فجرت السيستم")
    if c.data == "owner_broadcast":
        if uid != OWNER_ID: return
        return bot.send_message(uid, "اكتب: /broadcast رسالتك")

    if c.data == "check_sub":
        if not check_sub(uid):
            return bot.answer_callback_query(c.id, "❌ لسه مش مشترك في @yuoe80!", show_alert=True)
        online_users.add(uid); coins.setdefault(uid,500); inventory.setdefault(uid,[])
        return bot.send_message(uid, f"✅ اشتركت! اهلا بيك 🔥\n{status_text()}", reply_markup=main_menu())
    if uid in banned:
        return bot.answer_callback_query(c.id, "🚫 انت مبند")
    if not check_sub(uid):
        return bot.send_message(uid, "🚫 اشترك الاول!", reply_markup=sub_kb())
    if is_maintenance():
        left = int(maintenance_until - time.time())
        return bot.answer_callback_query(c.id, f"صيانة - فاضل {left//60} د")

    add_pressure(20)
    if is_maintenance(): return

    if c.data == "market":
        add_heat(5); bot.send_message(uid, f"🛒 السوق العادي\n{status_text()}", reply_markup=market_kb(False))
    elif c.data == "black":
        if not black_market_open and heat < 60:
            return bot.send_message(uid, f"🌑 مقفول! لازم حرارة 60°+\nدلوقتي: {heat}°")
        add_pressure(10); bot.send_message(uid, f"🌑 السوق الاسود\n{status_text()}", reply_markup=market_kb(True))
    elif c.data == "bag":
        items = inventory.get(uid,[]); txt="\n".join(items) if items else "فاضية"
        bot.send_message(uid, f"🎒 شنطتك:\n{txt}", reply_markup=main_menu())
    elif c.data == "balance":
        bot.send_message(uid, f"💰 معاك: {coins.get(uid,0)} 🪙", reply_markup=main_menu())
    elif c.data == "status":
        bot.send_message(uid, status_text(), reply_markup=main_menu())
    elif c.data == "back":
        bot.send_message(uid, "القايمة", reply_markup=main_menu())
    elif c.data == "sell_start":
        kb = InlineKeyboardMarkup()
        kb.add(InlineKeyboardButton("✨ جديد - زيرو", callback_data="sell_new"))
        kb.add(InlineKeyboardButton("♻️ مستعمل - قديم", callback_data="sell_old"))
        kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back"))
        bot.send_message(uid, "هتعرض ايه؟", reply_markup=kb)
    elif c.data in ["sell_new","sell_old"]:
        cond = "✨ جديد" if c.data=="sell_new" else "♻️ مستعمل"
        pending_sell[uid] = {"cond": cond}
        bot.send_message(uid, f"اخترت: {cond}\nابعت اسم الحاجة:")
    elif c.data == "people_market":
        if not user_listings:
            return bot.send_message(uid, "🏪 فاضي لسه!", reply_markup=main_menu())
        new_items = [x for x in user_listings if "جديد" in x['cond']]
        old_items = [x for x in user_listings if "مستعمل" in x['cond']]
        txt = "🏪 سوق الناس:\n\n✨ جديد:\n" + "\n".join([f"- {x['name']} | {x['price']} 🪙 | {x['seller_name']}" for x in new_items])
        txt += "\n\n♻️ مستعمل - قديم:\n" + "\n".join([f"- {x['name']} | {x['price']} 🪙 | {x['seller_name']}" for x in old_items])
        kb = InlineKeyboardMarkup()
        for i,item in enumerate(user_listings):
            kb.add(InlineKeyboardButton(f"{item['cond']} {item['name']} - {item['price']} 🪙", callback_data=f"buy_people_{i}"))
        kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back"))
        bot.send_message(uid, txt, reply_markup=kb)
    elif c.data.startswith("buy_people_"):
        idx = int(c.data.split("_")[-1])
        if idx >= len(user_listings): return bot.send_message(uid, "اتباعت!")
        item = user_listings[idx]
        if item['seller_id']==uid: return bot.send_message(uid, "دي حاجتك!")
        if coins.get(uid,0) < item['price']: return bot.send_message(uid, "❌ فلوسك مش كفاية!")
        coins[uid]-=item['price']; coins[item['seller_id']]=coins.get(item['seller_id'],0)+item['price']
        inventory.setdefault(uid,[]).append(f"{item['name']} ({item['cond']})")
        user_listings.pop(idx); add_heat(10); add_pressure(15)
        bot.send_message(uid, f"✅ اشتريت {item['name']} {item['cond']}", reply_markup=main_menu())
        try: bot.send_message(item['seller_id'], f"💰 حد اشترى: {item['name']} - خدت {item['price']} 🪙")
        except: pass
    elif c.data.startswith("buy_"):
        _,typ,idx = c.data.split("_"); idx=int(idx)
        if typ=="m": name,price=MARKET[idx]; add_heat(5)
        else: name,price=BLACK_MARKET[idx]; add_heat(15); add_pressure(15)
        if coins.get(uid,0)<price: return bot.send_message(uid, "❌ فلوسك مش كفاية!")
        coins[uid]-=price; inventory[uid].append(name)
        if "قنبلة" in name: add_pressure(30)
        elif "مصل" in name: heat=max(30,heat-20)
        bot.send_message(uid, f"✅ اشتريت {name}\nباقي: {coins[uid]} 🪙", reply_markup=main_menu())

@bot.message_handler(func=lambda m: m.chat.id in pending_sell)
def sell_flow(m):
    uid=m.chat.id
    if uid in banned: return
    if not check_sub(uid): return bot.send_message(uid, "اشترك الاول!", reply_markup=sub_kb())
    step=pending_sell[uid]
    if "name" not in step:
        step["name"]=m.text; bot.send_message(uid, f"تمام: {m.text} {step['cond']}\nهتبيعها بكام؟ ابعت رقم")
    elif "price" not in step:
        try: price=int(m.text)
        except: return bot.send_message(uid, "ابعت رقم بس")
        step["price"]=price
        user_listings.append({"name":step["name"],"cond":step["cond"],"price":price,"seller_id":uid,"seller_name":m.from_user.first_name})
        del pending_sell[uid]; add_heat(10); add_pressure(15)
        bot.send_message(uid, f"✅ نزلت في سوق الناس!\n📦 {step['name']} | {step['cond']} | {price} 🪙", reply_markup=main_menu())
        for other in list(online_users):
            if other!=uid:
                try: bot.send_message(other, f"🏪 عرض جديد!\n📦 {step['name']} | {step['cond']} | {price} 🪙")
                except: pass

print("البوت شغال - اونر 8188263997 - قناة @yuoe80")
bot.infinity_polling()
