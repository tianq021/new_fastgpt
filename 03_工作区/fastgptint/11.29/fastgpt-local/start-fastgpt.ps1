# FastGPT 本地部署一键启动 + root 密码重置
#
# 关于 root 密码（重要）：
#   FastGPT 网页登录时，前端会先对密码做 sha256，后端 schema 的 setter 再 hash 一次，
#   所以数据库里存的正常值是 sha256( sha256(明文) 的十六进制字符串 )，例如明文 1234 对应
#   756bc47cb5215dc3329ca7e1f7be33a2dad68990bb94b76d90aa07f4e44a233a
#   （app 每次启动 initRootUser 也会写成这个值）。
#   如果把它改成单层 sha256，网页就登不上了 —— 不要那样做。
#
# 用法：
#   .\start-fastgpt.ps1                  # 启动全部服务（不动密码）
#   .\start-fastgpt.ps1 -Password abc    # 启动并把 root 密码设为 abc
#   .\start-fastgpt.ps1 -ResetPassword   # 只重置 root 密码为 -Password（默认 1234）

param(
  [string]$Password = '1234',
  [switch]$ResetPassword
)

$ErrorActionPreference = 'Stop'
Set-Location -Path $PSScriptRoot

function Wait-Docker {
  param([int]$TimeoutSec = 180)
  $deadline = (Get-Date).AddSeconds($TimeoutSec)
  while ((Get-Date) -lt $deadline) {
    docker info --format '{{.ServerVersion}}' 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { return $true }
    Start-Sleep -Seconds 3
  }
  return $false
}

function Get-Sha256Hex([string]$Text) {
  $sha = [System.Security.Cryptography.SHA256]::Create()
  ($sha.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($Text)) | ForEach-Object { $_.ToString('x2') }) -join ''
}

function Set-RootPassword([string]$Plain) {
  # 与网页登录一致的存储值：sha256( sha256(明文) 的 hex 文本 )
  $hash = Get-Sha256Hex (Get-Sha256Hex $Plain)
  $js = 'db.users.updateOne({username:"root"},{$set:{password:"' + $hash + '"}})'
  docker exec fastgpt-mongo mongo -u myusername -p mypassword --authenticationDatabase admin fastgpt --quiet --eval $js | Out-Null
  if ($LASTEXITCODE -ne 0) { throw '写入 mongo 失败' }
  $check = ((docker exec fastgpt-mongo mongo -u myusername -p mypassword --authenticationDatabase admin fastgpt --quiet --eval 'print(db.users.findOne({username:"root"}).password)') -join '').Trim()
  if ($check -ne $hash) { throw "校验失败：库里是 $check" }
  Write-Host "      root 密码已写入（哈希 $($hash.Substring(0,12))…）" -ForegroundColor Green
}

if (-not $ResetPassword) {
  docker info --format '{{.ServerVersion}}' 2>$null | Out-Null
  if ($LASTEXITCODE -ne 0) {
    Write-Host '[1/3] 启动 Docker Desktop ...' -ForegroundColor Cyan
    $exe = "$env:LOCALAPPDATA\Programs\DockerDesktop\Docker Desktop.exe"
    if (Test-Path $exe) { Start-Process $exe } else { throw "未找到 Docker Desktop: $exe" }
  } else {
    Write-Host '[1/3] Docker 引擎已在运行' -ForegroundColor Green
  }
  if (-not (Wait-Docker)) { throw 'Docker 引擎 180 秒内未就绪' }

  Write-Host '[2/3] docker compose up -d ...' -ForegroundColor Cyan
  docker compose up -d
  if ($LASTEXITCODE -ne 0) { throw 'docker compose up -d 失败' }
} else {
  Write-Host '[1/3] -ResetPassword：跳过启动容器' -ForegroundColor Yellow
}

Write-Host '[3/3] 等待 FastGPT 就绪 ...' -ForegroundColor Cyan
$ok = $false
for ($i = 0; $i -lt 60; $i++) {
  try {
    $r = Invoke-WebRequest -Uri 'http://127.0.0.1:3000' -TimeoutSec 5 -UseBasicParsing
    if ($r.StatusCode -eq 200) { $ok = $true; break }
  } catch { }
  Start-Sleep -Seconds 3
}
if ($ok) { Write-Host '      app 已就绪' -ForegroundColor Green } else { Write-Host '      app 尚未响应' -ForegroundColor Yellow }

# 只有显式要求重置密码时才写库（默认不动，因为每次启动 app 自己会写成正常值）
if ($ResetPassword) {
  Set-RootPassword $Password
  Write-Host "      登录密码：$Password" -ForegroundColor White
}

Write-Host ''
Write-Host '完成。' -ForegroundColor Green
Write-Host '  访问地址: http://127.0.0.1:3000' -ForegroundColor White
Write-Host '  用户名:   root' -ForegroundColor White
Write-Host ''
Write-Host '提示：不要用单层 sha256 去改 root 密码，会导致网页登录失败。' -ForegroundColor Yellow
