#!/usr/bin/env python3
"""
zabbix_bale.py - Send Zabbix alerts to Bale messenger (bale.ai) via a Bale bot.

Bale's Bot API is Telegram-compatible: https://tapi.bale.ai/bot<TOKEN>/<method>
Python 3.6+ standard library only.

Zabbix media type (type: Script), script parameters in this order:
    {ALERT.SENDTO}     chat id (user, group or channel), several separated by ","
    {ALERT.SUBJECT}
    {ALERT.MESSAGE}

The bot token is read from the environment variable BALE_BOT_TOKEN or from
/etc/zabbix/zabbix_bale.token (one line, readable by the zabbix user).

Find your chat id:
    ./zabbix_bale.py --updates        (send any message to the bot first)

https://github.com/amissboy/zabbix-bale-bot  -  MIT License
"""
import json
import os
import sys
import urllib.error
import urllib.request

API = "https://tapi.bale.ai/bot{token}/{method}"
TOKEN_FILE = os.environ.get("BALE_TOKEN_FILE", "/etc/zabbix/zabbix_bale.token")
TIMEOUT = 15
MAX_LEN = 4000  # stay under the 4096 character message limit


def get_token():
    token = os.environ.get("BALE_BOT_TOKEN", "").strip()
    if not token and os.path.isfile(TOKEN_FILE):
        with open(TOKEN_FILE, encoding="utf-8") as fh:
            token = fh.read().strip()
    if not token:
        sys.exit("bot token not found (BALE_BOT_TOKEN or %s)" % TOKEN_FILE)
    return token


def call(token, method, payload=None):
    req = urllib.request.Request(
        API.format(token=token, method=method),
        data=json.dumps(payload or {}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as res:
            body = res.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
    try:
        return json.loads(body)
    except ValueError:
        return {"ok": False, "description": body[:300]}


def severity_icon(subject):
    s = subject.upper()
    if s.startswith(("OK", "RESOLVED")):
        return "✅"
    if "DISASTER" in s:
        return "🟥"
    if "HIGH" in s:
        return "🟧"
    if "AVERAGE" in s or "WARNING" in s:
        return "🟨"
    return "🔔"


def show_updates(token):
    data = call(token, "getUpdates")
    if not data.get("ok"):
        sys.exit("error: %s" % data.get("description"))
    seen = set()
    for upd in data.get("result", []):
        msg = upd.get("message") or upd.get("channel_post") or {}
        chat = msg.get("chat") or {}
        if chat.get("id") in seen:
            continue
        seen.add(chat.get("id"))
        name = chat.get("title") or chat.get("username") or chat.get("first_name") or ""
        print("%s\t%s\t%s" % (chat.get("id"), chat.get("type"), name))
    if not seen:
        print("no updates - send a message to the bot (or add it to the group) and retry")


def main(argv):
    if len(argv) == 2 and argv[1] == "--updates":
        show_updates(get_token())
        return 0
    if len(argv) < 4:
        print("usage: zabbix_bale.py <chat_id[,chat_id...]> <subject> <message>\n"
              "       zabbix_bale.py --updates", file=sys.stderr)
        return 2
    sendto, subject, message = argv[1], argv[2], argv[3]
    token = get_token()
    text = "%s %s\n\n%s" % (severity_icon(subject), subject.strip(), message.replace("\r", "").strip())
    text = text[:MAX_LEN]

    failed = 0
    for chat_id in [c.strip() for c in sendto.split(",") if c.strip()]:
        res = call(token, "sendMessage", {"chat_id": chat_id, "text": text})
        if res.get("ok"):
            print("sent to %s" % chat_id)
        else:
            print("FAILED %s: %s" % (chat_id, res.get("description")), file=sys.stderr)
            failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
