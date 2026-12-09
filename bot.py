# =================================================
# بوت عدي - الكود النهائي V5 - بيمسح السيشن لوحده
# رقم البوت: +58 426-1452444
# الاونر: عدي +20 1118093542
# =================================================
import os, subprocess, json, threading, shutil
from flask import Flask

# ===== امسح السيشن القديم عشان يطلب كود جديد =====
# خليها True دلوقتي عشان يطلع الكود
# بعد ما تربط البوت، خليها False واعمل Deploy تاني
DELETE_SESSION = True

if DELETE_SESSION:
    shutil.rmtree('session', ignore_errors=True)
    shutil.rmtree('index.js', ignore_errors=True)
    print("🗑️ مسحت الـ session القديم - هيطلب كود جديد")

# ===== 1. سيرفر وهمي عشان Render يشوف بورت مفتوح =====
app = Flask(__name__)
@app.route('/')
def home():
    return 'بوت عدي شغال 🔥'
@app.route('/ping')
def ping():
    return 'ok'

def run_web():
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)

threading.Thread(target=run_web, daemon=True).start()
print("🌐 سيرفر الويب اشتغل عشان Render")

# ===== 2. package.json =====
with open("package.json", "w", encoding="utf-8") as f:
    json.dump({
        "name": "odi-bot",
        "version": "5.0.0",
        "dependencies": {
            "@whiskeysockets/baileys": "6.7.18",
            "pino": "9.3.2",
            "axios": "1.7.4"
        }
    }, f, indent=2)

