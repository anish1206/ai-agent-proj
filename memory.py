import os
import json
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

CHAT_FOLDER = os.getenv("CHATS_FOLDER", "chat_history")


def list_chats():
    if not os.path.exists(CHAT_FOLDER):
        return []

    chats = []
    for filename in os.listdir(CHAT_FOLDER):
        if not filename.endswith(".json"):
            continue

        path = os.path.join(CHAT_FOLDER, filename)
        data = load_chat(path)
        if not data:
            continue

        messages = data.get("messages", [])
        chats.append({
            "file": filename,
            "path": path,
            "title": data.get("title", "Untitled Chat"),
            "updated_at": data.get("updated_at", ""),
            "message_count": len(messages),
        })

    chats.sort(key=lambda c: c["file"], reverse=True)
    return chats


def load_chat(path):
    if not os.path.exists(path):
        return None

    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def save_chat(path, messages, title=None):
    os.makedirs(CHAT_FOLDER, exist_ok=True)
    messages = [
        message.model_dump(exclude_unset=True, mode="json")
        if hasattr(message, "model_dump")
        else message
        for message in messages
    ]

    if not path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(CHAT_FOLDER, f"{timestamp}.json")

    if not title:
        first_user_msg = next(
            (m.get("content", "") for m in messages if m.get("role") == "user"),
            ""
        )
        title = (
            first_user_msg[:40] + "..."
            if len(first_user_msg) > 40
            else (first_user_msg or "Untitled Chat")
        )

    data = {
        "title": title,
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "messages": messages,
    }

    tmp_path = path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    os.replace(tmp_path, path)
    return path