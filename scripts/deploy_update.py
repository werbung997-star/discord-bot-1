import paramiko, time

HOST, USER, PASSWORD = "176.97.210.72", "Administrator", "cWM7T3rbm6e0Phdq"
LOCAL = r"C:\Users\hesse\OneDrive\Desktop\f"
REMOTE = "C:/aiobot"
PYTHON = r"C:\Python312\python.exe"

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, port=22, username=USER, password=PASSWORD, timeout=30)
sftp = c.open_sftp()

def run(cmd, ignore=False, t=120):
    _, so, se = c.exec_command(cmd, timeout=t)
    out = so.read().decode(errors='replace').strip()
    err = se.read().decode(errors='replace').strip()
    if out: print(f"  {out[:500]}")
    if err and not ignore: print(f"  ERR: {err[:300]}")
    return out

def upload(rel):
    import os
    lp = os.path.join(LOCAL, rel.replace("/", os.sep))
    rp = f"{REMOTE}/{rel}"
    try: sftp.put(lp, rp); print(f"  ✓ {rel}")
    except Exception as e: print(f"  ✗ {rel}: {e}")

print("[1] Dateien hochladen...")
upload("bot_manager.py")
upload("requirements.txt")
sftp.close()

print("\n[2] psutil installieren...")
run(f'"{PYTHON}" -m pip install psutil -q')

print("\n[3] Backend stoppen...")
run('powershell -Command "Get-Process python* | Stop-Process -Force -ErrorAction SilentlyContinue"', ignore=True)
time.sleep(3)

print("\n[4] Backend starten...")
run('schtasks /Run /TN "AioBotBackend"', ignore=True)
time.sleep(15)

print("\n[5] Health-Check...")
out = run('powershell -Command "try{(Invoke-RestMethod http://localhost:8000/health)|ConvertTo-Json}catch{$_.Exception.Message}"', ignore=True)
print(f"  {'=== OK ===' if 'ok' in out.lower() else 'FEHLER: ' + out[:100]}")

run('netstat -an | findstr ":8000"')
c.close()
print("\nFertig!")
