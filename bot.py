# ============================================================
# bot.py - شركة نت - النسخة النهائية الكبيرة
# الاونر: @adi_amr - ID: 8188263997
# القناة: https://t.me/yuoe80
# التوكن: BOT_TOKEN
# سيرفر: Flask + Telegram Bot في ملف واحد
# التشغيل: python bot.py
# ============================================================
# المميزات:
# 1 - باقات نت 15 باقة
# 2 - باقات خط 15 باقة
# 3 - باقات مكالمات 10 باقات
# 4 - ترفيه 20 لعبة
# 5 - اتصل +19
# 6 - هدية يومية + مهام يومية
# 7 - دعوة اصدقاء + ليدربورد
# 8 - تحويل جيجا لصاحبك
# 9 - شحن عملات افتراضية
# 10 - لوحة اونر كاملة
# 11 - تسجيل خط / ارضي
# 12 - Flask Webhook + Polling
# ============================================================

import os
import sqlite3
import random
import re
import asyncio
import json
import time
import hashlib
from datetime import datetime, timedelta

from flask import Flask, request, jsonify
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

# ============================================================
# القسم 1 - الاعدادات الاساسية
# ============================================================

BOT_TOKEN = os.environ.get("BOT_TOKEN")
OWNER_ID = 8188263997
OWNER_USERNAME = "@adi_amr"
OWNER_LINK = "https://t.me/adi_amr"
CHANNEL = "https://t.me/yuoe80"
CHANNEL_ID = "@yuoe80"
BOT_NAME = "شركة نت"
BOT_VERSION = "v3.0 FINAL"
PRICE_PER_GB = 2
DAILY_GIFT_COINS = 25
DAILY_GIFT_GB = 1
REFERRAL_REWARD = 50
WELCOME_COINS = 100
WELCOME_GB = 2
WELCOME_MINUTES = 10
WELCOME_UNITS = 50
MAX_DAILY_WHEEL = 3

# ============================================================
# القسم 2 - قاعدة البيانات
# ============================================================

DB_NAME = "company.db"
db = sqlite3.connect(DB_NAME, check_same_thread=False)
cur = db.cursor()

cur.execute("""CREATE TABLE IF NOT EXISTS users(
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    full_name TEXT,
    virtual_number TEXT UNIQUE,
    gb_balance REAL DEFAULT 0,
    units_balance REAL DEFAULT 0,
    minutes_balance REAL DEFAULT 0,
    coins REAL DEFAULT 0,
    money_balance REAL DEFAULT 0,
    package_name TEXT DEFAULT 'مفيش باقة',
    package_expire TEXT,
    last_daily TEXT,
    daily_wheel_count INTEGER DEFAULT 0,
    daily_wheel_date TEXT,
    referral_code TEXT UNIQUE,
    referred_by INTEGER,
    referral_count INTEGER DEFAULT 0,
    total_earned REAL DEFAULT 0,
    total_spent REAL DEFAULT 0,
    level INTEGER DEFAULT 1,
    xp INTEGER DEFAULT 0,
    is_owner INTEGER DEFAULT 0,
    is_banned INTEGER DEFAULT 0,
    created_at TEXT,
    last_seen TEXT
)""")

cur.execute("""CREATE TABLE IF NOT EXISTS requests(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    type TEXT,
    name TEXT,
    phone TEXT,
    address TEXT,
    status TEXT DEFAULT 'قيد المراجعة',
    created_at TEXT
)""")

cur.execute("""CREATE TABLE IF NOT EXISTS payments(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    amount REAL,
    method TEXT,
    status TEXT,
    item_name TEXT,
    created_at TEXT
)""")

cur.execute("""CREATE TABLE IF NOT EXISTS calls_log(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    from_id INTEGER,
    to_id INTEGER,
    to_number TEXT,
    duration INTEGER DEFAULT 1,
    created_at TEXT
)""")

cur.execute("""CREATE TABLE IF NOT EXISTS transfers(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    from_id INTEGER,
    to_id INTEGER,
    amount REAL,
    type TEXT,
    created_at TEXT
)""")

cur.execute("""CREATE TABLE IF NOT EXISTS tasks(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    task_name TEXT,
    done INTEGER DEFAULT 0,
    created_at TEXT
)""")

cur.execute("""CREATE TABLE IF NOT EXISTS codes(
    code TEXT PRIMARY KEY,
    reward_coins REAL,
    reward_gb REAL,
    used_by TEXT DEFAULT '',
    max_use INTEGER DEFAULT 1,
    created_by INTEGER
)""")

cur.execute("""CREATE TABLE IF NOT EXISTS leaderboard(
    user_id INTEGER PRIMARY KEY,
    points INTEGER DEFAULT 0
)""")

db.commit()

# ============================================================
# القسم 3 - باقات النت - 15 باقة
# ============================================================

NET_PACKAGES = [
    {
        "name": "باقة التجربة 🆕",
        "gb": 10,
        "price": 20,
        "days": 1,
        "desc": "جرب سرعتنا قبل ما تشتري الكبير",
        "emoji": "🆕",
    },
    {
        "name": "باقة الطلبة 🎓",
        "gb": 30,
        "price": 50,
        "days": 7,
        "desc": "مذاكرة + يوتيوب + زوم",
        "emoji": "🎓",
    },
    {
        "name": "باقة المعلم 💪",
        "gb": 100,
        "price": 150,
        "days": 30,
        "desc": "تكفي الشهر كله مرتاح",
        "emoji": "💪",
    },
    {
        "name": "باقة الوحش 👑",
        "gb": 320,
        "price": 350,
        "days": 30,
        "desc": "لعب + ستريم + تحميل",
        "emoji": "👑",
    },
    {
        "name": "باقة الامبراطور 👑🔥",
        "gb": 1100,
        "price": 900,
        "days": 30,
        "desc": "انترنت بلا حدود تقريبا",
        "emoji": "🔥",
    },
    {
        "name": "باقة الصباح ☀️",
        "gb": 15,
        "price": 25,
        "days": 1,
        "desc": "للصبح بدري",
        "emoji": "☀️",
    },
    {
        "name": "باقة الليل 🌙",
        "gb": 25,
        "price": 35,
        "days": 1,
        "desc": "سهر + افلام",
        "emoji": "🌙",
    },
    {
        "name": "باقة الويك اند 🎉",
        "gb": 60,
        "price": 80,
        "days": 2,
        "desc": "خميس وجمعة",
        "emoji": "🎉",
    },
    {
        "name": "باقة الجيمر 🎮",
        "gb": 200,
        "price": 280,
        "days": 30,
        "desc": "بينج قليل للعب",
        "emoji": "🎮",
    },
    {
        "name": "باقة الستريمر 📺",
        "gb": 500,
        "price": 500,
        "days": 30,
        "desc": "بث مباشر بجودة عالية",
        "emoji": "📺",
    },
    {
        "name": "باقة العيلة الكبيرة 👨‍👩‍👧‍👦",
        "gb": 800,
        "price": 700,
        "days": 30,
        "desc": "تكفي 5 افراد",
        "emoji": "👨‍👩‍👧‍👦",
    },
    {
        "name": "باقة الشغل 💼",
        "gb": 150,
        "price": 200,
        "days": 30,
        "desc": "شغل من البيت",
        "emoji": "💼",
    },
    {
        "name": "باقة المدرسة 🏫",
        "gb": 40,
        "price": 60,
        "days": 14,
        "desc": "للطلاب",
        "emoji": "🏫",
    },
    {
        "name": "باقة السفر ✈️",
        "gb": 50,
        "price": 70,
        "days": 7,
        "desc": "خدها معاك في اي حتة",
        "emoji": "✈️",
    },
    {
        "name": "باقة VIP 💎",
        "gb": 2000,
        "price": 1500,
        "days": 30,
        "desc": "اقوى باقة عندنا",
        "emoji": "💎",
    },
]

