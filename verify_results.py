import requests

r = requests.post('http://localhost:5000/api/auth/login', json={'username':'admin','password':'admin123'})
token = r.json()['data']['token']
h = {'Authorization': 'Bearer ' + token}

# Check task 6 results
r = requests.get('http://localhost:5000/api/detection/results', headers=h, params={'task_id': 6, 'size': 100})
data = r.json()['data']
print(f"Task 6 检测结果: {data['total']} 条")
for res in data['list'][:10]:
    print(f"  帧{res['frame_number']}: {res['behavior_name']}({res['behavior_type']}) 置信度={res['confidence']:.3f}")

# Check alerts for task 6
r = requests.get('http://localhost:5000/api/alert/list', headers=h, params={'size': 50})
alerts = r.json()['data']['list']
task6_alerts = [a for a in alerts if a.get('task_id') == 6]
print(f"\nTask 6 告警: {len(task6_alerts)} 条")
for a in task6_alerts[:5]:
    print(f"  {a['title']} - {a['description'][:50]}")

# Check dashboard stats
r = requests.get('http://localhost:5000/api/dashboard/stats', headers=h)
stats = r.json()['data']
print(f"\n仪表盘统计:")
print(f"  视频总数: {stats.get('video_count', 'N/A')}")
print(f"  任务总数: {stats.get('task_count', 'N/A')}")
print(f"  检测结果: {stats.get('result_count', 'N/A')}")
print(f"  告警数量: {stats.get('alert_count', 'N/A')}")

# Check behavior distribution
r = requests.get('http://localhost:5000/api/detection/statistics', headers=h)
stats_data = r.json()['data']
print(f"\n行为分布:")
for s in stats_data:
    print(f"  {s['behavior_name']}: {s['count']}次 ({s['percentage']}%) 平均置信度={s['avg_confidence']:.3f}")
