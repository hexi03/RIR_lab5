# Основной ресурс: локальный кластер Kubernetes (minikube).
# При изменение переменных (например, cpus: 2 -> 4) повторный
# terraform apply обновит только затронутые параметры.
resource "minikube_cluster" "lab5" {
  cluster_name       = var.cluster_name
  cpus               = var.cpus
  memory             = var.memory
  addons             = var.addons
  nodes              = 1
  kubernetes_version = var.kubernetes_version
}

# Опционально (шаг 4.2 методички): установка Helm-чарта из Terraform.
# Провайдер helm подключает kubeconfig от кластера выше. Раскомментируйте,
# если хотите управлять приложением тем же инструментом, что и инфраструктурой:
#
# provider "helm" {
#   kubernetes {
#     config_path = "~/.kube/config"
#   }
# }
#
# resource "helm_release" "integration_app" {
#   name             = "integration-release"
#   chart            = "../helm/integration-chart"
#   namespace        = "dev"
#   create_namespace = true
#   set {
#     name  = "imageTags.crm"
#     value = "1.0"
#   }
# }
