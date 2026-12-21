# Значения, которые могут отличаться у разных пар.
# Паролей здесь нет: они приходят снаружи (см. db_password).

variable "project_name" {
  description = "Приставка в именах создаваемых объектов"
  type        = string
  default     = "praktikum"
}

variable "ssh_public_key_path" {
  description = "Путь к вашему открытому ключу — он кладётся на «серверы»"
  type        = string
  default     = "~/.ssh/id_ed25519.pub"
}

variable "server_count" {
  description = "Сколько учебных «серверов» поднимать"
  type        = number
  default     = 2
}

variable "ssh_base_port" {
  description = "Первый порт для входа на «серверы»: 2201, 2202, …"
  type        = number
  default     = 2201
}

variable "app_base_port" {
  description = "Первый порт приложения на «серверах»: 8101, 8102, …"
  type        = number
  default     = 8101
}

variable "db_user" {
  description = "Пользователь базы данных"
  type        = string
  default     = "praktikum"
}

# Значения по умолчанию нет намеренно: пароль в репозитории не хранится.
# Передаётся переменной окружения TF_VAR_db_password или личным файлом
# terraform.tfvars (он в .gitignore, образец — terraform.tfvars.example).
variable "db_password" {
  description = "Пароль базы данных стенда"
  type        = string
  sensitive   = true
}

variable "db_name" {
  description = "Имя базы данных"
  type        = string
  default     = "accounts"
}

variable "db_port" {
  description = "Порт, на котором база данных видна на вашей машине"
  type        = number
  default     = 5432
}
