import os
import re
import json
import time
import hmac
import hashlib
import sqlite3
import logging
import threading
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import parse_qsl
from contextlib import contextmanager

import requests
import telebot
from telebot import types
from flask import Flask, request, jsonify, render_template_string

# ================= CONFIG =================

TOKEN = os.getenv("TOKEN", "").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b").strip()
OWNER_ID = int(os.getenv("OWNER_ID", "8188263997"))
APP_URL = os.getenv(
    "APP_URL", os.getenv("RENDER_EXTERNAL_URL", "")
).strip().rstrip("/")
PORT = int(os.getenv("PORT", "10000"))

VERSION = "4.0.0-free"

if not TOKEN:
    raise RuntimeError("Add TOKEN in Render Environment Variables.")

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("odai")

# ================= DATABASE =================

def choose_db():
    paths = [
        os.getenv("DB_PATH", ""),
        "/var/data/odai_ai.db",
        "/tmp/odai_ai.db",
        "./odai_ai.db",
    ]
    for raw in paths:
        if not raw:
            continue
        try:
            p = Path(raw).expanduser()
            p.parent.mkdir(parents=True, exist_ok=True)
            test = p.parent / ".odai_test"
            test.write_text("ok", encoding="utf-8")
            test.unlink(missing_ok=True)
            return str(p)
        except Exception as e:
            log.warning("DB path unavailable %s: %s", raw, e)
    raise RuntimeError("No writable database path.")

DB_PATH = choose_db()
DB_LOCK = threading.RLock()

@contextmanager
def database():
    with DB_LOCK:
        con = sqlite3.connect(DB_PATH, timeout=30)
        con.row_factory = sqlite3.Row
        try:
            con.execute("PRAGMA busy_timeout=30000")
            con.execute("PRAGMA journal_mode=WAL")
            yield con
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()

def now():
    return datetime.now(timezone.utc).isoformat()

def init_db():
    with database() as con:
        con.execute("""
        CREATE TABLE IF NOT EXISTS users(
            user_id INTEGER PRIMARY KEY,
            username TEXT DEFAULT '',
            first_name TEXT DEFAULT '',
            created_at TEXT
        )""")
        con.execute("""
        CREATE TABLE IF NOT EXISTS messages(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            role TEXT,
            content TEXT,
            created_at TEXT
        )""")
        con.execute("""
        CREATE TABLE IF NOT EXISTS games(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            title TEXT,
            html TEXT,
            created_at TEXT,
            updated_at TEXT
        )""")
        con.execute("""
        CREATE TABLE IF NOT EXISTS blocked(
            user_id INTEGER PRIMARY KEY,
            reason TEXT DEFAULT ''
        )""")

def register(user):
    with database() as con:
        con.execute("""
        INSERT INTO users(user_id,username,first_name,created_at)
        VALUES(?,?,?,?)
        ON CONFLICT(user_id) DO UPDATE SET
        username=excluded.username,
        first_name=excluded.first_name
        """, (
            user.id, user.username or "",
            user.first_name or "", now()
        ))

def is_blocked(uid):
    with database() as con:
        return con.execute(
            "SELECT 1 FROM blocked WHERE user_id=?", (uid,)
        ).fetchone() is not None

def save_message(uid, role, content):
    with database() as con:
        con.execute("""
        INSERT INTO messages(user_id,role,content,created_at)
        VALUES(?,?,?,?)
        """, (uid, role, content[:10000], now()))
        con.execute("""
        DELETE FROM messages WHERE user_id=?
        AND id NOT IN (
            SELECT id FROM messages WHERE user_id=?
            ORDER BY id DESC LIMIT 30
        )
        """, (uid, uid))

def history(uid):
    with database() as con:
        rows = con.execute("""
        SELECT role,content FROM messages
        WHERE user_id=? ORDER BY id DESC LIMIT 16
        """, (uid,)).fetchall()
    return [{"role": r["role"], "content": r["content"]}
            for r in reversed(rows)]

def clear_history(uid):
    with database() as con:
        con.execute("DELETE FROM messages WHERE user_id=?", (uid,))

# ================= AI =================

