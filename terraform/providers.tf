# ЛР5, этап 4. Infrastructure as Code: кластер Kubernetes создаётся
# декларативно. Для локального стенда используется провайдер minikube -
# terraform apply сам выполнит minikube start с заданными параметрами
# (аналог примера с AWS EKS из методички, но локальный и бесплатный).
terraform {
  required_version = ">= 1.5.0"
  required_providers {
    minikube = {
      source  = "scott-the-programmer/minikube"
      version = ">= 0.4.2"
    }
  }
}
