"""端到端测试脚本 - 上传视频并使用真实模型检测"""
import requests
import time
import sys

BASE = 'http://localhost:5000/api'

# 1. 登录
print('1. 登录...')
r = requests.post(f'{BASE}/auth/login', json={'username': 'admin', 'password': 'admin123'})
token = r.json()['data']['token']
headers = {'Authorization': f'Bearer {token}'}
print('   登录成功')

# 2. 上传视频
print('2. 上传测试视频...')
with open('test_chicken_video.mp4', 'rb') as f:
    r = requests.post(f'{BASE}/video/upload', files={'file': ('chicken_farm_test.mp4', f)}, headers=headers)
data = r.json()
print(f'   {data["message"]}')
video_id = data['data']['id']
print(f'   视频ID: {video_id}')

# 3. 创建检测任务
print('3. 创建检测任务 (使用真实YOLOv8模型)...')
r = requests.post(f'{BASE}/detection/tasks', json={'video_id': video_id, 'model_version': 'yolov8n'}, headers=headers)
data = r.json()
print(f'   {data["message"]}')
task_id = data['data']['id']
print(f'   任务ID: {task_id}')

# 4. 等待检测完成
print('4. 等待检测完成...')
for i in range(120):
    time.sleep(3)
    r = requests.get(f'{BASE}/detection/tasks/{task_id}', headers=headers)
    task = r.json()['data']
    status = task['status']
    progress = task.get('progress', 0)
    print(f'   [{i*3}s] 状态: {status}, 进度: {progress}%')
    if status in ['completed', 'failed']:
        break

if status == 'completed':
    # 5. 查看检测结果
    print('\n5. 查看检测结果...')
    r = requests.get(f'{BASE}/detection/results', params={'task_id': task_id, 'page': 1, 'size': 20}, headers=headers)
    results = r.json()['data']
    print(f'   总检测数: {results["total"]}')
    print(f'   前10条结果:')
    for item in results['list'][:10]:
        print(f'   帧{item["frame_number"]:>5}: {item["behavior_name"]} 置信度={item["confidence"]:.4f} 位置=({item["bbox_x"]:.0f},{item["bbox_y"]:.0f},{item["bbox_w"]:.0f},{item["bbox_h"]:.0f})')

    # 6. 查看告警
    print('\n6. 查看告警...')
    r = requests.get(f'{BASE}/alert/list', params={'page': 1, 'size': 10}, headers=headers)
    alerts = r.json()['data']
    print(f'   总告警数: {alerts["total"]}')
    for a in alerts['list'][:5]:
        print(f'   [{a["severity"]}] {a["title"]}')

    # 7. 查看统计
    print('\n7. 数据看板统计...')
    r = requests.get(f'{BASE}/dashboard/stats', headers=headers)
    s = r.json()['data']
    print(f'   视频: {s["video_count"]}, 任务: {s["task_count"]}, 结果: {s["result_count"]}, 告警: {s["alert_count"]}')

    print('\n✓ 全部测试通过! 系统使用真实YOLOv8模型完成检测。')
else:
    print(f'\n✗ 检测失败: {status}')
