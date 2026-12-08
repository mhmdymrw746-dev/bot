# ==========================================
# بوت عدي - تنزيل فيديوهات كامل
# تيك توك - ريلز - شورتس - فيسبوك
# ازرار + ارقام + روابط مختصرة + مجموعات + تنبيه الأونر
# ==========================================

import os
import requests
import subprocess
import uuid
from flask import Flask, request

app = Flask(__name__)

TOKEN = os.environ.get("WHATSAPP_TOKEN")
PHONE_ID = os.environ.get("PHONE_NUMBER_ID")
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "odi123")

# رقم الأونر - عدي
OWNER_NUMBER = "201118093542"

# ---------- ارسال نص ----------
def send_text(to_number, message_text):
    url = f"https://graph.facebook.com/v21.0/{PHONE_ID}/messages"
    headers = {"Authorization": f"Bearer {TOKEN}"}
    data = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "text": {"body": message_text}
    }
    requests.post(url, headers=headers, json=data)

# ---------- ارسال ازرار ----------
def send_buttons(to_number):
    url = f"https://graph.facebook.com/v21.0/{PHONE_ID}/messages"
    headers = {"Authorization": f"Bearer {TOKEN}"}
    data = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {"text": "🔥 اهلا بيك في بوت عدي 🔥\n\nاختار عايز تعمل ايه:"},
            "action": {"buttons": [
                {"type": "reply", "reply": {"id": "1", "title": "📥 تنزيل فيديو"}},
                {"type": "reply", "reply": {"id": "2", "title": "ℹ️ المساعدة"}},
                {"type": "reply", "reply": {"id": "3", "title": "👥 للمجموعة"}}
            ]}
        }
    }
    requests.post(url, headers=headers, json=data)

# ---------- فك الروابط المختصرة ----------
def fix_short_link(url):
    try:
        r = requests.head(url, allow_redirects=True, timeout=10)
        return r.url
    except:
        return url

# ---------- رفع الفيديو ----------
def upload_video(file_path):
    url = f"https://graph.facebook.com/v21.0/{PHONE_ID}/media"
    headers = {"Authorization": f"Bearer {TOKEN}"}
    with open(file_path, 'rb') as f:
        files = {"file": (file_path, f, "video/mp4")}
        data = {"messaging_product": "whatsapp", "type": "video"}
        res = requests.post(url, headers=headers, files=files, data=data)
    return res.json().get("id")

# ---------- ارسال الفيديو ----------
def send_video(to_number, file_path):
    media_id = upload_video(file_path)
    if not media_id:
        send_text(to_number, "❌ الفيديو كبير اوي، جرب فيديو اقصر من دقيقة.")
        return
    url = f"https://graph.facebook.com/v21.0/{PHONE_ID}/messages"
    headers = {"Authorization": f"Bearer {TOKEN}"}
    data = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "video",
        "video": {"id": media_id, "caption": "✅ تم التحميل بواسطة بوت عدي"}
    }
    requests.post(url, headers=headers, json=data)

# ---------- تنزيل الفيديو ----------
def download_video(original_url):
    real_url = fix_short_link(original_url)
    file_name = f"/tmp/{uuid.uuid4()}.mp4"
    cmd = ["yt-dlp", "-f", "mp4[height<=720]/best[height<=720]", "-o", file_name, real_url]
    subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if os.path.exists(file_name):
        return file_name
    return None

# ---------- تنبيه الأونر ----------
def notify_owner(from_number, text):
    if from_number != OWNER_NUMBER:
        send_text(OWNER_NUMBER, f"📩 حد جديد بعت للبوت\nرقمه: {from_number}\nقال: {text}")

# ---------- معالجة الرسائل ----------
def handle_message(from_number, text):
    text = text.strip()
    notify_owner(from_number, text)

    # لو لينك
    if "http" in text:
        send_text(from_number, "⏳ جاري تنزيل الفيديو... استنى ثواني...")
        try:
            path = download_video(text)
            if path:
                send_video(from_number, path)
                os.remove(path)
            else:
                send_text(from_number, "❌ مقدرتش انزل الفيديو ده. اتأكد ان اللينك صح والفيديو مش خاص.")
        except:
            send_text(from_number, "❌ حصل خطأ، جرب لينك تاني.")
        return

    if text.lower() in ["hi", "hello", "سلام", "سلامو عليكو", "ازيك", "start", "menu", "0", "القايمة"]:
        send_buttons(from_number)
        return

    if text == "1":
        send_text(from_number, "📥 ابعت لينك الفيديو اللي عايز تنزله\n\nبيدعم:\n- تيك توك\n- انستا ريلز\n- يوتيوب شورتس\n- فيسبوك\n\nحتى لو اللينك مختصر")
        return

    if text == "2":
        send_text(from_number, "ℹ️ طريقة الاستخدام:\n\n1- انسخ لينك اي فيديو\n2- ابعته هنا\n3- استنى ثواني وهيجيلك الفيديو\n\nمن غير علامة مائية ❤️")
        return

    if text == "3":
        send_text(from_number, "👥 اضافة البوت لمجموعة:\n\n1- ضيف رقم البوت للمجموعة\n2- اي حد يبعت لينك في المجموعة\n3- البوت هيرد بالفيديو\n\nرقم البوت: +15551758621")
        return

    send_text(from_number, "مش فاهمك 😅\nابعت لينك فيديو، او ابعت 0 للقايمة")
    send_buttons(from_number)

# ---------- التحقق ----------
@app.route("/webhook", methods=["GET"])
def verify():
    if request.args.get("hub.verify_token") == VERIFY_TOKEN:
        return request.args.get("hub.challenge")
    return "error", 403

# ---------- استقبال ----------
@app.route("/webhook", methods=["POST"])
def webhook():
    try:
        data = request.json
        value = data["entry"][0]["changes"][0]["value"]
        if "messages" not in value:
            return "ok", 200
        msg = value["messages"][0]
        frm = msg["from"]
        if msg["type"] == "interactive":
            handle_message(frm, msg["interactive"]["button_reply"]["id"])
        elif msg["type"] == "text":
            handle_message(frm, msg["text"]["body"])
    except Exception as e:
        print(e)
    return "ok", 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
