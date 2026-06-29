$ErrorActionPreference = 'Stop'

$archive = 'D:\spark-3.5.8-bin-hadoop3.tgz'
$expectedBytes = 401378872L
$sparkHome = 'D:\spark'
$log = 'D:\spark-install.log'

function Write-InstallLog([string]$message) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $message" | Tee-Object -FilePath $log -Append
}

Write-InstallLog 'Waiting for Spark archive download to complete.'
while ($true) {
    if (Test-Path -LiteralPath $archive) {
        $length = (Get-Item -LiteralPath $archive).Length
        if ($length -eq $expectedBytes) { break }
    }
    Start-Sleep -Seconds 15
}

if (Test-Path -LiteralPath $sparkHome) {
    throw 'D:\spark already exists; refusing to overwrite it.'
}

Write-InstallLog 'Archive complete. Extracting Spark.'
tar -xzf $archive -C 'D:\'
Rename-Item -LiteralPath 'D:\spark-3.5.8-bin-hadoop3' -NewName 'spark'
Remove-Item -LiteralPath $archive -Force

[Environment]::SetEnvironmentVariable('SPARK_HOME', $sparkHome, 'User')
$userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
if ($userPath -notlike '*D:\spark\bin*') {
    [Environment]::SetEnvironmentVariable('Path', ($userPath.TrimEnd(';') + ';D:\spark\bin'), 'User')
}

Write-InstallLog 'Running Spark version verification.'
& "$sparkHome\bin\spark-submit.cmd" --version 2>&1 | Tee-Object -FilePath $log -Append
Write-InstallLog 'Spark installation completed successfully.'