def groq(messages, max_tokens=1800, temperature=0.6):
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY مش مضبوط في Render.")

    r = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": GROQ_MODEL,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        },
        timeout=(15, 100),
    )
    if r.status_code >= 400:
        raise RuntimeError(
            f"Groq API {r.status_code}: {r.text[:300]}"
        )
    return r.json()["choices"][0]["message"]["content"].strip()

SYSTEM = (
    "أنت ODAI AI، مساعد مصري ذكي. "
    "تحدث بالعربية المصرية عند ملاءمة ذلك. "
    "كن واضحًا وصادقًا ولا تدّع تنفيذ شيء لم تنفذه."
)

def ask(uid, prompt):
    return groq(
        [{"role": "system", "content": SYSTEM}]
        + history(uid)
        + [{"role": "user", "content": prompt}]
    )

# ================= TELEGRAM =================

bot = telebot.TeleBot(TOKEN, threaded=True, num_threads=8)
app = Flask(__name__)

def keyboard(uid):
    k = types.ReplyKeyboardMarkup(resize_keyboard=True)
    k.row("💬 محادثة جديدة", "🎮 استوديو الألعاب")
    k.row("📚 محادثاتي", "🧹 مسح المحادثة")
    k.row("ℹ️ المساعدة", "🤖 عن ODAI")
    if uid == OWNER_ID:
        k.row("👑 لوحة المالك")
    return k

def send_studio(chat_id):
    if not APP_URL:
        bot.send_message(
            chat_id,
            "ضيف APP_URL في Render برابط الخدمة HTTPS الأول."
        )
        return
    k = types.InlineKeyboardMarkup()
    k.add(types.InlineKeyboardButton(
        "🎮 افتح استوديو الألعاب",
        web_app=types.WebAppInfo(url=APP_URL + "/games")
    ))
    bot.send_message(
        chat_id,
        "🎮 استوديو ODAI\nأنشئ لعبتك وجربها وعدّلها واحفظها.",
        reply_markup=k
    )

def owner_panel(chat_id):
    with database() as con:
        users = con.execute("SELECT COUNT(*) n FROM users").fetchone()["n"]
        msgs = con.execute("SELECT COUNT(*) n FROM messages").fetchone()["n"]
        games = con.execute("SELECT COUNT(*) n FROM games").fetchone()["n"]
        blocked = con.execute("SELECT COUNT(*) n FROM blocked").fetchone()["n"]
    bot.send_message(
        chat_id,
        f"👑 لوحة المالك\n\n"
        f"👥 المستخدمون: {users}\n"
        f"💬 الرسائل المحفوظة: {msgs}\n"
        f"🎮 الألعاب: {games}\n"
        f"🚫 المحظورون: {blocked}\n"
        f"🗄️ قاعدة البيانات: {DB_PATH}\n"
        f"⚙️ الإصدار: {VERSION}"
    )

@bot.message_handler(commands=["start", "help"])
def start(m):
    register(m.from_user)
    bot.send_message(
        m.chat.id,
        "أهلاً بيك في ODAI AI 🤖\n\n"
        "💬 اسألني أي سؤال.\n"
        "🎮 أنشئ ألعاب وجربها وعدّلها.\n"
        "📚 محادثاتك بتتحفظ.\n"
        "🆓 مجاني بالكامل بدون اشتراكات.",
        reply_markup=keyboard(m.from_user.id)
    )

@bot.message_handler(commands=["clear"])
def clear_cmd(m):
    clear_history(m.from_user.id)
    bot.send_message(m.chat.id, "تم مسح المحادثة.")

@bot.message_handler(commands=["owner"])
def owner_cmd(m):
    if m.from_user.id == OWNER_ID:
        owner_panel(m.chat.id)

@bot.message_handler(commands=["block"])
def block_cmd(m):
    if m.from_user.id != OWNER_ID:
        return
    parts = m.text.split(maxsplit=2)
    if len(parts) < 2 or not parts[1].isdigit():
        bot.reply_to(m, "استخدم: /block USER_ID سبب اختياري")
        return
    uid = int(parts[1])
    reason = parts[2] if len(parts) > 2 else ""
    with database() as con:
        con.execute(
            "INSERT OR REPLACE INTO blocked(user_id,reason) VALUES(?,?)",
            (uid, reason)
        )
    bot.reply_to(m, "تم حظر المستخدم.")

