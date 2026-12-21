# Что описание отдаёт наружу после применения.
# Посмотреть: tofu output
#
# Главный смысл этого файла: отсюда адреса «серверов»
# будут сами попадать в список серверов для сценария настройки, и никто
# больше не будет вписывать их руками.

output "database_url" {
  description = "Готовая строка подключения к базе данных стенда"
  value       = "postgresql+psycopg://${var.db_user}:${var.db_password}@localhost:${var.db_port}/${var.db_name}"
  sensitive   = true
}

output "servers" {
  description = "Учебные «серверы»: имя, порт для входа и порт приложения"
  value = [
    for index, container in docker_container.server : {
      name     = container.name
      ssh_port = var.ssh_base_port + index
      app_port = var.app_base_port + index
    }
  ]
}

# Готовый список серверов для сценария настройки. Адреса берутся из
# созданных контейнеров, руками их никто не вписывает:
#     ./Write-Inventory.ps1      (Windows PowerShell)
#     tofu output -raw ansible_inventory > ../ansible/inventory.ini   (Linux, macOS)
#
# host.docker.internal — потому что Ansible работает в контейнере
# tools/ansible, а для него localhost — это сам контейнер.
output "ansible_inventory" {
  description = "Список серверов для Ansible, собранный из созданных контейнеров"
  value = <<-EOT
    [app]
    ${join("\n", [
  for index, server in docker_container.server :
  "${trimprefix(server.name, "${var.project_name}-")} ansible_host=host.docker.internal ansible_port=${var.ssh_base_port + index}"
])}

    [app:vars]
    ansible_user=deploy
    ansible_python_interpreter=/usr/bin/python3
    ansible_ssh_common_args='-o StrictHostKeyChecking=accept-new -o UserKnownHostsFile=/dev/null'
  EOT
}
