from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, DetectionTask, DetectionResult, Video, Alert, SystemLog
from datetime import datetime
from sqlalchemy import func
import threading
import os

detection_bp = Blueprint('detection', __name__)

BEHAVIOR_MAP = {
    'standing': '直立', 'eating': '采食', 'drinking': '饮水',
    'limping': '跛行', 'crouching': '蜷缩'
}


def run_detection_task(app, task_id):
    """在后台线程中执行检测任务 - 使用真实YOLOv8模型逐帧检测"""
    with app.app_context():
        task = DetectionTask.query.get(task_id)
        if not task:
            return

        task.status = 'running'
        task.start_time = datetime.now()
        db.session.commit()

        try:
            from detector import get_detector
            import cv2
            import traceback as tb_module
            detector = get_detector()
            print(f"[Task {task_id}] 模型加载状态: {detector.model is not None}")

            if detector.model is None:
                task.status = 'failed'
                task.end_time = datetime.now()
                db.session.commit()
                print(f"[Task {task_id}] 模型未加载，无法检测")
                return

            video = Video.query.get(task.video_id)
            if not video or not video.file_path:
                task.status = 'failed'
                task.end_time = datetime.now()
                db.session.commit()
                print(f"[Task {task_id}] 视频记录不存在或无路径, video_id={task.video_id}")
                return

            video_path = video.file_path
            if not os.path.isabs(video_path):
                video_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'backend', video_path)
            
            print(f"[Task {task_id}] 视频路径: {video_path}, 存在: {os.path.exists(video_path)}")

            if not os.path.exists(video_path):
                task.status = 'failed'
                task.end_time = datetime.now()
                db.session.commit()
                print(f"[Task {task_id}] 视频文件不存在: {video_path}")
                return

            # 打开视频获取信息
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                task.status = 'failed'
                task.end_time = datetime.now()
                db.session.commit()
                print(f"无法打开视频: {video.file_path}")
                return

            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS) or 30
            # CPU模式下加大间隔，每5秒检测一帧，大幅提速
            frame_interval = max(int(fps * 5), 150)
            task.total_frames = total_frames
            db.session.commit()

            frame_num = 0
            detect_count = 0
            last_progress = -1
            print(f"开始检测视频: {video.original_name}, 总帧数: {total_frames}, FPS: {fps}, 检测间隔: {frame_interval}帧")

            # 使用seek跳帧，避免逐帧读取浪费时间
            while frame_num < total_frames:
                cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
                ret, frame = cap.read()
                if not ret:
                    break

                # 缩小图片加速CPU推理
                h, w = frame.shape[:2]
                if w > 640:
                    scale = 640 / w
                    frame_resized = cv2.resize(frame, (640, int(h * scale)))
                else:
                    frame_resized = frame

                # 使用真实YOLOv8模型检测当前帧
                results = detector.model(frame_resized, conf=0.15, imgsz=640, verbose=False)
                detections = detector._parse_results(results, frame_num, fps)

                for det in detections:
                    result = DetectionResult(
                        task_id=task_id,
                        frame_number=det['frame_number'],
                        timestamp=det['timestamp'],
                        behavior_type=det['behavior_type'],
                        confidence=det['confidence'],
                        bbox_x=det['bbox_x'],
                        bbox_y=det['bbox_y'],
                        bbox_w=det['bbox_w'],
                        bbox_h=det['bbox_h'],
                        created_at=datetime.now()
                    )
                    db.session.add(result)
                    detect_count += 1

                    # 异常行为生成告警
                    if det.get('is_abnormal') and det['confidence'] > 0.2:
                        behavior_zh = BEHAVIOR_MAP.get(det['behavior_type'], det['behavior_type'])
                        alert = Alert(
                            task_id=task_id,
                            alert_type='abnormal_behavior' if det['behavior_type'] == 'limping' else 'health_warning',
                            severity='high' if det['confidence'] > 0.5 else 'medium',
                            title=f"检测到{behavior_zh}鸡只",
                            description=f"在第{det['frame_number']}帧(时间{det['timestamp']}s)检测到{behavior_zh}行为，置信度{det['confidence']:.2f}",
                            behavior_type=det['behavior_type'],
                            confidence=det['confidence'],
                            frame_number=det['frame_number'],
                            is_read=False, handled=False,
                            created_at=datetime.now()
                        )
                        db.session.add(alert)

                # 更新进度
                cur_progress = round(frame_num / total_frames * 100, 1) if total_frames > 0 else 0
                if cur_progress - last_progress >= 2.0:
                    task.processed_frames = frame_num
                    task.progress = cur_progress
                    db.session.commit()
                    last_progress = cur_progress
                    print(f"  进度: {cur_progress}% ({frame_num}/{total_frames}), 已检测: {detect_count}个")

                frame_num += frame_interval

            cap.release()

            task.processed_frames = total_frames
            task.progress = 100.0
            task.status = 'completed'
            task.end_time = datetime.now()
            db.session.commit()
            print(f"检测完成: {detect_count} 个检测结果")

        except Exception as e:
            task.status = 'failed'
            task.end_time = datetime.now()
            db.session.commit()
            import traceback
            print(f"[Task {task_id}] 检测任务失败: {e}")
            traceback.print_exc()


