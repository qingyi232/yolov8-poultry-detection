from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='viewer')  # admin/operator/viewer
    real_name = db.Column(db.String(50))
    phone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    avatar = db.Column(db.String(256))
    status = db.Column(db.Integer, default=1)  # 1=active, 0=disabled
    created_at = db.Column(db.DateTime, default=datetime.now)
    last_login = db.Column(db.DateTime)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'role': self.role,
            'real_name': self.real_name,
            'phone': self.phone,
            'email': self.email,
            'avatar': self.avatar,
            'status': self.status,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'last_login': self.last_login.strftime('%Y-%m-%d %H:%M:%S') if self.last_login else None
        }


class Video(db.Model):
    __tablename__ = 'videos'
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(256), nullable=False)
    original_name = db.Column(db.String(256))
    file_path = db.Column(db.String(512))
    duration = db.Column(db.Float)
    resolution = db.Column(db.String(20))
    file_size = db.Column(db.Integer)
    status = db.Column(db.String(20), default='pending')  # pending/processing/completed/failed
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.now)

    uploader = db.relationship('User', backref='videos')

    def to_dict(self):
        return {
            'id': self.id,
            'filename': self.filename,
            'original_name': self.original_name,
            'file_path': self.file_path,
            'duration': self.duration,
            'resolution': self.resolution,
            'file_size': self.file_size,
            'status': self.status,
            'uploaded_by': self.uploaded_by,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }


class DetectionTask(db.Model):
    __tablename__ = 'detection_tasks'
    id = db.Column(db.Integer, primary_key=True)
    video_id = db.Column(db.Integer, db.ForeignKey('videos.id'))
    model_version = db.Column(db.String(50), default='yolov8n')
    status = db.Column(db.String(20), default='pending')  # pending/running/completed/failed
    progress = db.Column(db.Float, default=0.0)
    total_frames = db.Column(db.Integer, default=0)
    processed_frames = db.Column(db.Integer, default=0)
    start_time = db.Column(db.DateTime)
    end_time = db.Column(db.DateTime)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.now)

    video = db.relationship('Video', backref='tasks')
    creator = db.relationship('User', backref='tasks')

    def to_dict(self):
        return {
            'id': self.id,
            'video_id': self.video_id,
            'model_version': self.model_version,
            'status': self.status,
            'progress': self.progress,
            'total_frames': self.total_frames,
            'processed_frames': self.processed_frames,
            'start_time': self.start_time.strftime('%Y-%m-%d %H:%M:%S') if self.start_time else None,
            'end_time': self.end_time.strftime('%Y-%m-%d %H:%M:%S') if self.end_time else None,
            'created_by': self.created_by,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }


class DetectionResult(db.Model):
    __tablename__ = 'detection_results'
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('detection_tasks.id'))
    frame_number = db.Column(db.Integer)
    timestamp = db.Column(db.Float)
    behavior_type = db.Column(db.String(20))  # standing/eating/drinking/limping/crouching
    confidence = db.Column(db.Float)
    bbox_x = db.Column(db.Float)
    bbox_y = db.Column(db.Float)
    bbox_w = db.Column(db.Float)
    bbox_h = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.now)

    task = db.relationship('DetectionTask', backref='results')

    def to_dict(self):
        return {
            'id': self.id,
            'task_id': self.task_id,
            'frame_number': self.frame_number,
            'timestamp': self.timestamp,
            'behavior_type': self.behavior_type,
            'confidence': self.confidence,
            'bbox_x': self.bbox_x,
            'bbox_y': self.bbox_y,
            'bbox_w': self.bbox_w,
            'bbox_h': self.bbox_h,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }


class Alert(db.Model):
    __tablename__ = 'alerts'
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('detection_tasks.id'))
    alert_type = db.Column(db.String(30))  # abnormal_behavior/health_warning/death_detection
    severity = db.Column(db.String(10))  # low/medium/high/critical
    title = db.Column(db.String(200))
    description = db.Column(db.Text)
    behavior_type = db.Column(db.String(20))
    confidence = db.Column(db.Float)
    frame_number = db.Column(db.Integer)
    screenshot_path = db.Column(db.String(512))
    is_read = db.Column(db.Boolean, default=False)
    handled = db.Column(db.Boolean, default=False)
    handled_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    handled_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.now)

    task = db.relationship('DetectionTask', backref='alerts')
    handler = db.relationship('User', backref='handled_alerts')

    def to_dict(self):
        return {
            'id': self.id,
            'task_id': self.task_id,
            'alert_type': self.alert_type,
            'severity': self.severity,
            'title': self.title,
            'description': self.description,
            'behavior_type': self.behavior_type,
            'confidence': self.confidence,
            'frame_number': self.frame_number,
            'screenshot_path': self.screenshot_path,
            'is_read': self.is_read,
            'handled': self.handled,
            'handled_by': self.handled_by,
            'handled_at': self.handled_at.strftime('%Y-%m-%d %H:%M:%S') if self.handled_at else None,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }


class SystemLog(db.Model):
    __tablename__ = 'system_logs'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    action = db.Column(db.String(50))
    module = db.Column(db.String(50))
    detail = db.Column(db.Text)
    ip_address = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.now)

    user = db.relationship('User', backref='logs')

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'action': self.action,
            'module': self.module,
            'detail': self.detail,
            'ip_address': self.ip_address,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }


class CameraSource(db.Model):
    __tablename__ = 'camera_sources'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    url = db.Column(db.String(512))
    location = db.Column(db.String(200))
    status = db.Column(db.String(20), default='offline')  # online/offline
    type = db.Column(db.String(20), default='rtsp')  # rtsp/http/file
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.now)

    creator = db.relationship('User', backref='cameras')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'url': self.url,
            'location': self.location,
            'status': self.status,
            'type': self.type,
            'created_by': self.created_by,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }
