import requests
BASE = 'http://localhost:5000/api'
r = requests.post(BASE+'/auth/login', json={'username':'admin','password':'admin123'})
token = r.json()['data']['token']
h = {'Authorization': 'Bearer ' + token}
r = requests.get(BASE+'/detection/tasks', params={'page':1,'size':5}, headers=h)
tasks = r.json()['data']['list']
for t in tasks:
    print('Task %d: status=%s, progress=%s, video=%s' % (t['id'], t['status'], t['progress'], t['video_name']))
