# -*- coding: utf-8 -*-
"""ЛР5. Integration Gateway (из ЛР3), подготовлен к контейнеризации:
адрес Billing берётся из переменной окружения, порт - из PORT,
слушатель привязан к 0.0.0.0, добавлен /health для probes."""
import logging
import os
import xml.etree.ElementTree as ET

import requests
from flask import Flask, jsonify, request

app = Flask(__name__)
logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("gateway")

BILLING = os.environ.get("BILLING_URL", "http://127.0.0.1:8002")
PORT = int(os.environ.get("PORT", "8001"))


def json_to_xml(payload: dict) -> str:
    """Преобразование JSON-запроса CRM в XML по контракту Billing."""
    root = ET.Element("InvoiceRequest")
    ET.SubElement(root, "CustomerId").text = payload.get("customerId", "")
    ET.SubElement(root, "Amount").text = str(payload.get("amount", ""))
    if payload.get("description"):
        ET.SubElement(root, "Description").text = payload["description"]
    return ET.tostring(root, encoding="unicode")


def xml_to_dict(xml_text: str) -> dict:
    """Преобразование XML-ответа Billing в JSON-структуру."""
    root = ET.fromstring(xml_text)
    data = {"status": root.findtext("Status", ""),
            "message": root.findtext("Message", "")}
    invoice_id = root.findtext("InvoiceId", "")
    if invoice_id:
        data["invoiceId"] = invoice_id
    return data


@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "gateway"})


@app.post("/api/gateway/submitInvoice")
def submit_invoice():
    payload = request.get_json(silent=True)
    if payload is None or not isinstance(payload, dict):
        return jsonify({"error": "InvalidJSON",
                        "message": "Ожидается JSON-объект"}), 400
    log.info("Received JSON from CRM, converting to XML...")
    xml_req = json_to_xml(payload)
    log.info("Вызов Billing: %s", xml_req)
    try:
        resp = requests.post(BILLING + "/api/billing/invoice",
                             data=xml_req.encode("utf-8"),
                             headers={"Content-Type": "application/xml"},
                             timeout=5)
    except requests.exceptions.RequestException as exc:
        log.error("Billing недоступен: %s", exc)
        return jsonify({"status": "error", "error": "BillingUnavailable",
                        "message": "Billing service not responding"}), 502
    log.info("Received XML from Billing, converting to JSON...")
    data = xml_to_dict(resp.text)
    # нормализация статуса для CRM: Created -> created, Error -> error
    data["status"] = {"Created": "created",
                      "Error": "error"}.get(data["status"], data["status"])
    data["billingResponseCode"] = resp.status_code
    return jsonify(data)


if __name__ == "__main__":
    log.info("Gateway запущен на 0.0.0.0:%d", PORT)
    app.run(host="0.0.0.0", port=PORT, debug=False)
