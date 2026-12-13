# -*- coding: utf-8 -*-
"""ЛР5. Notification-сервис (из ЛР3), подготовлен к контейнеризации:
задержка доставки задаётся переменной окружения SEND_DELAY_SEC,
порт - из PORT, слушатель привязан к 0.0.0.0, добавлен /health."""
import logging
import os
import threading
import time

from flask import Flask, jsonify, request

app = Flask(__name__)
logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("notification")

NOTIFICATIONS = {}   # customerId -> список уведомлений
SEND_DELAY_SEC = float(os.environ.get("SEND_DELAY_SEC", "2"))
PORT = int(os.environ.get("PORT", "8003"))


def deliver(event: dict) -> None:
    """Отправка уведомления в фоновом потоке (после имитации задержки)."""
    time.sleep(SEND_DELAY_SEC)
    text = ("Уважаемый клиент %s, ваш счёт %s на сумму %s создан."
            % (event["customerId"], event["invoiceId"], event["amount"]))
    cid = event["customerId"]
    NOTIFICATIONS.setdefault(cid, []).append(
        {"invoiceId": event["invoiceId"], "amount": event["amount"],
         "text": text, "sent_at": time.time()})
    log.info("Уведомление доставлено: %s", text)


@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "notification"})


@app.post("/api/notify")
def notify():
    event = request.get_json(silent=True)
    if event is None or "customerId" not in event:
        return jsonify({"error": "InvalidEvent"}), 400
    log.info("Received event %s for Customer %s, sending notification...",
             event.get("event", "?"), event["customerId"])
    # брокер имитируется fire-and-forget: обработка не блокирует издателя
    threading.Thread(target=deliver, args=(event,), daemon=True).start()
    return jsonify({"status": "received"})


@app.get("/api/notifications")
def all_notifications():
    return jsonify({"count": sum(len(v) for v in NOTIFICATIONS.values()),
                    "items": NOTIFICATIONS})


@app.get("/api/notifications/<customer_id>")
def by_customer(customer_id):
    return jsonify({"customerId": customer_id,
                    "notifications": NOTIFICATIONS.get(customer_id, [])})


if __name__ == "__main__":
    log.info("Notification запущен на 0.0.0.0:%d", PORT)
    app.run(host="0.0.0.0", port=PORT, debug=False)
