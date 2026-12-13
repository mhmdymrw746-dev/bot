import os, telebot, time, threading, random
from flask import Flask
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

TOKEN = os.environ.get("TOKEN")
bot = telebot.TeleBot(TOKEN)

app = Flask(__name__)
@app.route('/')
def home(): return "البوت المولع شغال 🔥"
@app.route('/health')
def health(): return f"OK - Heat: {heat} - Pressure: {pressure} - Online: {len(online_users)}"
def run_flask():
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)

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
last_daily = {}
jackpot = 1000  # الجايزة الكبرى بتكبر مع كل خسارة

MAINTENANCE_TIME = 5 * 60
CRASH_USERS = 5

MARKET = [("🔫 سلاح نادر",100),("🛡️ درع اسطوري",150),("💎 جوهرة",200),("🚗 عربية سباق",500),("🏠 فيلا",1000)]
BLACK_MARKET = [("☠️ سلاح محظور",300),("👻 قناع مخفي",400),("💣 قنبلة ضغط",250),("🔑 مفتاح السوق الاسود",800),("🧪 مصل تبريد",150)]

# ===== احداث عشوائية مجنونة =====
EVENTS = [
    ("🌧️ مطر كوينز! كل الاونلاين خدوا 20 كوين", "rain"),
    ("🔥 موجة حرارة! الحرارة زادت 20°", "heat"),
    ("💣 حد رمى قنبلة! الضغط زاد 25%", "boom"),
    ("❄️ نسيم بارد! الحرارة نزلت 20°", "cool"),
    ("👻 شبح سرق 30 كوين من كل واحد!", "ghost"),
    ("🎁 صندوق طار في الشات! اول واحد يدوس /catch ياخده", "box"),
]

def random_event():
    while True:
        time.sleep(45) # كل 45 ثانية حدث
        if is_maintenance() or len(online_users)==0: continue
        msg, typ = random.choice(EVENTS)
        global heat, pressure, jackpot
        if typ=="rain":
            for uid in list(online_users): coins[uid]=coins.get(uid,0)+20
        elif typ=="heat": heat=min(100,heat+20)
        elif typ=="boom": pressure+=25
        elif typ=="cool": heat=max(30,heat-20)
        elif typ=="ghost":
            for uid in list(online_users): coins[uid]=max(0,coins.get(uid,0)-30)
        elif typ=="box":
            pass
        for uid in list(online_users):
            try: bot.send_message(uid, f"🎲 حدث عشوائي!\n{msg}\n{status_text()}")
            except: pass
        check_crash()

threading.Thread(target=random_event, daemon=True).start()

def is_subscribed(uid):
    try:
        m = bot.get_chat_member(CHANNEL_ID, uid)
        return m.status in ["member","administrator","creator"]
    except: return False
def check_sub(uid):
    if uid==OWNER_ID: return True
    if uid in banned: return False
    return is_subscribed(uid)
def sub_kb():
    kb=InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("📢 اشترك @yuoe80", url=CHANNEL_LINK))
    kb.add(InlineKeyboardButton("✅ تحققت", callback_data="check_sub"))
    return kb
def is_maintenance(): return time.time() < maintenance_until
def status_text():
    return f"👥 {len(online_users)}/{CRASH_USERS} | 🌡️ {heat}° | 🔥 {pressure}% | 🎰 جاكبوت: {jackpot} 🪙 | 🏪 عروض: {len(user_listings)}"
def add_pressure(a):
    global pressure
    if heat>=80: a+=10
    if black_market_open: a+=5
    pressure+=a; check_crash()
def add_heat(a):
    global heat
    heat=min(100,heat+a)
    if heat>=60: open_black()
    check_crash()
def check_crash():
    if pressure>=100 or heat>=100 or len(online_users)>=CRASH_USERS: start_maintenance()
def open_black():
    global black_market_open
    if not black_market_open:
        black_market_open=True
        for uid in list(online_users):
            try: bot.send_message(uid, "🌑 السوق الاسود فتح!")
            except: pass
