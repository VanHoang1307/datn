# Nén lại video MP4 (H.264) bằng bộ chuyển mã có sẵn của Windows (Media Foundation qua WinRT).
# OpenCV trên Windows ghi H.264 với bitrate rất cao; script này mã hoá lại ở bitrate chọn trước.
# Dùng: powershell -ExecutionPolicy Bypass -File tools/nen_video.ps1 -In vao.mp4 -Out ra.mp4 -Kbps 2500
param(
    [Parameter(Mandatory)] [string]$In,
    [Parameter(Mandatory)] [string]$Out,
    [int]$Kbps = 2500
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$methods = [System.WindowsRuntimeSystemExtensions].GetMethods()
$asTaskOp = $methods | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | Select-Object -First 1
$asTaskProgress = $methods | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncActionWithProgress`1' } | Select-Object -First 1
function Wait-Op($op, [type]$type) { $t = $asTaskOp.MakeGenericMethod($type).Invoke($null, @($op)); $t.Wait(-1) | Out-Null; $t.Result }

[Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime] | Out-Null
[Windows.Storage.StorageFolder, Windows.Storage, ContentType = WindowsRuntime] | Out-Null
[Windows.Media.Transcoding.MediaTranscoder, Windows.Media.Transcoding, ContentType = WindowsRuntime] | Out-Null
[Windows.Media.MediaProperties.MediaEncodingProfile, Windows.Media.MediaProperties, ContentType = WindowsRuntime] | Out-Null

$inPath = (Resolve-Path -LiteralPath $In).Path
$outFull = [System.IO.Path]::GetFullPath($Out)
$src = Wait-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync($inPath)) ([Windows.Storage.StorageFile])
$folder = Wait-Op ([Windows.Storage.StorageFolder]::GetFolderFromPathAsync([System.IO.Path]::GetDirectoryName($outFull))) ([Windows.Storage.StorageFolder])
$dst = Wait-Op ($folder.CreateFileAsync([System.IO.Path]::GetFileName($outFull), [Windows.Storage.CreationCollisionOption]::ReplaceExisting)) ([Windows.Storage.StorageFile])

# Giữ nguyên kích thước và tốc độ khung hình của video gốc, chỉ đổi bitrate.
$srcProfile = Wait-Op ([Windows.Media.MediaProperties.MediaEncodingProfile]::CreateFromFileAsync($src)) ([Windows.Media.MediaProperties.MediaEncodingProfile])
$profile = [Windows.Media.MediaProperties.MediaEncodingProfile]::CreateMp4([Windows.Media.MediaProperties.VideoEncodingQuality]::HD1080p)
$profile.Video.Width = $srcProfile.Video.Width
$profile.Video.Height = $srcProfile.Video.Height
$profile.Video.FrameRate.Numerator = $srcProfile.Video.FrameRate.Numerator
$profile.Video.FrameRate.Denominator = $srcProfile.Video.FrameRate.Denominator
$profile.Video.Bitrate = [uint32]($Kbps * 1000)
$profile.Audio = $null

$transcoder = New-Object Windows.Media.Transcoding.MediaTranscoder
$prepared = Wait-Op ($transcoder.PrepareFileTranscodeAsync($src, $dst, $profile)) ([Windows.Media.Transcoding.PrepareTranscodeResult])
if (-not $prepared.CanTranscode) { throw "Không chuyển mã được: $($prepared.FailureReason)" }
$task = $asTaskProgress.MakeGenericMethod([double]).Invoke($null, @($prepared.TranscodeAsync()))
$task.Wait(-1) | Out-Null
"OK {0} MB" -f [math]::Round((Get-Item -LiteralPath $outFull).Length / 1MB, 1)
