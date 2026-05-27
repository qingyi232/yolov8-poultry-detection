# -*- coding: utf-8 -*-
"""Full system check against requirements document"""
import requests, time, os, sys

BASE = 'http://localhost:5000'
passed = 0
failed = 0

def check(name, ok, detail=''):
    global passed, failed
    tag = 'PASS' if ok else 'FAIL'
    msg = f"[{tag}] {name}"
    if detail:
        msg += f" - {detail}"
    sys.stdout.buffer.write((msg + '\n').encode('utf-8'))
    sys.stdout.flush()
    if ok:
        passed += 1
    else:
        failed += 1
    return ok

# ===== 1. Web Access =====
r = requests.get(f'{BASE}/')
check('Web homepage accessible', r.status_code == 200, f'HTTP {r.status_code}')

# ===== 2. Auth - Admin login =====
r = requests.post(f'{BASE}/api/auth/login', json={'username':'admin','password':'admin123'})
admin_token = r.json().get('data',{}).get('token','')
check('Admin login (admin/admin123)', bool(admin_token))
admin_h = {'Authorization': f'Bearer {admin_token}'}

# ===== 3. Auth - Operator login =====
r = requests.post(f'{BASE}/api/auth/login', json={'username':'operator1','password':'123456'})
check('Operator login (operator1/123456)', bool(r.json().get('data',{}).get('token','')))

# ===== 4. Auth - Viewer login =====
r = requests.post(f'{BASE}/api/auth/login', json={'username':'viewer1','password':'123456'})
check('Viewer login (viewer1/123456)', bool(r.json().get('data',{}).get('token','')))

# ===== 5. User info =====
r = requests.get(f'{BASE}/api/auth/info', headers=admin_h)
check('Get user info', r.json().get('data',{}).get('username') == 'admin')

# ===== 6. User management =====
r = requests.get(f'{BASE}/api/auth/users', headers=admin_h)
udata = r.json().get('data', [])
ulist = udata if isinstance(udata, list) else udata.get('list', [])
check('User management - list', len(ulist) >= 3, f'{len(ulist)} users')

# ===== 7. Video management =====
r = requests.get(f'{BASE}/api/video/list', headers=admin_h, params={'page':1,'size':100})
videos = r.json().get('data',{}).get('list',[])
check('Video management - list', len(videos) >= 5, f'{len(videos)} videos')

# ===== 8. Video upload =====
test_video = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'test_chicken_video.mp4')
if os.path.exists(test_video):
    with open(test_video, 'rb') as f:
        r = requests.post(f'{BASE}/api/video/upload', headers=admin_h, files={'file': ('test_upload.mp4', f, 'video/mp4')})
    check('Video upload', r.json().get('code') == 200)
else:
    check('Video upload', False, 'test video file not found')

# ===== 9. Detection tasks - list =====
r = requests.get(f'{BASE}/api/detection/tasks', headers=admin_h)
tasks = r.json().get('data',{}).get('list',[])
check('Detection tasks - list', len(tasks) >= 4, f'{len(tasks)} tasks')

# ===== 10. Create detection task =====
r = requests.get(f'{BASE}/api/video/list', headers=admin_h, params={'page':1,'size':100})
vlist = r.json().get('data',{}).get('list',[])
vid = None
for v in vlist:
    if 'test' in v.get('original_name','').lower() or 'upload' in v.get('original_name','').lower():
        vid = v['id']
        break
if not vid and vlist:
    vid = vlist[-1]['id']

new_task_id = None
if vid:
    r = requests.post(f'{BASE}/api/detection/tasks', headers=admin_h, json={'video_id': vid, 'model_version': 'yolov8n'})
    new_task_id = r.json().get('data',{}).get('id')
    check('Create detection task', r.json().get('code') == 200, f'task_id={new_task_id}')
else:
    check('Create detection task', False, 'no video available')

# ===== 11. Wait for detection to complete =====
if new_task_id:
    sys.stdout.buffer.write(f'  Waiting for task {new_task_id}...\n'.encode('utf-8'))
    final_status = 'unknown'
    final_progress = 0
    for i in range(90):
        time.sleep(3)
        r = requests.get(f'{BASE}/api/detection/tasks/{new_task_id}', headers=admin_h)
        t = r.json().get('data',{})
        final_status = t.get('status','')
        final_progress = t.get('progress', 0)
        if i % 10 == 0:
            sys.stdout.buffer.write(f'    [{i*3}s] status={final_status}, progress={final_progress}%\n'.encode('utf-8'))
            sys.stdout.flush()
        if final_status in ('completed', 'failed'):
            break
    check('Detection task completed', final_status == 'completed', f'status={final_status}, progress={final_progress}%')
else:
    check('Detection task completed', False, 'no task created')

# ===== 12. Detection results =====
r = requests.get(f'{BASE}/api/detection/results', headers=admin_h, params={'size':200})
total_results = r.json().get('data',{}).get('total',0)
check('Detection results', total_results > 0, f'{total_results} results')

# ===== 13. 5 behavior types coverage =====
r = requests.get(f'{BASE}/api/detection/statistics', headers=admin_h)
stats = r.json().get('data',[])
all_behaviors = set(s['behavior_type'] for s in stats)
expected = {'standing', 'eating', 'drinking', 'limping', 'crouching'}
check('5 behavior types (standing/eating/drinking/limping/crouching)', expected.issubset(all_behaviors), f'found: {all_behaviors}')