@bot.message_handler(commands=["unblock"])
def unblock_cmd(m):
    if m.from_user.id != OWNER_ID:
        return
    parts = m.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        bot.reply_to(m, "استخدم: /unblock USER_ID")
        return
    with database() as con:
        con.execute("DELETE FROM blocked WHERE user_id=?", (int(parts[1]),))
    bot.reply_to(m, "تم رفع الحظر.")

@bot.message_handler(content_types=["text"])
def text_handler(m):
    uid = m.from_user.id
    txt = (m.text or "").strip()
    register(m.from_user)

    if is_blocked(uid):
        bot.reply_to(m, "حسابك غير متاح حاليًا.")
        return

    if txt == "👑 لوحة المالك":
        if uid == OWNER_ID:
            owner_panel(m.chat.id)
        return
    if txt == "🎮 استوديو الألعاب":
        send_studio(m.chat.id)
        return
    if txt == "🧹 مسح المحادثة":
        clear_history(uid)
        bot.reply_to(m, "اتمسحت المحادثة.")
        return
    if txt == "📚 محادثاتي":
        h = history(uid)
        if not h:
            bot.reply_to(m, "مفيش محادثات محفوظة لسه.")
        else:
            lines = []
            for x in h[-8:]:
                label = "أنت" if x["role"] == "user" else "ODAI"
                lines.append(f"{label}: {x['content'][:350]}")
            bot.send_message(m.chat.id, "\n\n".join(lines)[:3900])
        return
    if txt == "💬 محادثة جديدة":
        bot.reply_to(m, "ابعت سؤالك الجديد 👇")
        return
    if txt == "ℹ️ المساعدة":
        bot.reply_to(
            m, "ابعت سؤالك مباشرة.\n"
            "لإنشاء أو تعديل الألعاب افتح 🎮 استوديو الألعاب."
        )
        return
    if txt == "🤖 عن ODAI":
        bot.reply_to(m, f"ODAI AI {VERSION}\nمجاني بالكامل.")
        return
    if txt.startswith("/"):
        bot.reply_to(m, "الأمر غير معروف. اكتب /start.")
        return
    if len(txt) > 6000:
        bot.reply_to(m, "الرسالة طويلة؛ اختصرها شوية.")
        return

    wait = bot.send_message(m.chat.id, "⏳ بفكر في إجابتك...")
    try:
        answer = ask(uid, txt)
        save_message(uid, "user", txt)
        save_message(uid, "assistant", answer)
        bot.edit_message_text(
            answer[:4000], m.chat.id, wait.message_id
        )
    except Exception as e:
        log.exception("AI error")
        msg = "حصل خطأ في الاتصال بالذكاء الاصطناعي. جرّب بعد شوية."
        if uid == OWNER_ID:
            msg += "\n\n" + str(e)[:500]
        try:
            bot.edit_message_text(msg, m.chat.id, wait.message_id)
        except Exception:
            bot.send_message(m.chat.id, msg)

# ================= MINI APP AUTH =================

