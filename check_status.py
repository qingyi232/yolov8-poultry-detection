import requests

r = requests.get('http://localhost:5000/')
print('Homepage:', r.status_code)

r = requests.post('http://localhost:5000/api/auth/login', json={'username':'admin','password':'admin123'})
token = r.json()['data']['token']
h = {'Authorization': 'Bearer ' + token}

r = requests.get('http://localhost:5000/api/detection/tasks', headers=h)
tasks = r.json()['data']['list']
for t in tasks:
    print(f"Task {t['id']}: status={t['status']}, progress={t['progress']}, video={t.get('video_name','')}")
