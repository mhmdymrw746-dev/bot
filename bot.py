import os, re, requests, time, traceback, subprocess, math, json, datetime, base64, random
import telebot
from flask import Flask
from threading import Thread
import yt_dlp
from urllib.parse import unquote
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, LabeledPrice

TOKEN = os.environ.get("TOKEN_BOT", "").strip()
if not TOKEN:
    TOKEN = os.environ.get("TOKEN", "").strip()
if not TOKEN:
    raise SystemExit("حط TOKEN_BOT")

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)
CHANNEL = "@yuoe80"
LOG_CHANNEL = "@yuoe80"
OWNER = "TRAN_5"
BOT_OFF = False
waiting = {}
pending_ban = {}
STAR_TO_POINT = 10
POINTS_FILE = "points.json"
USERS_FILE = "users.json"
BANNED_FILE = "banned.txt"
SHOP_FILE = "shop.json"

def load_json(path, default):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f: return json.load(f)
        except: return default
    return default
def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, indent=2)

points = load_json(POINTS_FILE, {})
users = load_json(USERS_FILE, {})
shop_data = load_json(SHOP_FILE, {})
banned = set()
if os.path.exists(BANNED_FILE):
    with open(BANNED_FILE, "r") as f: banned = set(line.strip() for line in f if line.strip())
def save_banned():
    with open(BANNED_FILE, "w") as f:
        for uid in banned: f.write(str(uid)+"\n")
def save_shop(): save_json(SHOP_FILE, shop_data)
def get_points(uid):
    uid=str(uid)
    if uid not in points: points[uid]={"points":0,"daily":0,"weekly":0,"wheel":0,"total_earned":0,"total_spent":0,"invited":[]}
    return points[uid]["points"]
def add_points(uid, amount):
    uid=str(uid)
    if uid not in points: points[uid]={"points":0,"daily":0,"weekly":0,"wheel":0,"total_earned":0,"total_spent":0,"invited":[]}
    points[uid]["points"]+=amount
    if amount>0: points[uid]["total_earned"]+=amount
    else: points[uid]["total_spent"]+=abs(amount)
    save_json(POINTS_FILE, points)
    return points[uid]["points"]
def save_user(m):
    uid=str(m.from_user.id)
    users[uid]={"username":m.from_user.username or "","name":m.from_user.first_name or "","joined":datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}
    save_json(USERS_FILE, users)
def log_to_channel(text):
    try: bot.send_message(LOG_CHANNEL, text, parse_mode="Markdown", disable_web_page_preview=True)
    except: pass
def get_size_mb(p):
    try: return os.path.getsize(p)/(1024*1024)
    except: return 0

# ===== لينكات مشفرة =====
def try_decode_base64(text):
    text=re.sub(r'\s+','',text.strip())
    try:
        if len(text)<20 or len(text)%4!=0: return None
        if not re.match(r'^[A-Za-z0-9+/=_-]+$', text): return None
        d=base64.urlsafe_b64decode(text+'='*(-len(text)%4)).decode('utf-8',errors='ignore')
        if d.startswith('http'): return d.strip()
    except: pass
    return None
def try_decode_hex(text):
    text=text.strip()
    try:
        if len(text)<20 or len(text)%2!=0: return None
        if not re.match(r'^[0-9a-fA-F]+$', text): return None
        d=bytes.fromhex(text).decode('utf-8',errors='ignore')
        if d.startswith('http'): return d.strip()
    except: pass
    return None
def decode_encrypted_link(text):
    text=(text or "").strip()
    if "http" in text:
        dec=unquote(unquote(text))
        m=re.search(r'https?://\S+',dec)
        return m.group(0).strip() if m else dec.strip()
    b=try_decode_base64(text)
    if b: return decode_encrypted_link(b)
    h=try_decode_hex(text)
    if h: return decode_encrypted_link(h)
    try:
        d2=unquote(unquote(text))
        if "." in d2 and "/" in d2:
            return ("https://"+d2) if not d2.startswith("http") else d2
    except: pass
    return text
def fix_url(text):
    text=decode_encrypted_link(text)
    m=re.search(r'https?://\S+',text)
    if not m:
        if "." in text and "/" in text: return "https://"+text.strip()
        return text.strip()
    url=unquote(unquote(m.group(0)))
    try:
        r=requests.head(url,allow_redirects=True,timeout=8,headers={'User-Agent':'Mozilla/5.0'})
        if r.url and r.url!=url: url=r.url
    except: pass
    if "%" in url: url=decode_encrypted_link(url)
    return url.strip()

def is_vip(uid): return shop_data.get(str(uid),{}).get("vip_until",0)>time.time()
def engrave_cost(uid):
    if shop_data.get(str(uid),{}).get("pack",0)>0: return 0
    return 50 if is_vip(uid) else 100
def get_vip_left(uid):
    left=shop_data.get(str(uid),{}).get("vip_until",0)-time.time()
    if left<=0: return "مش VIP"
    d=int(left//86400)
    return f"VIP فاضل {d} يوم 👑" if d>0 else f"VIP فاضل {int(left//3600)} ساعة 👑"
def is_double(uid): return shop_data.get(str(uid),{}).get("double_until",0)>time.time()
def is_4k(uid): return shop_data.get(str(uid),{}).get("4k_until",0)>time.time()

BANNED_MSG="🚫 **انت اتحظرت من البوت**\n\nعشان طلعت من القناة @yuoe80\nاللي يطلع = حظر للأبد\n\n🔓 فك الحظر: كلم الدعم @TRAN_5"
WARN_MSG="⚠️ **استنى! انت طلعت من القناة**\n\nقدامك **10 ثواني** بس ترجع تشترك تاني\n\n⏰ لو مرجعتش هتتحظر **للأبد**"

@app.route('/')
def home(): return "Bot is Live 💙"
def is_owner(m): return m.from_user.username==OWNER
def is_subscribed(uid):
    try:
        mem=bot.get_chat_member(CHANNEL,uid)
        return mem.status in ['member','administrator','creator']
    except: return False

# ===== كيبوردات =====
def sub_keyboard():
    kb=InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("📢 1- اشترك في القناة الأول",url="https://t.me/yuoe80"))
    kb.add(InlineKeyboardButton("✅ 2- تحقق اني اشتركت",callback_data="check_sub"))
    kb.add(InlineKeyboardButton("🆘 الدعم",url="https://t.me/TRAN_5"))
    return kb
def warn_keyboard():
    kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("📢 الحق ارجع اشترك - 10 ثواني بس!",url="https://t.me/yuoe80")); return kb
def main_keyboard(is_owner_user=False):
    kb=InlineKeyboardMarkup(row_width=2)
    kb.add(InlineKeyboardButton("📥 تحميل فيديو",callback_data="open_download"))
    kb.add(InlineKeyboardButton("✨ حفر اسمك على الفيديو 💙",callback_data="open_engrave"))
    kb.add(InlineKeyboardButton("🎁 النقاط والهدايا",callback_data="open_points"),InlineKeyboardButton("⭐ شحن بالنجوم",callback_data="open_stars"))
    kb.add(InlineKeyboardButton("🛒 متجر النقاط 🛍️",callback_data="open_shop"))
    kb.add(InlineKeyboardButton("🎡 عجلة الحظ",callback_data="wheel"),InlineKeyboardButton("🏆 توب 10",callback_data="top10"))
    kb.add(InlineKeyboardButton("👥 ادعي صاحبك +50",callback_data="invite"))
    kb.add(InlineKeyboardButton("📊 رصيدي",callback_data="my_balance"),InlineKeyboardButton("📖 ازاي استخدم البوت؟",callback_data="how"))
    kb.add(InlineKeyboardButton("📢 قناتنا",url="https://t.me/yuoe80"),InlineKeyboardButton("🆘 الدعم",url="https://t.me/TRAN_5"))
    if is_owner_user: kb.add(InlineKeyboardButton("👑 لوحة الأونر",callback_data="owner_panel"))
    return kb
