# Деплой MapCamp (Астория) на Railway
# 1) railway login   (в браузере — завершить redirect на localhost)
# 2) powershell -ExecutionPolicy Bypass -File deploy-railway.ps1

Set-Location $PSScriptRoot
$ErrorActionPreference = "Stop"

Write-Host "Проверка авторизации Railway..." -ForegroundColor Cyan
railway whoami
if ($LASTEXITCODE -ne 0) {
    Write-Host "CLI не авторизован. Выполните: railway login" -ForegroundColor Yellow
    exit 1
}

if (-not (Test-Path ".railway")) {
    Write-Host "Создание проекта..." -ForegroundColor Cyan
    railway init --name "mapcamp-astoriya"
}

Write-Host "Добавление PostgreSQL..." -ForegroundColor Cyan
railway add --database postgres

Write-Host "Переменные окружения..." -ForegroundColor Cyan
$secret = -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 50 | ForEach-Object { [char]$_ })
railway variable set SECRET_KEY=$secret DEBUG=False ALLOWED_HOSTS="*"
railway variable set PGDATABASE='${{Postgres.PGDATABASE}}' PGUSER='${{Postgres.PGUSER}}' PGPASSWORD='${{Postgres.PGPASSWORD}}' PGHOST='${{Postgres.PGHOST}}' PGPORT='${{Postgres.PGPORT}}'

Write-Host "Деплой..." -ForegroundColor Cyan
railway up --detach

Write-Host "Публичный домен..." -ForegroundColor Cyan
railway domain

Write-Host "Готово:" -ForegroundColor Green
railway open
