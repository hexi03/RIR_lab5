# -*- coding: utf-8 -*-
"""ЛР5. Billing-сервис (из ЛР3), подготовлен к контейнеризации:
файл счётчика задаётся переменной окружения STATE_FILE (в поде
Kubernetes по умолчанию /tmp, при желании монтируется PVC),
порт - из PORT, слушатель привязан к 0.0.0.0, добавлен /health."""
import itertools
import json
import logging
import os
import xml.etree.ElementTree as ET

from flask import Flask, request, Response, jsonify

app = Flask(__name__)
logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("billing")

INVOICES = {}
STATE_FILE = os.environ.get("STATE_FILE", "/tmp/lab5_state.json")
PORT = int(os.environ.get("PORT", "8002"))


def next_number():
    n = 1001
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            n = json.load(f).get("next", 1001)
    with open(STATE_FILE, "w") as f:
        json.dump({"next": n + 1}, f)
    return n


def xml_response(root: ET.Element) -> Response:
    return Response(ET.tostring(root, encoding="unicode"),
                    mimetype="application/xml")


@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "billing"})


@app.post("/api/billing/invoice")
def create_invoice():
    try:
        req = ET.fromstring(request.data)
    except ET.ParseError:
        log.warning("Получен невалидный XML")
        root = ET.Element("InvoiceResponse")
        ET.SubElement(root, "Status").text = "Error"
        ET.SubElement(root, "Message").text = "Invalid request: bad XML"
        return xml_response(root)
    customer = req.findtext("CustomerId", "").strip()
    amount_text = req.findtext("Amount", "").strip()
    description = req.findtext("Description", "").strip()
    root = ET.Element("InvoiceResponse")
    if not amount_text:
        log.warning("Пропущено поле Amount")
        ET.SubElement(root, "Status").text = "Error"
        ET.SubElement(root, "Message").text = \
            "Invalid request: missing Amount"
        return xml_response(root)
    amount = float(amount_text)
    if amount > 50000:
        log.warning("Отказ: превышен кредитный лимит (%.2f)", amount)
        ET.SubElement(root, "Status").text = "Error"
        ET.SubElement(root, "Message").text = "Credit limit exceeded"
        return xml_response(root)
    invoice_id = "INV-%d" % next_number()
    INVOICES[invoice_id] = {"customer": customer, "amount": amount,
                            "description": description}
    log.info("Creating invoice for Customer %s, Amount %.2f -> %s",
             customer, amount, invoice_id)
    ET.SubElement(root, "InvoiceId").text = invoice_id
    ET.SubElement(root, "Status").text = "Created"
    ET.SubElement(root, "Message").text = "Invoice created successfully"
    return xml_response(root)


@app.get("/api/billing/invoice/<invoice_id>")
def get_invoice(invoice_id):
    inv = INVOICES.get(invoice_id)
    root = ET.Element("InvoiceResponse")
    if inv is None:
        ET.SubElement(root, "Status").text = "Error"
        ET.SubElement(root, "Message").text = "Invoice not found"
        return xml_response(root)
    ET.SubElement(root, "InvoiceId").text = invoice_id
    ET.SubElement(root, "Status").text = "Created"
    ET.SubElement(root, "Amount").text = str(inv["amount"])
    return xml_response(root)


if __name__ == "__main__":
    log.info("Billing запущен на 0.0.0.0:%d", PORT)
    app.run(host="0.0.0.0", port=PORT, debug=False)
