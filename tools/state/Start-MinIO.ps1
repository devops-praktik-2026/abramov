# Хранилище файла состояния OpenTofu: MinIO в контейнере на этом компьютере.
#
#     .\tools\state\Start-MinIO.ps1
#
# Что делает:
#   1. спрашивает учебный пароль (или берёт его из $env:AWS_SECRET_ACCESS_KEY);
#   2. поднимает контейнер praktikum-state с постоянным томом praktikum-state-data
#      (повторный запуск ничего не пересоздаёт, данные переживают перезапуск);
#   3. создаёт bucket praktikum-state и включает в нём версионирование;
#   4. задаёт в ТЕКУЩЕМ окне PowerShell AWS_ACCESS_KEY_ID и AWS_SECRET_ACCESS_KEY —
#      по ним tofu заходит в хранилище. В файлы пароль не пишется.
#
# Панель: http://127.0.0.1:9001 (пользователь praktikum).
# Хранилище живёт отдельно от стенда: tofu destroy его не трогает.
[CmdletBinding()]
param(
    [SecureString]$Password
)
$ErrorActionPreference = 'Stop'

# Образы закреплены по digest: на Docker Hub MinIO больше не публикуется,
# поэтому берётся сборка Chainguard. Обновлять — только осознанно.
$ServerImage = 'cgr.dev/chainguard/minio@sha256:d55f7d1f66811a6c43e045dcbda56809e1d7517af3e873db801970799a4a30b1'
$ClientImage = 'cgr.dev/chainguard/minio-client@sha256:42e12600bb3c827e81f6d65edd19d1f627f781963c614061b8b00d4453b02a86'
$Name   = 'praktikum-state'
$Volume = 'praktikum-state-data'
$User   = 'praktikum'
$Bucket = 'praktikum-state'

if ($Password) {
    $plain = [System.Net.NetworkCredential]::new('', $Password).Password
} elseif ($env:AWS_SECRET_ACCESS_KEY) {
    $plain = $env:AWS_SECRET_ACCESS_KEY
} else {
    $secure = Read-Host -AsSecureString 'Учебный пароль хранилища (не короче 8 символов)'
    $plain = [System.Net.NetworkCredential]::new('', $secure).Password
}
if ($plain.Length -lt 8) { throw 'Пароль короче 8 символов: MinIO его не примет.' }

# docker пишет предупреждения в stderr; в PowerShell 5.1 при Stop это ошибка.
$ErrorActionPreference = 'Continue'

# Пароль передаётся в docker только через переменные окружения (-e ИМЯ без
# значения), поэтому не виден в командной строке и истории.
$env:MINIO_ROOT_USER = $User
$env:MINIO_ROOT_PASSWORD = $plain
$env:MC_HOST_state = "http://${User}:$([uri]::EscapeDataString($plain))@127.0.0.1:9000"
try {
    $existing = docker ps -a --filter "name=^${Name}$" --format '{{.State}}'
    if (-not $existing) {
        docker run -d --name $Name `
            -p 127.0.0.1:9000:9000 -p 127.0.0.1:9001:9001 `
            -v "${Volume}:/data" `
            -e MINIO_ROOT_USER -e MINIO_ROOT_PASSWORD `
            --restart unless-stopped `
            $ServerImage server /data --console-address ':9001' | Out-Null
        if ($LASTEXITCODE -ne 0) { throw 'Не удалось создать контейнер хранилища.' }
        Write-Host "Создан контейнер $Name с томом $Volume"
    } elseif ($existing -ne 'running') {
        docker start $Name | Out-Null
        Write-Host "Запущен существующий контейнер $Name"
    } else {
        Write-Host "Контейнер $Name уже работает"
    }

    $ready = $false
    foreach ($i in 1..30) {
        try {
            $r = Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 'http://127.0.0.1:9000/minio/health/live'
            if ($r.StatusCode -eq 200) { $ready = $true; break }
        } catch { Start-Sleep -Seconds 1 }
    }
    if (-not $ready) { throw 'Хранилище не ответило за 30 секунд: docker logs praktikum-state' }

    $mc = @('run', '--rm', '--network', "container:$Name", '-e', 'MC_HOST_state', $ClientImage)
    docker @mc mb --ignore-existing "state/$Bucket" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Не удалось создать bucket: неверный пароль для существующего хранилища?' }
    docker @mc version enable "state/$Bucket" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Не удалось включить версионирование.' }
    Write-Host "Bucket $Bucket готов, версионирование включено"
} finally {
    Remove-Item Env:MINIO_ROOT_PASSWORD, Env:MC_HOST_state, Env:MINIO_ROOT_USER -ErrorAction SilentlyContinue
}

$env:AWS_ACCESS_KEY_ID = $User
$env:AWS_SECRET_ACCESS_KEY = $plain
Write-Host 'В этом окне заданы AWS_ACCESS_KEY_ID и AWS_SECRET_ACCESS_KEY: можно работать с tofu.'