def start_maintenance():
    global maintenance_until
    if is_maintenance(): return
    maintenance_until=time.time()+MAINTENANCE_TIME
    for uid in list(online_users):
        try: bot.send_message(uid, f"💥 وقع! 🌡️{heat}° 🔥{pressure}%\n🛠️ صيانة 5 دقايق")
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
    kb=InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("🛒 السوق", callback_data="market"), InlineKeyboardButton("🌑 السوق الاسود", callback_data="black"))
    kb.add(InlineKeyboardButton("📦 اعرض حاجتك", callback_data="sell_start"), InlineKeyboardButton("🏪 سوق الناس", callback_data="people_market"))
    kb.add(InlineKeyboardButton("🎰 كازينو", callback_data="casino"), InlineKeyboardButton("🎲 حظي", callback_data="luck"))
    kb.add(InlineKeyboardButton("🔫 اسرق حد", callback_data="steal"), InlineKeyboardButton("🏆 الاغنياء", callback_data="top"))
    kb.add(InlineKeyboardButton("🎁 هدية يومية", callback_data="daily"), InlineKeyboardButton("🎒 شنطتي", callback_data="bag"))
    kb.add(InlineKeyboardButton("💰 رصيدي", callback_data="balance"), InlineKeyboardButton("📊 حالة السيستم", callback_data="status"))
    return kb

def market_kb(is_black=False):
    kb=InlineKeyboardMarkup()
    items=BLACK_MARKET if is_black else MARKET
    for i,(n,p) in enumerate(items):
        kb.add(InlineKeyboardButton(f"{n} - {p} 🪙", callback_data=f"buy_{'b' if is_black else 'm'}_{i}"))
    kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back"))
    return kb

# ===== اوامر المتعة =====
@bot.message_handler(commands=['catch'])
def catch_box(m):
    uid=m.chat.id
    prize=random.randint(50,200)
    coins[uid]=coins.get(uid,0)+prize
    bot.send_message(uid, f"🎁 لحقت الصندوق! خدت {prize} 🪙")

@bot.message_handler(commands=['steal'])
def steal_cmd(m):
    uid=m.chat.id
    if len(online_users)<2: return bot.send_message(uid, "مفيش حد تسرقه، انت لوحدك 😂")
    victims=[x for x in online_users if x!=uid]
    victim=random.choice(victims)
    if random.random()<0.5:
        stolen=random.randint(20,100)
        stolen=min(stolen, coins.get(victim,0))
        coins[uid]=coins.get(uid,0)+stolen; coins[victim]-=stolen
        bot.send_message(uid, f"🔫 سرقت {stolen} 🪙 من حد!")
        try: bot.send_message(victim, f"😱 حد سرق منك {stolen} 🪙! انتقم بـ /steal")
        except: pass
    else:
        fine=50
        coins[uid]=max(0,coins.get(uid,0)-fine)
        bot.send_message(uid, f"🚔 اتمسكت وانت بتسرق! دفعت غرامة {fine} 🪙 😂")
    add_heat(10); add_pressure(10)

@bot.message_handler(commands=['owner'])
def owner_panel(m):
    if m.chat.id!=OWNER_ID: return bot.send_message(m.chat.id, "❌ مش انت!")
    kb=InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("📊 احصائيات", callback_data="owner_stats"))
    kb.add(InlineKeyboardButton("🛠️ صيانة", callback_data="owner_maint"))
    kb.add(InlineKeyboardButton("❄️ تبريد", callback_data="owner_cool"))
    kb.add(InlineKeyboardButton("💣 تفجير", callback_data="owner_crash"))
    kb.add(InlineKeyboardButton("🎁 مطر كوينز للكل", callback_data="owner_rain"))
    bot.send_message(m.chat.id, f"👑 لوحة الاونر\n{status_text()}", reply_markup=kb)

@bot.message_handler(commands=['addcoins'])
def addcoins_cmd(m):
    if m.chat.id!=OWNER_ID: return
    try:
        _,uid,amount=m.text.split(); coins[int(uid)]=coins.get(int(uid),0)+int(amount)
        bot.send_message(m.chat.id, f"✅ ضفت {amount} لـ {uid}")
    except: bot.send_message(m.chat.id, "استخدم: /addcoins [ايدي] [مبلغ]")
@bot.message_handler(commands=['ban'])
def ban_cmd(m):
    if m.chat.id!=OWNER_ID: return
    try: banned.add(int(m.text.split()[1])); bot.send_message(m.chat.id, "✅ بانت")
    except: bot.send_message(m.chat.id, "استخدم: /ban [ايدي]")
@bot.message_handler(commands=['unban'])
def unban_cmd(m):
    if m.chat.id!=OWNER_ID: return
    try: banned.discard(int(m.text.split()[1])); bot.send_message(m.chat.id, "✅ فكيت")
    except: bot.send_message(m.chat.id, "استخدم: /unban [ايدي]")
