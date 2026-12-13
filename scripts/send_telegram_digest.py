#!/usr/bin/env python3
"""scripts/send_telegram_digest.py — Send the most recent digest text file to Telegram.

Reads TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID from environment.
If either is missing, prints a message and exits 0 (non-fatal).
Never prints the token or chat ID.
"""
from __future__ import annotations
import argparse
import os
import sys

import requests


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("telegram_dir", help="Directory containing YYYY-MM-DD.txt files")
    ap.add_argument("--date", default="", help="Specific date file to send")
    args = ap.parse_args()

    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat  = os.environ.get("TELEGRAM_CHAT_ID", "")

    if not token or not chat:
        print("[send_telegram_digest] TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID not set — skipping.")
        sys.exit(0)

    # Find the file to send
    if args.date:
        path = os.path.join(args.telegram_dir, f"{args.date}.txt")
    else:
        files = sorted(f for f in os.listdir(args.telegram_dir) if f.endswith(".txt"))
        if not files:
            print("[send_telegram_digest] No .txt files found — skipping.")
            sys.exit(0)
        path = os.path.join(args.telegram_dir, files[-1])

    if not os.path.isfile(path):
        print(f"[send_telegram_digest] No digest file {os.path.basename(path)} — skipping.")
        sys.exit(0)

    with open(path, encoding="utf-8") as f:
        text = f.read().strip()

    if not text:
        print(f"[send_telegram_digest] File is empty: {path}")
        sys.exit(0)

    resp = requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat, "text": text, "disable_web_page_preview": False},
        timeout=15,
    )
    if resp.ok:
        print(f"[send_telegram_digest] Sent digest from {os.path.basename(path)}")
    else:
        print(f"[send_telegram_digest] Telegram HTTP {resp.status_code} — check token/chat ID")
        sys.exit(1)


if __name__ == "__main__":
    main()
