variable "aiven_api_token" {
  description = "Token de API da conta Aiven"
  type        = string
  sensitive   = true
}

variable "aiven_project_name" {
  description = "Nome do projeto na Aiven"
  type        = string
}

variable "cloud_name" {
  description = "Regiao de nuvem do plano gratuito"
  type        = string
}