@bot.message_handler(commands=['broadcast'])
def broadcast_cmd(m):
    if m.chat.id!=OWNER_ID: return
    text=m.text.replace("/broadcast","").strip()
    for uid in list(online_users):
        try: bot.send_message(uid, f"📢 من الاونر:\n{text}")
        except: pass
    bot.send_message(m.chat.id, "✅ اتبعتت")

@bot.message_handler(commands=['start'])
def start(m):
    uid=m.chat.id
    if uid in banned: return bot.send_message(uid, "🚫 مبند!")
    if not check_sub(uid):
        return bot.send_message(uid, "🚫 اشترك الاول!\n📢 @yuoe80", reply_markup=sub_kb())
    if is_maintenance():
        left=int(maintenance_until-time.time()); return bot.send_message(uid, f"🚧 صيانة فاضل {left//60}:{left%60:02d}")
    online_users.add(uid); coins.setdefault(uid,500); inventory.setdefault(uid,[])
    add_heat(15); add_pressure(20)
    if is_maintenance(): return
    bot.send_message(uid, f"اهلا بيك في المدينة المولعة 🔥\n{status_text()}\n\n🎲 جرب: /steal - /catch - كازينو", reply_markup=main_menu())

@bot.callback_query_handler(func=lambda c: True)
def handle(c):
    uid=c.message.chat.id
    if c.data=="owner_stats":
        if uid!=OWNER_ID: return
        return bot.send_message(uid, f"📊 {status_text()}\nاونلاين: {list(online_users)}\nجاكبوت: {jackpot}")
    if c.data=="owner_maint":
        if uid!=OWNER_ID: return
        start_maintenance(); return bot.send_message(uid, "🛠️ صيانة يدوي")
    if c.data=="owner_cool":
        global heat, pressure
        if uid!=OWNER_ID: return
        heat=30; pressure=0; return bot.send_message(uid, "❄️ بردت")
    if c.data=="owner_crash":
        if uid!=OWNER_ID: return
        pressure=100; check_crash(); return bot.send_message(uid, "💣 فجرت")
    if c.data=="owner_rain":
        if uid!=OWNER_ID: return
        for x in list(online_users): coins[x]=coins.get(x,0)+100
        return bot.send_message(uid, "🌧️ مطرت 100 لكل واحد!")
    if c.data=="check_sub":
        if not check_sub(uid): return bot.answer_callback_query(c.id, "❌ لسه مش مشترك!", show_alert=True)
        online_users.add(uid); coins.setdefault(uid,500); inventory.setdefault(uid,[])
        return bot.send_message(uid, f"✅ دخلت! 🔥\n{status_text()}", reply_markup=main_menu())
    if uid in banned: return bot.answer_callback_query(c.id, "🚫 مبند")
    if not check_sub(uid): return bot.send_message(uid, "اشترك الاول!", reply_markup=sub_kb())
    if is_maintenance(): return bot.answer_callback_query(c.id, "صيانة!")
    add_pressure(20)
    if is_maintenance(): return

    # ===== المتعة =====
    if c.data=="casino":
        kb=InlineKeyboardMarkup()
        kb.add(InlineKeyboardButton("🎰 سلوت - 50 🪙", callback_data="slot"))
        kb.add(InlineKeyboardButton("🎲 حجر نرد - 30 🪙", callback_data="dice"))
        kb.add(InlineKeyboardButton("🪙 ملك ولا كتابة - 20 🪙", callback_data="coinflip"))
        kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back"))
        bot.send_message(uid, f"🎰 كازينو المدينة\n🎰 الجاكبوت: {jackpot} 🪙\nمعاك: {coins.get(uid,0)} 🪙", reply_markup=kb)
    elif c.data=="slot":
        global jackpot
        if coins.get(uid,0)<50: return bot.send_message(uid, "❌ معكش 50!")
        coins[uid]-=50; jackpot+=50
        symbols=["🍒","🍋","💎","🔥","7️⃣","⭐"]
        r=[random.choice(symbols) for _ in range(3)]
        txt=" ".join(r)
        if r[0]==r[1]==r[2]:
            win=jackpot; coins[uid]+=win; jackpot=1000
            bot.send_message(uid, f"🎰 {txt}\n🎉 جاكبوت!! خدت {win} 🪙!!!", reply_markup=main_menu())
        elif r[0]==r[1] or r[1]==r[2]:
            coins[uid]+=100; bot.send_message(uid, f"🎰 {txt}\n✅ كسبت 100 🪙", reply_markup=main_menu())
        else:
            bot.send_message(uid, f"🎰 {txt}\n❌ خسرت 50، الجاكبوت بقى {jackpot}", reply_markup=main_menu())
        add_heat(5); add_pressure(5)
    elif c.data=="dice":
        if coins.get(uid,0)<30: return bot.send_message(uid, "❌ معكش 30!")
        coins[uid]-=30
        my=random.randint(1,6); botn=random.randint(1,6)
        if my>botn: coins[uid]+=80; bot.send_message(uid, f"🎲 انت {my} - البوت {botn}\n✅ كسبت 80 🪙", reply_markup=main_menu())
        elif my==botn: coins[uid]+=30; bot.send_message(uid, f"🎲 تعادل {my} - {botn}\nفلوسك رجعت", reply_markup=main_menu())
        else: bot.send_message(uid, f"🎲 انت {my} - البوت {botn}\n❌ خسرت", reply_markup=main_menu())
    elif c.data=="coinflip":
        kb=InlineKeyboardMarkup()
        kb.add(InlineKeyboardButton("👑 ملك", callback_data="flip_king"), InlineKeyboardButton("✍️ كتابة", callback_data="flip_write"))
        bot.send_message(uid, "🪙 اختار ملك ولا كتابة - 20 🪙", reply_markup=kb)
    elif c.data.startswith("flip_"):
        if coins.get(uid,0)<20: return bot.send_message(uid, "❌ معكش 20!")
        coins[uid]-=20
        choice="king" if c.data=="flip_king" else "write"
        result=random.choice(["king","write"])
        if choice==result: coins[uid]+=50; bot.send_message(uid, f"🪙 طلع {'ملك' if result=='king' else 'كتابة'} ✅ كسبت 50", reply_markup=main_menu())
        else: bot.send_message(uid, f"🪙 طلع {'ملك' if result=='king' else 'كتابة'} ❌ خسرت", reply_markup=main_menu())
    elif c.data=="luck":
        fortunes=["هتبقى غني النهاردة 💰","حد هيسرقك خلي بالك 🔫","هتكسب الجاكبوت 🎰","السيستم هيقع وانت جوه 😂","هتلاقي حب حياتك في السوق ❤️","هتبقى الاونر قريب 👑"]
        luck=random.choice(fortunes)
        prize=random.randint(0,50); coins[uid]=coins.get(uid,0)+prize
        bot.send_message(uid, f"🎲 حظك:\n{luck}\n+{prize} 🪙 هدية", reply_markup=main_menu())
    elif c.data=="steal":
        if len(online_users)<2: return bot.send_message(uid, "لوحدك!")
        victim=random.choice([x for x in online_users if x!=uid])
        if random.random()<0.5:
            stolen=min(random.randint(20,100), coins.get(victim,0))
            coins[uid]=coins.get(uid,0)+stolen; coins[victim]-=stolen
            bot.send_message(uid, f"🔫 سرقت {stolen} 🪙!", reply_markup=main_menu())
            try: bot.send_message(victim, f"😱 اتسرقت {stolen} 🪙! انتقم /steal")
            except: pass
        else:
            coins[uid]=max(0,coins.get(uid,0)-50); bot.send_message(uid, "🚔 اتمسكت! -50 🪙", reply_markup=main_menu())
        add_heat(10)
    elif c.data=="top":
        top=sorted(coins.items(), key=lambda x: x[1], reverse=True)[:5]
        txt="🏆 الاغنياء:\n\n"
        medals=["🥇","🥈","🥉","4️⃣","5️⃣"]
        for i,(u,amt) in enumerate(top):
            txt+=f"{medals[i]} {u} - {amt} 🪙 {'👑' if u==OWNER_ID else ''}\n"
        bot.send_message(uid, txt, reply_markup=main_menu())
    elif c.data=="daily":
        now=time.time()
        if uid in last_daily and now-last_daily[uid]<86400:
            left=int(86400-(now-last_daily[uid])); return bot.send_message(uid, f"⏰ خدت هديتك! فاضل {left//3600} ساعة")
        prize=random.randint(50,150); coins[uid]=coins.get(uid,0)+prize; last_daily[uid]=now
        bot.send_message(uid, f"🎁 هدية يومية: {prize} 🪙", reply_markup=main_menu())
    elif c.data=="market":
        add_heat(5); bot.send_message(uid, f"🛒 السوق\n{status_text()}", reply_markup=market_kb(False))
    elif c.data=="black":
        if not black_market_open and heat<60: return bot.send_message(uid, f"🌑 مقفول! لازم 60°+ دلوقتي {heat}°")
        add_pressure(10); bot.send_message(uid, f"🌑 السوق الاسود\n{status_text()}", reply_markup=market_kb(True))
    elif c.data=="bag":
        items=inventory.get(uid,[]); txt="\n".join(items) if items else "فاضية"
        bot.send_message(uid, f"🎒 شنطتك:\n{txt}", reply_markup=main_menu())
    elif c.data=="balance": bot.send_message(uid, f"💰 معاك: {coins.get(uid,0)} 🪙", reply_markup=main_menu())
    elif c.data=="status": bot.send_message(uid, status_text(), reply_markup=main_menu())
    elif c.data=="back": bot.send_message(uid, "القايمة", reply_markup=main_menu())
    elif c.data=="sell_start":
        kb=InlineKeyboardMarkup()
        kb.add(InlineKeyboardButton("✨ جديد", callback_data="sell_new"), InlineKeyboardButton("♻️ مستعمل", callback_data="sell_old"))
        bot.send_message(uid, "هتعرض ايه؟", reply_markup=kb)
    elif c.data in ["sell_new","sell_old"]:
        pending_sell[uid]={"cond":"✨ جديد" if c.data=="sell_new" else "♻️ مستعمل"}
        bot.send_message(uid, "ابعت اسم الحاجة:")
    elif c.data=="people_market":
        if not user_listings: return bot.send_message(uid, "🏪 فاضي!", reply_markup=main_menu())
        txt="🏪 سوق الناس:\n\n"
        for x in user_listings: txt+=f"- {x['name']} | {x['cond']} | {x['price']} 🪙 | {x['seller_name']}\n"
        kb=InlineKeyboardMarkup()
        for i,item in enumerate(user_listings):
            kb.add(InlineKeyboardButton(f"{item['cond']} {item['name']} - {item['price']} 🪙", callback_data=f"buy_people_{i}"))
        kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back"))
        bot.send_message(uid, txt, reply_markup=kb)
    elif c.data.startswith("buy_people_"):
        idx=int(c.data.split("_")[-1])
        if idx>=len(user_listings): return bot.send_message(uid, "اتباعت!")
        item=user_listings[idx]
        if item['seller_id']==uid: return bot.send_message(uid, "دي حاجتك!")
        if coins.get(uid,0)<item['price']: return bot.send_message(uid, "❌ فلوسك مش كفاية!")
        coins[uid]-=item['price']; coins[item['seller_id']]=coins.get(item['seller_id'],0)+item['price']
        inventory.setdefault(uid,[]).append(f"{item['name']} ({item['cond']})")
        user_listings.pop(idx); add_heat(10); add_pressure(15)
        bot.send_message(uid, f"✅ اشتريت {item['name']}", reply_markup=main_menu())
    elif c.data.startswith("buy_"):
        _,typ,idx=c.data.split("_"); idx=int(idx)
        if typ=="m": name,price=MARKET[idx]; add_heat(5)
        else: name,price=BLACK_MARKET[idx]; add_heat(15); add_pressure(15)
        if coins.get(uid,0)<price: return bot.send_message(uid, "❌ فلوسك مش كفاية!")
        coins[uid]-=price; inventory[uid].append(name)
        if "قنبلة" in name: add_pressure(30)
        elif "مصل" in name: heat=max(30,heat-20)
        bot.send_message(uid, f"✅ اشتريت {name}", reply_markup=main_menu())

