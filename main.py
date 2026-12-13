import os
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

# ==============================
# 基础配置
# ==============================

TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])

API = f"https://api.telegram.org/bot{TOKEN}"

# 管理员消息ID -> 客户Telegram ID
message_map = {}


# ==============================
# Telegram API 请求
# ==============================

def telegram(method, data):
    response = requests.post(
        f"{API}/{method}",
        json=data,
        timeout=30
    )

    result = response.json()

    if not result.get("ok"):
        print("Telegram API Error:", result)

    return result


# ==============================
# 网站检测
# ==============================

@app.route("/", methods=["GET"])
def home():
    return "Telegram Customer Service Bot is running!"


# ==============================
# 接收 Telegram 消息
# ==============================

@app.route("/telegram", methods=["POST"])
def webhook():

    update = request.get_json(silent=True) or {}

    message = update.get("message")

    if not message:
        return jsonify({"ok": True})

    chat_id = message["chat"]["id"]
    message_id = message["message_id"]

    sender = message.get("from", {})

    user_id = sender.get("id", chat_id)

    first_name = sender.get("first_name", "未知")
    last_name = sender.get("last_name", "")
    username = sender.get("username")

    # ==============================
    # 判断是不是管理员
    # ==============================

    if chat_id == ADMIN_ID:

        reply = message.get("reply_to_message")

        if not reply:
            return jsonify({"ok": True})

        admin_reply_id = reply["message_id"]

        # 查找原客户
        customer_id = message_map.get(admin_reply_id)

        if not customer_id:
            print("找不到对应客户:", admin_reply_id)
            return jsonify({"ok": True})

        # 将管理员回复发送给对应客户
        result = telegram("copyMessage", {
            "chat_id": customer_id,
            "from_chat_id": ADMIN_ID,
            "message_id": message_id
        })

        print("管理员回复结果:", result)

        return jsonify({"ok": True})


    # ==============================
    # 客户消息转发给管理员
    # ==============================

    full_name = f"{first_name} {last_name}".strip()

    if username:
        username_text = f"@{username}"
    else:
        username_text = "没有设置用户名"

    # 客户身份信息
    info = (
        "📩 新客户消息\n\n"
        f"👤 姓名：{full_name}\n"
        f"🔗 用户名：{username_text}\n"
        f"🆔 Telegram ID：{user_id}\n"
        f"💬 Chat ID：{chat_id}\n\n"
        "👇 客户原始消息："
    )

    # 先发送客户身份信息
    header = telegram("sendMessage", {
        "chat_id": ADMIN_ID,
        "text": info
    })

    if not header.get("ok"):
        print("管理员消息发送失败:", header)
        return jsonify({"ok": True})

    header_id = header["result"]["message_id"]

    # 身份信息也绑定客户
    message_map[header_id] = chat_id

    # ==============================
    # 转发客户原始消息
    # ==============================

    # 优先使用原生转发，保留发送者信息
    result = telegram("forwardMessage", {
        "chat_id": ADMIN_ID,
        "from_chat_id": chat_id,
        "message_id": message_id
    })

    # 如果无法转发，尝试复制
    if not result.get("ok"):

        result = telegram("copyMessage", {
            "chat_id": ADMIN_ID,
            "from_chat_id": chat_id,
            "message_id": message_id
        })

    if result.get("ok"):

        admin_message_id = result["result"]["message_id"]

        # 建立管理员消息与客户的对应关系
        message_map[admin_message_id] = chat_id

        print(
            f"客户消息成功转发："
            f"{full_name} / {user_id}"
        )

    else:

        print("客户消息转发失败:", result)

    return jsonify({"ok": True})


# ==============================
# 启动 Flask
# ==============================

if __name__ == "__main__":

    port = int(os.environ.get("PORT", 10000))

    app.run(
        host="0.0.0.0",
        port=port
    )