@detection_bp.route('/tasks', methods=['GET'])
@jwt_required()
def get_tasks():
    page = request.args.get('page', 1, type=int)
    size = request.args.get('size', 20, type=int)
    status = request.args.get('status', '')
    query = DetectionTask.query
    if status:
        query = query.filter_by(status=status)
    pagination = query.order_by(DetectionTask.created_at.desc()).paginate(page=page, per_page=size, error_out=False)
    tasks = []
    for t in pagination.items:
        td = t.to_dict()
        td['video_name'] = t.video.original_name if t.video else ''
        td['creator_name'] = t.creator.real_name if t.creator else ''
        tasks.append(td)
    return jsonify({
        'code': 200,
        'data': {'list': tasks, 'total': pagination.total, 'page': page, 'size': size}
    })


@detection_bp.route('/tasks', methods=['POST'])
@jwt_required()
def create_task():
    data = request.get_json()
    video_id = data.get('video_id')
    video = Video.query.get(video_id)
    if not video:
        return jsonify({'code': 404, 'message': '视频不存在'})
    user_id = int(get_jwt_identity())
    task = DetectionTask(
        video_id=video_id, model_version=data.get('model_version', 'yolov8n'),
        status='pending', progress=0.0, total_frames=0, processed_frames=0,
        created_by=user_id, created_at=datetime.now()
    )
    db.session.add(task)
    log = SystemLog(user_id=user_id, action='创建检测任务', module='检测管理',
                    detail=f'创建检测任务，视频: {video.original_name}',
                    ip_address=request.remote_addr, created_at=datetime.now())
    db.session.add(log)
    db.session.commit()

    # 启动后台检测线程
    from flask import current_app
    app = current_app._get_current_object()
    t = threading.Thread(target=run_detection_task, args=(app, task.id))
    t.daemon = True
    t.start()

    return jsonify({'code': 200, 'message': '任务创建成功，正在后台检测', 'data': task.to_dict()})


@detection_bp.route('/tasks/<int:tid>/restart', methods=['POST'])
@jwt_required()
def restart_task(tid):
    """重新启动失败或卡住的检测任务"""
    task = DetectionTask.query.get(tid)
    if not task:
        return jsonify({'code': 404, 'message': '任务不存在'})
    if task.status == 'running':
        return jsonify({'code': 400, 'message': '任务正在运行中'})

    # 清除旧的检测结果和告警
    DetectionResult.query.filter_by(task_id=tid).delete()
    Alert.query.filter_by(task_id=tid).delete()

    task.status = 'pending'
    task.progress = 0.0
    task.processed_frames = 0
    task.start_time = None
    task.end_time = None
    db.session.commit()

    from flask import current_app
    app = current_app._get_current_object()
    t = threading.Thread(target=run_detection_task, args=(app, task.id))
    t.daemon = True
    t.start()

    return jsonify({'code': 200, 'message': '任务已重新启动', 'data': task.to_dict()})


