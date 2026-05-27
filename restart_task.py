import requests
import time

r = requests.post('http://localhost:5000/api/auth/login', json={'username':'admin','password':'admin123'})
token = r.json()['data']['token']
h = {'Authorization': 'Bearer ' + token}

# Restart task 6
r = requests.post('http://localhost:5000/api/detection/tasks/6/restart', headers=h)
print('Restart:', r.json())

# Monitor progress
for i in range(30):
    time.sleep(5)
    r = requests.get('http://localhost:5000/api/detection/tasks/6', headers=h)
    t = r.json()['data']
    print(f"[{i*5}s] Task 6: status={t['status']}, progress={t['progress']}%")
    if t['status'] in ('completed', 'failed'):
        break
