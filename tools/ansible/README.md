# Переход от занятия 5 к Ansible

OpenTofu и Docker продолжают работать в обычном PowerShell на компьютере студента. Сохраняются прежние `infra/terraform`, `.terraform`, `terraform.tfstate` и Windows SSH-ключ. Ansible запускается отдельно в Linux-контейнере. В нем нет OpenTofu, другого Docker-демона или нового состояния стенда.

## Подготовка

Скопируйте содержимое этой папки в `tools/ansible` **прежней рабочей копии** репозитория пары. Из корня этого репозитория в PowerShell:

```powershell
docker version
tofu version
docker build -t praktikum-ansible:14.6 tools/ansible
.\tools\ansible\Start-Ansible.ps1
```

Для ключа с другим именем укажите прежний файл, которому соответствует открытый ключ занятия 5:

```powershell
.\tools\ansible\Start-Ansible.ps1 -PrivateKey "$env:USERPROFILE\.ssh\my_course_key"
```

Скрипт открывает Bash в `/workspace/infra/ansible`. Это **та же** папка `infra/ansible` проекта Windows, подключенная для чтения. Файлы редактируют и создают в Windows; контейнер сразу видит изменения. OpenTofu по-прежнему выполняют в другом окне PowerShell.

Существующий закрытый ключ подключается для чтения и временно копируется в память контейнера с правами `0600`. Права и содержимое оригинала Windows не меняются. Внутри контейнера Ansible получает путь через `ANSIBLE_PRIVATE_KEY_FILE`. Сам ключ не включается в образ и не копируется на целевые серверы.

Если ключ защищён парольной фразой, в открытом Bash выполните:

```bash
eval "$(ssh-agent -s)"
ssh-add "$ANSIBLE_PRIVATE_KEY_FILE"
```

Введите существующую парольную фразу. Это требуется для текущего сеанса; создавать новый ключ или менять образ сервера не нужно.

## Подключение к серверам

В PowerShell создайте `infra/ansible/inventory.ini` из образца. **Исходный образец, выданный до занятия 5, содержит `127.0.0.1`: замените оба `ansible_host` в своей рабочей копии на `host.docker.internal`, сохранив порты.** Для контейнера Ansible это адрес Windows:

```ini
[app]
server-1 ansible_host=host.docker.internal ansible_port=2201
server-2 ansible_host=host.docker.internal ansible_port=2202

[app:vars]
ansible_user=deploy
ansible_python_interpreter=/usr/bin/python3
ansible_ssh_common_args='-o StrictHostKeyChecking=accept-new -o UserKnownHostsFile=/dev/null'
```

Последний параметр относится только к пересоздаваемым учебным контейнерам. В Bash Ansible выполните:

```bash
ansible-inventory -i inventory.ini --graph
ansible -i inventory.ini app -m wait_for_connection -a 'timeout=60'
ansible -i inventory.ini app -m ping
ansible-playbook -i inventory.ini site.yml --syntax-check
ansible-playbook -i inventory.ini site.yml
```

| Команда/проверка | Где выполняется | Адрес |
| --- | --- | --- |
| `tofu`, `docker`, `git`, сборка wheel | Windows PowerShell | Прежний проект и состояние Windows |
| Вход `ssh` с Windows | Windows PowerShell | `127.0.0.1:2201` или `2202` |
| Подключение Ansible по SSH | Контейнер Ansible | `host.docker.internal:2201` или `2202` |
| Внешняя проверка `curl.exe` | Windows PowerShell | `127.0.0.1:8101` или `8102` |
| Модуль `uri` | Целевой сервер | `127.0.0.1:8000` |
| Backend MinIO | OpenTofu на Windows | `127.0.0.1:9000` |

Для завершения сеанса контейнера выполните `exit`. Скрипт удаляет временный контейнер, его настройки и копию ключа; серверы, проект и state Windows сохраняются.

При неинтерактивном использовании скрипт принимает массив команд, например:

```powershell
.\tools\ansible\Start-Ansible.ps1 -NonInteractive -Command @('ansible', '-i', 'inventory.ini', 'app', '-m', 'ping')
```
