# Записывает список серверов для Ansible из состояния стенда.
#
#     cd infra/terraform
#     ./Write-Inventory.ps1
#
# Почему не `tofu output -raw ansible_inventory > ...`: в Windows PowerShell 5.1
# перенаправление > пишет файл в UTF-16, и Ansible его не читает. Здесь файл
# сохраняется в UTF-8 без BOM и с переводами строк LF.
[CmdletBinding()]
param(
    [string]$OutFile = (Join-Path $PSScriptRoot '..\ansible\inventory.ini')
)
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    $lines = & tofu output -raw ansible_inventory
    if ($LASTEXITCODE -ne 0) { throw 'tofu output не сработал: стенд создан (tofu apply)?' }
} finally {
    Pop-Location
}
$text = (($lines -join "`n").TrimEnd()) + "`n"
$path = [System.IO.Path]::GetFullPath($OutFile)
[System.IO.File]::WriteAllText($path, $text, (New-Object System.Text.UTF8Encoding($false)))
Write-Host "Записан $path"