@bot.message_handler(func=lambda m: m.chat.id in pending_sell)
def sell_flow(m):
    uid=m.chat.id
    if uid in banned: return
    if not check_sub(uid): return bot.send_message(uid, "اشترك الاول!", reply_markup=sub_kb())
    step=pending_sell[uid]
    if "name" not in step:
        step["name"]=m.text; bot.send_message(uid, f"تمام: {m.text} {step['cond']}\nهتبيعها بكام؟")
    elif "price" not in step:
        try: price=int(m.text)
        except: return bot.send_message(uid, "ابعت رقم بس")
        step["price"]=price
        user_listings.append({"name":step["name"],"cond":step["cond"],"price":price,"seller_id":uid,"seller_name":m.from_user.first_name})
        del pending_sell[uid]; add_heat(10); add_pressure(15)
        bot.send_message(uid, f"✅ نزلت في السوق!\n📦 {step['name']} | {step['cond']} | {price} 🪙", reply_markup=main_menu())
        for other in list(online_users):
            if other!=uid:
                try: bot.send_message(other, f"🏪 عرض جديد!\n📦 {step['name']} | {step['cond']} | {price} 🪙")
                except: pass

if __name__=="__main__":
    threading.Thread(target=run_flask, daemon=True).start()
    print("البوت المولع شغال...")
    bot.infinity_polling()
