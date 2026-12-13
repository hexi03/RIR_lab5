# Входные переменные инфраструктуры (terraform plan -var 'cpus=4')
variable "cluster_name" {
  description = "Имя профиля minikube"
  type        = string
  default     = "lab5"
}

variable "cpus" {
  description = "Число vCPU у узла кластера"
  type        = number
  default     = 2
}

variable "memory" {
  description = "Память узла кластера"
  type        = string
  default     = "4g"
}

variable "kubernetes_version" {
  description = "Версия Kubernetes (пусто - последняя поддерживаемая)"
  type        = string
  default     = ""
}

variable "addons" {
  description = "Дополнения minikube (провижинеры storage нужны для PVC)"
  type        = list(string)
  default     = ["default-storageclass", "storage-provisioner"]
}
