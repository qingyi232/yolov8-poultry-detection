from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, Video, SystemLog
from datetime import datetime
from werkzeug.utils import secure_filename
import os
import uuid

video_bp = Blueprint('video', __name__)

ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv', 'flv', 'wmv'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@video_bp.route('/list', methods=['GET'])
@jwt_required()
def get_videos():
    page = request.args.get('page', 1, type=int)
    size = request.args.get('size', 20, type=int)
    status = request.args.get('status', '')
    query = Video.query
    if status:
        query = query.filter_by(status=status)
    pagination = query.order_by(Video.created_at.desc()).paginate(page=page, per_page=size, error_out=False)
    return jsonify({
        'code': 200,
        'data': {
            'list': [v.to_dict() for v in pagination.items],
            'total': pagination.total,
            'page': page,
            'size': size
        }
    })


@video_bp.route('/upload', methods=['POST'])
@jwt_required()
def upload_video():
    if 'file' not in request.files:
        return jsonify({'code': 400, 'message': '未选择文件'})
    file = request.files['file']
    if file.filename == '':
        return jsonify({'code': 400, 'message': '未选择文件'})
    if not allowed_file(file.filename):
        return jsonify({'code': 400, 'message': '不支持的文件格式'})

    from flask import current_app
    original_name = file.filename
    ext = original_name.rsplit('.', 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)
    file_size = os.path.getsize(filepath)

    user_id = int(get_jwt_identity())
    video = Video(
        filename=filename, original_name=original_name,
        file_path=filepath, file_size=file_size,
        status='pending', uploaded_by=user_id,
        created_at=datetime.now()
    )
    db.session.add(video)
    log = SystemLog(user_id=user_id, action='上传视频', module='视频管理',
                    detail=f'上传视频: {original_name}',
                    ip_address=request.remote_addr, created_at=datetime.now())
    db.session.add(log)
    db.session.commit()
    return jsonify({'code': 200, 'message': '上传成功', 'data': video.to_dict()})


@video_bp.route('/<int:vid>', methods=['GET'])
@jwt_required()
def get_video(vid):
    video = Video.query.get(vid)
    if not video:
        return jsonify({'code': 404, 'message': '视频不存在'})
    return jsonify({'code': 200, 'data': video.to_dict()})


@video_bp.route('/<int:vid>', methods=['DELETE'])
@jwt_required()
def delete_video(vid):
    video = Video.query.get(vid)
    if not video:
        return jsonify({'code': 404, 'message': '视频不存在'})
    if video.file_path and os.path.exists(video.file_path):
        os.remove(video.file_path)
    db.session.delete(video)
    db.session.commit()
    return jsonify({'code': 200, 'message': '删除成功'})
