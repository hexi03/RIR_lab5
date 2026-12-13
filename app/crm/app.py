# -*- coding: utf-8 -*-
"""ЛР5. CRM-сервис (из ЛР3), подготовлен к контейнеризации:
URL зависимых сервисов берутся из переменных окружения, порт
настраивается через PORT, слушатель привязан к 0.0.0.0,
добавлен эндпоинт /health для probes Kubernetes."""
import logging
import os
import threading

import requests
from flask import Flask, jsonify, request

app = Flask(__name__)
logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("crm")

# Адреса соседних сервисов: в кластере подставляются имена DNS сервисов
GATEWAY = os.environ.get("GATEWAY_URL", "http://127.0.0.1:8001")
NOTIFY = os.environ.get("NOTIFY_URL", "http://127.0.0.1:8003")
PORT = int(os.environ.get("PORT", "8000"))


def publish_event(event: dict) -> None:
    """Имитация брокера: публикация события без ожидания результата."""
    try:
        requests.post(NOTIFY + "/api/notify", json=event, timeout=3)
        log.info("Событие %s опубликовано в Notification", event["event"])
    except requests.exceptions.RequestException as exc:
        log.warning("Не удалось доставить событие: %s", exc)


@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "crm"})


@app.post("/api/crm/createInvoice")
def create_invoice():
    payload = request.get_json(silent=True)
    if payload is None or not isinstance(payload, dict):
        return jsonify({"status": "error", "error": "InvalidJSON",
                        "message": "Тело запроса должно быть JSON"}), 400
    customer_id = payload.get("customerId")
    amount = payload.get("amount")
    # валидация: ошибки не передаются в Billing и Notification
    if not isinstance(customer_id, str) or not customer_id:
        return jsonify({"status": "error", "error": "ValidationError",
                        "message": "Field 'customerId' is required"}), 400
    if not isinstance(amount, (int, float)) or amount <= 0:
        return jsonify({"status": "error", "error": "ValidationError",
                        "message": "Field 'amount' is required"}), 400
    log.info("Получен запрос на создание счёта: %s, %.2f руб.",
             customer_id, amount)
    # синхронный вызов Billing через Gateway (request/response)
    try:
        resp = requests.post(GATEWAY + "/api/gateway/submitInvoice",
                             json=payload, timeout=5)
    except requests.exceptions.RequestException:
        log.error("Gateway/Billing недоступен")
        return jsonify({"status": "error", "error": "BillingUnavailable",
                        "message": "Billing service not responding"}), 500
    if resp.status_code >= 500:
        log.error("Billing недоступен: Gateway вернул %d", resp.status_code)
        return jsonify({"status": "error", "error": "BillingUnavailable",
                        "message": "Billing service not responding"}), 500
    data = resp.json()
    if data.get("status") != "created":
        log.warning("Billing вернул ошибку: %s", data.get("message"))
        return jsonify({"status": "error", "error": "BillingError",
                        "message": data.get("message", "Billing error")}), 200
    # асинхронное уведомление: CRM не ждёт обработки события
    event = {"event": "InvoiceCreated", "invoiceId": data["invoiceId"],
             "customerId": customer_id, "amount": amount}
    threading.Thread(target=publish_event, args=(event,),
                     daemon=True).start()
    log.info("Счёт %s создан, событие отправлено", data["invoiceId"])
    return jsonify({"invoiceId": data["invoiceId"], "status": "created",
                    "amount": amount,
                    "message": "Invoice created successfully"})


if __name__ == "__main__":
    log.info("CRM запущен на 0.0.0.0:%d", PORT)
    app.run(host="0.0.0.0", port=PORT, debug=False)
