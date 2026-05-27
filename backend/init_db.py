"""
数据库初始化脚本 - 创建表并插入示例数据
运行方式: python init_db.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app import create_app
from models import db, User, Video, DetectionTask, DetectionResult, Alert, SystemLog, CameraSource
from datetime import datetime, timedelta
import random


def init_database():
    app = create_app()
    with app.app_context():
        # 清空并重建所有表
        db.drop_all()
        db.create_all()
        print('数据库表创建成功')

        # ========== 1. 创建用户 ==========
        create_users()
        # ========== 2. 创建摄像头 ==========
        create_cameras()
        # ========== 3. 创建视频 ==========
        create_videos()
        # ========== 4. 创建检测任务 ==========
        create_tasks()
        # ========== 5. 创建检测结果 ==========
        create_results()
        # ========== 6. 创建告警 ==========
        create_alerts()
        # ========== 7. 创建系统日志 ==========
        create_logs()

        print('所有示例数据插入完成！')


def create_users():
    users = [
        {'username': 'admin', 'password': 'admin123', 'role': 'admin',
         'real_name': '管理员', 'phone': '13800000001', 'email': 'admin@farm.com'},
        {'username': 'operator1', 'password': '123456', 'role': 'operator',
         'real_name': '张三', 'phone': '13800000002', 'email': 'zhangsan@farm.com'},
        {'username': 'viewer1', 'password': '123456', 'role': 'viewer',
         'real_name': '李四', 'phone': '13800000003', 'email': 'lisi@farm.com'},
    ]
    for u in users:
        user = User(
            username=u['username'], role=u['role'], real_name=u['real_name'],
            phone=u['phone'], email=u['email'], status=1,
            created_at=datetime.now() - timedelta(days=random.randint(30, 90)),
            last_login=datetime.now() - timedelta(hours=random.randint(1, 48))
        )
        user.set_password(u['password'])
        db.session.add(user)
    db.session.commit()
    print(f'创建 {len(users)} 个用户')


def create_cameras():
    cameras = [
        {'name': '1号鸡舍-东区', 'url': 'rtsp://192.168.1.101:554/stream1',
         'location': '1号鸡舍东侧', 'status': 'online', 'type': 'rtsp'},
        {'name': '1号鸡舍-西区', 'url': 'rtsp://192.168.1.102:554/stream1',
         'location': '1号鸡舍西侧', 'status': 'online', 'type': 'rtsp'},
        {'name': '2号鸡舍-中央', 'url': 'rtsp://192.168.1.103:554/stream1',
         'location': '2号鸡舍中央区域', 'status': 'offline', 'type': 'rtsp'},
        {'name': '室外活动区', 'url': 'rtsp://192.168.1.104:554/stream1',
         'location': '养殖场室外散养区', 'status': 'online', 'type': 'rtsp'},
    ]
    for c in cameras:
        cam = CameraSource(
            name=c['name'], url=c['url'], location=c['location'],
            status=c['status'], type=c['type'], created_by=1,
            created_at=datetime.now() - timedelta(days=60)
        )
        db.session.add(cam)
    db.session.commit()
    print(f'创建 {len(cameras)} 个摄像头')


def create_videos():
    videos = [
        {'filename': 'henhouse1_east_20240315.mp4', 'original_name': '1号鸡舍东区_20240315_上午巡检.mp4',
         'duration': 1800.0, 'resolution': '1920x1080', 'file_size': 524288000, 'status': 'completed'},
        {'filename': 'henhouse1_west_20240315.mp4', 'original_name': '1号鸡舍西区_20240315_下午喂食.mp4',
         'duration': 1200.0, 'resolution': '1920x1080', 'file_size': 358400000, 'status': 'completed'},
        {'filename': 'henhouse2_center_20240316.mp4', 'original_name': '2号鸡舍中央_20240316_晨间监控.mp4',
         'duration': 2400.0, 'resolution': '1280x720', 'file_size': 460800000, 'status': 'completed'},
        {'filename': 'outdoor_20240316.mp4', 'original_name': '室外活动区_20240316_散养观察.mp4',
         'duration': 900.0, 'resolution': '1920x1080', 'file_size': 268435456, 'status': 'pending'},
        {'filename': 'henhouse1_east_20240317.mp4', 'original_name': '1号鸡舍东区_20240317_异常行为记录.mp4',
         'duration': 600.0, 'resolution': '1920x1080', 'file_size': 178257920, 'status': 'completed'},
    ]
    for v in videos:
        video = Video(
            filename=v['filename'], original_name=v['original_name'],
            file_path=f"uploads/{v['filename']}", duration=v['duration'],
            resolution=v['resolution'], file_size=v['file_size'],
            status=v['status'], uploaded_by=1,
            created_at=datetime.now() - timedelta(days=random.randint(1, 20))
        )
        db.session.add(video)
    db.session.commit()
    print(f'创建 {len(videos)} 个视频')


def create_tasks():
    tasks_data = [
        {'video_id': 1, 'model_version': 'yolov8n', 'status': 'completed', 'progress': 100.0,
         'total_frames': 54000, 'processed_frames': 54000},
        {'video_id': 2, 'model_version': 'yolov8n', 'status': 'completed', 'progress': 100.0,
         'total_frames': 36000, 'processed_frames': 36000},
        {'video_id': 3, 'model_version': 'yolov8s', 'status': 'completed', 'progress': 100.0,
         'total_frames': 72000, 'processed_frames': 72000},
        {'video_id': 5, 'model_version': 'yolov8n', 'status': 'completed', 'progress': 100.0,
         'total_frames': 18000, 'processed_frames': 18000},
    ]
    base_time = datetime.now() - timedelta(days=5)
    for i, t in enumerate(tasks_data):
        start = base_time + timedelta(hours=i * 3)
        task = DetectionTask(
            video_id=t['video_id'], model_version=t['model_version'],
            status=t['status'], progress=t['progress'],
            total_frames=t['total_frames'], processed_frames=t['processed_frames'],
            start_time=start, end_time=start + timedelta(minutes=random.randint(10, 45)),
            created_by=1, created_at=start
        )
        db.session.add(task)
    db.session.commit()
    print(f'创建 {len(tasks_data)} 个检测任务')


def create_results():
    behavior_types = ['standing', 'eating', 'drinking', 'limping', 'crouching']
    # 正常行为权重高，异常行为权重低（更真实）
    weights = [0.30, 0.30, 0.20, 0.10, 0.10]
    count = 0
    for task_id in [1, 2, 3, 4]:
        total = random.randint(80, 150)
        for _ in range(total):
            behavior = random.choices(behavior_types, weights=weights, k=1)[0]
            conf = round(random.uniform(0.65, 0.98), 4) if behavior in ['standing', 'eating', 'drinking'] \
                else round(random.uniform(0.50, 0.88), 4)
            result = DetectionResult(
                task_id=task_id,
                frame_number=random.randint(1, 50000),
                timestamp=round(random.uniform(0.0, 1800.0), 2),
                behavior_type=behavior,
                confidence=conf,
                bbox_x=round(random.uniform(50, 1600), 1),
                bbox_y=round(random.uniform(50, 900), 1),
                bbox_w=round(random.uniform(40, 200), 1),
                bbox_h=round(random.uniform(40, 200), 1),
                created_at=datetime.now() - timedelta(days=random.randint(1, 5))
            )
            db.session.add(result)
            count += 1
    db.session.commit()
    print(f'创建 {count} 条检测结果')


def create_alerts():
    alerts_data = [
        {'task_id': 1, 'alert_type': 'abnormal_behavior', 'severity': 'medium',
         'title': '1号鸡舍东区检测到跛行鸡只',
         'description': '在第12560帧检测到1只鸡出现跛行行为，置信度0.82，建议关注该区域鸡只健康状况。',
         'behavior_type': 'limping', 'confidence': 0.82, 'frame_number': 12560},
        {'task_id': 1, 'alert_type': 'health_warning', 'severity': 'high',
         'title': '1号鸡舍东区发现蜷缩鸡只',
         'description': '在第23400帧检测到2只鸡持续蜷缩不动，置信度0.76，可能存在健康问题，建议立即巡检。',
         'behavior_type': 'crouching', 'confidence': 0.76, 'frame_number': 23400},
        {'task_id': 2, 'alert_type': 'abnormal_behavior', 'severity': 'low',
         'title': '1号鸡舍西区采食量异常',
         'description': '下午喂食时段检测到采食行为鸡只数量偏少，仅占总数的35%，低于正常水平60%。',
         'behavior_type': 'eating', 'confidence': 0.71, 'frame_number': 8900},
        {'task_id': 3, 'alert_type': 'health_warning', 'severity': 'critical',
         'title': '2号鸡舍中央区域多只鸡异常蜷缩',
         'description': '晨间监控中检测到5只鸡持续蜷缩超过30分钟，置信度0.85，疑似群体性健康问题，请立即处理！',
         'behavior_type': 'crouching', 'confidence': 0.85, 'frame_number': 45000},
        {'task_id': 4, 'alert_type': 'abnormal_behavior', 'severity': 'medium',
         'title': '1号鸡舍东区跛行鸡只复现',
         'description': '在异常行为记录视频中再次检测到跛行鸡只，与前次告警位置相近，建议隔离观察。',
         'behavior_type': 'limping', 'confidence': 0.79, 'frame_number': 5600},
    ]
    for a in alerts_data:
        alert = Alert(
            task_id=a['task_id'], alert_type=a['alert_type'], severity=a['severity'],
            title=a['title'], description=a['description'],
            behavior_type=a['behavior_type'], confidence=a['confidence'],
            frame_number=a['frame_number'], is_read=random.choice([True, False]),
            handled=False, created_at=datetime.now() - timedelta(days=random.randint(1, 5))
        )
        db.session.add(alert)
    db.session.commit()
    print(f'创建 {len(alerts_data)} 条告警')


def create_logs():
    logs_data = [
        {'user_id': 1, 'action': '登录', 'module': '认证模块', 'detail': '管理员admin登录系统', 'ip': '192.168.1.10'},
        {'user_id': 1, 'action': '上传视频', 'module': '视频管理', 'detail': '上传视频: 1号鸡舍东区_20240315_上午巡检.mp4', 'ip': '192.168.1.10'},
        {'user_id': 1, 'action': '创建检测任务', 'module': '检测管理', 'detail': '创建检测任务，视频ID: 1，模型: yolov8n', 'ip': '192.168.1.10'},
        {'user_id': 2, 'action': '登录', 'module': '认证模块', 'detail': '操作员operator1登录系统', 'ip': '192.168.1.20'},
        {'user_id': 2, 'action': '上传视频', 'module': '视频管理', 'detail': '上传视频: 1号鸡舍西区_20240315_下午喂食.mp4', 'ip': '192.168.1.20'},
        {'user_id': 1, 'action': '处理告警', 'module': '告警管理', 'detail': '处理告警: 1号鸡舍东区检测到跛行鸡只', 'ip': '192.168.1.10'},
        {'user_id': 3, 'action': '登录', 'module': '认证模块', 'detail': '观察员viewer1登录系统', 'ip': '192.168.1.30'},
        {'user_id': 3, 'action': '查看报表', 'module': '数据看板', 'detail': '查看行为统计报表', 'ip': '192.168.1.30'},
        {'user_id': 1, 'action': '添加摄像头', 'module': '系统管理', 'detail': '添加摄像头: 室外活动区', 'ip': '192.168.1.10'},
        {'user_id': 2, 'action': '创建检测任务', 'module': '检测管理', 'detail': '创建检测任务，视频ID: 3，模型: yolov8s', 'ip': '192.168.1.20'},
    ]
    for i, l in enumerate(logs_data):
        log = SystemLog(
            user_id=l['user_id'], action=l['action'], module=l['module'],
            detail=l['detail'], ip_address=l['ip'],
            created_at=datetime.now() - timedelta(days=5) + timedelta(hours=i * 6)
        )
        db.session.add(log)
    db.session.commit()
    print(f'创建 {len(logs_data)} 条系统日志')


if __name__ == '__main__':
    init_database()
