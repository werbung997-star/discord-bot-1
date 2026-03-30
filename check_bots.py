import paramiko
import urllib.request
import json
import time

API_KEY = "aiobot_super_secret_api_key_change_this_now_xyz987"

# Bot neu starten via API
req = urllib.request.Request(
    'http://176.97.210.72:8000/api/bots/1/restart',
    method='POST',
    headers={'X-API-Key': API_KEY, 'Content-Type': 'application/json'}
)
try:
    with urllib.request.urlopen(req, timeout=15) as resp:
        print("Restart:", resp.status, resp.read().decode())
except Exception as e:
    print("Restart Fehler:", e)

time.sleep(5)

# Status prüfen
req2 = urllib.request.Request(
    'http://176.97.210.72:8000/api/bots',
    headers={'X-API-Key': API_KEY}
)
try:
    with urllib.request.urlopen(req2, timeout=10) as resp:
        data = json.loads(resp.read().decode())
        for b in data:
            print(f"[{b['id']}] {b['bot_name']} — {b['status']} — PID: {b.get('pid')}")
except Exception as e:
    print("Status Fehler:", e)

# Log nach Start
c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect('176.97.210.72', username='Administrator', password='cWM7T3rbm6e0Phdq', timeout=10)
time.sleep(3)
_, o, _ = c.exec_command('powershell -Command "Get-Content C:\\aiobot\\hosted_bots\\1\\bot.log -Tail 20 -ErrorAction SilentlyContinue"')
print("\n=== bot.log ===")
print(o.read().decode())
c.close()