@detection_bp.route('/detect-image', methods=['POST'])
@jwt_required()
def detect_image():
    """对单张图片进行行为检测"""
    if 'file' not in request.files:
        return jsonify({'code': 400, 'message': '未上传图片'})

    file = request.files['file']
    from flask import current_app
    import uuid
    filename = f"detect_{uuid.uuid4().hex[:8]}.jpg"
    filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)

    from detector import get_detector
    detector = get_detector()
    detections = detector.detect_image(filepath)

    return jsonify({
        'code': 200,
        'data': {
            'detections': detections,
            'total': len(detections),
            'abnormal': sum(1 for d in detections if d.get('is_abnormal'))
        }
    })


@detection_bp.route('/tasks/<int:tid>', methods=['GET'])
@jwt_required()
def get_task_detail(tid):
    task = DetectionTask.query.get(tid)
    if not task:
        return jsonify({'code': 404, 'message': '任务不存在'})
    td = task.to_dict()
    td['video_name'] = task.video.original_name if task.video else ''
    td['creator_name'] = task.creator.real_name if task.creator else ''
    return jsonify({'code': 200, 'data': td})


@detection_bp.route('/results', methods=['GET'])
@jwt_required()
def get_results():
    task_id = request.args.get('task_id', type=int)
    behavior = request.args.get('behavior', '')
    page = request.args.get('page', 1, type=int)
    size = request.args.get('size', 50, type=int)
    query = DetectionResult.query
    if task_id:
        query = query.filter_by(task_id=task_id)
    if behavior:
        query = query.filter_by(behavior_type=behavior)
    pagination = query.order_by(DetectionResult.frame_number).paginate(page=page, per_page=size, error_out=False)
    results = []
    for r in pagination.items:
        rd = r.to_dict()
        rd['behavior_name'] = BEHAVIOR_MAP.get(r.behavior_type, r.behavior_type)
        results.append(rd)
    return jsonify({
        'code': 200,
        'data': {'list': results, 'total': pagination.total, 'page': page, 'size': size}
    })


@detection_bp.route('/statistics', methods=['GET'])
@jwt_required()
def get_statistics():
    task_id = request.args.get('task_id', type=int)
    query = db.session.query(
        DetectionResult.behavior_type,
        func.count(DetectionResult.id).label('count'),
        func.avg(DetectionResult.confidence).label('avg_confidence')
    )
    if task_id:
        query = query.filter(DetectionResult.task_id == task_id)
    stats = query.group_by(DetectionResult.behavior_type).all()
    data = []
    for s in stats:
        data.append({
            'behavior_type': s.behavior_type,
            'behavior_name': BEHAVIOR_MAP.get(s.behavior_type, s.behavior_type),
            'count': s.count,
            'avg_confidence': round(float(s.avg_confidence), 4) if s.avg_confidence else 0
        })
    total = sum(d['count'] for d in data)
    for d in data:
        d['percentage'] = round(d['count'] / total * 100, 2) if total > 0 else 0
    return jsonify({'code': 200, 'data': data})


@detection_bp.route('/trend', methods=['GET'])
@jwt_required()
def get_trend():
    """获取行为检测趋势数据（按任务分组）"""
    results = db.session.query(
        DetectionTask.id,
        DetectionResult.behavior_type,
        func.count(DetectionResult.id).label('count')
    ).join(DetectionResult, DetectionTask.id == DetectionResult.task_id
    ).group_by(DetectionTask.id, DetectionResult.behavior_type
    ).order_by(DetectionTask.id).all()

    task_ids = sorted(set(r[0] for r in results))
    trend_data = {}
    for behavior in BEHAVIOR_MAP:
        trend_data[behavior] = []
        for tid in task_ids:
            cnt = next((r[2] for r in results if r[0] == tid and r[1] == behavior), 0)
            trend_data[behavior].append(cnt)

    return jsonify({
        'code': 200,
        'data': {
            'task_ids': [f'任务{tid}' for tid in task_ids],
            'series': [
                {'name': BEHAVIOR_MAP[b], 'type': b, 'data': trend_data[b]}
                for b in BEHAVIOR_MAP
            ]
        }
    })
