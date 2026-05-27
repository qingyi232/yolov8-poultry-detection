"""
YOLOv8 鸡只行为检测推理服务
用于后端API调用，对上传的图片/视频进行行为检测
使用真实训练的YOLOv8模型，不包含任何模拟检测逻辑
"""

import os
import cv2
import numpy as np
from pathlib import Path

# 行为类别映射
BEHAVIOR_CLASSES = {
    0: {'en': 'standing', 'zh': '直立', 'color': (34, 139, 34)},
    1: {'en': 'eating', 'zh': '采食', 'color': (0, 165, 255)},
    2: {'en': 'drinking', 'zh': '饮水', 'color': (255, 191, 0)},
    3: {'en': 'limping', 'zh': '跛行', 'color': (0, 140, 255)},
    4: {'en': 'crouching', 'zh': '蜷缩', 'color': (0, 0, 255)},
}

# 异常行为类别 (需要告警)
ABNORMAL_BEHAVIORS = {'limping', 'crouching'}


class ChickenBehaviorDetector:
    """鸡只行为检测器 - 基于真实YOLOv8训练模型"""

    def __init__(self, model_path=None):
        self.model = None
        self.model_path = model_path

        if model_path is None:
            base = Path(__file__).parent
            candidates = [
                base / "models_weights" / "chicken_behavior_best.pt",
                base.parent / "model_training" / "runs" / "chicken_behavior" / "weights" / "best.pt",
                base.parent / "best_real.pt",
                base.parent / "best.pt",
            ]
            for p in candidates:
                if p.exists():
                    self.model_path = str(p)
                    break

        self._load_model()

    def _load_model(self):
        """加载YOLOv8模型"""
        if self.model_path and os.path.exists(self.model_path):
            try:
                from ultralytics import YOLO
                self.model = YOLO(self.model_path)
                print(f"YOLOv8模型加载成功: {self.model_path}")
                print(f"模型类别: {self.model.names}")
            except Exception as e:
                print(f"模型加载失败: {e}")
                raise RuntimeError(f"YOLOv8模型加载失败: {e}")
        else:
            print(f"警告: 模型文件不存在: {self.model_path}")
            print("请将训练好的模型放到 backend/models_weights/chicken_behavior_best.pt")

    def detect_image(self, image_path, conf_threshold=0.15):
        """检测单张图片"""
        if self.model is None:
            raise RuntimeError("模型未加载，无法进行检测")
        results = self.model(image_path, conf=conf_threshold, verbose=False)
        return self._parse_results(results, 0, 0)

    def detect_video(self, video_path, conf_threshold=0.15, frame_interval=30):
        """检测视频 - 使用真实YOLOv8模型逐帧检测"""
        if self.model is None:
            raise RuntimeError("模型未加载，无法进行检测")

        if not os.path.exists(video_path):
            raise FileNotFoundError(f"视频文件不存在: {video_path}")

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise RuntimeError(f"无法打开视频: {video_path}")

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS) or 30
        all_results = []
        frame_num = 0

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            if frame_num % frame_interval == 0:
                results = self.model(frame, conf=conf_threshold, verbose=False)
                detections = self._parse_results(results, frame_num, fps)
                all_results.extend(detections)

            frame_num += 1

        cap.release()
        return all_results, total_frames

    def _parse_results(self, results, frame_num, fps):
        """解析YOLOv8检测结果"""
        detections = []
        for result in results:
            boxes = result.boxes
            if boxes is None:
                continue
            for i in range(len(boxes)):
                cls_id = int(boxes.cls[i].item())
                conf = float(boxes.conf[i].item())
                x1, y1, x2, y2 = boxes.xyxy[i].tolist()

                behavior_info = BEHAVIOR_CLASSES.get(cls_id, BEHAVIOR_CLASSES[0])
                detections.append({
                    'frame_number': frame_num,
                    'timestamp': round(frame_num / fps, 2) if fps > 0 else 0,
                    'behavior_type': behavior_info['en'],
                    'behavior_name': behavior_info['zh'],
                    'confidence': round(conf, 4),
                    'bbox_x': round(x1, 1),
                    'bbox_y': round(y1, 1),
                    'bbox_w': round(x2 - x1, 1),
                    'bbox_h': round(y2 - y1, 1),
                    'is_abnormal': behavior_info['en'] in ABNORMAL_BEHAVIORS
                })
        return detections

    def draw_detections(self, image, detections):
        """在图片上绘制检测结果"""
        for det in detections:
            x, y, w, h = det['bbox_x'], det['bbox_y'], det['bbox_w'], det['bbox_h']
            cls_id = next(
                (k for k, v in BEHAVIOR_CLASSES.items() if v['en'] == det['behavior_type']),
                0
            )
            color = BEHAVIOR_CLASSES[cls_id]['color']
            label = f"{det['behavior_name']} {det['confidence']:.2f}"

            cv2.rectangle(image, (int(x), int(y)), (int(x+w), int(y+h)), color, 2)
            cv2.putText(image, label, (int(x), int(y)-8),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

        return image


# 全局检测器实例
_detector = None


def get_detector():
    """获取全局检测器实例 (单例模式)"""
    global _detector
    if _detector is None:
        _detector = ChickenBehaviorDetector()
    return _detector
