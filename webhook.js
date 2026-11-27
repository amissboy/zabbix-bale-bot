// Zabbix 6.0+ Webhook media type for Bale messenger (no file needed on the server).
// Alerts -> Media types -> Create media type -> Type: Webhook, paste this script.
//
// Parameters:
//   Token    = your bot token (from @botfather in Bale)
//   To       = {ALERT.SENDTO}
//   Subject  = {ALERT.SUBJECT}
//   Message  = {ALERT.MESSAGE}
//   HTTPProxy = (optional) http://proxy:3128
//
// https://github.com/amissboy/zabbix-bale-bot  -  MIT License

var params = JSON.parse(value);

if (!params.Token) {
    throw 'Bale: parameter "Token" is empty';
}
if (!params.To) {
    throw 'Bale: parameter "To" (chat id) is empty';
}

var subject = (params.Subject || '').trim();
var icon = '🔔';
var up = subject.toUpperCase();
if (up.indexOf('OK') === 0 || up.indexOf('RESOLVED') === 0) {
    icon = '✅';
} else if (up.indexOf('DISASTER') !== -1) {
    icon = '🟥';
} else if (up.indexOf('HIGH') !== -1) {
    icon = '🟧';
} else if (up.indexOf('AVERAGE') !== -1 || up.indexOf('WARNING') !== -1) {
    icon = '🟨';
}

var text = icon + ' ' + subject + '\n\n' + (params.Message || '').replace(/\r/g, '').trim();
if (text.length > 4000) {
    text = text.substring(0, 4000);
}

var chats = params.To.split(',');
var errors = [];

for (var i = 0; i < chats.length; i++) {
    var chatId = chats[i].trim();
    if (!chatId) {
        continue;
    }
    var req = new HttpRequest();
    req.addHeader('Content-Type: application/json');
    if (params.HTTPProxy) {
        req.setProxy(params.HTTPProxy);
    }
    var resp = req.post(
        'https://tapi.bale.ai/bot' + params.Token + '/sendMessage',
        JSON.stringify({ chat_id: chatId, text: text })
    );
    var data = {};
    try {
        data = JSON.parse(resp);
    } catch (e) {
        data = { ok: false, description: String(resp).substring(0, 200) };
    }
    if (req.getStatus() !== 200 || !data.ok) {
        errors.push(chatId + ': ' + (data.description || ('HTTP ' + req.getStatus())));
    }
}

if (errors.length) {
    throw 'Bale: ' + errors.join('; ');
}

return 'OK';