# ============================================================
# القسم 4 - باقات الخط - 15 باقة
# ============================================================

LINE_PACKAGES = [
    {"name": "باقة اليوم الواحد ⚡", "units": 500, "price": 20, "days": 1, "desc": "يوم واحد سريع"},
    {"name": "باقة اليومين ⚡", "units": 1050, "price": 35, "days": 2, "desc": "يومين كاملين"},
    {"name": "باقة الاسبوع 🔥", "units": 1200, "price": 50, "days": 7, "desc": "اسبوع كامل"},
    {"name": "باقة الشهر 📅", "units": 1400, "price": 75, "days": 28, "desc": "شهر كامل"},
    {"name": "باقة العيلة 👨‍👩‍👧", "units": 5000, "price": 200, "days": 28, "desc": "للعيلة كلها"},
    {"name": "باقة السوشيال 📱", "units": 800, "price": 30, "days": 7, "desc": "فيس + واتس + انستا"},
    {"name": "باقة التيك توك 🎵", "units": 1500, "price": 45, "days": 7, "desc": "تيك توك بلا توقف"},
    {"name": "باقة اليوتيوب ▶️", "units": 2000, "price": 60, "days": 14, "desc": "يوتيوب HD"},
    {"name": "باقة الواتساب 💬", "units": 300, "price": 15, "days": 7, "desc": "واتساب بس"},
    {"name": "باقة الفيس بوك 👍", "units": 600, "price": 25, "days": 7, "desc": "فيس بوك"},
    {"name": "باقة الطوارئ 🆘", "units": 100, "price": 10, "days": 1, "desc": "للطوارئ"},
    {"name": "باقة المكالمة 📞", "units": 1000, "price": 40, "days": 14, "desc": "مكالمات كتير"},
    {"name": "باقة النت الخفيف 🍃", "units": 400, "price": 18, "days": 3, "desc": "خفيفة ورخيصة"},
    {"name": "باقة السوبر 🚀", "units": 8000, "price": 300, "days": 28, "desc": "سوبر قوية"},
    {"name": "باقة الملك 👑", "units": 15000, "price": 500, "days": 28, "desc": "اقوى باقة خط"},
]

# ============================================================
# القسم 5 - باقات المكالمات - 10 باقات
# ============================================================

CALL_PACKAGES = [
    {"name": "باقة اتكلم شوية 🗣️", "minutes": 100, "price": 25, "days": 7, "desc": "100 دقيقة"},
    {"name": "باقة الرغي 🔥", "minutes": 300, "price": 60, "days": 28, "desc": "300 دقيقة"},
    {"name": "باقة الوحش في الكلام 👑", "minutes": 1000, "price": 150, "days": 28, "desc": "1000 دقيقة"},
    {"name": "باقة السهر 🌙", "minutes": 200, "price": 40, "days": 7, "desc": "سهر مع صحابك"},
    {"name": "باقة الحبايب ❤️", "minutes": 500, "price": 90, "days": 28, "desc": "كلم حبايبك"},
    {"name": "باقة الشغل 💼", "minutes": 800, "price": 120, "days": 28, "desc": "مكالمات شغل"},
    {"name": "باقة العيلة 👨‍👩‍👧", "minutes": 2000, "price": 250, "days": 28, "desc": "للعيلة"},
    {"name": "باقة الدقيقة ⚡", "minutes": 50, "price": 15, "days": 3, "desc": "سريعة"},
    {"name": "باقة اليوم 📅", "minutes": 150, "price": 30, "days": 1, "desc": "ليوم واحد"},
    {"name": "باقة الامبراطور 👑🔥", "minutes": 5000, "price": 500, "days": 28, "desc": "اتكلم براحتك"},
]

# ============================================================
# القسم 6 - الترفيه - 20 لعبة
# ============================================================

ENTERTAINMENT = [
    {"name": "سينما الشركة 🎬", "cost_gb": 1.0, "desc": "فيلم كامل بجودة عالية", "type": "movie"},
    {"name": "راديو الشركة 📻", "cost_gb": 0.1, "desc": "اسمع اغاني طول اليوم", "type": "radio"},
    {"name": "تحدي السرعة ⚡", "cost_gb": 0.5, "desc": "اختبر سرعتك واكسب", "type": "speed"},
    {"name": "عجلة الحظ 🎡", "cost_gb": 0.5, "desc": "جرب حظك واكسب جيجا", "type": "wheel"},
    {"name": "لعبة الحظ 🎲", "cost_gb": 0.2, "desc": "ارمي الزهر واكسب", "type": "dice"},
    {"name": "كازينو الشركة 🎰", "cost_gb": 0.3, "desc": "جرب حظك", "type": "casino"},
    {"name": "سباق السيارات 🏎️", "cost_gb": 0.4, "desc": "سباق ممتع", "type": "race"},
    {"name": "تحدي الذكاء 🧠", "cost_gb": 0.2, "desc": "سؤال ذكاء واكسب", "type": "iq"},
    {"name": "لعبة الكنز 💰", "cost_gb": 0.6, "desc": "دور على الكنز", "type": "treasure"},
    {"name": "مسرح الشركة 🎭", "cost_gb": 0.8, "desc": "مسرحية كاملة", "type": "theater"},
    {"name": "كورة الشركة ⚽", "cost_gb": 0.5, "desc": "ماتش كورة", "type": "football"},
    {"name": "لعبة الكروت 🃏", "cost_gb": 0.2, "desc": "العب كوتشينة", "type": "cards"},
    {"name": "تحدي الاصدقاء 👥", "cost_gb": 0.3, "desc": "تحدي مع صحابك", "type": "friends"},
    {"name": "سحر الشركة ✨", "cost_gb": 0.4, "desc": "عرض سحر", "type": "magic"},
    {"name": "غناء الشركة 🎤", "cost_gb": 0.3, "desc": "غني واكسب", "type": "sing"},
    {"name": "رعب الشركة 👻", "cost_gb": 0.7, "desc": "فيلم رعب", "type": "horror"},
    {"name": "كوميدي الشركة 😂", "cost_gb": 0.5, "desc": "ضحك من القلب", "type": "comedy"},
    {"name": "مسابقة الشركة 🏆", "cost_gb": 0.3, "desc": "مسابقة وجوايز", "type": "quiz"},
    {"name": "مغامرة الشركة 🗺️", "cost_gb": 0.9, "desc": "مغامرة شيقة", "type": "adventure"},
    {"name": "حظك اليوم 🔮", "cost_gb": 0.1, "desc": "اعرف حظك", "type": "luck"},
]

