import urllib.request
import json

url = "http://localhost:8000/api/access-keys"
payload = {"name": "Admin Master Key", "key_value": "admin2024", "duration_hours": None}
data = json.dumps(payload).encode("utf-8")
headers = {
    "Content-Type": "application/json",
    "X-API-Key": "aiobot_super_secret_api_key_change_this_now_xyz987",
}

req = urllib.request.Request(url, data=data, headers=headers, method="POST")
try:
    with urllib.request.urlopen(req) as resp:
        result = json.loads(resp.read().decode())
        print("Key erstellt!")
        print(f"  Name:      {result['name']}")
        print(f"  Key-Wert:  {result['key_value']}")
        print(f"  Laeuft ab: {result['expires_at'] or 'Nie'}")
except urllib.error.HTTPError as e:
    body = e.read().decode()
    if "bereits vergeben" in body:
        print("Key 'admin2024' existiert bereits - du kannst ihn direkt benutzen!")
    else:
        print(f"Fehler {e.code}: {body}")
