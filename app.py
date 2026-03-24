import os
import re
from flask import Flask, request, abort
from linebot import LineBotApi, WebhookHandler
from linebot.exceptions import InvalidSignatureError
from linebot.models import MessageEvent, TextMessage, TextSendMessage
from pyairtable import Api
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

line_bot_api = LineBotApi(os.environ.get('LINE_CHANNEL_ACCESS_TOKEN'))
handler = WebhookHandler(os.environ.get('LINE_CHANNEL_SECRET'))

api = Api(os.environ.get('AIRTABLE_API_KEY'))
table = api.table(os.environ.get('AIRTABLE_BASE_ID'), os.environ.get('AIRTABLE_TABLE_NAME'))

def calculate_bmi(weight, height_cm):
    height_m = height_cm / 100
    return round(weight / (height_m ** 2), 2)

def get_advice(bmi):
    if bmi < 18.5:
        return "คุณผอมเกินไป  ควรทานอาหารให้ครบ 5 หมู่"
    elif 18.5 <= bmi <= 22.9:
        return "ยอดเยี่ยม! คุณมีน้ำหนักสมส่วน "
    elif 23.0 <= bmi <= 24.9:
        return "คุณเริ่มมีน้ำหนักเกิน  ลดขนมหวาน"
    elif 25.0 <= bmi <= 29.9:
        return "คุณอยู่ในเกณฑ์อ้วนระดับ 1 "
    else:
        return "คุณอยู่ในเกณฑ์อ้วนระดับ 2  ปรึกษาแพทย์"

@app.route("/callback", methods=['POST'])
def callback():
    signature = request.headers['X-Line-Signature']
    body = request.get_data(as_text=True)
    try:
        handler.handle(body, signature)
    except InvalidSignatureError:
        abort(400)
    return 'OK'

@handler.add(MessageEvent, message=TextMessage)
def handle_message(event):
    text = event.message.text.strip()
    numbers = re.findall(r"\d+\.?\d*", text)
    
    if len(numbers) >= 2:
        try:
            weight = float(numbers[0])
            height = float(numbers[1])
            
            if weight > 200 or height > 250:
                reply_text = "ข้อมูลไม่ถูกต้อง กรุณาตรวจสอบ"
            else:
                bmi = calculate_bmi(weight, height)
                advice = get_advice(bmi)
                status = "Normal" if 18.5 <= bmi <= 22.9 else "Warning"
                
                try:
                    table.create({
                        "User_ID": event.source.user_id,
                        "Weight": weight,
                        "Height": height,
                        "BMI_Result": bmi,
                        "Health_Status": status
                    })
                except Exception as e:
                    print(f"Error: {e}")
                
                reply_text = f"📊 BMI: {bmi}\n\n💡 คำแนะนำ:\n{advice}"
        except:
            reply_text = "เกิดข้อผิดพลาด"
    else:
        reply_text = "👋 พิมพ์น้ำหนักและส่วนสูง\nตัวอย่าง: 65 170"

    line_bot_api.reply_message(event.reply_token, TextSendMessage(text=reply_text))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))