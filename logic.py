import os
import time
import pandas as pd

from telethon.sync import TelegramClient
from telethon.tl.patched import Message as TelegramMessage

from config import OUTPUT_DIR


def extract_data_from_message_object(message: TelegramMessage) -> dict:
    message_dict = {
        "channel_id": None,
        "message_id": None,
        "message_datetime": None,
        "message_views": None,
        "message_forwards": None,
        "message_text": None,
        "forwardee_channel_id": None,
        "forwardee_message_id": None,
        "message_is_forward": False,
        "message_url": None,
        "reactions": None,  # 👈 NEW
        "api_response": None,
    }

    try:
        raw = message.to_dict()

        message_dict["message_id"] = raw.get("id")
        message_dict["message_datetime"] = raw.get("date")
        message_dict["message_views"] = raw.get("views")
        message_dict["message_forwards"] = raw.get("forwards")
        message_dict["message_text"] = raw.get("message")
        message_dict["api_response"] = message.to_json()

        peer_id = raw.get("peer_id", {})
        if isinstance(peer_id, dict):
            message_dict["channel_id"] = peer_id.get("channel_id")

        # 🔁 FORWARDED MESSAGE
        if message.fwd_from is not None:
            message_dict["message_is_forward"] = True
            fwd_from = raw.get("fwd_from", {})
            from_id = fwd_from.get("from_id")

            if isinstance(from_id, dict) and "channel_id" in from_id:
                message_dict["forwardee_channel_id"] = from_id.get("channel_id")
                message_dict["forwardee_message_id"] = fwd_from.get("channel_post")

        # ❤️ REACTIONS (NEW PART)
        if message.reactions is not None:
            try:
                reaction_data = {}
                for r in message.reactions.results:
                    reaction_data[str(r.reaction)] = r.count
                message_dict["reactions"] = reaction_data
            except Exception:
                message_dict["reactions"] = None

    except Exception as e:
        print(f"Skipping one message due to parsing error: {e}")

    return message_dict


def retrieve_channel_messages_from_telegram(
    channel_name: str,
    app_name: str,
    api_id: int,
    api_hash: str,
    batch_size: int = 100,
    pause_seconds: int = 1,
) -> list[dict]:
    new_max_id = 0
    messages = []

    with TelegramClient(app_name, api_id, api_hash) as client:
        while True:
            try:
                message_iterator = client.iter_messages(
                    channel_name,
                    min_id=0,
                    max_id=new_max_id,
                    limit=batch_size,
                )
                new_messages = list(message_iterator)
            except Exception as e:
                print(f"Error retrieving messages for @{channel_name}: {e}")
                new_messages = []

            if len(new_messages) > 0:
                new_max_id = min(message.id for message in new_messages)
                messages += new_messages
                print(
                    f"@{channel_name}: found {len(messages)} messages so far "
                    f"(new_max_id={new_max_id})"
                )

            if len(new_messages) < batch_size:
                break

            time.sleep(pause_seconds)

    records = []
    for message in messages:
        try:
            raw = message.to_dict()
            if raw.get("_") == "Message":
                records.append(extract_data_from_message_object(message))
        except Exception as e:
            print(f"Skipping malformed message in @{channel_name}: {e}")

    for record in records:
        if record.get("message_id") is not None:
            record["message_url"] = f"https://t.me/{channel_name}/{record['message_id']}"

    return records


def save_records_to_csv(records: list[dict], channel_name: str) -> str:
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    filepath = os.path.join(OUTPUT_DIR, f"{channel_name}_messages.csv")
    df = pd.DataFrame(records)
    df.to_csv(filepath, index=False)

    return filepath


def retrieve_and_save_channel_messages(
    channel_name: str,
    app_name: str,
    api_id: int,
    api_hash: str,
) -> str:
    records = retrieve_channel_messages_from_telegram(
        channel_name=channel_name,
        app_name=app_name,
        api_id=api_id,
        api_hash=api_hash,
    )

    filepath = save_records_to_csv(records, channel_name)
    print(f"Saved {len(records)} messages from @{channel_name} to: {filepath}")

    return filepath