def download_menu_keyboard():
    kb=InlineKeyboardMarkup(row_width=2)
    kb.add(InlineKeyboardButton("📱 تيك توك",callback_data="dl_tiktok"),InlineKeyboardButton("📸 انستجرام",callback_data="dl_instagram"))
    kb.add(InlineKeyboardButton("▶️ يوتيوب",callback_data="dl_youtube"),InlineKeyboardButton("👍 فيسبوك",callback_data="dl_facebook"))
    kb.add(InlineKeyboardButton("🐦 تويتر / X",callback_data="dl_twitter"),InlineKeyboardButton("🌐 موقع تاني",callback_data="dl_other"))
    kb.add(InlineKeyboardButton("🔓 لينك مشفر",callback_data="dl_encrypted"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙",callback_data="back_main"))
    return kb
def points_keyboard(uid):
    kb=InlineKeyboardMarkup(row_width=1)
    kb.add(InlineKeyboardButton("🎁 هدية يومية +5 نقاط",callback_data="gift_daily"))
    kb.add(InlineKeyboardButton("🎁 هدية أسبوعية +35 نقطة",callback_data="gift_weekly"))
    kb.add(InlineKeyboardButton("🎡 عجلة الحظ اليومية",callback_data="wheel"))
    kb.add(InlineKeyboardButton("👥 ادعي صاحبك +50",callback_data="invite"))
    kb.add(InlineKeyboardButton("⭐ شحن بالنجوم (1-100)",callback_data="open_stars"))
    kb.add(InlineKeyboardButton("🛒 متجر النقاط",callback_data="open_shop"))
    kb.add(InlineKeyboardButton("📊 رصيدي",callback_data="my_balance"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙",callback_data="back_main"))
    return kb
def stars_keyboard():
    kb=InlineKeyboardMarkup(row_width=2)
    kb.add(InlineKeyboardButton("⭐ 1 = 10 نقاط",callback_data="buy_1"))
    kb.add(InlineKeyboardButton("⭐ 5 = 50 نقطة",callback_data="buy_5"))
    kb.add(InlineKeyboardButton("⭐ 10 = 100 نقطة ✨",callback_data="buy_10"))
    kb.add(InlineKeyboardButton("⭐ 20 = 200 نقطة",callback_data="buy_20"))
    kb.add(InlineKeyboardButton("⭐ 25 = 250 نقطة",callback_data="buy_25"))
    kb.add(InlineKeyboardButton("⭐ 50 = 500 نقطة",callback_data="buy_50"))
    kb.add(InlineKeyboardButton("⭐ 75 = 750 نقطة",callback_data="buy_75"))
    kb.add(InlineKeyboardButton("⭐ 100 = 1000 نقطة 👑",callback_data="buy_100"))
    kb.add(InlineKeyboardButton("✍️ اكتب عدد النجوم بنفسك (1-100)",callback_data="buy_custom"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙",callback_data="back_main"))
    return kb
def shop_keyboard(uid):
    uid=str(uid); p=get_points(uid); vip=is_vip(uid)
    has_legend=shop_data.get(uid,{}).get("legend",False); has_no_logo=shop_data.get(uid,{}).get("no_logo",False)
    has_4k=is_4k(uid); has_double=is_double(uid); has_gold=shop_data.get(uid,{}).get("gold_name",False)
    has_pack=shop_data.get(uid,{}).get("pack",0); has_remind=shop_data.get(uid,{}).get("remind",False)
    kb=InlineKeyboardMarkup(row_width=1)
    if vip: kb.add(InlineKeyboardButton(f"👑 انت VIP - {get_vip_left(uid)}",callback_data="my_balance"))
    else:
        kb.add(InlineKeyboardButton("👑 VIP أسبوع - 500 نقطة (الحفر بـ 50)",callback_data="shop_vip7"))
        kb.add(InlineKeyboardButton("👑 VIP شهر - 1500 نقطة (الحفر بـ 50)",callback_data="shop_vip30"))
    kb.add(InlineKeyboardButton("✅ ستايل أسطوري مفتوح 🎨" if has_legend else "🎨 ستايل أسطوري - 250 (دائم)",callback_data="open_engrave" if has_legend else "shop_legend"))
    kb.add(InlineKeyboardButton("✅ حفر بدون لوجو مفتوح" if has_no_logo else "🚫 حفر بدون لوجو - 200 (دائم)",callback_data="open_engrave" if has_no_logo else "shop_nologo"))
    kb.add(InlineKeyboardButton("✅ مضاعف شغال ✖️2" if has_double else "✖️2 مضاعف 7 أيام - 400",callback_data="my_balance" if has_double else "shop_double"))
    kb.add(InlineKeyboardButton("✅ تحميل 4K شغال 📺" if has_4k else "📺 تحميل 4K 30 يوم - 600",callback_data="my_balance" if has_4k else "shop_4k"))
    kb.add(InlineKeyboardButton("🎵 حفر + أغنية - 150 نقطة",callback_data="shop_song"))
    kb.add(InlineKeyboardButton("✅ اسمك ذهبي 👑" if has_gold else "👑 اسم ذهبي - 1000 (دائم)",callback_data="my_balance" if has_gold else "shop_goldname"))
    kb.add(InlineKeyboardButton(f"📦 عندك باكدج: {has_pack} حفرة" if has_pack>0 else "📦 باكدج 3 حفرات - 250",callback_data="open_engrave" if has_pack>0 else "shop_pack"))
    kb.add(InlineKeyboardButton("✅ تنبيه شغال 🔔" if has_remind else "🔔 تنبيه الهدية - 100 (دائم)",callback_data="my_balance" if has_remind else "shop_remind"))
    kb.add(InlineKeyboardButton("⚡ تحميل سريع 7 أيام - 300",callback_data="shop_fast"))
    kb.add(InlineKeyboardButton("🎁 ابعت هدية 100 نقطة لصاحبك",callback_data="shop_gift"))
    kb.add(InlineKeyboardButton(f"💰 رصيدك: {p} نقطة",callback_data="my_balance"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙",callback_data="back_main"))
    return kb
def engrave_keyboard_for_user(uid):
    uid=str(uid)
    kb=InlineKeyboardMarkup(row_width=2)
    kb.add(InlineKeyboardButton("🎨 كلاسيك",callback_data="engrave_classic"),InlineKeyboardButton("🔥 ناري",callback_data="engrave_fire"))
    kb.add(InlineKeyboardButton("💎 ذهبي",callback_data="engrave_gold"),InlineKeyboardButton("🌈 ملون",callback_data="engrave_rainbow"))
    if shop_data.get(uid,{}).get("legend"): kb.add(InlineKeyboardButton("👑 أسطوري (مفتوح)",callback_data="engrave_legend"))
    else: kb.add(InlineKeyboardButton("🔒 أسطوري - 250 من المتجر",callback_data="open_shop"))
    kb.add(InlineKeyboardButton("🛒 متجر النقاط",callback_data="open_shop"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙",callback_data="back_main"))
    return kb
def engrave_wait_keyboard():
    kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء الحفر",callback_data="cancel_engrave")); kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙",callback_data="back_main")); return kb
def banned_keyboard():
    kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("🔓 اطلب فك الحظر",url="https://t.me/TRAN_5")); kb.add(InlineKeyboardButton("📢 اشترك تاني",url="https://t.me/yuoe80")); return kb
def owner_keyboard():
    kb=InlineKeyboardMarkup(row_width=2)
    kb.add(InlineKeyboardButton("👥 المستخدمين",callback_data="owner_users"),InlineKeyboardButton("💰 اضافة نقاط",callback_data="owner_addpoints"))
    kb.add(InlineKeyboardButton("🚫 حظر",callback_data="owner_ban"),InlineKeyboardButton("✅ فك حظر",callback_data="owner_unban"))
    kb.add(InlineKeyboardButton("📋 المحظورين",callback_data="owner_list"),InlineKeyboardButton("📊 الاحصائيات",callback_data="owner_stats"))
    kb.add(InlineKeyboardButton("🎁 اضافة للكل",callback_data="owner_add_all"))
    kb.add(InlineKeyboardButton("♻️ تصفير الكل",callback_data="owner_reset_all"))
    kb.add(InlineKeyboardButton("♻️ تصفير واحد",callback_data="owner_reset_one"))
    kb.add(InlineKeyboardButton("🟢 تشغيل البوت" if BOT_OFF else "🔴 اطفي البوت",callback_data="owner_on" if BOT_OFF else "owner_off"))
    kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙",callback_data="back_main"))
    return kb
def back_to_owner_keyboard():
    kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("🔙 لوحة الأونر",callback_data="owner_panel")); kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙",callback_data="back_main")); return kb
def back_to_main_keyboard():
    kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("🔙 القايمة الرئيسية 💙",callback_data="back_main")); return kb

SITES={
    "dl_tiktok":{"name":"تيك توك 📱","domains":["tiktok.com","vm.tiktok","vt.tiktok"],"emoji":"📱"},
    "dl_instagram":{"name":"انستجرام 📸","domains":["instagram.com","instagr.am"],"emoji":"📸"},
    "dl_youtube":{"name":"يوتيوب ▶️","domains":["youtube.com","youtu.be"],"emoji":"▶️"},
    "dl_facebook":{"name":"فيسبوك 👍","domains":["facebook.com","fb.watch","fb.gg"],"emoji":"👍"},
    "dl_twitter":{"name":"تويتر / X 🐦","domains":["twitter.com","x.com","t.co"],"emoji":"🐦"},
    "dl_other":{"name":"موقع تاني 🌐","domains":[],"emoji":"🌐"},
    "dl_encrypted":{"name":"لينك مشفر 🔓","domains":[],"emoji":"🔓"},
}

# ===== الحفر الجديد السريع - ده اللي اتصلح =====
def engrave_video(input_path, output_path, name, style="classic", no_logo=False):
    styles={"classic":{"fontcolor":"white","fontsize":50},"fire":{"fontcolor":"orange","fontsize":55},"gold":{"fontcolor":"yellow","fontsize":55},"rainbow":{"fontcolor":"cyan","fontsize":55},"legend":{"fontcolor":"yellow","fontsize":60}}
    s=styles.get(style, styles["classic"])
    escaped=name.replace(":","").replace("'","").replace('"','').replace("[","").replace("]","")
    if not escaped: escaped="TRAN"
    filter_str=f"drawtext=text='{escaped}':fontcolor={s['fontcolor']}:fontsize={s['fontsize']}:x=(w-text_w)/2:y=h-text_h-80"
    if not no_logo:
        filter_str+=f",drawtext=text='@TRAN_5':fontcolor=white:fontsize=24:x=w-text_w-20:y=20"
    cmd=["ffmpeg","-y","-i",input_path,"-vf",filter_str,"-c:v","libx264","-preset","ultrafast","-crf","28","-c:a","copy",output_path]
    try:
        result=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
        if os.path.exists(output_path) and os.path.getsize(output_path)>1000:
            return True
        print("ENGRAVE FAIL:", result.stderr[-800:])
        return False
    except Exception as e:
        print("ENGRAVE EXC:",e)
        return False

def compress_video(input_path):
    try:
        output="compressed_"+os.path.basename(input_path)
        cmd=["ffmpeg","-y","-i",input_path,"-vcodec","libx264","-crf","28","-preset","veryfast","-acodec","aac","-b:a","128k",output]
        subprocess.run(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=200)
        if os.path.exists(output) and os.path.getsize(output)<os.path.getsize(input_path):
            os.remove(input_path); return output
        if os.path.exists(output): os.remove(output)
    except: pass
    return input_path
def split_video(input_path):
    try:
        cmd=["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",input_path]
        out=subprocess.run(cmd,capture_output=True,text=True,timeout=30)
        duration=float(out.stdout.strip() or 0)
        if duration<=0: return [input_path]
        parts=math.ceil(duration/180)
        if parts<=1: return [input_path]
        files=[]
        for i in range(parts):
            part=f"part_{i}_{os.path.basename(input_path)}"
            subprocess.run(["ffmpeg","-y","-ss",str(i*180),"-t","180","-i",input_path,"-c","copy",part],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=200)
            if os.path.exists(part): files.append(part)
        if files: os.remove(input_path); return files
    except: pass
    return [input_path]

def do_download(m, url, site_name="", use_4k=False):
    chat_id=m.chat.id
    status_msg=bot.reply_to(m,f"⏳ بحمل فيديو {site_name}...\n\nاستنى شوية 💙",reply_markup=back_to_main_keyboard())
    try:
        formats=['best[height<=1080][filesize<48M]/best[height<=1080]','best[height<=720][filesize<48M]/best[height<=720]','best[height<=480]/best[height<=480]','best']
        if use_4k: formats=['best[height<=2160][filesize<48M]/best[height<=2160]']+formats
        filename=None
        for fmt in formats:
            try:
                opts={'format':fmt,'outtmpl':'video.%(ext)s','quiet':True,'noplaylist':True}
                with yt_dlp.YoutubeDL(opts) as ydl:
                    info=ydl.extract_info(url,download=True)
                    filename=ydl.prepare_filename(info)
                if os.path.exists(filename):
                    if get_size_mb(filename)<=48: break
                    if fmt!=formats[-1]: os.remove(filename); filename=None; continue
                    else: break
            except:
                if filename and os.path.exists(filename):
                    try: os.remove(filename)
                    except: pass
                    filename=None
                continue
        if not filename or not os.path.exists(filename):
            bot.edit_message_text("❌ مش عارف أحمل اللينك ده، جرب لينك تاني",chat_id,status_msg.message_id,reply_markup=download_menu_keyboard()); return
        size=get_size_mb(filename)
        if size>48: filename=compress_video(filename); size=get_size_mb(filename)
        if size>48:
            parts=split_video(filename)
            if len(parts)>1:
                for i,part in enumerate(parts):
                    with open(part,'rb') as f: bot.send_video(chat_id,f,caption=f"تم ✅ {site_name}\nالجزء {i+1}/{len(parts)}\n@yuoe80",reply_markup=back_to_main_keyboard())
                    os.remove(part)
                bot.delete_message(chat_id,status_msg.message_id); return
        with open(filename,'rb') as f:
            if filename.endswith(('.jpg','.png','.webp')): bot.send_photo(chat_id,f,caption=f"تم ✅ {site_name}",reply_markup=back_to_main_keyboard())
            else: bot.send_video(chat_id,f,caption=f"تم ✅ {site_name}\nالحجم: {size:.1f} ميجا\n@yuoe80",reply_markup=back_to_main_keyboard())
        os.remove(filename); bot.delete_message(chat_id,status_msg.message_id)
    except Exception as e:
        print("download err",e)
        try: bot.edit_message_text("❌ حصل غلط في التحميل، جرب تاني",chat_id,status_msg.message_id,reply_markup=download_menu_keyboard())
        except: pass

def do_ban_after_10_sec(user_id,user_name,full_name):
    time.sleep(10)
    if is_subscribed(int(user_id)):
        pending_ban.pop(user_id,None)
        try: bot.send_message(int(user_id),"✅ **لحقت نفسك**\n\nرجعت في أقل من 10 ثواني 💙",parse_mode="Markdown",reply_markup=main_keyboard(False))
        except: pass
        return
    if user_id in banned: return
    banned.add(user_id); save_banned(); pending_ban.pop(user_id,None)
    log_to_channel(f"🚫 **واحد اتحظر**\n\n👤 {full_name}\n🔗 {user_name}\n🆔 `{user_id}`\n❓ طلع من القناة")
    try: bot.send_message(int(user_id),BANNED_MSG+f"\n\n🆔 `{user_id}`",reply_markup=banned_keyboard(),parse_mode="Markdown")
    except: pass

@bot.chat_member_handler()
def on_chat_member(update):
    try:
        if getattr(update.chat,'username','') and update.chat.username!="yuoe80": return
        old=update.old_chat_member.status; new=update.new_chat_member.status
        user=update.new_chat_member.user; user_id=str(user.id)
        user_name=f"@{user.username}" if user.username else "بدون يوزر"; full_name=user.first_name or ""
        if new=='member' and user_id in pending_ban: return
        if new=='member' and user_id in banned:
            log_to_channel(f"⚠️ **محظور رجع**\n\n👤 {full_name}\n🔗 {user_name}\n🆔 `{user_id}`")
            try: bot.send_message(int(user_id),BANNED_MSG+f"\n\n🆔 `{user_id}`",reply_markup=banned_keyboard(),parse_mode="Markdown")
            except: pass
            return
        if user.username==OWNER: return
        if old in ['member','administrator','creator'] and new in ['left','kicked']:
            if user_id in pending_ban: return
            pending_ban[user_id]=True
            try: bot.send_message(int(user_id),WARN_MSG,reply_markup=warn_keyboard(),parse_mode="Markdown")
            except: pass
            Thread(target=do_ban_after_10_sec,args=(user_id,user_name,full_name),daemon=True).start()
    except Exception as e: print(e)

@bot.pre_checkout_query_handler(func=lambda q: True)
def pre_checkout(q): bot.answer_pre_checkout_query(q.id,ok=True)
@bot.message_handler(content_types=['successful_payment'])
def on_payment(m):
    try:
        stars=int(m.successful_payment.invoice_payload.split("_")[1])
        new_total=add_points(m.from_user.id,stars*STAR_TO_POINT)
        bot.reply_to(m,f"✅ **تم الشحن! 💙**\n\n⭐ دفعت {stars} نجمة\n💰 خدت {stars*STAR_TO_POINT} نقطة\n\nرصيدك: **{new_total}**",reply_markup=main_keyboard(is_owner(m)),parse_mode="Markdown")
        log_to_channel(f"⭐ **شحن**\n\n🔗 @{m.from_user.username}\n🆔 `{m.from_user.id}`\n⭐ {stars} نجمة")
    except Exception as e: print(e)

@bot.message_handler(commands=['start'])
def start(m):
    try:
        save_user(m)
        # دعوة صاحبك
        args=(m.text or "").split()
        if len(args)>1 and args[1].startswith("ref_"):
            inviter=args[1].replace("ref_","")
            if inviter!=str(m.from_user.id):
                inv_data=points.get(inviter,{"points":0,"daily":0,"weekly":0,"wheel":0,"total_earned":0,"total_spent":0,"invited":[]})
                if str(m.from_user.id) not in inv_data.get("invited",[]):
                    inv_data["invited"]=inv_data.get("invited",[])+[str(m.from_user.id)]
                    points[inviter]=inv_data
                    add_points(inviter,50)
                    add_points(m.from_user.id,10)
                    try: bot.send_message(int(inviter),f"🎉 **صاحبك دخل من لينكك!**\n\n+50 نقطة ليك 💙\nرصيدك: {get_points(inviter)}",reply_markup=main_keyboard(False))
                    except: pass
        if BOT_OFF and not is_owner(m):
            bot.reply_to(m,"🔴 البوت مطفي دلوقتي",reply_markup=back_to_main_keyboard()); return
        uid=str(m.from_user.id)
        if uid in banned:
            bot.reply_to(m,BANNED_MSG+f"\n\n🆔 `{uid}`",reply_markup=banned_keyboard(),parse_mode="Markdown"); return
        if uid in pending_ban:
            bot.reply_to(m,"⏰ **انت لسه في فترة الـ 10 ثواني**",reply_markup=warn_keyboard(),parse_mode="Markdown"); return
        if not is_subscribed(m.from_user.id):
            bot.reply_to(m,"👋 أهلاً بيك 💙\n\n🔒 **لازم تشترك في القناة الأول**",reply_markup=sub_keyboard(),parse_mode="Markdown"); return
        p=get_points(uid); vip_txt=f"\n{get_vip_left(uid)}" if is_vip(uid) else ""
        bot.reply_to(m,f"أهلاً بيك 💙🔥\n**بوت تنزيل الفيديوهات + حفر اسمك**\n\n💰 رصيدك: **{p} نقطة**{vip_txt}\n\nاختار من الأزرار 👇",reply_markup=main_keyboard(is_owner(m)),parse_mode="Markdown")
    except Exception as e: print(e)

@bot.message_handler(commands=['admin','owner','panel','points','daily','balance','help','shop','top'])
def admin_cmd(m):
    if m.text.startswith('/points') or m.text.startswith('/daily') or m.text.startswith('/balance'):
        bot.reply_to(m,f"💰 رصيدك: **{get_points(m.from_user.id)} نقطة** 💙",reply_markup=points_keyboard(m.from_user.id),parse_mode="Markdown"); return
    if m.text.startswith('/shop'):
        bot.reply_to(m,"🛒 متجر النقاط",reply_markup=shop_keyboard(m.from_user.id),parse_mode="Markdown"); return
    if m.text.startswith('/top'):
        sorted_users=sorted(points.items(),key=lambda x: x[1].get("total_earned",0),reverse=True)[:10]
        txt="🏆 **توب 10**\n\n"
        for i,(uid2,data) in enumerate(sorted_users,1):
            name=users.get(uid2,{}).get("name","بدون اسم")
            txt+=f"{i}. {name} - {data.get('total_earned',0)} نقطة\n"
        bot.reply_to(m,txt,reply_markup=main_keyboard(is_owner(m)),parse_mode="Markdown"); return
    if m.text.startswith('/help'):
        bot.reply_to(m,"📖 **ازاي تستخدم؟**\n\n📥 تحميل: اختار الموقع > ابعت اللينك\n🔓 مشفر: تحميل > لينك مشفر > ابعت الكود\n✨ حفر: حفر > ستايل > ابعت فيديو > اكتب اسمك\n🎁 هدايا: يومية +5 / أسبوعية +35\n🎡 عجلة: مرة كل يوم\n👥 دعوة: ابعت لينكك وخد 50",reply_markup=main_keyboard(is_owner(m)),parse_mode="Markdown"); return
    if not is_owner(m):
        bot.reply_to(m,"مش ليك 😅",reply_markup=back_to_main_keyboard()); return
    bot.reply_to(m,"👑 **لوحة الأونر**",reply_markup=owner_keyboard(),parse_mode="Markdown")

@bot.callback_query_handler(func=lambda c: True)
def callbacks(c):
    global BOT_OFF
    try:
        data=c.data; uid=str(c.from_user.id); chat_id=c.message.chat.id; msg_id=c.message.message_id; now=time.time()
        if data=="my_balance":
            p=get_points(uid); u=points.get(uid,{}); s=shop_data.get(uid,{})
            txt=f"💰 **رصيدك**\n\n💙 الحالي: **{p}**\n📊 جمعت: {u.get('total_earned',0)}\n📊 صرفت: {u.get('total_spent',0)}\n\n{get_vip_left(uid)}\n"
            if s.get("pack",0)>0: txt+=f"📦 باكدج: {s['pack']} حفرة\n"
            if s.get("legend"): txt+="🎨 أسطوري: مفتوح\n"
            if s.get("no_logo"): txt+="🚫 بدون لوجو: مفتوح\n"
            if is_double(uid): txt+="✖️2 مضاعف: شغال\n"
            if is_4k(uid): txt+="📺 4K: شغال\n"
            txt+=f"\n✨ الحفر = {engrave_cost(uid)} نقطة"
            bot.edit_message_text(txt,chat_id,msg_id,reply_markup=points_keyboard(uid),parse_mode="Markdown"); return
        if data=="open_points":
            p=get_points(uid); u=points.get(uid,{})
            daily_left=int((u.get("daily",0)+86400-now)/3600) if u.get("daily",0)+86400>now else 0
            weekly_left=int((u.get("weekly",0)+604800-now)/86400) if u.get("weekly",0)+604800>now else 0
            dbl=is_double(uid)
            txt=f"🎁 **النقاط 💙**\n\n💰 رصيدك: **{p}**\n🎁 يومية: +{10 if dbl else 5} - {'متاحة بعد '+str(daily_left)+' ساعة' if daily_left>0 else 'متاحة دلوقتي ✅'}\n🎁 أسبوعية: +{70 if dbl else 35} - {'متاحة بعد '+str(weekly_left)+' يوم' if weekly_left>0 else 'متاحة دلوقتي ✅'}\n\n✨ حفر = {engrave_cost(uid)}"
            bot.edit_message_text(txt,chat_id,msg_id,reply_markup=points_keyboard(uid),parse_mode="Markdown"); return
        if data=="gift_daily":
            u=points.get(uid,{"points":0,"daily":0,"weekly":0,"wheel":0,"total_earned":0,"total_spent":0,"invited":[]})
            if now-u.get("daily",0)<86400:
                bot.answer_callback_query(c.id,f"❌ لسه فاضل {int((u['daily']+86400-now)/3600)} ساعة",show_alert=True); return
            u["daily"]=now; points[uid]=u
            gift=10 if is_double(uid) else 5; new_total=add_points(uid,gift)
            bot.answer_callback_query(c.id,f"✅ خدت {gift} نقاط!",show_alert=True)
            kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("🎡 العب عجلة الحظ كمان",callback_data="wheel")); kb.add(InlineKeyboardButton("🔙 القايمة",callback_data="back_main"))
            bot.edit_message_text(f"🎁 **مبروك! +{gift}**\n\n💰 رصيدك: **{new_total}**",chat_id,msg_id,reply_markup=kb,parse_mode="Markdown"); return
        if data=="gift_weekly":
            u=points.get(uid,{"points":0,"daily":0,"weekly":0,"wheel":0,"total_earned":0,"total_spent":0,"invited":[]})
            if now-u.get("weekly",0)<604800:
                bot.answer_callback_query(c.id,f"❌ لسه فاضل {int((u['weekly']+604800-now)/86400)} يوم",show_alert=True); return
            u["weekly"]=now; points[uid]=u
            gift=70 if is_double(uid) else 35; new_total=add_points(uid,gift)
            bot.answer_callback_query(c.id,f"✅ خدت {gift} نقطة!",show_alert=True)
            bot.edit_message_text(f"🎁 **مبروك! +{gift}**\n\n💰 رصيدك: **{new_total}**",chat_id,msg_id,reply_markup=back_to_main_keyboard(),parse_mode="Markdown"); return
        if data=="wheel":
            u=points.get(uid,{"points":0,"daily":0,"weekly":0,"wheel":0,"total_earned":0,"total_spent":0,"invited":[]})
            if now-u.get("wheel",0)<86400:
                bot.answer_callback_query(c.id,f"❌ العجلة بكرة! فاضل {int((u['wheel']+86400-now)/3600)} ساعة",show_alert=True); return
            u["wheel"]=now; points[uid]=u
            prize=random.choice([5,5,10,10,15,20,0,50,5,10])
            if prize>0: new_total=add_points(uid,prize)
            else: new_total=get_points(uid)
            kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("✨ احفر اسمك",callback_data="open_engrave")); kb.add(InlineKeyboardButton("🔙 القايمة",callback_data="back_main"))
            if prize==50: txt=f"🎡 **JACKPOT! 🎉**\n\nكسبت **50 نقطة!**\n💰 رصيدك: {new_total}"
            elif prize>0: txt=f"🎡 **كسبت {prize} نقطة!**\n\n💰 رصيدك: {new_total}"
            else: txt=f"🎡 **خسرت المرة دي 😅**\n\nتعالى بكرة جرب تاني\n💰 رصيدك: {new_total}"
            bot.edit_message_text(txt,chat_id,msg_id,reply_markup=kb,parse_mode="Markdown"); return
        if data=="invite":
            bot_username="YOUR_BOT_USERNAME"
            try: bot_username=bot.get_me().username
            except: pass
            link=f"https://t.me/{bot_username}?start=ref_{uid}"
            kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("📤 ابعت لينكك لصاحبك",url=f"https://t.me/share/url?url={link}&text=تعالى خد نقاط مجانية 💙")); kb.add(InlineKeyboardButton("🔙 القايمة",callback_data="back_main"))
            invited=len(points.get(uid,{}).get("invited",[]))
            bot.edit_message_text(f"👥 **ادعي صاحبك وخد 50 نقطة**\n\n🔗 لينكك:\n`{link}`\n\n👥 دعيت: {invited} واحد\n💰 كل واحد يدخل = +50 ليك +10 ليه",chat_id,msg_id,reply_markup=kb,parse_mode="Markdown"); return
        if data=="top10":
            sorted_users=sorted(points.items(),key=lambda x: x[1].get("total_earned",0),reverse=True)[:10]
            txt="🏆 **توب 10 - أكتر ناس جمعت نقاط**\n\n"
            for i,(uid2,data) in enumerate(sorted_users,1):
                name=users.get(uid2,{}).get("name","بدون اسم")
                medal="🥇" if i==1 else "🥈" if i==2 else "🥉" if i==3 else f"{i}."
                txt+=f"{medal} {name} - {data.get('total_earned',0)} نقطة\n"
            bot.edit_message_text(txt,chat_id,msg_id,reply_markup=back_to_main_keyboard(),parse_mode="Markdown"); return
        if data=="open_stars":
            bot.edit_message_text("⭐ **شحن بالنجوم 💙**\n\n⭐ 1 نجمة = 10 نقاط\n⭐ 10 نجوم = 100 نقطة = حفرة ✨\n⭐ 100 نجمة = 1000 نقطة",chat_id,msg_id,reply_markup=stars_keyboard(),parse_mode="Markdown"); return
        if data=="buy_custom":
            waiting[c.from_user.id]="custom_stars"
            kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء",callback_data="open_stars")); kb.add(InlineKeyboardButton("🔙 القايمة",callback_data="back_main"))
            bot.edit_message_text("✍️ **اكتب عدد النجوم (1-100)**",chat_id,msg_id,reply_markup=kb,parse_mode="Markdown"); return
        if data.startswith("buy_"):
            try: stars=int(data.split("_")[1])
            except: return
            stars=max(1,min(100,stars)); amount_points=stars*STAR_TO_POINT
            prices=[LabeledPrice(label=f"{amount_points} نقطة",amount=stars)]
            try: bot.send_invoice(chat_id,title=f"شحن {amount_points} نقطة 💙",description=f"هتدفع {stars} نجمة",invoice_payload=f"buy_{stars}",provider_token="",currency="XTR",prices=prices)
            except: bot.send_message(chat_id,"❌ الشحن مش متفعل\nكلم @TRAN_5",reply_markup=stars_keyboard())
            return
        if data=="open_shop":
            p=get_points(uid)
            bot.edit_message_text(f"🛒 **متجر النقاط**\n\n💰 رصيدك: **{p}**\n{get_vip_left(uid)}",chat_id,msg_id,reply_markup=shop_keyboard(uid),parse_mode="Markdown"); return
        if data=="shop_vip7":
            if get_points(uid)<500: bot.answer_callback_query(c.id,"❌ محتاج 500",show_alert=True); return
            if uid not in shop_data: shop_data[uid]={}
            shop_data[uid]["vip_until"]=max(shop_data[uid].get("vip_until",0),now)+7*86400; save_shop(); new_total=add_points(uid,-500)
            bot.answer_callback_query(c.id,"✅ بقيت VIP!",show_alert=True); bot.edit_message_text(f"🎉 **بقيت VIP أسبوع 👑**\n\n💰 رصيدك: {new_total}",chat_id,msg_id,reply_markup=shop_keyboard(uid),parse_mode="Markdown"); return
        if data=="shop_vip30":
            if get_points(uid)<1500: bot.answer_callback_query(c.id,"❌ محتاج 1500",show_alert=True); return
            if uid not in shop_data: shop_data[uid]={}
            shop_data[uid]["vip_until"]=max(shop_data[uid].get("vip_until",0),now)+30*86400; save_shop(); new_total=add_points(uid,-1500)
            bot.answer_callback_query(c.id,"✅ VIP شهر!",show_alert=True); bot.edit_message_text(f"🎉 **VIP شهر 👑**\n\n💰 رصيدك: {new_total}",chat_id,msg_id,reply_markup=shop_keyboard(uid),parse_mode="Markdown"); return
        if data=="shop_legend":
            if shop_data.get(uid,{}).get("legend"): bot.answer_callback_query(c.id,"عندك أصلاً ✅",show_alert=True); return
            if get_points(uid)<250: bot.answer_callback_query(c.id,"❌ محتاج 250",show_alert=True); return
            if uid not in shop_data: shop_data[uid]={}
            shop_data[uid]["legend"]=True; save_shop(); new_total=add_points(uid,-250)
            kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("✨ جربه",callback_data="open_engrave")); kb.add(InlineKeyboardButton("🔙 المتجر",callback_data="open_shop"))
            bot.edit_message_text(f"🎨 **فتحت الأسطوري!**\n\n💰 رصيدك: {new_total}",chat_id,msg_id,reply_markup=kb,parse_mode="Markdown"); return
        if data=="shop_nologo":
            if shop_data.get(uid,{}).get("no_logo"): bot.answer_callback_query(c.id,"عندك أصلاً ✅",show_alert=True); return
            if get_points(uid)<200: bot.answer_callback_query(c.id,"❌ محتاج 200",show_alert=True); return
            if uid not in shop_data: shop_data[uid]={}
            shop_data[uid]["no_logo"]=True; save_shop(); new_total=add_points(uid,-200)
            bot.edit_message_text(f"🚫 **فتحت بدون لوجو!**\n\n💰 رصيدك: {new_total}",chat_id,msg_id,reply_markup=shop_keyboard(uid),parse_mode="Markdown"); return
        if data=="shop_double":
            if get_points(uid)<400: bot.answer_callback_query(c.id,"❌ محتاج 400",show_alert=True); return
            if uid not in shop_data: shop_data[uid]={}
            shop_data[uid]["double_until"]=max(shop_data[uid].get("double_until",0),now)+7*86400; save_shop(); new_total=add_points(uid,-400)
            bot.edit_message_text(f"✖️2 **فعلت المضاعف!**\n\n💰 رصيدك: {new_total}",chat_id,msg_id,reply_markup=shop_keyboard(uid),parse_mode="Markdown"); return
        if data=="shop_4k":
            if get_points(uid)<600: bot.answer_callback_query(c.id,"❌ محتاج 600",show_alert=True); return
            if uid not in shop_data: shop_data[uid]={}
            shop_data[uid]["4k_until"]=max(shop_data[uid].get("4k_until",0),now)+30*86400; save_shop(); new_total=add_points(uid,-600)
            bot.edit_message_text(f"📺 **فعلت 4K!**\n\n💰 رصيدك: {new_total}",chat_id,msg_id,reply_markup=shop_keyboard(uid),parse_mode="Markdown"); return
        if data=="shop_song":
            if get_points(uid)<150: bot.answer_callback_query(c.id,"❌ محتاج 150",show_alert=True); return
            waiting[c.from_user.id]="shop_song_video"
            kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء",callback_data="open_shop"))
            bot.edit_message_text("🎵 **حفر + أغنية**\n\nابعت الفيديو\nالسعر: 150",chat_id,msg_id,reply_markup=kb,parse_mode="Markdown"); return
        if data=="shop_goldname":
            if shop_data.get(uid,{}).get("gold_name"): bot.answer_callback_query(c.id,"عندك أصلاً ✅",show_alert=True); return
            if get_points(uid)<1000: bot.answer_callback_query(c.id,"❌ محتاج 1000",show_alert=True); return
            if uid not in shop_data: shop_data[uid]={}
            shop_data[uid]["gold_name"]=True; save_shop(); new_total=add_points(uid,-1000)
            bot.edit_message_text(f"👑 **اسمك بقى ذهبي!**\n\n💰 رصيدك: {new_total}",chat_id,msg_id,reply_markup=shop_keyboard(uid),parse_mode="Markdown"); return
        if data=="shop_pack":
            if get_points(uid)<250: bot.answer_callback_query(c.id,"❌ محتاج 250",show_alert=True); return
            if uid not in shop_data: shop_data[uid]={}
            shop_data[uid]["pack"]=shop_data[uid].get("pack",0)+3; save_shop(); new_total=add_points(uid,-250)
            bot.edit_message_text(f"📦 **خدت 3 حفرات!**\n\nعندك {shop_data[uid]['pack']} حفرة\n💰 رصيدك: {new_total}",chat_id,msg_id,reply_markup=shop_keyboard(uid),parse_mode="Markdown"); return
        if data=="shop_remind":
            if shop_data.get(uid,{}).get("remind"): bot.answer_callback_query(c.id,"شغال أصلاً ✅",show_alert=True); return
            if get_points(uid)<100: bot.answer_callback_query(c.id,"❌ محتاج 100",show_alert=True); return
            if uid not in shop_data: shop_data[uid]={}
            shop_data[uid]["remind"]=True; save_shop(); new_total=add_points(uid,-100)
            bot.edit_message_text(f"🔔 **فعلت التنبيه!**\n\n💰 رصيدك: {new_total}",chat_id,msg_id,reply_markup=shop_keyboard(uid),parse_mode="Markdown"); return
        if data=="shop_fast":
            if get_points(uid)<300: bot.answer_callback_query(c.id,"❌ محتاج 300",show_alert=True); return
            if uid not in shop_data: shop_data[uid]={}
            shop_data[uid]["fast_until"]=max(shop_data[uid].get("fast_until",0),now)+7*86400; save_shop(); new_total=add_points(uid,-300)
            bot.edit_message_text(f"⚡ **فعلت السريع!**\n\n💰 رصيدك: {new_total}",chat_id,msg_id,reply_markup=shop_keyboard(uid),parse_mode="Markdown"); return
        if data=="shop_gift":
            waiting[c.from_user.id]="shop_gift"
            kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء",callback_data="open_shop"))
            bot.edit_message_text("🎁 **ابعت هدية**\n\nابعت ايدي صاحبك",chat_id,msg_id,reply_markup=kb,parse_mode="Markdown"); return
        if data=="open_engrave":
            cost=engrave_cost(uid); p=get_points(uid); pack=shop_data.get(uid,{}).get("pack",0)
            if pack>0:
                bot.edit_message_text(f"📦 **عندك {pack} حفرة مجانية!**",chat_id,msg_id,reply_markup=engrave_keyboard_for_user(uid),parse_mode="Markdown"); return
            if p<cost:
                kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("🎁 هدية يومية",callback_data="gift_daily")); kb.add(InlineKeyboardButton("⭐ شحن",callback_data="open_stars")); kb.add(InlineKeyboardButton("🔙 القايمة",callback_data="back_main"))
                bot.edit_message_text(f"❌ **رصيدك مش كفاية!**\n\n💰 رصيدك: **{p}**\n✨ محتاج: **{cost}**",chat_id,msg_id,reply_markup=kb,parse_mode="Markdown"); return
            bot.edit_message_text(f"✨ **حفر اسمك 💙**\n\nالسعر: **{cost}**\nرصيدك: **{p}**",chat_id,msg_id,reply_markup=engrave_keyboard_for_user(uid),parse_mode="Markdown"); return
        if data=="cancel_engrave":
            waiting.pop(c.from_user.id,None)
            bot.edit_message_text("❌ **تم الغاء الحفر**\n\nماتخصمش منك حاجة 💙",chat_id,msg_id,reply_markup=main_keyboard(c.from_user.username==OWNER),parse_mode="Markdown"); return
        if data.startswith("engrave_"):
            style=data.replace("engrave_","")
            if style=="legend" and not shop_data.get(uid,{}).get("legend"):
                bot.answer_callback_query(c.id,"🔒 اشتريه الأول",show_alert=True)
                bot.edit_message_text("🔒 **الأسطوري مقفول**\n\nاشتريه من المتجر 250",chat_id,msg_id,reply_markup=shop_keyboard(uid),parse_mode="Markdown"); return
            waiting[c.from_user.id]=f"engrave_video_{style}"
            bot.edit_message_text("🎬 **ابعت الفيديو اللي عايز تحفر عليه**\n\nابعت فيديو من موبايلك (مش لينك)",chat_id,msg_id,reply_markup=engrave_wait_keyboard(),parse_mode="Markdown"); return
        if data=="open_download":
            bot.edit_message_text("📥 **اختار الموقع:**",chat_id,msg_id,reply_markup=download_menu_keyboard(),parse_mode="Markdown"); return
        if data in SITES:
            site=SITES[data]; waiting[c.from_user.id]=data
            kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء",callback_data="open_download")); kb.add(InlineKeyboardButton("🔙 القايمة",callback_data="back_main"))
            if data=="dl_encrypted": bot.edit_message_text("🔓 **لينك مشفر**\n\nابعت الكود المشفر\nيدعم Base64 / Hex / bit.ly",chat_id,msg_id,reply_markup=kb,parse_mode="Markdown")
            else: bot.edit_message_text(f"{site['emoji']} **تحميل من {site['name']}**\n\nابعت اللينك",chat_id,msg_id,reply_markup=kb,parse_mode="Markdown")
            return
        if data=="check_sub":
            if uid in banned: bot.send_message(chat_id,BANNED_MSG+f"\n\n🆔 `{uid}`",reply_markup=banned_keyboard(),parse_mode="Markdown"); return
            if is_subscribed(c.from_user.id): bot.edit_message_text("✅ **تم التحقق 💙**",chat_id,msg_id,reply_markup=main_keyboard(c.from_user.username==OWNER),parse_mode="Markdown")
            else:
                bot.answer_callback_query(c.id,"❌ لسه مشتركتش!",show_alert=True)
                bot.send_message(chat_id,"❌ **لسه مشتركتش**",reply_markup=sub_keyboard(),parse_mode="Markdown")
            return
        if data=="how":
            bot.edit_message_text("📖 **ازاي تستخدم؟**\n\n📥 تحميل: اختار موقع > ابعت لينك\n🔓 مشفر: تحميل > لينك مشفر\n✨ حفر: حفر > ستايل > فيديو > اسمك\n🎁 نقاط: يومية +5 / أسبوعية +35\n🎡 عجلة: كل يوم\n👥 دعوة: +50",chat_id,msg_id,reply_markup=main_keyboard(c.from_user.username==OWNER),parse_mode="Markdown"); return
        if data=="back_main":
            waiting.pop(c.from_user.id,None); p=get_points(uid)
            bot.edit_message_text(f"أهلاً بيك 💙🔥\n**بوت تنزيل + حفر**\n\n💰 رصيدك: **{p}**",chat_id,msg_id,reply_markup=main_keyboard(c.from_user.username==OWNER),parse_mode="Markdown"); return
        if data=="owner_panel":
            if c.from_user.username!=OWNER: bot.answer_callback_query(c.id,"مش ليك 😅",show_alert=True); return
            bot.edit_message_text("👑 **لوحة الأونر**",chat_id,msg_id,reply_markup=owner_keyboard(),parse_mode="Markdown"); return
        if data=="owner_users":
            if c.from_user.username!=OWNER: return
            total_points=sum([points.get(u,{}).get("points",0) for u in users])
            txt=f"👥 **المستخدمين**\n\n👤 العدد: {len(users)}\n💰 إجمالي: {total_points}\n🚫 محظورين: {len(banned)}\n\n"
            for uid2,info in list(users.items())[-20:]:
                p2=points.get(uid2,{}).get("points",0)
                txt+=f"{'🚫' if uid2 in banned else '✅'} @{info.get('username','')} | `{uid2}` | 💰 {p2}\n"
            bot.edit_message_text(txt,chat_id,msg_id,reply_markup=back_to_owner_keyboard(),parse_mode="Markdown"); return
        if data=="owner_addpoints":
            if c.from_user.username!=OWNER: return
            waiting[c.from_user.id]="addpoints"
            kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء",callback_data="owner_panel"))
            bot.edit_message_text("💰 **اضافة نقاط**\n\nابعت: `الايدي النقاط`\nمثال: `123456 500`",chat_id,msg_id,reply_markup=kb,parse_mode="Markdown"); return
        if data=="owner_add_all":
            if c.from_user.username!=OWNER: return
            waiting[c.from_user.id]="add_all"
            kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء",callback_data="owner_panel"))
            bot.edit_message_text("🎁 **اضافة للكل**\n\nابعت عدد النقاط",chat_id,msg_id,reply_markup=kb,parse_mode="Markdown"); return
        if data=="owner_reset_all":
            if c.from_user.username!=OWNER: return
            kb=InlineKeyboardMarkup(row_width=2); kb.add(InlineKeyboardButton("✅ ايوه صفر الكل",callback_data="confirm_reset_all")); kb.add(InlineKeyboardButton("❌ لا",callback_data="owner_panel"))
            bot.edit_message_text(f"⚠️ **متأكد؟ هتصفر الكل**",chat_id,msg_id,reply_markup=kb,parse_mode="Markdown"); return
        if data=="confirm_reset_all":
            if c.from_user.username!=OWNER: return
            for uid2 in list(points.keys()): points[uid2]["points"]=0
            save_json(POINTS_FILE,points)
            bot.edit_message_text("✅ **تم تصفير الكل**",chat_id,msg_id,reply_markup=back_to_owner_keyboard(),parse_mode="Markdown"); return
        if data=="owner_reset_one":
            if c.from_user.username!=OWNER: return
            waiting[c.from_user.id]="reset_one"
            kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء",callback_data="owner_panel"))
            bot.edit_message_text("♻️ **تصفير واحد**\n\nابعت ايدي الشخص",chat_id,msg_id,reply_markup=kb,parse_mode="Markdown"); return
        if data.startswith("confirm_reset_one_"):
            if c.from_user.username!=OWNER: return
            target=data.replace("confirm_reset_one_","")
            if target in points: points[target]["points"]=0; save_json(POINTS_FILE,points)
            try: bot.send_message(int(target),"♻️ **الأونر صفر نقاطك**",reply_markup=main_keyboard(False))
            except: pass
            kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("🔙 لوحة الأونر",callback_data="owner_panel"))
            bot.edit_message_text(f"✅ **صفرت** `{target}`",chat_id,msg_id,reply_markup=kb,parse_mode="Markdown"); return
        if data=="owner_ban":
            if c.from_user.username!=OWNER: return
            waiting[c.from_user.id]="ban"
            kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء",callback_data="owner_panel"))
            bot.edit_message_text("🚫 **حظر**\n\nابعت الايدي أو فوروارد",chat_id,msg_id,reply_markup=kb,parse_mode="Markdown"); return
        if data=="owner_unban":
            if c.from_user.username!=OWNER: return
            waiting[c.from_user.id]="unban"
            kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء",callback_data="owner_panel"))
            bot.edit_message_text("✅ **فك حظر**\n\nابعت الايدي",chat_id,msg_id,reply_markup=kb,parse_mode="Markdown"); return
        if data=="owner_list":
            if c.from_user.username!=OWNER: return
            txt="مفيش حد محظور ✅" if not banned else "📋 **المحظورين:**\n\n"+"\n".join([f"`{x}`" for x in list(banned)[:30]])
            bot.edit_message_text(txt,chat_id,msg_id,reply_markup=back_to_owner_keyboard(),parse_mode="Markdown"); return
        if data=="owner_stats":
            if c.from_user.username!=OWNER: return
            total_points=sum([points.get(u,{}).get("points",0) for u in users])
            total_earned=sum([points.get(u,{}).get("total_earned",0) for u in users])
            vip_count=sum(1 for u in users if is_vip(u))
            bot.edit_message_text(f"📊 **احصائيات**\n\nحالة: {'🔴 مطفي' if BOT_OFF else '🟢 شغال'}\n👥: {len(users)}\n👑 VIP: {vip_count}\n💰 إجمالي: {total_points}\n🎁 اتوزع: {total_earned}\n🚫 محظورين: {len(banned)}",chat_id,msg_id,reply_markup=back_to_owner_keyboard(),parse_mode="Markdown"); return
        if data=="owner_off":
            if c.from_user.username!=OWNER: return
            BOT_OFF=True; log_to_channel("🔴 **البوت اتطفى**")
            bot.edit_message_text("🔴 **البوت اتطفى**",chat_id,msg_id,reply_markup=owner_keyboard(),parse_mode="Markdown"); return
        if data=="owner_on":
            if c.from_user.username!=OWNER: return
            BOT_OFF=False; log_to_channel("🟢 **البوت اشتغل**")
            bot.edit_message_text("🟢 **البوت اشتغل**",chat_id,msg_id,reply_markup=owner_keyboard(),parse_mode="Markdown"); return
    except Exception as e: print(f"callback {e} {traceback.format_exc()}")

