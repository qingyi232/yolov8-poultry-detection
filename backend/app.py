from flask import Flask, send_from_directory
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from config import Config
from models import db
from routes.auth import auth_bp
from routes.detection import detection_bp
from routes.video import video_bp
from routes.alert import alert_bp
from routes.dashboard import dashboard_bp
from routes.system import system_bp
import os
from datetime import datetime


def create_app():
    app = Flask(__name__, static_folder='../frontend/dist', static_url_path='')
    app.config.from_object(Config)

    CORS(app, supports_credentials=True)
    db.init_app(app)
    JWTManager(app)

    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(detection_bp, url_prefix='/api/detection')
    app.register_blueprint(video_bp, url_prefix='/api/video')
    app.register_blueprint(alert_bp, url_prefix='/api/alert')
    app.register_blueprint(dashboard_bp, url_prefix='/api/dashboard')
    app.register_blueprint(system_bp, url_prefix='/api/system')

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['RESULT_FOLDER'], exist_ok=True)

    with app.app_context():
        db.create_all()
        # 启动时修复卡住的任务（上次异常退出导致的）
        from models import DetectionTask
        stuck = DetectionTask.query.filter_by(status='running').all()
        for t in stuck:
            t.status = 'failed'
            t.end_time = datetime.now()
        if stuck:
            db.session.commit()
            print(f'修复了 {len(stuck)} 个卡住的任务')

    @app.route('/')
    @app.route('/<path:path>')
    def serve_frontend(path=''):
        dist_dir = os.path.join(os.path.dirname(__file__), '..', 'frontend', 'dist')
        file_path = os.path.join(dist_dir, path)
        if path and os.path.exists(file_path):
            return send_from_directory(dist_dir, path)
        return send_from_directory(dist_dir, 'index.html')

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=False, host='0.0.0.0', port=5000)
