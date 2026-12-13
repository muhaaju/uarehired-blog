#!/usr/bin/env python3
"""scripts/send_telegram_message.py: send one message to the Telegram channel with the digest bot.

Reads TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID and MESSAGE_TEXT from the environment (LINK_PREVIEW=true shows link previews).
Unlike the daily digest, a missing secret is an error here, because someone asked for this message on purpose.
Never prints the token or the chat id.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request


def main() -> int:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    text = os.environ.get("MESSAGE_TEXT", "").strip()
    preview = os.environ.get("LINK_PREVIEW", "false").strip().lower() == "true"

    if not token or not chat:
        print("TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID is not set in this repo's secrets. Nothing was sent.")
        return 1
    if not text:
        print("The message text is empty. Nothing was sent.")
        return 1
    if len(text) > 4096:
        print(f"The message is {len(text)} characters; Telegram allows 4096. Nothing was sent.")
        return 1

    data = urllib.parse.urlencode({
        "chat_id": chat,
        "text": text,
        "disable_web_page_preview": "false" if preview else "true",
    }).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="replace")[:300]
        print(f"Telegram refused the message (HTTP {err.code}): {detail}")
        return 1
    except urllib.error.URLError as err:
        print(f"Could not reach Telegram: {err.reason}")
        return 1
    if not body.get("ok"):
        print(f"Telegram refused the message: {str(body)[:300]}")
        return 1
    print(f"Sent. Message id {body['result']['message_id']}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
