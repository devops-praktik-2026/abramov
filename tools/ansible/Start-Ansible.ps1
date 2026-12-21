[CmdletBinding()]
param(
    [string]$RepoRoot = (Get-Location).Path,
    [string]$PrivateKey = (Join-Path $env:USERPROFILE '.ssh/id_ed25519'),
    [string]$Image = 'praktikum-ansible:14.6',
    [string[]]$Command = @('bash'),
    [switch]$NonInteractive
)
$ErrorActionPreference = 'Stop'
$repoSource = (Resolve-Path -LiteralPath $RepoRoot).Path
$keySource = (Resolve-Path -LiteralPath $PrivateKey).Path
if (-not (Test-Path -LiteralPath (Join-Path $repoSource 'infra/ansible/site.yml'))) {
    throw 'Run from the existing course repository root, or pass -RepoRoot.'
}
$dockerArguments = @('run', '--rm')
if (-not $NonInteractive) { $dockerArguments += '-it' }
$dockerArguments += @(
    '--mount', "type=bind,source=$repoSource,target=/workspace,readonly",
    '--mount', "type=bind,source=$keySource,target=/run/key-source,readonly",
    '--tmpfs', '/run/ansible-ssh:mode=0700',
    $Image
)
$dockerArguments += $Command
# В Windows PowerShell 5.1 при ErrorActionPreference = Stop любая строка,
# которую docker пишет в stderr (например, предупреждение Python внутри
# контейнера), превращается в ошибку и обрывает запуск. Об успехе судим
# только по коду выхода.
$ErrorActionPreference = 'Continue'
& docker @dockerArguments
if ($LASTEXITCODE -ne 0) { throw "Ansible container exited with code $LASTEXITCODE" }
