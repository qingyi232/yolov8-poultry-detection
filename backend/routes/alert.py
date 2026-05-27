from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, Alert, SystemLog
from datetime import datetime

alert_bp = Blueprint('alert', __name__)

SEVERITY_MAP = {'low': '低', 'medium': '中', 'high': '高', 'critical': '紧急'}
TYPE_MAP = {'abnormal_behavior': '异常行为', 'health_warning': '健康预警', 'death_detection': '死亡检测'}


@alert_bp.route('/list', methods=['GET'])
@jwt_required()
def get_alerts():
    page = request.args.get('page', 1, type=int)
    size = request.args.get('size', 20, type=int)
    severity = request.args.get('severity', '')
    alert_type = request.args.get('alert_type', '')
    handled = request.args.get('handled', '')
    query = Alert.query
    if severity:
        query = query.filter_by(severity=severity)
    if alert_type:
        query = query.filter_by(alert_type=alert_type)
    if handled != '':
        query = query.filter_by(handled=handled == 'true')
    pagination = query.order_by(Alert.created_at.desc()).paginate(page=page, per_page=size, error_out=False)
    alerts = []
    for a in pagination.items:
        ad = a.to_dict()
        ad['severity_name'] = SEVERITY_MAP.get(a.severity, a.severity)
        ad['type_name'] = TYPE_MAP.get(a.alert_type, a.alert_type)
        alerts.append(ad)
    return jsonify({
        'code': 200,
        'data': {'list': alerts, 'total': pagination.total, 'page': page, 'size': size}
    })


@alert_bp.route('/<int:aid>/read', methods=['PUT'])
@jwt_required()
def mark_read(aid):
    alert = Alert.query.get(aid)
    if not alert:
        return jsonify({'code': 404, 'message': '告警不存在'})
    alert.is_read = True
    db.session.commit()
    return jsonify({'code': 200, 'message': '已标记为已读'})


@alert_bp.route('/<int:aid>/handle', methods=['PUT'])
@jwt_required()
def handle_alert(aid):
    alert = Alert.query.get(aid)
    if not alert:
        return jsonify({'code': 404, 'message': '告警不存在'})
    user_id = int(get_jwt_identity())
    alert.handled = True
    alert.handled_by = user_id
    alert.handled_at = datetime.now()
    alert.is_read = True
    log = SystemLog(user_id=user_id, action='处理告警', module='告警管理',
                    detail=f'处理告警: {alert.title}',
                    ip_address=request.remote_addr, created_at=datetime.now())
    db.session.add(log)
    db.session.commit()
    return jsonify({'code': 200, 'message': '告警已处理'})


@alert_bp.route('/batch-read', methods=['PUT'])
@jwt_required()
def batch_read():
    Alert.query.filter_by(is_read=False).update({'is_read': True})
    db.session.commit()
    return jsonify({'code': 200, 'message': '全部标记为已读'})


@alert_bp.route('/stats', methods=['GET'])
@jwt_required()
def alert_stats():
    from sqlalchemy import func
    total = Alert.query.count()
    unread = Alert.query.filter_by(is_read=False).count()
    unhandled = Alert.query.filter_by(handled=False).count()
    by_severity = db.session.query(
        Alert.severity, func.count(Alert.id)
    ).group_by(Alert.severity).all()
    by_type = db.session.query(
        Alert.alert_type, func.count(Alert.id)
    ).group_by(Alert.alert_type).all()
    return jsonify({
        'code': 200,
        'data': {
            'total': total, 'unread': unread, 'unhandled': unhandled,
            'by_severity': [{'severity': s, 'severity_name': SEVERITY_MAP.get(s, s), 'count': c} for s, c in by_severity],
            'by_type': [{'type': t, 'type_name': TYPE_MAP.get(t, t), 'count': c} for t, c in by_type]
        }
    })
