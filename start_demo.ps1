# Khởi động bản demo TLU Smart Parking trên Windows.
#   1. Bật MySQL/MariaDB của XAMPP nếu chưa chạy
#   2. Tạo/kiểm tra CSDL và dữ liệu mẫu (python -m app.seed)
#   3. Chạy server FastAPI, tự nhận diện mỗi $AutoDetectSeconds giây, mở trình duyệt
# Dùng: chuột phải -> Run with PowerShell, hoặc nhấp đúp start_demo.bat
# -PrepareOnly: chỉ làm bước 1, 2 rồi thoát (VS Code gọi trước khi chạy máy chủ hoặc kiểm thử)
param(
    [int]$AutoDetectSeconds = 10,
    [int]$Port = 8000,
    [switch]$NoBrowser,
    [switch]$PrepareOnly
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

function Stop-WithError([string]$message) {
    Write-Host $message -ForegroundColor Red
    if (-not $PrepareOnly) { Read-Host 'Nhấn Enter để thoát' }
    exit 1
}

$python = if ($env:TLU_PYTHON) { $env:TLU_PYTHON } else { 'D:\venvs\datn\Scripts\python.exe' }
if (-not (Test-Path -LiteralPath $python)) {
    Stop-WithError ("Không tìm thấy Python của môi trường đồ án: $python`n" +
                    'Tạo môi trường: xem mục "Cài đặt" trong README_Demo_TLU_Smart_Parking.md')
}

function Test-Port([int]$p) {
    $client = New-Object System.Net.Sockets.TcpClient
    try { $client.ConnectAsync('127.0.0.1', $p).Wait(500) -and $client.Connected } catch { $false } finally { $client.Dispose() }
}

if (-not (Test-Port 3306)) {
    $xampp = @('D:\xampp', 'C:\xampp') | Where-Object { Test-Path "$_\mysql\bin\mysqld.exe" } | Select-Object -First 1
    if (-not $xampp) { Stop-WithError 'MySQL chưa chạy và không tìm thấy XAMPP. Hãy bật MySQL rồi chạy lại.' }
    Write-Host "Đang bật MySQL (XAMPP tại $xampp)..."
    # MariaDB 10.4 của XAMPP có lúc tự dừng ngay sau khi bật ("InnoDB: Failing assertion: slot", os0file.cc
    # trong mysql_error.log). Lỗi nằm ở phần đọc/ghi bất đồng bộ gốc của Windows (IOCP) nên tắt nó đi
    # (innodb-use-native-aio=0); không nạp lại bộ đệm cũ (ib_buffer_pool); bộ đệm 256 MB thay cho 16 MB.
    # Các tuỳ chọn này chỉ đổi cách MySQL đọc/ghi tệp, dữ liệu không đổi. my.ini của XAMPP cũng đã ghi như vậy.
    $mysqlArgs = @("--defaults-file=`"$xampp\mysql\bin\my.ini`"", '--standalone', '--innodb-buffer-pool-load-at-startup=0',
                   '--innodb-use-native-aio=0', '--innodb-buffer-pool-size=256M')
    Start-Process -FilePath "$xampp\mysql\bin\mysqld.exe" -ArgumentList $mysqlArgs -WindowStyle Hidden
    $deadline = (Get-Date).AddSeconds(30)
    while (-not (Test-Port 3306)) {
        if ((Get-Date) -gt $deadline) { Stop-WithError 'MySQL không khởi động được.' }
        Start-Sleep -Milliseconds 500
    }
}
Write-Host 'MySQL đã sẵn sàng.' -ForegroundColor Green

$env:PYTHONIOENCODING = 'utf-8'
& $python -m app.seed
if ($LASTEXITCODE -ne 0) { Stop-WithError 'Lỗi khi tạo dữ liệu.' }
if ($PrepareOnly) { exit 0 }

$url = "http://127.0.0.1:$Port"
# Mở trình duyệt khi server đã sẵn sàng (nạp YOLOv8m mất vài giây).
if (-not $NoBrowser) { Start-Job -ArgumentList $url -ScriptBlock {
    param($u)
    for ($i = 0; $i -lt 120; $i++) {
        try { Invoke-WebRequest "$u/login" -UseBasicParsing -TimeoutSec 2 | Out-Null; Start-Process $u; break }
        catch { Start-Sleep -Seconds 1 }
    }
} | Out-Null }

$env:TLU_AUTO_DETECT_SECONDS = "$AutoDetectSeconds"
Write-Host "Server: $url  (tự nhận diện mỗi $AutoDetectSeconds giây). Nhấn Ctrl+C để dừng." -ForegroundColor Green
# uvicorn ghi log ra stderr: không coi đó là lỗi của PowerShell.
$ErrorActionPreference = 'Continue'
& $python -m uvicorn app.main:app --host 127.0.0.1 --port $Port
