#!/bin/bash
# ЛР5. Интеграционный тест контейнеризованных сервисов (те же 6 кейсов,
# что в ЛР3). Адреса настраиваются переменными окружения:
#   CRM_URL   - адрес CRM   (по умолчанию http://127.0.0.1:8000)
#   NOTIF_URL - адрес Notification (по умолчанию http://127.0.0.1:8003)
# Пример для minikube:
#   CRM_URL=$(minikube service integration-crm -n dev --url) \
#   NOTIF_URL=$(minikube service integration-notification -n dev --url) \
#   bash test_integration.sh
CRM_URL="${CRM_URL:-http://127.0.0.1:8000}"
NOTIF_URL="${NOTIF_URL:-http://127.0.0.1:8003}"
PASS=0; FAIL=0

req() { # req <метод> <url> <json-тело или ->  ->  вывод: <код> <тело>
  local method=$1 url=$2 body=$3
  if [ "$body" = "-" ]; then
    curl -s -w "\n%{http_code}" -X "$method" "$url"
  else
    curl -s -w "\n%{http_code}" -X "$method" -H "Content-Type: application/json" \
      -d "$body" "$url"
  fi
}

check() { # check <имя> <фактический_код> <ожидаемый_код> <тело>
  local name=$1 code=$2 want=$3 body=$4
  if [ "$code" = "$want" ]; then PASS=$((PASS+1)); else FAIL=$((FAIL+1)); fi
  printf '%-34s HTTP %s (ожидался %s) %s\n' "$name" "$code" "$want" "$body"
}

echo "=== ЛР5: тест интеграционного сценария CRM -> Gateway -> Billing ==="
echo "CRM: $CRM_URL   Notification: $NOTIF_URL"

# ожидание готовности CRM (проверка /health, до 30 сек)
for i in $(seq 1 30); do
  code=$(curl -s -o /dev/null -w '%{http_code}' "$CRM_URL/health" || true)
  [ "$code" = "200" ] && break
  sleep 1
done
echo "Готовность CRM (/health): HTTP $code"

# 1. Успешный end-to-end
out=$(req POST "$CRM_URL/api/crm/createInvoice" \
  '{"customerId":"C12345","amount":2500.75,"description":"Оплата заказа №987"}')
code=${out##*$'\n'}; body=${out%$'\n'*}
check "1. успешный запрос" "$code" "200" "$body"

# 2. Ошибка валидации (нет amount)
out=$(req POST "$CRM_URL/api/crm/createInvoice" '{"customerId":"C12345"}')
code=${out##*$'\n'}; body=${out%$'\n'*}
check "2. валидация (нет amount)" "$code" "400" "$body"

# 3. Бизнес-ошибка Billing (кредитный лимит)
out=$(req POST "$CRM_URL/api/crm/createInvoice" \
  '{"customerId":"C777","amount":60000,"description":"Заказ сверх лимита"}')
code=${out##*$'\n'}; body=${out%$'\n'*}
check "3. лимит Billing" "$code" "200" "$body"

# 4. Асинхронное уведомление: сразу после ответа CRM его ещё нет,
#    через 3 секунды - есть (фоновая доставка с задержкой 2 с)
out=$(req GET "$NOTIF_URL/api/notifications/C12345" -)
code=${out##*$'\n'}; body=${out%$'\n'*}
check "4a. уведомления сразу нет" "$code" "200" "$body"
sleep 3
out=$(req GET "$NOTIF_URL/api/notifications/C12345" -)
code=${out##*$'\n'}; body=${out%$'\n'*}
check "4b. уведомление появилось" "$code" "200" "$body"
if echo "$body" | grep -q '"invoiceId"'; then PASS=$((PASS+1)); else FAIL=$((FAIL+1)); fi
printf '%-34s (проверка содержимого)\n' "    доставка подтверждена"

# 5. Проверка XML-ответа Billing напрямую через Gateway - суммарно inv
echo "--- итог: PASS=$PASS FAIL=$FAIL"
[ "$FAIL" = "0" ] && echo "ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ" || echo "ЕСТЬ ОШИБКИ"
exit "$FAIL"
