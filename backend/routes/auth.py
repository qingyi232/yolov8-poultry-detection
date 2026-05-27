from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from models import db, User, SystemLog
from datetime import datetime

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    if not username or not password:
        return jsonify({'code': 400, 'message': '用户名和密码不能为空'})
    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({'code': 401, 'message': '用户名或密码错误'})
    if user.status != 1:
        return jsonify({'code': 403, 'message': '账号已被禁用'})
    user.last_login = datetime.now()
    log = SystemLog(user_id=user.id, action='登录', module='认证模块',
                    detail=f'{user.real_name}({user.username})登录系统',
                    ip_address=request.remote_addr, created_at=datetime.now())
    db.session.add(log)
    db.session.commit()
    token = create_access_token(identity=str(user.id))
    return jsonify({'code': 200, 'message': '登录成功', 'data': {'token': token, 'user': user.to_dict()}})


@auth_bp.route('/info', methods=['GET'])
@jwt_required()
def get_user_info():
    user_id = get_jwt_identity()
    user = User.query.get(int(user_id))
    if not user:
        return jsonify({'code': 404, 'message': '用户不存在'})
    return jsonify({'code': 200, 'data': user.to_dict()})


@auth_bp.route('/users', methods=['GET'])
@jwt_required()
def get_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return jsonify({'code': 200, 'data': [u.to_dict() for u in users]})


@auth_bp.route('/users', methods=['POST'])
@jwt_required()
def create_user():
    data = request.get_json()
    if User.query.filter_by(username=data.get('username')).first():
        return jsonify({'code': 400, 'message': '用户名已存在'})
    user = User(
        username=data['username'], role=data.get('role', 'viewer'),
        real_name=data.get('real_name', ''), phone=data.get('phone', ''),
        email=data.get('email', ''), status=1, created_at=datetime.now()
    )
    user.set_password(data.get('password', '123456'))
    db.session.add(user)
    db.session.commit()
    return jsonify({'code': 200, 'message': '创建成功', 'data': user.to_dict()})


@auth_bp.route('/users/<int:uid>', methods=['PUT'])
@jwt_required()
def update_user(uid):
    user = User.query.get(uid)
    if not user:
        return jsonify({'code': 404, 'message': '用户不存在'})
    data = request.get_json()
    for field in ['real_name', 'phone', 'email', 'role', 'status']:
        if field in data:
            setattr(user, field, data[field])
    if 'password' in data and data['password']:
        user.set_password(data['password'])
    db.session.commit()
    return jsonify({'code': 200, 'message': '更新成功', 'data': user.to_dict()})


@auth_bp.route('/users/<int:uid>', methods=['DELETE'])
@jwt_required()
def delete_user(uid):
    user = User.query.get(uid)
    if not user:
        return jsonify({'code': 404, 'message': '用户不存在'})
    db.session.delete(user)
    db.session.commit()
    return jsonify({'code': 200, 'message': '删除成功'})


@auth_bp.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    user_id = get_jwt_identity()
    user = User.query.get(int(user_id))
    data = request.get_json()
    if not user.check_password(data.get('old_password', '')):
        return jsonify({'code': 400, 'message': '原密码错误'})
    user.set_password(data['new_password'])
    db.session.commit()
    return jsonify({'code': 200, 'message': '密码修改成功'})
