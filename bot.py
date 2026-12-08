# =================================================
# بوت عدي PRO MAX - النسخة الكاملة
# ربط بكود + تنزيل فيديو + صوت + صور + احصائيات
# رقم البوت: +58 426-1452444
# الاونر: عدي +20 1118093542
# =================================================
import os, subprocess, json

# بيعمل package.json لوحده - مش محتاج تعمله
with open("package.json", "w") as f:
    json.dump({
        "name": "odi-bot",
        "version": "2.0.0",
        "dependencies": {
            "@whiskeysockets/baileys": "^6.7.18",
            "pino": "^9.3.2",
            "axios": "^1.7.0"
        }
    }, f)

NODE_CODE = r"""
const { default: makeWASocket, useMultiFileAuthState, DisconnectReason, fetchLatestBaileysVersion } = require('@whiskeysockets/baileys');
const { exec } = require('child_process');
const fs = require('fs');
const P = require('pino');
const axios = require('axios');

// ============ الاعدادات ============
const MY_NUMBER = '584261452444'; // رقم البوت
const OWNER_NUMBER = '201118093542@s.whatsapp.net'; // عدي
const BOT_NAME = 'بوت عدي';
const MAX_SIZE = 60 * 1024 * 1024; // 60 ميجا
// ===================================

// ذاكرة بسيطة - احصائيات و سبام
let stats = { total: 0, videos: 0, users: new Set() };
let lastMsg = {}; // منع السبام
let banned = new Set();

async function start() {
  const { state, saveCreds } = await useMultiFileAuthState('session');
  const { version } = await fetchLatestBaileysVersion();

  const sock = makeWASocket({
    version,
    auth: state,
    logger: P({ level: 'silent' }),
    printQRInTerminal: false,
    browser: ['Odi Bot', 'Chrome', '2.0'],
    syncFullHistory: false,
    markOnlineOnConnect: true,
    generateHighQualityLinkPreview: true,
  });

  // ===== كود الربط =====
  if (!state.creds.registered) {
    setTimeout(async () => {
      try {
        const code = await sock.requestPairingCode(MY_NUMBER);
        console.log('==========================================');
        console.log('🔥 كود الربط بتاعك هو: ' + code);
        console.log('==========================================');
        console.log('افتح واتساب +58 426-1452444');
        console.log('الاجهزة المرتبطة > ربط جهاز > ربط برقم الهاتف');
        console.log('الكود بيخلص بعد 60 ثانية، لو خلص اعمل Restart');
        console.log('==========================================');
      } catch(e){ console.log('❌ مشكلة في الكود:', e.message); }
    }, 4000);
  }

  sock.ev.on('creds.update', saveCreds);

  sock.ev.on('connection.update', (u) => {
    const { connection, lastDisconnect } = u;
    if (connection === 'open') {
      console.log('✅ البوت اشتغل واتربط - ' + BOT_NAME);
      // رسالة للاونر ان البوت اشتغل
      sock.sendMessage(OWNER_NUMBER, { text: '✅ البوت اشتغل يا عدي 🔥\n\nالبوت جاهز يستقبل لينكات دلوقتي' }).catch(()=>{});
    }
    if (connection === 'close') {
      const code = lastDisconnect?.error?.output?.statusCode;
      console.log('⚠️ اتقفل، كود: ' + code);
      if (code !== DisconnectReason.loggedOut) setTimeout(start, 3000);
      else console.log('اتعمل تسجيل خروج، امسح فولدر session');
    }
  });

  // ===== دالة فك الروابط المختصرة =====
  async function unshort(url) {
    // قايمة الروابط المختصرة المعروفة
    const shortDomains = ['vm.tiktok', 'vt.tiktok', 'bit.ly', 't.co', 'tinyurl', 'fb.watch', 'instagr.am', 'cutt.ly', 'shorte.st', 'is.gd'];
    let isShort = shortDomains.some(d => url.includes(d));
    if (!isShort && url.length < 60) return url; // لو لينك طويل مش مختصر
    try {
      const r = await axios.head(url, { maxRedirects: 10, timeout: 10000, validateStatus: () => true });
      if (r.request?.res?.responseUrl) return r.request.res.responseUrl;
      // طريقة تانية
      const r2 = await fetch(url, { method: 'HEAD', redirect: 'follow' });
      if (r2.url) return r2.url;
    } catch {}
    return url;
  }

  // ===== دالة تنزيل فيديو =====
  function downloadVideo(url, from, isAudioOnly) {
    const ext = isAudioOnly ? 'mp3' : 'mp4';
    const file = `dl_${Date.now()}.${ext}`;
    let cmd;
    if (isAudioOnly) {
      cmd = `yt-dlp -f "bestaudio/best" --extract-audio --audio-format mp3 -o "${file}" "${url}"`;
    } else {
      cmd = `yt-dlp -f "best[height<=720]/best" --merge-output-format mp4 --no-playlist --remux-video mp4 -o "${file}" "${url}"`;
    }
    exec(cmd, async (err) => {
      if (err || !fs.existsSync(file)) {
        await sock.sendMessage(from, { text: '❌ مقدرتش انزل ده.\n\nاتأكد ان:\n- اللينك صح\n- الفيديو عام مش خاص\n- الفيديو مش محذوف\n\nجرب لينك تاني' });
        return;
      }
      const size = fs.statSync(file).size;
      if (size > MAX_SIZE) {
        await sock.sendMessage(from, { text: `❌ الملف كبير اوي (${(size/1024/1024).toFixed(1)} ميجا).\nواتساب بيقبل لحد 60 ميجا بس.\nجرب فيديو اقصر من دقيقة.` });
        fs.unlinkSync(file);
        return;
      }
      stats.videos++;
      if (isAudioOnly) {
        await sock.sendMessage(from, { audio: fs.readFileSync(file), mimetype: 'audio/mpeg', fileName: 'odi_audio.mp3', caption: '🎵 تم التحميل بواسطة بوت عدي' });
      } else {
        await sock.sendMessage(from, { video: fs.readFileSync(file), caption: '✅ تم التحميل بواسطة بوت عدي 🔥\n\nابعت لينك تاني لو عايز تنزل فيديو تاني ❤️' });
      }
      fs.unlinkSync(file);
    });
  }

  // ===== دالة القايمة =====
  async function sendMenu(from) {
    await sock.sendMessage(from, { text:
`🔥 اهلا بيك في ${BOT_NAME} 🔥

انا بنزل اي فيديو من غير علامة مائية

📋 القايمة:

1️⃣  📥 تنزيل فيديو
ابعت 1

2️⃣  🎵 تنزيل صوت بس (MP3)
ابعت 2

3️⃣  ℹ️ المساعدة
ابعت 3

4️⃣  👥 اضافة للمجموعة
ابعت 4

5️⃣  👑 كلم الاونر
ابعت 5

6️⃣  📊 احصائيات البوت
ابعت 6

---
💡 او ابعت اللينك على طول وانا انزلهولك
حتى لو اللينك مختصر زي vm.tiktok.com` });
  }

  // ===== استقبال الرسايل =====
  sock.ev.on('messages.upsert', async ({ messages }) => {
    const msg = messages[0];
    if (!msg.message || msg.key.fromMe) return;

    const from = msg.key.remoteJid;
    const isGroup = from.endsWith('@g.us');
    const pushName = msg.pushName || 'صديق';
    const text = msg.message.conversation || msg.message.extendedTextMessage?.text || msg.message.imageMessage?.caption || msg.message.videoMessage?.caption || '';
    const clean = text.trim();
    const lower = clean.toLowerCase();

    // منع السبام - لو بعت 3 رسايل في ثانيتين تجاهله
    const now = Date.now();
    if (lastMsg[from] && now - lastMsg[from] < 1500) return;
    lastMsg[from] = now;

    // لو محظور
    if (banned.has(from)) return;

    // احصائيات
    stats.total++;
    stats.users.add(from);

    // تنبيه الاونر - اول مرة بس
    if (from !== OWNER_NUMBER && clean && !isGroup && !stats.users.has(from + '_notified')) {
      stats.users.add(from + '_notified');
      try {
        await sock.sendMessage(OWNER_NUMBER, { text: `📩 حد جديد بعت للبوت\n\n👤 الاسم: ${pushName}\n📱 رقمه: +${from.replace('@s.whatsapp.net','')}\n💬 قال: ${clean}\n⏰ ${new Date().toLocaleString('ar-EG')}\n\n📊 اجمالي المستخدمين: ${stats.users.size}` });
      } catch {}
    }

    // ===== اوامر الاونر فقط =====
    if (from === OWNER_NUMBER) {
      if (lower === 'احصائيات' || lower === 'stats') {
        await sock.sendMessage(from, { text: `📊 احصائيات البوت:\n\n📩 اجمالي الرسايل: ${stats.total}\n🎬 فيديوهات اتنزلت: ${stats.videos}\n👥 عدد المستخدمين: ${stats.users.size}\n\nالبوت شغال تمام ✅` });
        return;
      }
      if (clean.startsWith('حظر ')) {
        let num = clean.replace('حظر ', '').replace('+','').replace(' ','') + '@s.whatsapp.net';
        banned.add(num);
        await sock.sendMessage(from, { text: '✅ اتحظر' });
        return;
      }
      if (clean.startsWith('فك حظر ')) {
        let num = clean.replace('فك حظر ', '').replace('+','').replace(' ','') + '@s.whatsapp.net';
        banned.delete(num);
        await sock.sendMessage(from, { text: '✅ اتفك الحظر' });
        return;
      }
      if (lower === 'اذاعة') {
        await sock.sendMessage(from, { text: 'اكتب بعد كلمة اذاعة الرسالة اللي عايز تبعتها لكل الناس\nمثال: اذاعة البوت رجع اشتغل 🔥' });
        return;
      }
    }

    // ===== لو لينك =====
    if (clean.includes('http')) {
      const match = clean.match(/https?:\/\/[^\s]+/);
      if (!match) return;
      let realUrl = match[0];

      // هل هو صوت؟ لو بعت "صوت + لينك"
      let isAudio = clean.toLowerCase().includes('صوت') || clean.toLowerCase().includes('mp3') || clean.toLowerCase().includes('audio');

      await sock.sendMessage(from, { text: isAudio ? '🎵 جاري تنزيل الصوت... استنى ثواني...' : '⏳ جاري تنزيل الفيديو... استنى ثواني... 🔥' });

      // فك الرابط المختصر
      realUrl = await unshort(realUrl);
      downloadVideo(realUrl, from, isAudio);
      return;
    }

    // ===== القايمة والاوامر =====
    if (['hi','hello','سلام','سلامو عليكو','ازيك','start','menu','0','القايمة','القائمة','قايمة','/start'].includes(lower)) { await sendMenu(from); return; }
    if (clean === '1') { await sock.sendMessage(from, { text: '📥 ابعت لينك الفيديو اللي عايز تنزله\n\nبيدعم:\n✅ تيك توك - من غير علامة مائية\n✅ انستا ريلز\n✅ يوتيوب شورتس\n✅ فيسبوك فيديو وريلز\n\nحتى لو اللينك مختصر زي:\nvm.tiktok.com / bit.ly / fb.watch' }); return; }
    if (clean === '2') { await sock.sendMessage(from, { text: '🎵 تنزيل صوت بس:\n\nابعت كلمة "صوت" وبعدها اللينك\nمثال:\nصوت https://www.tiktok.com/...' }); return; }
    if (clean === '3') { await sock.sendMessage(from, { text: 'ℹ️ طريقة الاستخدام:\n\n1- انسخ لينك اي فيديو\n2- ابعته هنا\n3- استنى ثواني وهيجيلك الفيديو\n\n⚠️ ملاحظات:\n- الفيديو لازم يكون عام مش خاص\n- اقصى حجم 60 ميجا\n- لو الفيديو طويل اوي ممكن ياخد وقت\n- لو اللينك مختصر هنفكه لوحدنا\n\nمن غير علامة مائية ❤️' }); return; }
    if (clean === '4') { await sock.sendMessage(from, { text: '👥 اضافة البوت لمجموعة:\n\n1- ضيف رقم البوت للمجموعة\n2- اي حد يبعت لينك في المجموعة\n3- البوت هيرد بالفيديو لوحده\n\nرقم البوت: +58 426-1452444\n\nجرب تبعته في اي مجموعة دلوقتي!' }); return; }
    if (clean === '5') {
      await sock.sendMessage(from, { text: '👑 الاونر عدي هيرد عليك قريب\n\nرقمه: +20 1118093542\nابعتله واتساب على طول' });
      await sock.sendMessage(OWNER_NUMBER, { text: `👑 حد طلب يكلمك\n\nاسمه: ${pushName}\nرقمه: +${from.replace('@s.whatsapp.net','')}` });
      return;
    }
    if (clean === '6') { await sock.sendMessage(from, { text: `📊 احصائيات البوت:\n\n🎬 فيديوهات اتنزلت: ${stats.videos}\n👥 مستخدمين: ${stats.users.size}\n\nالبوت شغال 🔥` }); return; }

    // رد تلقائي لو حد بعت "شكرا"
    if (['شكرا','شكراا','thanks','thank you','تسلم'].includes(lower)) {
      await sock.sendMessage(from, { text: 'العفو يا صاحبي ❤️\nابعت لينك تاني لو عايز تنزل فيديو تاني' });
      return;
    }

    // لو مش فاهم - في الخاص بس
    if (!isGroup && clean) {
      await sock.sendMessage(from, { text: 'مش فاهمك 😅\n\nابعت لينك فيديو، او ابعت 0 للقايمة' });
    }
  });
}

start();
"""

with open("index.js", "w", encoding="utf-8") as f:
    f.write(NODE_CODE)

print("🔥 بنجهز بوت عدي PRO MAX...")
subprocess.run(["npm", "install"], check=False)
subprocess.run(["pip", "install", "yt-dlp"], check=False)
print("✅ جاهز... استنى كود الربط في الـ Logs")
subprocess.run(["node", "index.js"])
