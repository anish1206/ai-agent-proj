import os
import json
from datetime import datetime
from dotenv import load_dotenv
from google.cloud import storage

load_dotenv()

BUCKET_NAME = os.getenv("CHATS_BUCKET", "chat_history")

client = storage.Client(project="floci-local")
bucket = client.bucket(BUCKET_NAME)

if not bucket.exists():
    client.create_bucket(BUCKET_NAME)


def list_chats():
    chats = []

    for blob in client.list_blobs(BUCKET_NAME):
        if not blob.name.endswith(".json"):
            continue

        data = load_chat(blob.name)
        if not data:
            continue

        messages = data.get("messages", [])
        chats.append({
            "file": blob.name.split("/")[-1],
            "path": blob.name,
            "title": data.get("title", "Untitled Chat"),
            "updated_at": data.get("updated_at", ""),
            "message_count": len(messages),
        })

    chats.sort(key=lambda c: c["file"], reverse=True)
    return chats

def load_chat(path):
    blob = bucket.blob(path)

    if not blob.exists():
        return None

    try:
        return json.loads(blob.download_as_text(encoding="utf-8"))
    except Exception:
        return None

def save_chat(path, messages, title=None):
    messages = [
        message.model_dump(exclude_unset=True, mode="json")
        if hasattr(message, "model_dump")
        else message
        for message in messages
    ]

    if not path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = f"{timestamp}.json"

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

    blob = bucket.blob(path)
    blob.upload_from_string(
        json.dumps(data, indent=2, ensure_ascii=False),
        content_type="application/json",
    )
    return path