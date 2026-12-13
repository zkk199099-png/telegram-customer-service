import os
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])

API = f"https://api.telegram.org/bot{TOKEN}"

# 管理员收到的消息ID对应客户ID
message_map = {}


def telegram(method, data):
    response = requests.post(
        f"{API}/{method}",
        json=data,
        timeout=30
    )
    response.raise_for_status()
    return response.json()


@app.route("/", methods=["GET"])
def home():
    return "Bot is running!"


@app.route("/telegram", methods=["POST"])
def webhook():
    update = request.get_json(force=True)
    message = update.get("message")

    if not message:
        return jsonify(ok=True)

    chat_id = message["chat"]["id"]
    message_id = message["message_id"]

    # 管理员回复客户
    if chat_id == ADMIN_ID:

        reply = message.get("reply_to_message")

        if reply:
            customer_id = message_map.get(reply["message_id"])

            if customer_id:
                telegram("copyMessage", {
                    "chat_id": customer_id,
                    "from_chat_id": ADMIN_ID,
                    "message_id": message_id
                })

        return jsonify(ok=True)

    # 客户所有消息直接转发给管理员
    result = telegram("copyMessage", {
        "chat_id": ADMIN_ID,
        "from_chat_id": chat_id,
        "message_id": message_id
    })

    if result.get("ok"):
        admin_message_id = result["result"]["message_id"]
        message_map[admin_message_id] = chat_id

    return jsonify(ok=True)


if __name__ == "__main__":
    import threading
    import time

    def setup_webhook():
        time.sleep(3)

        url = os.environ.get("RENDER_EXTERNAL_URL")

        if url:
            telegram("setWebhook", {
                "url": url + "/telegram"
            })

    threading.Thread(
        target=setup_webhook,
        daemon=True
    ).start()

    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 10000))
    )
