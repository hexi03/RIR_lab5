# Выводимые параметры кластера для подключения kubectl и helm.
# Провайдер minikube также сам прописывает профиль в ~/.kube/config,
# поэтому после apply обычный kubectl сразу указывает на кластер.
output "cluster_name" {
  description = "Имя кластера (профиль minikube)"
  value       = minikube_cluster.lab5.cluster_name
}

output "api_server_host" {
  description = "Адрес API-сервера Kubernetes"
  value       = minikube_cluster.lab5.host
}

output "api_server_port" {
  description = "Порт API-сервера Kubernetes"
  value       = minikube_cluster.lab5.apiserver_port
}

output "cluster_ca_certificate" {
  description = "CA-сертификат кластера (base64)"
  value       = minikube_cluster.lab5.cluster_ca_certificate
  sensitive   = true
}
