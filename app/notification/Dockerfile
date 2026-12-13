# ЛР5. Образ Notification-сервиса (базовый образ со slim-вариантом Python)
FROM python:3.13-slim
WORKDIR /app
# Сначала зависимости - этот слой кешируется между сборками
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# Копируем исходный код приложения
COPY app.py .
# Порт, который слушает сервис внутри контейнера
EXPOSE 8003
# В контейнере Flask обязан слушать 0.0.0.0 (иначе недоступен извне)
CMD ["python", "app.py"]
