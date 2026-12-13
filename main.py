import os
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

# 环境变量
TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])

API = f"https://api.telegram.org/bot{TOKEN}/"

# 管理员收到的消息ID -> 客户Chat ID
message_map = {}


# Telegram API请求
def telegram(method, data):
    try:
        response = requests.post(
            API + method,
            json=data,
            timeout=30
        )

        result = response.json()

        if not result.get("ok"):
            print("Telegram API Error:", result)

        return result

    except Exception as e:
        print("Request Error:", str(e))
        return {"ok": False, "description": str(e)}


# 网站健康检查
@app.route("/", methods=["GET"])
def home():
    return "Telegram Customer Service Bot is running!"


# Telegram Webhook
@app.route("/telegram", methods=["POST"])
def webhook():

    try:
        update = request.get_json(force=True)

        message = update.get("message")

        if not message:
            return jsonify({"ok": True})

        chat_id = message["chat"]["id"]
        message_id = message["message_id"]

        user = message.get("from", {})
        user_id = user.get("id")

        # =========================
        # 管理员回复客户
        # =========================

        if user_id == ADMIN_ID:

            reply = message.get("reply_to_message")

            if not reply:
                print("管理员发送了非回复消息")
                return jsonify({"ok": True})

            replied_message_id = reply["message_id"]

            customer_id = message_map.get(
                replied_message_id
            )

            if not customer_id:
                print(
                    "找不到客户ID，管理员消息ID:",
                    replied_message_id
                )
                return jsonify({"ok": True})

            result = telegram("copyMessage", {
                "chat_id": customer_id,
                "from_chat_id": chat_id,
                "message_id": message_id
            })

            if result.get("ok"):
                print("管理员回复客户成功:", customer_id)
            else:
                print("管理员回复客户失败:", result)

            return jsonify({"ok": True})

        # =========================
        # 客户发送消息给管理员
        # =========================

        result = telegram("copyMessage", {
            "chat_id": ADMIN_ID,
            "from_chat_id": chat_id,
            "message_id": message_id
        })

        if result.get("ok"):

            admin_message_id = result["result"]["message_id"]

            message_map[admin_message_id] = chat_id

            print("客户消息转发成功:", chat_id)

        else:
            print("客户消息转发失败:", result)

        return jsonify({"ok": True})

    except Exception as e:

        print("Webhook Error:", str(e))

        return jsonify({"ok": True})


if __name__ == "__main__":

    port = int(os.environ.get("PORT", 10000))

    app.run(
        host="0.0.0.0",
        port=port
    )
