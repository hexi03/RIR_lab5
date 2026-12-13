#!/bin/bash
# ЛР5. Сборка образов всех компонентов интеграции (шаг 1.2 методички).
# Вариант A (рекомендуется для minikube): сборка прямо во внутренний
# демон minikube - образы сразу видны кластеру, registry не нужен:
#   eval $(minikube docker-env)
#   bash build_all.sh
# Вариант B: обычная сборка на хосте, затем загрузка в minikube:
#   bash build_all.sh && minikube image load integration/crm:1.0 ...
set -e
VERSION="${1:-1.0}"
for svc in crm gateway billing notification; do
  echo "=== docker build integration/$svc:$VERSION ==="
  docker build -t "integration/$svc:$VERSION" "$svc"
done
echo "=== docker images ==="
docker images | grep integration/ | grep "$VERSION"