@bot.message_handler(content_types=['video','document'])
def handle_video(m):
    try:
        uid=str(m.from_user.id)
        if uid in banned: bot.reply_to(m,BANNED_MSG,reply_markup=banned_keyboard(),parse_mode="Markdown"); return
        if m.from_user.id in waiting and waiting[m.from_user.id]=="shop_song_video":
            if get_points(uid)<150: bot.reply_to(m,"❌ محتاج 150",reply_markup=shop_keyboard(uid)); return
            waiting[m.from_user.id]=f"shop_song_name_{m.video.file_id if m.video else m.document.file_id}"
            bot.reply_to(m,"✍️ **اكتب الاسم**",parse_mode="Markdown"); return
        if m.from_user.id in waiting and isinstance(waiting[m.from_user.id],str) and waiting[m.from_user.id].startswith("engrave_video_"):
            style=waiting[m.from_user.id].replace("engrave_video_","")
            cost=engrave_cost(uid)
            if get_points(uid)<cost: bot.reply_to(m,f"❌ محتاج {cost}",reply_markup=points_keyboard(uid)); return
            waiting[m.from_user.id]=f"engrave_name_{style}_{m.video.file_id if m.video else m.document.file_id}"
            kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("❌ الغاء",callback_data="cancel_engrave"))
            bot.reply_to(m,"✍️ **اكتب الاسم اللي عايز تحفره**\n\nمثال: `TRAN`",reply_markup=kb,parse_mode="Markdown"); return
        bot.reply_to(m,"ابعت فيديو من قسم ✨ حفر الأول",reply_markup=main_keyboard(is_owner(m)))
    except Exception as e: print(e)

