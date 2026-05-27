import requests
import sys
sys.path.insert(0, 'backend')

# Check video file path
from config import Config
import os

r = requests.post('http://localhost:5000/api/auth/login', json={'username':'admin','password':'admin123'})
token = r.json()['data']['token']
h = {'Authorization': 'Bearer ' + token}

# Get task 6 detail
r = requests.get('http://localhost:5000/api/detection/tasks/6', headers=h)
t = r.json()['data']
print(f"Task 6: video_id={t['video_id']}")

# Get video detail
r = requests.get('http://localhost:5000/api/video/list', headers=h, params={'page':1, 'size':100})
videos = r.json()['data']['list']
for v in videos:
    print(f"Video {v['id']}: {v.get('original_name','')} path={v.get('file_path','')}")

# Check model file
model_path = os.path.join('backend', 'models_weights', 'chicken_behavior_best.pt')
print(f"\nModel exists: {os.path.exists(model_path)}, path: {os.path.abspath(model_path)}")

# Check upload folder
upload_dir = os.path.join('backend', 'uploads')
if os.path.exists(upload_dir):
    files = os.listdir(upload_dir)
    print(f"Upload dir files: {files[:10]}")
else:
    print(f"Upload dir not found: {upload_dir}")