def verify_init_data(init_data):
    if not init_data:
        return None
    try:
        values = dict(parse_qsl(init_data, keep_blank_values=True))
        received = values.pop("hash", None)
        if not received:
            return None

        check = "\n".join(
            f"{k}={v}" for k, v in sorted(values.items())
        )
        secret = hmac.new(
            b"WebAppData", TOKEN.encode(), hashlib.sha256
        ).digest()
        calculated = hmac.new(
            secret, check.encode(), hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(calculated, received):
            return None

        auth_date = int(values.get("auth_date", "0"))
        current = int(time.time())
        if current - auth_date > 86400 or auth_date > current + 60:
            return None

        user = json.loads(values.get("user", "{}"))
        uid = int(user.get("id", 0))
        return uid or None
    except Exception:
        return None

def api_auth():
    data = request.get_json(silent=True) or {}
    uid = verify_init_data(data.get("initData", ""))
    if uid and is_blocked(uid):
        return None, data
    return uid, data

# ================= GAME STUDIO UI =================

PAGE = r"""
<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<title>ODAI Game Studio</title>
<style>
*{box-sizing:border-box}
body{margin:0;padding:15px;background:#0b1020;color:#f5f6ff;font-family:Arial}
main{max-width:850px;margin:auto}
header,.box{background:#171f36;border:1px solid #303d60;border-radius:17px;padding:16px;margin-bottom:13px}
header{background:linear-gradient(130deg,#293b78,#582a77)}
h2{margin:0 0 8px}
p{line-height:1.6;color:#d4dbf4}
input,textarea{width:100%;padding:13px;border-radius:11px;border:1px solid #405078;background:#0e172b;color:white;margin:7px 0;font-size:16px}
textarea{min-height:105px}
button{padding:12px 15px;border:0;border-radius:11px;background:#6b5cff;color:white;font-weight:bold;margin:4px;cursor:pointer}
button.alt{background:#304365}
button.red{background:#9b3850}
button:disabled{opacity:.5}
iframe{width:100%;height:430px;background:white;border:0;border-radius:12px}
.muted{color:#aab6d4;font-size:13px}
#status{color:#a9edc1;min-height:24px}
.game{padding:10px;border-bottom:1px solid #33415f}
</style>
</head>
<body>
<main>
<header>
<h2>🎮 ODAI Game Studio</h2>
<p>أنشئ لعبتك، جرّبها، وبعدها اطلب تعديلات عليها بالعربي.</p>
</header>

<section class="box">
<h3>✨ إنشاء لعبة جديدة</h3>
<input id="title" maxlength="55" placeholder="اسم اللعبة">
<textarea id="prompt" maxlength="1200" placeholder="اوصف لعبتك بالتفصيل: طريقة اللعب، الألوان، المراحل، الشخصيات..."></textarea>
<button id="generate">إنشاء اللعبة</button>
</section>

<section class="box">
<h3>🛠️ تعديل اللعبة الحالية</h3>
<p class="muted">مثال: ضيف مرحلة جديدة، غيّر شكل اللاعب، زوّد صعوبة اللعبة، أصلح زر البداية.</p>
<textarea id="editPrompt" maxlength="900" placeholder="اكتب التعديل المطلوب..."></textarea>
<button id="edit">نفّذ التعديل</button>
</section>

<section class="box">
<h3>🕹️ تجربة اللعبة</h3>
<iframe id="preview" sandbox="allow-scripts" title="معاينة اللعبة"></iframe>
<button class="alt" id="refresh">إعادة تشغيل اللعبة</button>
<button id="save">حفظ اللعبة</button>
<div id="status"></div>
</section>

<section class="box">
<h3>📚 ألعابي المحفوظة</h3>
<div id="games">تحميل...</div>
</section>
</main>

<script>
const tg=window.Telegram?.WebApp;
tg?.ready();tg?.expand();

let currentHtml="";
let currentTitle="لعبتي";
let currentId=null;

const $=id=>document.getElementById(id);
const status=(s)=>$("status").textContent=s;

async function api(path,body={}){
 const r=await fetch(path,{
  method:"POST",
  headers:{"Content-Type":"application/json"},
  body:JSON.stringify({...body,initData:tg?.initData||""})
 });
 const d=await r.json();
 if(!r.ok)throw new Error(d.error||"حصل خطأ");
 return d;
}

function preview(html){
 currentHtml=html;
 $("preview").srcdoc=html;
}

$("generate").onclick=async()=>{
 const prompt=$("prompt").value.trim();
 if(prompt.length<8){status("اكتب وصف اللعبة الأول.");return}
 $("generate").disabled=true;
 status("⏳ جاري إنشاء اللعبة...");
 try{
  const d=await api("/api/games/generate",{
   title:$("title").value.trim(),
   prompt
  });
  currentTitle=d.title;
  currentId=null;
  preview(d.html);
  status("✅ اللعبة جاهزة للتجربة.");
 }catch(e){status("⚠️ "+e.message)}
 finally{$("generate").disabled=false}
};

$("edit").onclick=async()=>{
 const instruction=$("editPrompt").value.trim();
 if(!currentHtml){status("أنشئ لعبة أو افتح لعبة محفوظة الأول.");return}
 if(instruction.length<3){status("اكتب التعديل المطلوب.");return}
 $("edit").disabled=true;
 status("🛠️ جاري تعديل اللعبة...");
 try{
  const d=await api("/api/games/edit",{
   html:currentHtml,
   title:currentTitle,
   instruction
  });
  preview(d.html);
  currentId=null;
  status("✅ تم التعديل. جرّب اللعبة واحفظ النسخة الجديدة.");
 }catch(e){status("⚠️ "+e.message)}
 finally{$("edit").disabled=false}
};

$("refresh").onclick=()=>{
 if(currentHtml)preview(currentHtml);
};

$("save").onclick=async()=>{
 if(!currentHtml){status("مفيش لعبة للحفظ.");return}
 try{
  const d=await api("/api/games/save",{
   id:currentId,
   title:currentTitle,
   html:currentHtml
  });
  currentId=d.id;
  status("💾 تم حفظ اللعبة.");
  loadGames();
 }catch(e){status("⚠️ "+e.message)}
};

async function loadGames(){
 const box=$("games");
 try{
  const d=await api("/api/games/list");
  box.innerHTML="";
  if(!d.games.length){box.textContent="لسه مفيش ألعاب محفوظة.";return}
  d.games.forEach(g=>{
   const row=document.createElement("div");
   row.className="game";
   const name=document.createElement("b");
   name.textContent=g.title;
   const open=document.createElement("button");
   open.className="alt";open.textContent="فتح";
   open.onclick=async()=>{
    try{
     const x=await api("/api/games/get",{id:g.id});
     currentId=x.id;currentTitle=x.title;preview(x.html);
     status("تم فتح اللعبة. اكتب تعديلك لو عايز تطورها.");
    }catch(e){status(e.message)}
   };
   const del=document.createElement("button");
   del.className="red";del.textContent="حذف";
   del.onclick=async()=>{
    if(!confirm("متأكد إنك عايز تحذف اللعبة؟"))return;
    try{await api("/api/games/delete",{id:g.id});loadGames()}
    catch(e){status(e.message)}
   };
   row.append(name,open,del);box.append(row);
  });
 }catch(e){box.textContent=e.message}
}
loadGames();
</script>
</body>
</html>
"""

@app.get("/")
def home():
    return "ODAI AI is running", 200

@app.get("/health")
def health():
    try:
        with database() as con:
            con.execute("SELECT 1")
        return jsonify(status="ok", database="ok", version=VERSION)
    except Exception as e:
        return jsonify(status="error", error=str(e)[:200]), 500

@app.get("/version")
def version():
    return jsonify(version=VERSION, model=GROQ_MODEL)

@app.get("/games")
def games_page():
    return render_template_string(PAGE)

# ================= GAME GENERATION =================

GAME_SYSTEM = """
You are a professional HTML5 game developer.
Return ONLY complete HTML code, no markdown fences.
Create a polished, playable, mobile-friendly game.
Use inline CSS and JavaScript only.
Do not use external libraries, URLs, network requests, fetch,
tracking, login forms, credential collection, or redirects.
Include instructions, clear controls, scoring where appropriate,
and a restart button. Keep the full HTML below 22000 characters.
"""

def clean_html(raw):
    raw = raw.strip()
    raw = re.sub(r"^```(?:html)?\s*", "", raw, flags=re.I)
    raw = re.sub(r"\s*```$", "", raw)
    if "<html" not in raw.lower() and "<!doctype" not in raw.lower():
        raw = "<!doctype html><html><head><meta charset='utf-8'></head><body>" + raw + "</body></html>"
    if len(raw) > 22000:
        raise ValueError("كود اللعبة كبير جدًا. قلل تفاصيل الطلب.")
    return raw

@app.post("/api/games/generate")
def game_generate():
    uid, data = api_auth()
    if not uid:
        return jsonify(error="افتح الاستوديو من زر تيليجرام."), 401

    prompt = str(data.get("prompt", "")).strip()[:1200]
    title = str(data.get("title", "")).strip()[:55] or "لعبتي"
    if len(prompt) < 8:
        return jsonify(error="وصف اللعبة قصير جدًا."), 400

    try:
        raw = groq([
            {"role": "system", "content": GAME_SYSTEM},
            {"role": "user", "content": f"Game name: {title}\nGame idea: {prompt}\nBuild the complete game."}
        ], max_tokens=6000, temperature=0.45)
        return jsonify(title=title, html=clean_html(raw))
    except Exception as e:
        log.exception("Game generation failed")
        return jsonify(error=str(e)[:350]), 502

@app.post("/api/games/edit")
def game_edit():
    uid, data = api_auth()
    if not uid:
        return jsonify(error="جلسة تيليجرام غير صالحة."), 401

    old_html = str(data.get("html", ""))
    instruction = str(data.get("instruction", "")).strip()[:900]
    title = str(data.get("title", "لعبتي"))[:55]

    if not old_html or len(old_html) > 22000:
        return jsonify(error="افتح لعبة صالحة الأول."), 400
    if len(instruction) < 3:
        return jsonify(error="اكتب التعديل المطلوب."), 400

    try:
        raw = groq([
            {"role": "system", "content": GAME_SYSTEM + "\nModify the supplied existing game. Preserve working features unless asked to change them. Return the entire updated HTML document."},
            {"role": "user", "content": (
                f"Game title: {title}\n"
                f"Requested changes: {instruction}\n\n"
                f"Current HTML:\n{old_html}"
            )}
        ], max_tokens=6500, temperature=0.35)
        return jsonify(html=clean_html(raw))
    except Exception as e:
        log.exception("Game edit failed")
        return jsonify(error=str(e)[:350]), 502

# ================= GAME STORAGE =================

@app.post("/api/games/save")
def game_save():
    uid, data = api_auth()
    if not uid:
        return jsonify(error="جلسة غير صالحة."), 401

    title = str(data.get("title", "لعبتي"))[:55] or "لعبتي"
    html = str(data.get("html", ""))
    if not html or len(html) > 22000:
        return jsonify(error="محتوى اللعبة غير صالح."), 400

    game_id = data.get("id")
    with database() as con:
        if game_id:
            try:
                game_id = int(game_id)
            except Exception:
                return jsonify(error="رقم اللعبة غير صحيح."), 400
            cur = con.execute("""
                UPDATE games SET title=?,html=?,updated_at=?
                WHERE id=? AND user_id=?
            """, (title, html, now(), game_id, uid))
            if cur.rowcount:
                return jsonify(ok=True, id=game_id)
        cur = con.execute("""
            INSERT INTO games(user_id,title,html,created_at,updated_at)
            VALUES(?,?,?,?,?)
        """, (uid, title, html, now(), now()))
        return jsonify(ok=True, id=cur.lastrowid)

@app.post("/api/games/list")
def game_list():
    uid, _ = api_auth()
    if not uid:
        return jsonify(error="جلسة غير صالحة."), 401
    with database() as con:
        rows = con.execute("""
            SELECT id,title,updated_at FROM games
            WHERE user_id=? ORDER BY id DESC LIMIT 50
        """, (uid,)).fetchall()
    return jsonify(games=[dict(r) for r in rows])

@app.post("/api/games/get")
def game_get():
    uid, data = api_auth()
    if not uid:
        return jsonify(error="جلسة غير صالحة."), 401
    try:
        gid = int(data.get("id"))
    except Exception:
        return jsonify(error="رقم اللعبة غير صحيح."), 400
    with database() as con:
        row = con.execute("""
            SELECT id,title,html FROM games
            WHERE id=? AND user_id=?
        """, (gid, uid)).fetchone()
    if not row:
        return jsonify(error="اللعبة غير موجودة."), 404
    return jsonify(dict(row))

@app.post("/api/games/delete")
def game_delete():
    uid, data = api_auth()
    if not uid:
        return jsonify(error="جلسة غير صالحة."), 401
    try:
        gid = int(data.get("id"))
    except Exception:
        return jsonify(error="رقم اللعبة غير صحيح."), 400
    with database() as con:
        cur = con.execute(
            "DELETE FROM games WHERE id=? AND user_id=?", (gid, uid)
        )
    return jsonify(ok=cur.rowcount > 0)

# ================= START =================

def run_flask():
    app.run(host="0.0.0.0", port=PORT, threaded=True, use_reloader=False)

def run_bot():
    while True:
        try:
            bot.remove_webhook()
            bot.infinity_polling(
                timeout=30,
                long_polling_timeout=30,
                skip_pending=True
            )
        except Exception:
            log.exception("Telegram polling error")
            time.sleep(5)

if __name__ == "__main__":
    init_db()
    threading.Thread(target=run_flask, daemon=True).start()
    log.info("ODAI AI %s started. DB=%s", VERSION, DB_PATH)
    run_bot()
