from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required
from models import db, Video, DetectionTask, DetectionResult, Alert, CameraSource, User
from sqlalchemy import func
from datetime import datetime, timedelta

dashboard_bp = Blueprint('dashboard', __name__)

BEHAVIOR_MAP = {
    'standing': '直立', 'eating': '采食', 'drinking': '饮水',
    'limping': '跛行', 'crouching': '蜷缩'
}


@dashboard_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_stats():
    video_count = Video.query.count()
    task_count = DetectionTask.query.count()
    completed_tasks = DetectionTask.query.filter_by(status='completed').count()
    result_count = DetectionResult.query.count()
    alert_count = Alert.query.count()
    unread_alerts = Alert.query.filter_by(is_read=False).count()
    unhandled_alerts = Alert.query.filter_by(handled=False).count()
    camera_online = CameraSource.query.filter_by(status='online').count()
    camera_total = CameraSource.query.count()
    user_count = User.query.count()

    # 异常行为数量
    abnormal_count = DetectionResult.query.filter(
        DetectionResult.behavior_type.in_(['limping', 'crouching'])
    ).count()

    return jsonify({
        'code': 200,
        'data': {
            'video_count': video_count,
            'task_count': task_count,
            'completed_tasks': completed_tasks,
            'result_count': result_count,
            'alert_count': alert_count,
            'unread_alerts': unread_alerts,
            'unhandled_alerts': unhandled_alerts,
            'camera_online': camera_online,
            'camera_total': camera_total,
            'user_count': user_count,
            'abnormal_count': abnormal_count
        }
    })


@dashboard_bp.route('/behavior-distribution', methods=['GET'])
@jwt_required()
def behavior_distribution():
    stats = db.session.query(
        DetectionResult.behavior_type,
        func.count(DetectionResult.id).label('count')
    ).group_by(DetectionResult.behavior_type).all()
    data = [
        {'name': BEHAVIOR_MAP.get(s[0], s[0]), 'value': s[1], 'type': s[0]}
        for s in stats
    ]
    return jsonify({'code': 200, 'data': data})


@dashboard_bp.route('/recent-alerts', methods=['GET'])
@jwt_required()
def recent_alerts():
    alerts = Alert.query.order_by(Alert.created_at.desc()).limit(10).all()
    severity_map = {'low': '低', 'medium': '中', 'high': '高', 'critical': '紧急'}
    data = []
    for a in alerts:
        ad = a.to_dict()
        ad['severity_name'] = severity_map.get(a.severity, a.severity)
        data.append(ad)
    return jsonify({'code': 200, 'data': data})


@dashboard_bp.route('/recent-tasks', methods=['GET'])
@jwt_required()
def recent_tasks():
    tasks = DetectionTask.query.order_by(DetectionTask.created_at.desc()).limit(5).all()
    data = []
    for t in tasks:
        td = t.to_dict()
        td['video_name'] = t.video.original_name if t.video else ''
        data.append(td)
    return jsonify({'code': 200, 'data': data})


@dashboard_bp.route('/confidence-stats', methods=['GET'])
@jwt_required()
def confidence_stats():
    stats = db.session.query(
        DetectionResult.behavior_type,
        func.avg(DetectionResult.confidence).label('avg'),
        func.min(DetectionResult.confidence).label('min'),
        func.max(DetectionResult.confidence).label('max')
    ).group_by(DetectionResult.behavior_type).all()
    data = [
        {
            'behavior': BEHAVIOR_MAP.get(s[0], s[0]),
            'type': s[0],
            'avg': round(float(s[1]), 4) if s[1] else 0,
            'min': round(float(s[2]), 4) if s[2] else 0,
            'max': round(float(s[3]), 4) if s[3] else 0
        }
        for s in stats
    ]
    return jsonify({'code': 200, 'data': data})
