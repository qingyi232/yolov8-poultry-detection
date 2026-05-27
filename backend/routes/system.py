from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, SystemLog, CameraSource, User
from datetime import datetime

system_bp = Blueprint('system', __name__)


@system_bp.route('/logs', methods=['GET'])
@jwt_required()
def get_logs():
    page = request.args.get('page', 1, type=int)
    size = request.args.get('size', 20, type=int)
    module = request.args.get('module', '')
    query = SystemLog.query
    if module:
        query = query.filter_by(module=module)
    pagination = query.order_by(SystemLog.created_at.desc()).paginate(page=page, per_page=size, error_out=False)
    logs = []
    for l in pagination.items:
        ld = l.to_dict()
        ld['username'] = l.user.username if l.user else ''
        ld['real_name'] = l.user.real_name if l.user else ''
        logs.append(ld)
    return jsonify({
        'code': 200,
        'data': {'list': logs, 'total': pagination.total, 'page': page, 'size': size}
    })


@system_bp.route('/cameras', methods=['GET'])
@jwt_required()
def get_cameras():
    cameras = CameraSource.query.order_by(CameraSource.created_at.desc()).all()
    return jsonify({'code': 200, 'data': [c.to_dict() for c in cameras]})


@system_bp.route('/cameras', methods=['POST'])
@jwt_required()
def create_camera():
    data = request.get_json()
    user_id = int(get_jwt_identity())
    camera = CameraSource(
        name=data['name'], url=data.get('url', ''),
        location=data.get('location', ''), status='offline',
        type=data.get('type', 'rtsp'), created_by=user_id,
        created_at=datetime.now()
    )
    db.session.add(camera)
    log = SystemLog(user_id=user_id, action='添加摄像头', module='系统管理',
                    detail=f'添加摄像头: {data["name"]}',
                    ip_address=request.remote_addr, created_at=datetime.now())
    db.session.add(log)
    db.session.commit()
    return jsonify({'code': 200, 'message': '添加成功', 'data': camera.to_dict()})


@system_bp.route('/cameras/<int:cid>', methods=['PUT'])
@jwt_required()
def update_camera(cid):
    camera = CameraSource.query.get(cid)
    if not camera:
        return jsonify({'code': 404, 'message': '摄像头不存在'})
    data = request.get_json()
    for field in ['name', 'url', 'location', 'status', 'type']:
        if field in data:
            setattr(camera, field, data[field])
    db.session.commit()
    return jsonify({'code': 200, 'message': '更新成功', 'data': camera.to_dict()})


@system_bp.route('/cameras/<int:cid>', methods=['DELETE'])
@jwt_required()
def delete_camera(cid):
    camera = CameraSource.query.get(cid)
    if not camera:
        return jsonify({'code': 404, 'message': '摄像头不存在'})
    db.session.delete(camera)
    db.session.commit()
    return jsonify({'code': 200, 'message': '删除成功'})