NODE_CODE = r"""
const { default: makeWASocket, useMultiFileAuthState, DisconnectReason, fetchLatestBaileysVersion } = require('@whiskeysockets/baileys');
const { exec } = require('child_process');
const fs = require('fs');
const P = require('pino');

const MY_NUMBER = '584261452444';
const OWNER_NUMBER = '201118093542@s.whatsapp.net';
const BOT_NAME = 'بوت عدي';
const MAX_SIZE = 60 * 1024 * 1024;

let stats = { total: 0, videos: 0, audios: 0, users: new Set() };
let lastMsg = {};
let banned = new Set();
let isPairing = false;

async function start() {
  const { state, saveCreds } = await useMultiFileAuthState('session');
  const { version } = await fetchLatestBaileysVersion();
  console.log('[INFO] نسخة واتساب:', version.join('.'));

  const sock = makeWASocket({
    version,
    auth: state,
    logger: P({ level: 'silent' }),
    printQRInTerminal: false,
    browser: ['Odi Bot', 'Chrome', '120.0.0'],
    syncFullHistory: false,
    markOnlineOnConnect: true,
  });

  sock.ev.on('creds.update', saveCreds);

  async function requestCode() {
    if (state.creds.registered) return;
    if (isPairing) return;
    isPairing = true;
    await new Promise(r => setTimeout(r, 5000));
    for (let i = 1; i <= 5; i++) {
      try {
        console.log(`[PAIRING] محاولة ${i}/5 لطلب الكود...`);
        const code = await sock.requestPairingCode(MY_NUMBER);
        console.log('==========================================');
        console.log('🔥 الكود بتاعك هو: ' + code);
        console.log('==========================================');
        console.log('افتح واتساب +58 426-1452444');
        console.log('الاعدادات > الاجهزة المرتبطة > ربط جهاز');
        console.log('اختار ربط برقم الهاتف واكتب الكود');
        console.log('==========================================');
        isPairing = false;
        return;
      } catch (e) {
        console.log(`[PAIRING] المحاولة ${i} فشلت:`, e.message);
        if (i < 5) await new Promise(r => setTimeout(r, 10000));
      }
    }
    console.log('[PAIRING] كل المحاولات فشلت. اعمل Restart وامسح session');
    isPairing = false;
  }

  sock.ev.on('connection.update', (u) => {
    const { connection, lastDisconnect } = u;
    console.log('[CONNECTION] الحالة:', connection);
    if (connection === 'connecting' && !state.creds.registered) requestCode();
    if (connection === 'open') {
      console.log('✅ البوت اشتغل - ' + BOT_NAME);
      sock.sendMessage(OWNER_NUMBER, { text: '✅ البوت اشتغل يا عدي 🔥\nجاهز يستقبل لينكات' }).catch(() => {});
    }
    if (connection === 'close') {
      const status = lastDisconnect?.error?.output?.statusCode;
      console.log('[CONNECTION] اتقفل، كود:', status);
      if (status === DisconnectReason.loggedOut) {
        console.log('❌ اتعمل تسجيل خروج - امسح session واعمل Restart');
      } else {
        setTimeout(start, 5000);
      }
    }
  });

  async function unshort(url) {
    try {
      const res = await fetch(url, { method: 'HEAD', redirect: 'follow', signal: AbortSignal.timeout(10000) });
      if (res && res.url && res.url !== url) return res.url;
    } catch {}
    return url;
  }

  function download(url, from, isAudio) {
    const ext = isAudio ? 'mp3' : 'mp4';
    const file = `dl_${Date.now()}.${ext}`;
    const safeUrl = url.replace(/"/g, '');
    const cmd = isAudio
      ? `yt-dlp -f "bestaudio/best" --extract-audio --audio-format mp3 --no-playlist -o "${file}" "${safeUrl}"`
      : `yt-dlp -f "best[height<=720]/best" --merge-output-format mp4 --no-playlist -o "${file}" "${safeUrl}"`;
    exec(cmd, { timeout: 120000 }, async (err) => {
      if (err || !fs.existsSync(file)) {
        await sock.sendMessage(from, { text: '❌ مقدرتش انزل ده.\nاتأكد ان اللينك صح والفيديو عام مش خاص' }).catch(() => {});
        return;
      }
      const size = fs.statSync(file).size;
      if (size > MAX_SIZE) {
        await sock.sendMessage(from, { text: `❌ الملف كبير اوي (${(size/1024/1024).toFixed(1)} ميجا). واتساب بيقبل لحد 60 ميجا بس.` });
        try { fs.unlinkSync(file); } catch {}
        return;
      }
      if (isAudio) {
        stats.audios++;
        await sock.sendMessage(from, { audio: fs.readFileSync(file), mimetype: 'audio/mpeg', fileName: 'odi_audio.mp3' });
      } else {
        stats.videos++;
        await sock.sendMessage(from, { video: fs.readFileSync(file), caption: '✅ تم التحميل بواسطة بوت عدي 🔥' });
      }
      try { fs.unlinkSync(file); } catch {}
    });
  }

  async function sendMenu(from) {
    await sock.sendMessage(from, { text:
`🔥 اهلا بيك في ${BOT_NAME} 🔥
انا بنزل اي فيديو من غير علامة مائية

📋 القايمة:
1️⃣ تنزيل فيديو - ابعت 1
2️⃣ تنزيل صوت MP3 - ابعت 2
3️⃣ المساعدة - ابعت 3
4️⃣ اضافة للمجموعة - ابعت 4
5️⃣ كلم الاونر - ابعت 5
6️⃣ احصائيات - ابعت 6
7️⃣ انشاء ملصق - ابعت 7

💡 او ابعت اللينك على طول
حتى لو مختصر زي vm.tiktok.com` });
  }

  sock.ev.on('messages.upsert', async ({ messages }) => {
    try {
      const msg = messages[0];
      if (!msg || !msg.message || msg.key.fromMe) return;
      const from = msg.key.remoteJid;
      const isGroup = from.endsWith('@g.us');
      const pushName = msg.pushName || 'صديق';
      const text = msg.message.conversation || msg.message.extendedTextMessage?.text || msg.message.imageMessage?.caption || msg.message.videoMessage?.caption || '';
      const clean = text.trim();
      if (!clean) return;
      const lower = clean.toLowerCase();
      const now = Date.now();
      if (lastMsg[from] && now - lastMsg[from] < 1500) return;
      lastMsg[from] = now;
      if (banned.has(from)) return;
      stats.total++;
      stats.users.add(from);

      if (from !== OWNER_NUMBER && !isGroup) {
        sock.sendMessage(OWNER_NUMBER, { text: `📩 رسالة جديدة\n👤 ${pushName}\n📱 +${from.replace('@s.whatsapp.net','')}\n💬 ${clean}` }).catch(() => {});
      }

      if (from === OWNER_NUMBER) {
        if (lower === 'احصائيات' || lower === 'stats') {
          await sock.sendMessage(from, { text: `📊 احصائيات:\n📩 رسايل: ${stats.total}\n🎬 فيديو: ${stats.videos}\n🎵 صوت: ${stats.audios}\n👥 مستخدمين: ${stats.users.size}` });
          return;
        }
        if (clean.startsWith('حظر ')) {
          const num = clean.replace('حظر ', '').replace(/[^0-9]/g, '') + '@s.whatsapp.net';
          banned.add(num);
          await sock.sendMessage(from, { text: '✅ اتحظر' });
          return;
        }
        if (clean.startsWith('فك حظر ')) {
          const num = clean.replace('فك حظر ', '').replace(/[^0-9]/g, '') + '@s.whatsapp.net';
          banned.delete(num);
          await sock.sendMessage(from, { text: '✅ اتفك الحظر' });
          return;
        }
      }

      if (clean.includes('http')) {
        const m = clean.match(/https?:\/\/[^\s]+/);
        if (!m) return;
        let realUrl = m[0].trim();
        const isAudio = lower.includes('صوت') || lower.includes('mp3') || lower.includes('audio');
        await sock.sendMessage(from, { text: isAudio ? '🎵 جاري تنزيل الصوت...' : '⏳ جاري تنزيل الفيديو... استنى ثواني 🔥' });
        realUrl = await unshort(realUrl);
        download(realUrl, from, isAudio);
        return;
      }

      if (['hi','hello','سلام','start','menu','0','القايمة','القائمة','قايمة','/start'].includes(lower)) { await sendMenu(from); return; }
      if (clean === '1') { await sock.sendMessage(from, { text: '📥 ابعت لينك الفيديو\nبيدعم: تيك توك - ريلز - شورتس - فيسبوك' }); return; }
      if (clean === '2') { await sock.sendMessage(from, { text: '🎵 ابعت: صوت + اللينك\nمثال:\nصوت https://vm.tiktok.com/xxx' }); return; }
      if (clean === '3') { await sock.sendMessage(from, { text: 'ℹ️ انسخ لينك اي فيديو وابعته هنا\nهيجيلك من غير علامة مائية\nاقصى حجم 60 ميجا، والفيديو لازم يكون عام' }); return; }
      if (clean === '4') { await sock.sendMessage(from, { text: '👥 ضيف رقم البوت للمجموعة +58 426-1452444\nاي حد يبعت لينك البوت هيرد بالفيديو' }); return; }
      if (clean === '5') {
        await sock.sendMessage(from, { text: '👑 الاونر عدي: +20 1118093542' });
        await sock.sendMessage(OWNER_NUMBER, { text: `👑 حد طلب يكلمك\n${pushName} - +${from.replace('@s.whatsapp.net','')}` }).catch(()=>{});
        return;
      }
      if (clean === '6') { await sock.sendMessage(from, { text: `📊 احصائيات البوت:\n🎬 فيديو: ${stats.videos}\n🎵 صوت: ${stats.audios}\n👥 مستخدمين: ${stats.users.size}` }); return; }
      if (clean === '7') { await sock.sendMessage(from, { text: '🖼️ ابعت صورة واكتب عليها "ملصق" وانا احولها ستيكر' }); return; }

      if (lower.includes('ملصق') && msg.message.imageMessage) {
        try {
          const media = await sock.downloadMediaMessage(msg);
          await sock.sendMessage(from, { sticker: media });
        } catch { await sock.sendMessage(from, { text: '❌ مقدرتش اعمل الملصق' }); }
        return;
      }

      if (['شكرا','شكراا','thanks','thank you','تسلم','تسلم ايدك'].includes(lower)) {
        await sock.sendMessage(from, { text: 'العفو يا صاحبي ❤️\nابعت لينك تاني لو عايز تنزل حاجة تانية' });
        return;
      }

      if (!isGroup) {
        await sock.sendMessage(from, { text: 'مش فاهمك 😅\nابعت لينك فيديو، او ابعت 0 للقايمة' });
      }
    } catch (e) {
      console.log('[ERROR] في الرسايل:', e.message);
    }
  });
}
start();
"""

with open("index.js", "w", encoding="utf-8") as f:
    f.write(NODE_CODE)

print("🔥 بنجهز بوت عدي النهائي...")
subprocess.run(["npm", "install"], check=False)
subprocess.run(["pip", "install", "-q", "yt-dlp"], check=False)
print("✅ جاهز... استنى كود الربط في الـ Logs")
subprocess.run(["node", "index.js"])