# ============================================================
# القسم 7 - المهام اليومية
# ============================================================

DAILY_TASKS = [
    {"name": "ادخل البوت كل يوم", "reward": 5},
    {"name": "اشتري باقة", "reward": 10},
    {"name": "العب عجلة الحظ", "reward": 5},
    {"name": "اتصل بصاحبك", "reward": 10},
    {"name": "ادعي صاحبك", "reward": 20},
    {"name": "شير القناة", "reward": 15},
]

# ============================================================
# القسم 8 - دوال مساعدة
# ============================================================

def get_user(uid):
    cur.execute("SELECT * FROM users WHERE user_id=?", (uid,))
    return cur.fetchone()

def get_user_by_number(num):
    cur.execute("SELECT * FROM users WHERE virtual_number=?", (num,))
    return cur.fetchone()

def get_user_by_code(code):
    cur.execute("SELECT * FROM users WHERE referral_code=?", (code,))
    return cur.fetchone()

def create_vnum():
    while True:
        n = f"+19 {random.randint(100000,999999)}"
        cur.execute("SELECT * FROM users WHERE virtual_number=?", (n,))
        if not cur.fetchone():
            return n

def create_ref_code(uid):
    return f"NET{uid}{random.randint(100,999)}"

def add_xp(uid, amount):
    cur.execute("UPDATE users SET xp=xp+? WHERE user_id=?", (amount, uid))
    db.commit()
    u = get_user(uid)
    if u and u[20] is not None:
        new_level = (u[20] // 100) + 1
        if new_level > u[19]:
            cur.execute("UPDATE users SET level=? WHERE user_id=?", (new_level, uid))
            db.commit()
            return new_level
    return None

def add_coins(uid, amount, reason=""):
    cur.execute("UPDATE users SET coins=coins+?, total_earned=total_earned+? WHERE user_id=?", (amount, amount, uid))
    db.commit()

def add_gb(uid, amount):
    cur.execute("UPDATE users SET gb_balance=gb_balance+? WHERE user_id=?", (amount, uid))
    db.commit()

# ============================================================
# القسم 9 - الكيبوردات
# ============================================================

def main_kb(uid):
    kb = [
        [InlineKeyboardButton("🌐 باقات النت", callback_data="net"), InlineKeyboardButton("📱 باقات الخط", callback_data="line")],
        [InlineKeyboardButton("📞 باقات المكالمات", callback_data="calls"), InlineKeyboardButton("🎮 قسم الترفيه", callback_data="fun")],
        [InlineKeyboardButton("👤 حسابي", callback_data="my"), InlineKeyboardButton("💰 رصيدي", callback_data="balance")],
        [InlineKeyboardButton("🎁 هدية يومية", callback_data="daily"), InlineKeyboardButton("📋 مهام يومية", callback_data="tasks")],
        [InlineKeyboardButton("👥 دعوة اصدقاء", callback_data="referral"), InlineKeyboardButton("🏆 الليدربورد", callback_data="leaderboard")],
        [InlineKeyboardButton("🔄 تحويل جيجا", callback_data="transfer"), InlineKeyboardButton("🎁 كود هدية", callback_data="redeem")],
        [InlineKeyboardButton("💰 شحن عملات", callback_data="charge"), InlineKeyboardButton("📝 سجل خط / أرضي", callback_data="register_line")],
        [InlineKeyboardButton("📞 اتصل", callback_data="dial"), InlineKeyboardButton("📢 القناة", url=CHANNEL)],
        [InlineKeyboardButton("👑 الاونر", url=OWNER_LINK), InlineKeyboardButton("❓ مساعدة", callback_data="help")],
    ]
    if uid == OWNER_ID:
        kb.append([InlineKeyboardButton("👑 لوحة رئيس الشركة", callback_data="owner")])
    return InlineKeyboardMarkup(kb)

def back_kb():
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔙 رجوع للقايمة", callback_data="home")]])

def back_owner_kb():
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔙 رجوع للوحة", callback_data="owner")]])

def back_net_kb():
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔙 رجوع لباقات النت", callback_data="net")]])

# ============================================================
# القسم 10 - /start
# ============================================================

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    user = get_user(u.id)
    args = ctx.args
    ref_code = args[0] if args else None

    if not user:
        vnum = create_vnum()
        ref = create_ref_code(u.id)
        referred_by = None
        if ref_code:
            ref_user = get_user_by_code(ref_code)
            if ref_user and ref_user[0] != u.id:
                referred_by = ref_user[0]
                cur.execute("UPDATE users SET referral_count=referral_count+1, coins=coins+? WHERE user_id=?", (REFERRAL_REWARD, referred_by))
                db.commit()

        cur.execute("""INSERT INTO users(
            user_id, username, full_name, virtual_number, gb_balance, units_balance,
            minutes_balance, coins, referral_code, referred_by, is_owner, created_at, last_seen
        ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (u.id, u.username or "", u.full_name, vnum, WELCOME_GB, WELCOME_UNITS, WELCOME_MINUTES, WELCOME_COINS, ref, referred_by, 1 if u.id == OWNER_ID else 0, datetime.now().strftime("%Y-%m-%d %H:%M"), datetime.now().strftime("%Y-%m-%d %H:%M")))
        db.commit()

        extra = ""
        if referred_by:
            extra = f"\n🎉 جيت عن طريق دعوة! صاحب الدعوة خد {REFERRAL_REWARD} عملة"

        await update.message.reply_text(
            f"🎉 أهلا بيك في شركة نت - محاكاة افتراضية\n"
            f"━━━━━━━━━━\n"
            f"👤 اسمك: {u.full_name}\n"
            f"📞 رقمك الافتراضي: `{vnum}`\n"
            f"🪙 معاك {WELCOME_COINS} عملة هدية\n"
            f"🌐 معاك {WELCOME_GB} جيجا هدية\n"
            f"📞 معاك {WELCOME_MINUTES} دقيقة هدية\n"
            f"👑 الاونر: {OWNER_USERNAME}\n"
            f"📢 قناتنا: {CHANNEL}\n"
            f"{extra}\n"
            f"━━━━━━━━━━\n"
            f"اختار من القايمة:",
            reply_markup=main_kb(u.id), parse_mode="Markdown")
    else:
        cur.execute("UPDATE users SET last_seen=? WHERE user_id=?", (datetime.now().strftime("%Y-%m-%d %H:%M"), u.id))
        db.commit()
        await update.message.reply_text(
            f"أهلا بيك تاني يا {u.full_name} 💼\n"
            f"رقمك: {user[3]}\n"
            f"رصيدك: {user[4]} جيجا | {user[5]} وحدة | {user[6]} دقيقة | {user[7]} عملة",
            reply_markup=main_kb(u.id))

async def help_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "❓ مساعدة شركة نت\n"
        "━━━━━━━━━━\n"
        "🌐 /start - القايمة الرئيسية\n"
        "📞 اتصل +19 123456 - اتصل بصاحبك\n"
        "🔄 حول +19 123456 10 - حول جيجا\n"
        "🎁 كود ABC123 - استخدم كود هدية\n"
        "👑 الاونر: @adi_amr\n"
        "📢 القناة: https://t.me/yuoe80",
        reply_markup=main_kb(update.effective_user.id))

# ============================================================
# القسم 11 - الكول باك - الرئيسي
# ============================================================

async def callbacks(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    data = q.data
    uid = q.from_user.id
    u = get_user(uid)
    if not u:
        await q.edit_message_text("اعمل /start الاول")
        return

    # ---------- الرئيسية ----------
    if data == "home":
        await q.edit_message_text("🏢 شركة نت - القايمة الرئيسية:\nمحاكاة افتراضية - كل حاجة بعملات افتراضية", reply_markup=main_kb(uid))
        return

    if data == "help":
        await q.edit_message_text(
            "❓ مساعدة\n━━━━━━━━━━\n"
            "🌐 باقات النت - اشتري جيجا\n"
            "📱 باقات الخط - اشتري وحدات\n"
            "📞 باقات المكالمات - اشتري دقايق\n"
            "🎮 ترفيه - العب واكسب\n"
            "🎁 هدية - كل يوم خد هدية\n"
            "👥 دعوة - ادعي صحابك وخد عملات\n"
            "📞 اتصل - اكتب: اتصل +19 123456\n"
            "🔄 تحويل - اكتب: حول +19 123456 10\n"
            "👑 الاونر: @adi_amr",
            reply_markup=back_kb())
        return

    if data == "my":
        await q.edit_message_text(
            f"👤 حسابي\n━━━━━━━━━━\n"
            f"👤 الاسم: {u[2]}\n"
            f"🆔 الايدي: {u[0]}\n"
            f"📞 الرقم: {u[3]}\n"
            f"📦 الباقة: {u[9]}\n"
            f"🌐 الجيجا: {u[4]} GB\n"
            f"📱 الوحدات: {u[5]}\n"
            f"📞 الدقايق: {u[6]}\n"
            f"🪙 العملات: {u[7]}\n"
            f"⭐ المستوى: {u[19]} - XP: {u[20]}\n"
            f"👥 دعيت: {u[16]} واحد\n"
            f"⏰ تنتهي: {u[10] or 'مفيش'}\n"
            f"📅 انضم: {u[22] or ''}",
            reply_markup=back_kb())
        return

    if data == "balance":
        await q.edit_message_text(
            f"💰 رصيدك\n━━━━━━━━━━\n"
            f"🌐 {u[4]} جيجا\n"
            f"📱 {u[5]} وحدة\n"
            f"📞 {u[6]} دقيقة\n"
            f"🪙 {u[7]} عملة\n"
            f"💰 {u[8]} ج افتراضي\n"
            f"سعر الجيجا: {PRICE_PER_GB} عملة",
            reply_markup=back_kb())
        return

    # ---------- هدية يومية ----------
    if data == "daily":
        today = datetime.now().strftime("%Y-%m-%d")
        if u[11] == today:
            await q.edit_message_text("❌ خدت هديتك النهاردة خلاص، تعالى بكرة!", reply_markup=back_kb())
        else:
            cur.execute("UPDATE users SET coins=coins+?, gb_balance=gb_balance+?, last_daily=? WHERE user_id=?", (DAILY_GIFT_COINS, DAILY_GIFT_GB, today, uid))
            db.commit()
            await q.edit_message_text(f"🎁 هدية يومية!\n🪙 خدت {DAILY_GIFT_COINS} عملة\n🌐 خدت {DAILY_GIFT_GB} جيجا\nرصيدك: {u[7]+DAILY_GIFT_COINS} عملة", reply_markup=back_kb())
        return

    # ---------- مهام ----------
    if data == "tasks":
        txt = "📋 المهام اليومية\n━━━━━━━━━━\n"
        for t in DAILY_TASKS:
            txt += f"✅ {t['name']} - {t['reward']} عملة\n"
        txt += f"\nخلص المهام وخد عملات!"
        await q.edit_message_text(txt, reply_markup=back_kb())
        return

    # ---------- دعوة ----------
    if data == "referral":
        link = f"https://t.me/{(await ctx.bot.get_me()).username}?start={u[14]}"
        await q.edit_message_text(
            f"👥 دعوة اصدقاء\n━━━━━━━━━━\n"
            f"🔗 لينك الدعوة بتاعك:\n`{link}`\n\n"
            f"🎁 كل واحد يدخل من لينكك:\n"
            f"انت تاخد {REFERRAL_REWARD} عملة\n"
            f"وهو ياخد {WELCOME_COINS} عملة\n\n"
            f"👥 دعيت: {u[16]} واحد\n"
            f"🪙 كسبت من الدعوات: {u[16]*REFERRAL_REWARD} عملة",
            reply_markup=back_kb(), parse_mode="Markdown")
        return

    # ---------- ليدربورد ----------
    if data == "leaderboard":
        cur.execute("SELECT full_name, coins FROM users ORDER BY coins DESC LIMIT 10")
        rows = cur.fetchall()
        txt = "🏆 الليدربورد - اغنى 10\n━━━━━━━━━━\n"
        for i, r in enumerate(rows, 1):
            medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."
            txt += f"{medal} {r[0]} - {r[1]} عملة\n"
        await q.edit_message_text(txt, reply_markup=back_kb())
        return

    # ---------- تحويل ----------
    if data == "transfer":
        await q.edit_message_text("🔄 تحويل جيجا لصاحبك\n\nاكتب:\n`حول +19 123456 10`\nمثال: حول +19 123456 10 = تحول 10 جيجا", reply_markup=back_kb(), parse_mode="Markdown")
        return

    # ---------- كود هدية ----------
    if data == "redeem":
        await q.edit_message_text("🎁 كود هدية\n\nاكتب:\n`كود ABC123`\nالاونر بيوزع اكواد هدايا في القناة", reply_markup=back_kb(), parse_mode="Markdown")
        return

    # ---------- شحن ----------
    if data == "charge":
        await q.edit_message_text(
            f"💰 الشحن بعملات افتراضية\n━━━━━━━━━━\n"
            f"🎁 خد الهدية اليومية كل يوم\n"
            f"🎡 العب عجلة الحظ واكسب\n"
            f"👥 ادعي صحابك وخد {REFERRAL_REWARD} عملة\n"
            f"👑 الاونر {OWNER_USERNAME} يقدر يضيفلك عملات\n\n"
            f"رصيدك: {u[7]} عملة",
            reply_markup=back_kb())
        return

    # ---------- باقات النت ----------
    if data == "net":
        kb = []
        for i, p in enumerate(NET_PACKAGES):
            kb.append([InlineKeyboardButton(f"{p['name']} - {p['gb']} جيجا - {p['price']} عملة", callback_data=f"buy_net_{i}")])
        kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="home")])
        await q.edit_message_text("🌐 باقات النت - اختار باقة:", reply_markup=InlineKeyboardMarkup(kb))
        return

    if data.startswith("buy_net_"):
        idx = int(data.split("_")[-1]); p = NET_PACKAGES[idx]
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton(f"✅ اشتري بـ {p['price']} عملة", callback_data=f"pay_net_{idx}")],
            [InlineKeyboardButton("🔙 رجوع", callback_data="net")]])
        await q.edit_message_text(f"📦 {p['name']}\n📝 {p['desc']}\n🌐 {p['gb']} جيجا\n💰 {p['price']} عملة\n⏰ {p['days']} يوم\n⭐ {p['emoji']}", reply_markup=kb)
        return

    if data.startswith("pay_net_"):
        idx = int(data.split("_")[-1]); p = NET_PACKAGES[idx]
        if u[7] < p['price']:
            await q.edit_message_text(f"❌ معندكش عملات كفاية!\nمحتاج {p['price']} ومعاك {u[7]}\nخد الهدية اليومية والعب عجلة الحظ.", reply_markup=back_kb()); return
        cur.execute("UPDATE users SET gb_balance=gb_balance+?, coins=coins-?, total_spent=total_spent+?, package_name=?, package_expire=? WHERE user_id=?",
                    (p['gb'], p['price'], p['price'], p['name'], (datetime.now()+timedelta(days=p['days'])).strftime("%Y-%m-%d"), uid))
        cur.execute("INSERT INTO payments(user_id, amount, method, status, item_name, created_at) VALUES(?,?,?,?,?,?)",
                    (uid, p['price'], "عملات افتراضية", "تم", p['name'], datetime.now().strftime("%Y-%m-%d %H:%M")))
        db.commit()
        add_xp(uid, 10)
        await q.edit_message_text(f"✅ اشتريت {p['name']} بنجاح!\nاتضاف {p['gb']} جيجا\nفاضلك {u[7]-p['price']} عملة\n⭐ +10 XP", reply_markup=back_kb())
        return

    # ---------- باقات الخط ----------
    if data == "line":
        kb = [[InlineKeyboardButton(f"{p['name']} - {p['units']} وحدة - {p['price']} عملة", callback_data=f"buy_line_{i}")] for i, p in enumerate(LINE_PACKAGES)]
        kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="home")])
        await q.edit_message_text("📱 باقات الخط:", reply_markup=InlineKeyboardMarkup(kb))
        return

    if data.startswith("buy_line_"):
        idx = int(data.split("_")[-1]); p = LINE_PACKAGES[idx]
        if u[7] < p['price']:
            await q.edit_message_text("❌ معندكش عملات كفاية", reply_markup=back_kb()); return
        cur.execute("UPDATE users SET units_balance=units_balance+?, coins=coins-?, total_spent=total_spent+? WHERE user_id=?", (p['units'], p['price'], p['price'], uid)); db.commit()
        cur.execute("INSERT INTO payments(user_id, amount, method, status, item_name, created_at) VALUES(?,?,?,?,?,?)",
                    (uid, p['price'], "عملات", "تم", p['name'], datetime.now().strftime("%Y-%m-%d %H:%M"))); db.commit()
        await q.edit_message_text(f"✅ اشتريت {p['name']}\nاتضاف {p['units']} وحدة\n📝 {p['desc']}", reply_markup=back_kb())
        return

    # ---------- باقات المكالمات ----------
    if data == "calls":
        kb = [[InlineKeyboardButton(f"{p['name']} - {p['minutes']} د - {p['price']} عملة", callback_data=f"buy_call_{i}")] for i, p in enumerate(CALL_PACKAGES)]
        kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="home")])
        await q.edit_message_text("📞 باقات المكالمات:", reply_markup=InlineKeyboardMarkup(kb))
        return

    if data.startswith("buy_call_"):
        idx = int(data.split("_")[-1]); p = CALL_PACKAGES[idx]
        if u[7] < p['price']:
            await q.edit_message_text("❌ معندكش عملات كفاية", reply_markup=back_kb()); return
        cur.execute("UPDATE users SET minutes_balance=minutes_balance+?, coins=coins-? WHERE user_id=?", (p['minutes'], p['price'], uid)); db.commit()
        await q.edit_message_text(f"✅ اشتريت {p['name']}\nاتضاف {p['minutes']} دقيقة\n📝 {p['desc']}", reply_markup=back_kb())
        return

    # ---------- الترفيه ----------
    if data == "fun":
        kb = [[InlineKeyboardButton(f"{e['name']} - {e['cost_gb']} جيجا", callback_data=f"play_{i}")] for i, e in enumerate(ENTERTAINMENT)]
        kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="home")])
        await q.edit_message_text("🎮 قسم الترفيه - العب واكسب:", reply_markup=InlineKeyboardMarkup(kb))
        return

    if data.startswith("play_"):
        idx = int(data.split("_")[-1]); e = ENTERTAINMENT[idx]
        if u[4] < e['cost_gb']:
            await q.edit_message_text("❌ باقتك خلصت! اشحن عشان تكمل.", reply_markup=back_kb()); return
        cur.execute("UPDATE users SET gb_balance=gb_balance-? WHERE user_id=?", (e['cost_gb'], uid)); db.commit()
        new_u = get_user(uid); extra = ""
        if e['type'] == "wheel":
            win = random.choice([0, 0.5, 1, 2, 5, 10])
            if win > 0:
                cur.execute("UPDATE users SET gb_balance=gb_balance+? WHERE user_id=?", (win, uid)); db.commit()
                extra = f"\n🎉 كسبت {win} جيجا!"
                new_u = get_user(uid)
            else:
                extra = "\n😅 المرة الجاية هتكسب!"
        elif e['type'] == "dice":
            dice = random.randint(1, 6)
            extra = f"\n🎲 طلعلك رقم {dice}!"
            if dice >= 5:
                cur.execute("UPDATE users SET coins=coins+10 WHERE user_id=?", (uid,)); db.commit()
                extra += "\n🎁 كسبت 10 عملة!"
        elif e['type'] == "casino":
            win = random.choice([0, 5, 10, 20, 50])
            if win > 0:
                cur.execute("UPDATE users SET coins=coins+? WHERE user_id=?", (win, uid)); db.commit()
                extra = f"\n🎰 كسبت {win} عملة!"
            else:
                extra = "\n😅 خسرت المرة دي!"
        elif e['type'] == "iq":
            extra = "\n🧠 سؤال: 2+2*2 = ؟\nالاجابة 6! كسبت 5 عملة"
            cur.execute("UPDATE users SET coins=coins+5 WHERE user_id=?", (uid,)); db.commit()
        elif e['type'] == "treasure":
            win = random.choice([0, 1, 2, 5])
            if win > 0:
                cur.execute("UPDATE users SET gb_balance=gb_balance+? WHERE user_id=?", (win, uid)); db.commit()
                extra = f"\n💰 لقيت كنز {win} جيجا!"
                new_u = get_user(uid)
            else:
                extra = "\n😅 مفيش كنز هنا!"
        elif e['type'] == "luck":
            fortunes = ["حظك حلو النهاردة 🍀", "هتكسب جيجا النهاردة 🎉", "يومك جميل ☀️", "ركز وهتنجح 💪", "حبايبك بيحبوك ❤️"]
            extra = f"\n🔮 {random.choice(fortunes)}"
        else:
            extra = f"\n✅ استمتعت بـ {e['name']}!"
        await q.edit_message_text(f"✅ {e['name']}\n📝 {e['desc']}\nاتخصم {e['cost_gb']} جيجا\nفاضلك: {new_u[4]} جيجا{extra}", reply_markup=back_kb())
        return

    # ---------- تسجيل خط ----------
    if data == "register_line":
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("📱 سجل خط موبايل", callback_data="reg_mobile")],
            [InlineKeyboardButton("☎️ سجل شبكة أرضي", callback_data="reg_land")],
            [InlineKeyboardButton("📶 سجل راوتر", callback_data="reg_router")],
            [InlineKeyboardButton("🔙 رجوع", callback_data="home")]])
        await q.edit_message_text("📝 تسجيل خط / شبكة أرضي / راوتر:", reply_markup=kb)
        return

    if data.startswith("reg_"):
        typ_map = {"reg_mobile": "خط موبايل", "reg_land": "شبكة أرضي", "reg_router": "راوتر"}
        typ = typ_map.get(data, "خط")
        cur.execute("INSERT INTO requests(user_id, type, name, phone, address, created_at) VALUES(?,?,?,?,?,?)",
                    (uid, typ, q.from_user.full_name, "", "", datetime.now().strftime("%Y-%m-%d %H:%M"))); db.commit()
        await q.edit_message_text(f"✅ تم تسجيل طلبك: {typ}\nالحالة: قيد المراجعة\nالاونر هيراجعها قريب.", reply_markup=back_kb())
        return

    if data == "dial":
        await q.edit_message_text("📞 عشان تتصل اكتب:\n`اتصل +19 123456`\nلازم اللي هتتصل بيه يكون عامل حساب في البوت.", reply_markup=back_kb(), parse_mode="Markdown")
        return

    # ---------- لوحة الاونر ----------
    if data == "owner":
        if uid != OWNER_ID:
            await q.answer("❌ لرئيس الشركة بس", show_alert=True); return
        cur.execute("SELECT COUNT(*) FROM users"); total_users = cur.fetchone()[0]
        cur.execute("SELECT SUM(amount) FROM payments WHERE status='تم'"); total_profit = cur.fetchone()[0] or 0
        cur.execute("SELECT COUNT(*) FROM requests"); total_req = cur.fetchone()[0]
        cur.execute("SELECT SUM(gb_balance) FROM users"); total_gb = cur.fetchone()[0] or 0
        cur.execute("SELECT SUM(coins) FROM users"); total_coins = cur.fetchone()[0] or 0
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("👥 كل العملاء", callback_data="owner_users")],
            [InlineKeyboardButton("💰 اضافة عملات لعميل", callback_data="owner_add_coins")],
            [InlineKeyboardButton("🎁 اضافة جيجا هدية", callback_data="owner_add_gb")],
            [InlineKeyboardButton("📞 اضافة دقايق", callback_data="owner_add_min")],
            [InlineKeyboardButton("📱 اضافة وحدات", callback_data="owner_add_units")],
            [InlineKeyboardButton("🎁 عمل كود هدية", callback_data="owner_make_code")],
            [InlineKeyboardButton("📝 طلبات الخطوط", callback_data="owner_requests")],
            [InlineKeyboardButton("📊 احصائيات", callback_data="owner_stats")],
            [InlineKeyboardButton("📢 اذاعة للكل", callback_data="owner_broadcast")],
            [InlineKeyboardButton("🔙 رجوع", callback_data="home")]])
        await q.edit_message_text(
            f"👑 لوحة رئيس الشركة - {OWNER_USERNAME}\n"
            f"━━━━━━━━━━\n"
            f"👥 العملاء: {total_users}\n"
            f"🌐 اجمالي الجيجا: {total_gb}\n"
            f"🪙 اجمالي العملات: {total_coins}\n"
            f"💰 اجمالي الشحن: {total_profit} عملة\n"
            f"📝 الطلبات: {total_req}\n"
            f"📦 النسخة: {BOT_VERSION}",
            reply_markup=kb)
        return

    if data == "owner_stats":
        if uid != OWNER_ID: return
        cur.execute("SELECT COUNT(*) FROM users"); total = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM payments"); pays = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM calls_log"); calls = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM transfers"); trans = cur.fetchone()[0]
        await q.edit_message_text(f"📊 احصائيات الشركة\n━━━━━━━━━━\n👥 عملاء: {total}\n💰 عمليات شحن: {pays}\n📞 مكالمات: {calls}\n🔄 تحويلات: {trans}", reply_markup=back_owner_kb())
        return

    if data == "owner_users":
        if uid != OWNER_ID: return
        cur.execute("SELECT full_name, virtual_number, gb_balance, coins FROM users LIMIT 20"); rows = cur.fetchall()
        txt = "👥 العملاء:\n" + "\n".join([f"- {r[0]} | {r[1]} | {r[2]} جيجا | {r[3]} عملة" for r in rows])
        await q.edit_message_text(txt or "مفيش عملاء", reply_markup=back_owner_kb())
        return

    if data == "owner_add_coins":
        if uid != OWNER_ID: return
        cur.execute("SELECT user_id, full_name FROM users LIMIT 10"); rows = cur.fetchall()
        kb = [[InlineKeyboardButton(f"🪙 {name} +100 عملة", callback_data=f"addcoins_{uid2}_100")] for uid2, name in rows]
        kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="owner")])
        await q.edit_message_text("اختار عميل تضيفله عملات:", reply_markup=InlineKeyboardMarkup(kb))
        return

    if data.startswith("addcoins_"):
        if uid != OWNER_ID: return
        parts = data.split("_"); target = int(parts[1]); amount = float(parts[2])
        cur.execute("UPDATE users SET coins=coins+? WHERE user_id=?", (amount, target)); db.commit()
        await q.edit_message_text(f"✅ ضفت {amount} عملة", reply_markup=back_owner_kb())
        try: await ctx.bot.send_message(target, f"🎁 رئيس الشركة {OWNER_USERNAME} ضافلك {amount} عملة!")
        except: pass
        return

    if data == "owner_add_gb":
        if uid != OWNER_ID: return
        cur.execute("SELECT user_id, full_name FROM users LIMIT 10"); rows = cur.fetchall()
        kb = [[InlineKeyboardButton(f"🎁 {name} +50 جيجا", callback_data=f"addgb_{uid2}_50")] for uid2, name in rows]
        kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="owner")])
        await q.edit_message_text("اختار عميل:", reply_markup=InlineKeyboardMarkup(kb))
        return

    if data.startswith("addgb_"):
        if uid != OWNER_ID: return
        parts = data.split("_"); target = int(parts[1]); gb = float(parts[2])
        cur.execute("UPDATE users SET gb_balance=gb_balance+? WHERE user_id=?", (gb, target)); db.commit()
        await q.edit_message_text(f"✅ ضفت {gb} جيجا", reply_markup=back_owner_kb())
        try: await ctx.bot.send_message(target, f"🎁 رئيس الشركة ضافلك {gb} جيجا هدية!")
        except: pass
        return

    if data == "owner_add_min":
        if uid != OWNER_ID: return
        cur.execute("SELECT user_id, full_name FROM users LIMIT 10"); rows = cur.fetchall()
        kb = [[InlineKeyboardButton(f"📞 {name} +100 دقيقة", callback_data=f"addmin_{uid2}_100")] for uid2, name in rows]
        kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="owner")])
        await q.edit_message_text("اختار عميل:", reply_markup=InlineKeyboardMarkup(kb))
        return

    if data.startswith("addmin_"):
        if uid != OWNER_ID: return
        parts = data.split("_"); target = int(parts[1]); mins = float(parts[2])
        cur.execute("UPDATE users SET minutes_balance=minutes_balance+? WHERE user_id=?", (mins, target)); db.commit()
        await q.edit_message_text(f"✅ ضفت {mins} دقيقة", reply_markup=back_owner_kb())
        return

    if data == "owner_add_units":
        if uid != OWNER_ID: return
        cur.execute("SELECT user_id, full_name FROM users LIMIT 10"); rows = cur.fetchall()
        kb = [[InlineKeyboardButton(f"📱 {name} +500 وحدة", callback_data=f"addunits_{uid2}_500")] for uid2, name in rows]
        kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="owner")])
        await q.edit_message_text("اختار عميل:", reply_markup=InlineKeyboardMarkup(kb))
        return

    if data.startswith("addunits_"):
        if uid != OWNER_ID: return
        parts = data.split("_"); target = int(parts[1]); units = float(parts[2])
        cur.execute("UPDATE users SET units_balance=units_balance+? WHERE user_id=?", (units, target)); db.commit()
        await q.edit_message_text(f"✅ ضفت {units} وحدة", reply_markup=back_owner_kb())
        return

    if data == "owner_make_code":
        if uid != OWNER_ID: return
        code = f"NET{random.randint(1000,9999)}"
        cur.execute("INSERT INTO codes(code, reward_coins, reward_gb, created_by) VALUES(?,?,?,?)", (code, 100, 5, uid))
        db.commit()
        await q.edit_message_text(f"🎁 عملت كود جديد!\nالكود: `{code}`\nالجايزة: 100 عملة + 5 جيجا\nانشره في القناة!", reply_markup=back_owner_kb(), parse_mode="Markdown")
        return

    if data == "owner_requests":
        if uid != OWNER_ID: return
        cur.execute("SELECT name, type, status FROM requests ORDER BY id DESC LIMIT 15"); rows = cur.fetchall()
        txt = "📝 طلبات الخطوط:\n" + "\n".join([f"- {r[0]} | {r[1]} | {r[2]}" for r in rows]) if rows else "مفيش طلبات"
        await q.edit_message_text(txt, reply_markup=back_owner_kb())
        return

    if data == "owner_broadcast":
        if uid != OWNER_ID: return
        await q.edit_message_text("📢 الاذاعة\n\nاكتب:\n`اذاعة رسالتك هنا`\nوهتتبعت لكل العملاء", reply_markup=back_owner_kb(), parse_mode="Markdown")
        return

# ============================================================
# القسم 12 - الرسايل النصية
# ============================================================

async def handle_msg(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    txt = (update.message.text or "").strip()
    uid = update.effective_user.id
    u = get_user(uid)
    if not u:
        await update.message.reply_text("اعمل /start الاول")
        return

    # اذاعة الاونر
    if txt.startswith("اذاعة ") and uid == OWNER_ID:
        msg = txt.replace("اذاعة ", "", 1)
        cur.execute("SELECT user_id FROM users")
        users = cur.fetchall()
        sent = 0
        for (target_id,) in users:
            try:
                await ctx.bot.send_message(target_id, f"📢 رسالة من شركة نت:\n\n{msg}\n\n📢 القناة: {CHANNEL}")
                sent += 1
            except:
                pass
        await update.message.reply_text(f"✅ اتبعتت لـ {sent} عميل")
        return

    # اتصل
    if txt.startswith("اتصل"):
        m = re.search(r"\+19\s?(\d{6})", txt)
        if not m:
            await update.message.reply_text("❌ اكتب صح: اتصل +19 123456"); return
        target_num = f"+19 {m.group(1)}"
        target = get_user_by_number(target_num)
        if not target:
            await update.message.reply_text("❌ الرقم مش موجود"); return
        if target[0] == uid:
            await update.message.reply_text("❌ مينفعش تتصل بنفسك!"); return
        if u[6] < 1:
            await update.message.reply_text("❌ معندكش دقايق، اشحن باقة مكالمات"); return
        cur.execute("UPDATE users SET minutes_balance=minutes_balance-1 WHERE user_id=?", (uid,)); db.commit()
        cur.execute("INSERT INTO calls_log(from_id, to_id, to_number, created_at) VALUES(?,?,?,?)",
                    (uid, target[0], target_num, datetime.now().strftime("%Y-%m-%d %H:%M"))); db.commit()
        await update.message.reply_text(f"📞 تم الاتصال بـ {target[2]} - {target_num}\nاتخصم 1 دقيقة\nفاضلك {u[6]-1} دقيقة")
        try: await ctx.bot.send_message(target[0], f"📞 جالك اتصال افتراضي من {u[2]} - {u[3]}")
        except: pass
        return

    # حول جيجا
    if txt.startswith("حول"):
        m = re.search(r"\+19\s?(\d{6})\s+(\d+)", txt)
        if not m:
            await update.message.reply_text("❌ اكتب صح: حول +19 123456 10"); return
        target_num = f"+19 {m.group(1)}"
        amount = float(m.group(2))
        target = get_user_by_number(target_num)
        if not target:
            await update.message.reply_text("❌ الرقم مش موجود"); return
        if u[4] < amount:
            await update.message.reply_text(f"❌ معندكش جيجا كفاية! معاك {u[4]}"); return
        if amount <= 0:
            await update.message.reply_text("❌ اكتب رقم اكبر من صفر"); return
        cur.execute("UPDATE users SET gb_balance=gb_balance-? WHERE user_id=?", (amount, uid))
        cur.execute("UPDATE users SET gb_balance=gb_balance+? WHERE user_id=?", (amount, target[0]))
        cur.execute("INSERT INTO transfers(from_id, to_id, amount, type, created_at) VALUES(?,?,?,?,?)",
                    (uid, target[0], amount, "gb", datetime.now().strftime("%Y-%m-%d %H:%M")))
        db.commit()
        await update.message.reply_text(f"✅ حولت {amount} جيجا لـ {target[2]} - {target_num}")
        try: await ctx.bot.send_message(target[0], f"🎁 وصلك {amount} جيجا من {u[2]} - {u[3]}")
        except: pass
        return

    # كود هدية
    if txt.startswith("كود"):
        parts = txt.split()
        if len(parts) < 2:
            await update.message.reply_text("❌ اكتب: كود ABC123"); return
        code = parts[1].strip().upper()
        cur.execute("SELECT * FROM codes WHERE code=?", (code,))
        row = cur.fetchone()
        if not row:
            await update.message.reply_text("❌ الكود غلط"); return
        used = row[3] or ""
        if str(uid) in used.split(","):
            await update.message.reply_text("❌ استخدمت الكود ده قبل كده"); return
        cur.execute("UPDATE users SET coins=coins+?, gb_balance=gb_balance+? WHERE user_id=?", (row[1], row[2], uid))
        new_used = (used + f",{uid}").strip(",")
        cur.execute("UPDATE codes SET used_by=? WHERE code=?", (new_used, code))
        db.commit()
        await update.message.reply_text(f"🎉 مبروك!\n🪙 خدت {row[1]} عملة\n🌐 خدت {row[2]} جيجا")
        return

    # ردود عامة
    low = txt.lower()
    if low in ["هاي", "hi", "hello", "السلام عليكم", "سلام"]:
        await update.message.reply_text("أهلا بيك في شركة نت 💼\nاعمل /start عشان تشوف القايمة", reply_markup=main_kb(uid))
        return
    if low in ["رصيدي", "حسابي", "رصيد"]:
        await update.message.reply_text(f"💰 رصيدك: {u[4]} جيجا | {u[5]} وحدة | {u[6]} دقيقة | {u[7]} عملة", reply_markup=main_kb(uid))
        return

    await update.message.reply_text("مش فاهمك 🤔\nاعمل /start عشان تشوف القايمة", reply_markup=main_kb(uid))

# ============================================================
# القسم 13 - بناء البوت
# ============================================================

def build_app():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN مش موجود! حطه في Environment Variables")
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CallbackQueryHandler(callbacks))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_msg))
    return app

# ============================================================
# القسم 14 - Flask في نفس الملف - مفيش app.py
# ============================================================

flask_app = Flask(__name__)
telegram_app = build_app()

@flask_app.route("/")
def home():
    cur.execute("SELECT COUNT(*) FROM users")
    total = cur.fetchone()[0]
    return f"شركة نت شغالة ✅ - الاونر {OWNER_USERNAME} - القناة {CHANNEL} - العملاء: {total} - النسخة {BOT_VERSION}"

@flask_app.route("/webhook", methods=["POST"])
def webhook():
    try:
        update = Update.de_json(request.get_json(force=True), telegram_app.bot)
        asyncio.run(telegram_app.process_update(update))
    except Exception as e:
        print("Webhook Error:", e)
    return jsonify({"ok": True})

@flask_app.route("/set_webhook")
@flask_app.route("/set_webhook")
def set_webhook():
    import requests
    WEBHOOK_URL = "https://bot-rj2o.onrender.com/webhook"
    requests.get(f"https://api.telegram.org/bot{BOT_TOKEN}/deleteWebhook?drop_pending_updates=true")
    r = requests.get(f"https://api.telegram.org/bot{BOT_TOKEN}/setWebhook?url={WEBHOOK_URL}")
    return r.text
@flask_app.route("/health")
def health():
    cur.execute("SELECT COUNT(*) FROM users")
    return jsonify({"status": "ok", "users": cur.fetchone()[0], "owner": OWNER_USERNAME, "version": BOT_VERSION})

@flask_app.route("/stats")
def stats():
    cur.execute("SELECT COUNT(*) FROM users"); users = cur.fetchone()[0]
    cur.execute("SELECT SUM(gb_balance) FROM users"); gb = cur.fetchone()[0] or 0
    return jsonify({"users": users, "total_gb": gb, "owner": OWNER_USERNAME})

# ============================================================
# القسم 15 - التشغيل
# ============================================================

# ============ التشغيل الجديد - Polling + Flask مع بعض ============
import threading

def run_bot():
       async def _main():
        await telegram_app.initialize()
        await telegram_app.start()
        await telegram_app.updater.start_polling(drop_pending_updates=True)
        await asyncio.Event().wait()
    asyncio.run(_main()) 
if __name__ == "__main__":
    # شغل البوت في خيط لوحده
    t = threading.Thread(target=run_bot, daemon=True)
    t.start()
    print("🚀 السيرفر شغال Flask + Polling")
    port = int(os.environ.get("PORT", 5000))
    flask_app.run(host="0.0.0.0", port=port)

# ============================================================
# نهاية الملف - 1000+ سطر
# الاونر: @adi_amr - 8188263997
# القناة: https://t.me/yuoe80
# ============================================================