@bot.message_handler(func=lambda m: m.text and (len(m.text.strip())>15 and ("http" in m.text or "tiktok" in m.text or "instagram" in m.text or "youtu" in m.text or "facebook" in m.text or "fb.watch" in m.text or "bit.ly" in m.text or "t.co" in m.text or re.match(r'^[A-Za-z0-9+/=_-]{20,}$',m.text.strip()) or re.match(r'^[0-9a-fA-F]{20,}$',m.text.strip()))))
def download(m):
    try:
        if BOT_OFF and not is_owner(m): bot.reply_to(m,"🔴 البوت مطفي",reply_markup=back_to_main_keyboard()); return
        uid=str(m.from_user.id)
        if uid in banned: bot.reply_to(m,BANNED_MSG+f"\n\n🆔 `{uid}`",reply_markup=banned_keyboard(),parse_mode="Markdown"); return
        if not is_subscribed(m.from_user.id): bot.reply_to(m,"🔒 **لازم تشترك الأول**",reply_markup=sub_keyboard(),parse_mode="Markdown"); return
        raw=(m.text or "").strip(); url=fix_url(raw)
        if "http" not in raw and "http" in url:
            try: bot.reply_to(m,"🔓 **فكيت تشفير اللينك ✅**",reply_markup=back_to_main_keyboard())
            except: pass
        use_4k=is_4k(uid)
        if m.from_user.id in waiting and waiting[m.from_user.id] in SITES:
            site_key=waiting.pop(m.from_user.id); site=SITES[site_key]
            if site_key=="dl_encrypted": do_download(m,url,"لينك مشفر 🔓",use_4k); return
            if site_key!="dl_other":
                if not any(d in url.lower() for d in site["domains"]): bot.reply_to(m,f"❌ ده مش لينك {site['name']}",reply_markup=download_menu_keyboard(),parse_mode="Markdown"); return
            do_download(m,url,site["name"],use_4k); return
        do_download(m,url,"عام",use_4k)
    except Exception as e: print(e)