# ===== 14. Behavior statistics =====
check('Behavior statistics API', len(stats) > 0, f'{len(stats)} types')
for s in stats:
    sys.stdout.buffer.write(f"    {s['behavior_name']}: {s['count']}x ({s['percentage']}%) conf={s['avg_confidence']:.3f}\n".encode('utf-8'))
sys.stdout.flush()

# ===== 15. Behavior trend =====
r = requests.get(f'{BASE}/api/detection/trend', headers=admin_h)
trend = r.json().get('data',{})
check('Behavior trend API', len(trend.get('task_ids',[])) > 0, f"{len(trend.get('task_ids',[]))} tasks")

# ===== 16. Alert management =====
r = requests.get(f'{BASE}/api/alert/list', headers=admin_h, params={'size':100})
alerts = r.json().get('data',{}).get('list',[])
check('Alert management - list', len(alerts) >= 5, f'{len(alerts)} alerts')

# ===== 17. Alert statistics =====
r = requests.get(f'{BASE}/api/alert/stats', headers=admin_h)
alert_stats = r.json().get('data',{})
check('Alert statistics', alert_stats.get('total',0) > 0, f"total={alert_stats.get('total',0)}")

# ===== 18. Dashboard stats =====
r = requests.get(f'{BASE}/api/dashboard/stats', headers=admin_h)
dash = r.json().get('data',{})
check('Dashboard - basic stats', dash.get('video_count',0) > 0,
    f"videos={dash.get('video_count')}, tasks={dash.get('task_count')}, results={dash.get('result_count')}, alerts={dash.get('alert_count')}")

# ===== 19. Dashboard - behavior distribution =====
r = requests.get(f'{BASE}/api/dashboard/behavior-distribution', headers=admin_h)
bd = r.json().get('data',[])
check('Dashboard - behavior distribution', len(bd) > 0, f'{len(bd)} types')

# ===== 20. Dashboard - recent alerts =====
r = requests.get(f'{BASE}/api/dashboard/recent-alerts', headers=admin_h)
ra = r.json().get('data',[])
check('Dashboard - recent alerts', len(ra) > 0, f'{len(ra)} alerts')

# ===== 21. Dashboard - recent tasks =====
r = requests.get(f'{BASE}/api/dashboard/recent-tasks', headers=admin_h)
rt = r.json().get('data',[])
check('Dashboard - recent tasks', len(rt) > 0, f'{len(rt)} tasks')

# ===== 22. Camera management =====
r = requests.get(f'{BASE}/api/system/cameras', headers=admin_h)
cams = r.json().get('data',{})
cam_list = cams.get('list', []) if isinstance(cams, dict) else cams
check('Camera management', len(cam_list) >= 4, f'{len(cam_list)} cameras')

# ===== 23. System logs =====
r = requests.get(f'{BASE}/api/system/logs', headers=admin_h)
logs_data = r.json().get('data',{})
log_list = logs_data.get('list', []) if isinstance(logs_data, dict) else logs_data
check('System logs', len(log_list) >= 10, f'{len(log_list)} logs')

# ===== 24. Change password =====
r = requests.post(f'{BASE}/api/auth/change-password', headers=admin_h,
    json={'old_password':'admin123','new_password':'admin123'})
check('Change password API', r.json().get('code') == 200)

# ===== 25. Image detection =====
if os.path.exists(test_video):
    import cv2
    cap = cv2.VideoCapture(test_video)
    ret, frame = cap.read()
    cap.release()
    if ret:
        tmp = 'tmp_test_frame.jpg'
        cv2.imwrite(tmp, frame)
        with open(tmp, 'rb') as f:
            r = requests.post(f'{BASE}/api/detection/detect-image', headers=admin_h, files={'file': ('test.jpg', f, 'image/jpeg')})
        img_det = r.json().get('data',{})
        check('Image detection API', r.json().get('code') == 200, f"{img_det.get('total',0)} detections")
        os.remove(tmp)
    else:
        check('Image detection API', False, 'cannot read video frame')

# ===== 26. Model file =====
model_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'backend', 'models_weights', 'chicken_behavior_best.pt')
check('YOLOv8 trained model file', os.path.exists(model_path))

# ===== 27. Dataset config =====
ds_yaml = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'model_training', 'chicken_behavior.yaml')
check('Dataset config (chicken_behavior.yaml)', os.path.exists(ds_yaml))

# ===== 28. Training script =====
train_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'model_training', 'scripts', 'train.py')
check('Training script (train.py)', os.path.exists(train_script))

# ===== 29. Data augmentation script =====
aug_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'model_training', 'scripts', 'augment_data.py')
check('Data augmentation script', os.path.exists(aug_script))

# ===== 30. Restart failed task =====
r = requests.get(f'{BASE}/api/detection/tasks', headers=admin_h)
tasks = r.json().get('data',{}).get('list',[])
failed_tasks = [t for t in tasks if t['status'] == 'failed']
if failed_tasks:
    r = requests.post(f'{BASE}/api/detection/tasks/{failed_tasks[0]["id"]}/restart', headers=admin_h)
    check('Restart failed task API', r.json().get('code') == 200)
else:
    check('Restart failed task API', True, 'no failed tasks (OK)')

# ===== SUMMARY =====
sys.stdout.buffer.write(f'\n{"="*60}\n'.encode('utf-8'))
sys.stdout.buffer.write(f'Result: {passed}/{passed+failed} passed\n'.encode('utf-8'))
if failed == 0:
    sys.stdout.buffer.write('ALL CHECKS PASSED! System is complete!\n'.encode('utf-8'))
else:
    sys.stdout.buffer.write(f'WARNING: {failed} items failed\n'.encode('utf-8'))
sys.stdout.flush()
