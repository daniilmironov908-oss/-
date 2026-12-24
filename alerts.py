import logging, os, smtplib
from email.message import EmailMessage
import requests
import models

log = logging.getLogger("alerts")

def send_email(to, subject, text):
    host = os.getenv("SMTP_HOST")
    if not host or not to:
        log.warning("SMTP не настроен или нет адреса — пропуск email")
        return
    msg = EmailMessage()
    msg["From"] = os.getenv("SMTP_FROM", "monitor@local")
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(text)
    with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", 587))) as s:
        s.starttls()
        s.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASS"))
        s.send_message(msg)

def send_telegram(chat_id, text):
    token = os.getenv("TG_TOKEN")
    if not token or not chat_id:
        log.warning("Telegram не настроен — пропуск")
        return
    requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat_id, "text": text}, timeout=5,
    )

def check_thresholds():
    for t in models.get_thresholds():
        rows = models.get_measurements(metric_id=t["metric_id"], limit=1)
        if not rows:
            continue
        last = rows[0]
        v = last["value"]
        out = (t["min_value"] is not None and v < t["min_value"]) or \
              (t["max_value"] is not None and v > t["max_value"])
        if not out:
            continue
        text = (f"⚠ {t['metric']} = {v} вышел за пределы "
                f"[{t['min_value']}, {t['max_value']}] в {last['measured_at']}")
        log.warning(text)
        send_email(t["notify_email"], "Порог метрики превышен", text)
        send_telegram(t["notify_telegram"], text)