# zabbix-bale-bot

Send **Zabbix** alerts to **Bale messenger (پیام‌رسان بله)** through a Bale bot.
Bale is reachable from inside Iran without any proxy, and its Bot API is Telegram-compatible
(`https://tapi.bale.ai/bot<TOKEN>/sendMessage`).

Two ways, pick one:

| | `webhook.js` | `zabbix_bale.py` |
|---|---|---|
| Zabbix media type | Webhook (6.0+) | Script (5.4+) |
| File on server | none | one Python 3 file, no dependencies |
| Token stored in | Zabbix media type parameter | `/etc/zabbix/zabbix_bale.token` |

Features: several chat ids per user (`123,456`), users / groups / channels, severity icons
(🟥 Disaster, 🟧 High, 🟨 Average/Warning, ✅ resolved), messages trimmed to Bale's limit,
failures reported back to Zabbix so it retries.

> ارسال هشدارهای زبیکس به پیام‌رسان بله با ربات. [راهنمای فارسی پایین صفحه](#راهنمای-فارسی)

## 1. Create the bot

1. In Bale, open **@botfather**, send `/newbot`, choose a name and a username ending in `bot`.
2. Copy the token.
3. Send any message to your bot (or add the bot to a group / as admin to a channel).
4. Get the chat id:
   ```bash
   curl -s https://tapi.bale.ai/bot<TOKEN>/getUpdates
   # or: BALE_BOT_TOKEN=<TOKEN> ./zabbix_bale.py --updates
   ```

## 2a. Webhook media type (recommended, Zabbix 6.0+)

**Alerts → Media types → Create media type**

- Type: `Webhook`
- Parameters:

  | Name | Value |
  |---|---|
  | `Token` | your bot token |
  | `To` | `{ALERT.SENDTO}` |
  | `Subject` | `{ALERT.SUBJECT}` |
  | `Message` | `{ALERT.MESSAGE}` |
  | `HTTPProxy` | *(empty, or `http://proxy:3128`)* |

- Script: paste the content of [`webhook.js`](webhook.js)
- Message templates: add *Problem* and *Problem recovery* (and *Problem update* if you like).

## 2b. Script media type

```bash
grep ^AlertScriptsPath /etc/zabbix/zabbix_server.conf   # default /usr/lib/zabbix/alertscripts
sudo curl -fsSL -o /usr/lib/zabbix/alertscripts/zabbix_bale.py \
  https://raw.githubusercontent.com/amissboy/zabbix-bale-bot/main/zabbix_bale.py
sudo chmod 755 /usr/lib/zabbix/alertscripts/zabbix_bale.py

echo '<TOKEN>' | sudo tee /etc/zabbix/zabbix_bale.token >/dev/null
sudo chown root:zabbix /etc/zabbix/zabbix_bale.token && sudo chmod 640 /etc/zabbix/zabbix_bale.token

sudo -u zabbix /usr/lib/zabbix/alertscripts/zabbix_bale.py <CHAT_ID> "PROBLEM test: High" "hello from Zabbix"
```

Media type: Type `Script`, script name `zabbix_bale.py`, parameters
`{ALERT.SENDTO}`, `{ALERT.SUBJECT}`, `{ALERT.MESSAGE}`.

## 3. User media and action

- **Users → user → Media → Add**: type = Bale, *Send to* = chat id(s).
- **Alerts → Actions → Trigger actions**: operation *Send message* to that user or group.

Suggested subject templates (the icon is picked from the subject):

```
Problem:          PROBLEM {HOST.NAME}: {EVENT.NAME} ({EVENT.SEVERITY})
Problem recovery: OK {HOST.NAME}: {EVENT.NAME} after {EVENT.DURATION}
```

## Troubleshooting

- `403` / `Forbidden` → the user has not started the bot, or the bot is not a member/admin of the group/channel.
- `400 chat not found` → wrong chat id; run `--updates` again after sending a message to the bot.
- Nothing in Zabbix → **Reports → Action log** shows the error returned by the script/webhook.

---

## راهنمای فارسی

۱. در بله به **@botfather** پیام دهید، با `/newbot` ربات بسازید و توکن را کپی کنید.
۲. به ربات پیام بدهید (یا آن را به گروه اضافه کنید) و با `getUpdates` شناسه‌ی گفت‌وگو (chat id) را پیدا کنید.
۳. در زبیکس یک Media type از نوع **Webhook** بسازید، پارامترهای `Token`، `To`، `Subject` و `Message` را تعریف کنید و محتوای `webhook.js` را در بخش Script قرار دهید.
۴. در پروفایل کاربر، chat id را به‌عنوان Media اضافه کنید و در Action ارسال پیام را فعال کنید.

مزیت بله نسبت به تلگرام: بدون پروکسی از داخل سرورهای ایران در دسترس است. برای هشدارهای بحرانی می‌توانید هم‌زمان از [ارسال پیامک](https://github.com/amissboy/zabbix-sms-iran) استفاده کنید.

راه‌اندازی مانیتورینگ شبکه و سرور با زبیکس: [hermitweb.ir/services/network-monitoring](https://hermitweb.ir/services/network-monitoring/)

## License

MIT © HermitWeb