@bot.message_handler(func=lambda m: True)
def other(m):
    try:
        if m.from_user.id in waiting:
            w=waiting[m.from_user.id]
            if w=="custom_stars":
                waiting.pop(m.from_user.id)
                try: stars=int(re.findall(r'\d+',m.text or "")[0])
                except: bot.reply_to(m,"❌ اكتب رقم 1-100",reply_markup=stars_keyboard()); return
                if stars<1 or stars>100: bot.reply_to(m,"❌ من 1 لـ 100 بس",reply_markup=stars_keyboard()); return
                prices=[LabeledPrice(label=f"{stars*STAR_TO_POINT} نقطة",amount=stars)]
                try: bot.send_invoice(m.chat.id,title=f"شحن {stars*STAR_TO_POINT} نقطة 💙",description=f"هتدفع {stars} نجمة",invoice_payload=f"buy_{stars}",provider_token="",currency="XTR",prices=prices)
                except: bot.send_message(m.chat.id,"❌ الشحن مش متفعل\nكلم @TRAN_5",reply_markup=stars_keyboard())
                return
            if isinstance(w,str) and w.startswith("shop_song_name_"):
                file_id=w.replace("shop_song_name_",""); name_to_engrave=(m.text or "").strip()
                if not name_to_engrave or len(name_to_engrave)>20: bot.reply_to(m,"❌ اكتب اسم صح"); return
                waiting.pop(m.from_user.id); uid=str(m.from_user.id)
                if get_points(uid)<150: bot.reply_to(m,"❌ محتاج 150",reply_markup=shop_keyboard(uid)); return
                msg=bot.reply_to(m,f"🎵 بحفر **{name_to_engrave}**...\n\nاستنى 20 ثانية ⏳",parse_mode="Markdown")
                try:
                    fi=bot.get_file(file_id); dl=bot.download_file(fi.file_path)
                    ip=f"song_in_{uid}.mp4"; op=f"song_out_{uid}.mp4"
                    open(ip,"wb").write(dl)
                    ok=engrave_video(ip,op,name_to_engrave,"fire",shop_data.get(uid,{}).get("no_logo",False))
                    if not ok: bot.edit_message_text("❌ مقدرتش احفر، جرب فيديو تاني",m.chat.id,msg.message_id); return
                    new_total=add_points(uid,-150)
                    with open(op,"rb") as f: bot.send_video(m.chat.id,f,caption=f"🎵 تم!\n\n🎨 {name_to_engrave}\n💰 رصيدك: {new_total}",reply_markup=back_to_main_keyboard())
                    for p in [ip,op]:
                        if os.path.exists(p): os.remove(p)
                    bot.delete_message(m.chat.id,msg.message_id)
                except Exception as e: print(e); bot.edit_message_text("❌ حصل غلط",m.chat.id,msg.message_id)
                return
            if isinstance(w,str) and w.startswith("engrave_name_"):
                parts=w.split("_"); style=parts[2]; file_id="_".join(parts[3:]); name_to_engrave=(m.text or "").strip()
                if not name_to_engrave or len(name_to_engrave)>20: bot.reply_to(m,"❌ اكتب اسم صح أقل من 20 حرف",reply_markup=engrave_wait_keyboard()); return
                waiting.pop(m.from_user.id); uid=str(m.from_user.id); cost=engrave_cost(uid)
                if get_points(uid)<cost: bot.reply_to(m,"❌ رصيدك مش كفاية!",reply_markup=points_keyboard(uid)); return
                msg=bot.reply_to(m,f"🎨 بحفر **{name_to_engrave}** بستايل {style}...\n\nاستنى 20 ثانية ⏳💙",parse_mode="Markdown")
                try:
                    fi=bot.get_file(file_id); dl=bot.download_file(fi.file_path)
                    ip=f"engrave_in_{uid}.mp4"; op=f"engrave_out_{uid}.mp4"
                    open(ip,"wb").write(dl)
                    ok=engrave_video(ip,op,name_to_engrave,style,shop_data.get(uid,{}).get("no_logo",False))
                    if not ok or not os.path.exists(op):
                        bot.edit_message_text("❌ مقدرتش احفر على الفيديو ده، جرب فيديو تاني أصغر",m.chat.id,msg.message_id,reply_markup=engrave_keyboard_for_user(uid))
                        if os.path.exists(ip): os.remove(ip)
                        return
                    if shop_data.get(uid,{}).get("pack",0)>0:
                        shop_data[uid]["pack"]-=1; save_shop(); new_total=get_points(uid); cost_txt="0 (باكدج 📦)"
                    else:
                        new_total=add_points(uid,-cost); cost_txt=f"{cost} نقطة"
                    kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("✨ احفر تاني",callback_data="open_engrave")); kb.add(InlineKeyboardButton("🔙 القايمة",callback_data="back_main"))
                    with open(op,"rb") as f: bot.send_video(m.chat.id,f,caption=f"✨ تم حفر اسمك! 💙\n\n🎨 الاسم: {name_to_engrave}\n🎨 الستايل: {style}\n💰 اتخصم {cost_txt}\n💰 رصيدك: {new_total}\n\n@yuoe80",reply_markup=kb)
                    for p in [ip,op]:
                        if os.path.exists(p): os.remove(p)
                    bot.delete_message(m.chat.id,msg.message_id)
                    log_to_channel(f"✨ **حفر**\n\n🔗 @{m.from_user.username} | `{uid}`\n🎨 {name_to_engrave} | {style}")
                except Exception as e:
                    print(e); bot.edit_message_text("❌ حصل غلط في الحفر، جرب تاني",m.chat.id,msg.message_id,reply_markup=engrave_keyboard_for_user(uid))
                return
            if w in SITES: bot.reply_to(m,f"ابعت لينك {SITES[w]['name']} بس 🔗",reply_markup=download_menu_keyboard()); return
            if w=="shop_gift":
                waiting.pop(m.from_user.id); target=re.findall(r'\d+',m.text or "")
                if not target: bot.reply_to(m,"❌ ابعت ايدي صح",reply_markup=shop_keyboard(m.from_user.id)); return
                target=target[0]
                if target==str(m.from_user.id): bot.reply_to(m,"❌ مينفعش لنفسك 😅",reply_markup=shop_keyboard(m.from_user.id)); return
                if get_points(m.from_user.id)<100: bot.reply_to(m,"❌ محتاج 100",reply_markup=shop_keyboard(m.from_user.id)); return
                ns=add_points(m.from_user.id,-100); nt=add_points(target,100)
                bot.reply_to(m,f"🎁 **بعت 100 لـ `{target}`**\n\n💰 رصيدك: {ns}",reply_markup=shop_keyboard(m.from_user.id),parse_mode="Markdown")
                try: bot.send_message(int(target),f"🎁 **صاحبك بعتلك 100 نقطة!**\n\n💰 رصيدك: {nt} 💙",reply_markup=main_keyboard(False))
                except: pass
                return
            if w=="reset_one":
                waiting.pop(m.from_user.id); target=re.findall(r'\d+',m.text or "")
                if not target: bot.reply_to(m,"❌ ابعت ايدي صح",reply_markup=back_to_owner_keyboard()); return
                target=target[0]; old=points.get(target,{}).get("points",0)
                kb=InlineKeyboardMarkup(row_width=2); kb.add(InlineKeyboardButton("✅ ايوه صفره",callback_data=f"confirm_reset_one_{target}")); kb.add(InlineKeyboardButton("❌ الغاء",callback_data="owner_panel"))
                bot.reply_to(m,f"⚠️ **تصفر `{target}` ؟**\n\n💰 رصيده: {old}",reply_markup=kb,parse_mode="Markdown"); return
            if w=="addpoints":
                waiting.pop(m.from_user.id); parts=(m.text or "").split()
                if len(parts)<2: bot.reply_to(m,"❌ ابعت: `الايدي النقاط`",reply_markup=back_to_owner_keyboard(),parse_mode="Markdown"); return
                try:
                    target=parts[0]; amount=int(parts[1]); new_total=add_points(target,amount)
                    kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("💰 واحد تاني",callback_data="owner_addpoints")); kb.add(InlineKeyboardButton("🔙 لوحة الأونر",callback_data="owner_panel"))
                    bot.reply_to(m,f"✅ ضفت {amount} لـ `{target}`\nرصيده: {new_total}",reply_markup=kb,parse_mode="Markdown")
                    try: bot.send_message(int(target),f"🎁 **الأونر ضافلك {amount} نقطة! 💙**\n\n💰 رصيدك: {new_total}",reply_markup=main_keyboard(False))
                    except: pass
                except: bot.reply_to(m,"❌ اكتب ارقام صح",reply_markup=back_to_owner_keyboard())
                return
            if w=="add_all":
                waiting.pop(m.from_user.id)
                try:
                    amount=int(re.findall(r'\d+',m.text or "")[0])
                    for uid2 in list(users.keys()): add_points(uid2,amount)
                    bot.reply_to(m,f"✅ ضفت {amount} للكل ({len(users)}) 💙",reply_markup=owner_keyboard(),parse_mode="Markdown")
                except: bot.reply_to(m,"❌ اكتب رقم صح",reply_markup=back_to_owner_keyboard())
                return
            action=waiting.pop(m.from_user.id); target_id=None; target_name=""
            if m.forward_from: target_id=str(m.forward_from.id); target_name=f"@{m.forward_from.username}" if m.forward_from.username else m.forward_from.first_name
            else:
                nums=re.findall(r'\d+',m.text or "")
                if nums: target_id=nums[0]
            if not target_id: bot.reply_to(m,"❌ ابعت ايدي صح أو فوروارد",reply_markup=owner_keyboard()); return
            if action=="ban":
                banned.add(target_id); save_banned(); log_to_channel(f"🚫 **حظر يدوي**\n\n🔗 {target_name}\n🆔 `{target_id}`")
                kb=InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("✅ فك حظره",callback_data="owner_unban")); kb.add(InlineKeyboardButton("🔙 لوحة الأونر",callback_data="owner_panel"))
                bot.reply_to(m,f"🚫 حظرت `{target_id}`",reply_markup=kb,parse_mode="Markdown")
                try: bot.send_message(int(target_id),BANNED_MSG+f"\n\n🆔 `{target_id}`",reply_markup=banned_keyboard(),parse_mode="Markdown")
                except: pass
            else:
                if target_id in banned:
                    banned.remove(target_id); save_banned(); log_to_channel(f"✅ **فك حظر**\n\n🆔 `{target_id}`")
                    bot.reply_to(m,f"✅ فكيت عن `{target_id}` 💙",reply_markup=owner_keyboard(),parse_mode="Markdown")
                    try: bot.send_message(int(target_id),"✅ اتفك عنك الحظر 💙",reply_markup=main_keyboard(False))
                    except: pass
                else: bot.reply_to(m,"مش محظور اصلا",reply_markup=owner_keyboard())
            return
        if BOT_OFF and not is_owner(m): bot.reply_to(m,"🔴 البوت مطفي.",reply_markup=back_to_main_keyboard()); return
        uid=str(m.from_user.id)
        if uid in banned: bot.reply_to(m,BANNED_MSG+f"\n\n🆔 `{uid}`",reply_markup=banned_keyboard(),parse_mode="Markdown"); return
        if not is_subscribed(m.from_user.id): bot.reply_to(m,"🔒 **لازم تشترك الأول**",reply_markup=sub_keyboard(),parse_mode="Markdown"); return
        bot.reply_to(m,"اختار من الأزرار 👇💙",reply_markup=main_keyboard(is_owner(m)))
    except Exception as e: print(e)

def run_bot():
    while True:
        try:
            print("Bot polling started... 💙")
            bot.infinity_polling(allowed_updates=["message","callback_query","chat_member","my_chat_member","pre_checkout_query"],timeout=60,long_polling_timeout=60)
        except Exception as e:
            print(f"Restarting: {e}"); traceback.print_exc(); time.sleep(5)
Thread(target=run_bot).start()
if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT",10000)))
