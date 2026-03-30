$logfile = "C:\aiobot\backend_new.log"
$proc = Start-Process -FilePath "C:\Python312\python.exe" -ArgumentList "run_dashboard.py" -WorkingDirectory "C:\aiobot" -RedirectStandardOutput $logfile -RedirectStandardError "C:\aiobot\backend_err.log" -PassThru
Start-Sleep -Seconds 5
if ($proc.HasExited) {
    Write-Host "CRASHED - Exit code: $($proc.ExitCode)"
    Get-Content "C:\aiobot\backend_err.log" -Tail 20
} else {
    Write-Host "RUNNING - PID: $($proc.Id)"
}
