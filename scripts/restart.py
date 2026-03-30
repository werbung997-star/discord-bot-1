import paramiko, time
c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect('176.97.210.72', port=22, username='Administrator', password='cWM7T3rbm6e0Phdq', timeout=30)

def run(cmd, t=30):
    _, so, se = c.exec_command(cmd, timeout=t)
    out = so.read().decode(errors='replace').strip()
    err = se.read().decode(errors='replace').strip()
    if out: print(out[:300])
    if err: print('ERR:', err[:200])

print('=== STOPPE Backend ===')
run('powershell -Command "Get-Process python* | Stop-Process -Force -ErrorAction SilentlyContinue"')
time.sleep(3)
run('netstat -an | findstr ":8000"')

print('\n=== STARTE Backend ===')
run('schtasks /Run /TN "AioBotBackend"')
time.sleep(15)

print('\n=== Health-Check ===')
run('powershell -Command "try { (Invoke-RestMethod http://localhost:8000/health)|ConvertTo-Json } catch { $_.Exception.Message }"')
run('netstat -an | findstr ":8000"')
c.close()
print('Fertig!')
