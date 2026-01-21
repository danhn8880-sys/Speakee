# ssh -L 6010:localhost:6010 -L 9010:localhost:9010 -L 6379:localhost:6379 -L 8001:localhost:8001 -L 8002:localhost:8002 server-gpu.phuocnguyn.id.vn
# chưa chạy đc
# ssh -o ServerAliveInterval=60 -L 6010:localhost:6010 -L 9010:localhost:9010 -L 6379:localhost:6379 -L 8001:localhost:8004 -L 8002:localhost:8005 server-gpu.phuocnguyn.id.vn

$ErrorActionPreference = "Stop"

function Load-Env {
    param($Path = ".env")
    if (Test-Path $Path) {
        Get-Content $Path | ForEach-Object {
            $line = $_.Trim()
            if ($line -and -not $line.StartsWith("#")) {
                if ($line -match '^([^=]+)=(.*)$') {
                    $key = $Matches[1].Trim()
                    $value = $Matches[2].Trim().Trim("'").Trim('"') # Loại bỏ dấu ngoặc kép nếu có
                    # Set vào cả Environment và Scope local để chắc chắn
                    Set-Item -Path "Env:\$key" -Value $value
                    Set-Variable -Name $key -Value $value -Scope Script
                }
            }
        }
    }
}

# 1. Load file .env
Load-Env

# Sử dụng biến local đã load hoặc biến môi trường
$HOST_TO_CONNECT = if ($SSH_HOST) { $SSH_HOST } else { $env:SSH_HOST }
$PORTS_TO_FORWARD = if ($SSH_FORWARD_PORTS) { $SSH_FORWARD_PORTS } else { $env:SSH_FORWARD_PORTS }

if (-not $HOST_TO_CONNECT) {
    Write-Host "LỖI: Không tìm thấy SSH_HOST trong .env" -ForegroundColor Red
    exit 1
}

# 2. Xây dựng tham số Port Forwarding
$portArgs = @()
if ($PORTS_TO_FORWARD) {
    # Tách bằng dấu cách hoặc dấu phẩy
    $ports = $PORTS_TO_FORWARD -split "[\s,]+" 
    foreach ($p in $ports) {
        if ($p.Trim()) {
            $portArgs += "-L"
            $portArgs += $p.Trim()
        }
    }
}

# 3. Kiểm tra và dọn dẹp tiến trình cũ (Tùy chọn)
$existing = Get-CimInstance Win32_Process -Filter "Name = 'ssh.exe'" | Where-Object { $_.CommandLine -like "*$HOST_TO_CONNECT*" }
if ($existing) {
    Write-Host "Đang có một kết nối tới $HOST_TO_CONNECT. Đang tắt để khởi động lại..." -ForegroundColor Yellow
    Stop-Process -Id $existing.ProcessId -Force
}

# 4. Chạy lệnh SSH
Write-Host "🚀 Đang thiết lập Forwarding tới: $HOST_TO_CONNECT" -ForegroundColor Cyan
Write-Host "Ports: $PORTS_TO_FORWARD" -ForegroundColor Gray

# Thêm tham số -o StrictHostKeyChecking=accept-new để tránh bị treo khi kết nối lần đầu
& ssh -o ServerAliveInterval=60 -o ExitOnForwardFailure=yes -o StrictHostKeyChecking=accept-new $portArgs $HOST_TO_CONNECT -N

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Lỗi: SSH tunnel thất bại (Exit Code: $LASTEXITCODE)." -ForegroundColor Red
}