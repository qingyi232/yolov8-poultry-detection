#!/bin/bash
# ============================================================
#  AutoDL / 恒源云 一键训练脚本
#  基于YOLOv8的鸡只行为检测模型训练
#
#  使用方法:
#    1. 租一台GPU服务器 (推荐 RTX 3080/3090, 约1-2元/小时)
#    2. 上传整个 model_training 文件夹到服务器
#    3. 运行: bash cloud_train.sh
#
#  推荐平台:
#    - AutoDL: https://www.autodl.com (最便宜，RTX 3090 约1.5元/小时)
#    - 恒源云: https://gpushare.com
#    - 矩池云: https://matpool.com
# ============================================================

set -e
echo "============================================"
echo "  YOLOv8 鸡只行为检测 - 云端训练脚本"
echo "============================================"

# ---- 1. 环境配置 ----
echo ""
echo "[1/6] 安装依赖..."
pip install ultralytics opencv-python-headless roboflow -q
echo "  依赖安装完成 ✓"

# ---- 2. 下载数据集 ----
echo ""
echo "[2/6] 准备数据集..."

# 检查是否已有数据
TRAIN_COUNT=$(find dataset/images/train -name "*.jpg" 2>/dev/null | wc -l)

if [ "$TRAIN_COUNT" -lt 100 ]; then
    echo "  训练集图片不足，尝试下载Roboflow数据集..."
    echo ""
    echo "  ================================================"
    echo "  请选择数据集获取方式:"
    echo "  1) 使用Roboflow API自动下载 (需要API Key)"
    echo "  2) 使用已上传的数据集 (跳过下载)"
    echo "  3) 使用示例数据集 (仅用于验证流程)"
    echo "  ================================================"
    read -p "  选择 (1/2/3): " CHOICE

    if [ "$CHOICE" = "1" ]; then
        read -p "  输入Roboflow API Key: " API_KEY
        python -c "
from roboflow import Roboflow
rf = Roboflow(api_key='$API_KEY')
project = rf.workspace('cornell-university-gxjqt').project('chicken-pose-all')
version = project.version(1)
dataset = version.download('yolov8', location='dataset/roboflow_raw')
print('下载完成!')
"
        echo "  转换标签格式..."
        python scripts/prepare_dataset.py
    elif [ "$CHOICE" = "3" ]; then
        python scripts/download_dataset.py <<< "2"
    fi
else
    echo "  检测到 $TRAIN_COUNT 张训练图片 ✓"
fi

# ---- 3. 数据增强 ----
echo ""
echo "[3/6] 数据增强..."
TRAIN_COUNT=$(find dataset/images/train -name "*.jpg" 2>/dev/null | wc -l)
if [ "$TRAIN_COUNT" -lt 200 ]; then
    python scripts/augment_data.py
    echo "  数据增强完成 ✓"
else
    echo "  训练集已有 $TRAIN_COUNT 张，跳过增强"
fi

# ---- 4. 开始训练 ----
echo ""
echo "[4/6] 开始训练..."
echo "  模型: YOLOv8n"
echo "  轮数: 100"
echo "  批大小: 16"
echo "  图片尺寸: 640"
echo ""

python -c "
from ultralytics import YOLO
import torch

# 检测GPU
device = '0' if torch.cuda.is_available() else 'cpu'
gpu_name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU'
print(f'训练设备: {gpu_name}')
print(f'CUDA可用: {torch.cuda.is_available()}')
if torch.cuda.is_available():
    print(f'显存: {torch.cuda.get_device_properties(0).total_mem / 1024**3:.1f} GB')
print()

model = YOLO('yolov8n.pt')
results = model.train(
    data='chicken_behavior.yaml',
    epochs=100,
    batch=16,
    imgsz=640,
    device=device,
    workers=4,
    project='runs',
    name='chicken_behavior',
    exist_ok=True,
    patience=30,
    save=True,
    save_period=10,
    plots=True,
    # 数据增强参数
    hsv_h=0.015,
    hsv_s=0.7,
    hsv_v=0.4,
    degrees=10.0,
    translate=0.1,
    scale=0.5,
    fliplr=0.5,
    flipud=0.1,
    mosaic=1.0,
    mixup=0.1,
)
print()
print('训练完成!')
"

# ---- 5. 模型评估 ----
echo ""
echo "[5/6] 评估模型..."
python -c "
from ultralytics import YOLO
model = YOLO('runs/chicken_behavior/weights/best.pt')
metrics = model.val(data='chicken_behavior.yaml')
print(f'mAP50:    {metrics.box.map50:.4f}')
print(f'mAP50-95: {metrics.box.map:.4f}')
print(f'精确率:   {metrics.box.mp:.4f}')
print(f'召回率:   {metrics.box.mr:.4f}')
"

# ---- 6. 导出模型 ----
echo ""
echo "[6/6] 导出模型..."
python -c "
from ultralytics import YOLO
model = YOLO('runs/chicken_behavior/weights/best.pt')
model.export(format='onnx', imgsz=640, simplify=True)
print('ONNX导出完成')
"

# 复制到后端目录
mkdir -p ../backend/models_weights
cp runs/chicken_behavior/weights/best.pt ../backend/models_weights/chicken_behavior_best.pt 2>/dev/null || true

echo ""
echo "============================================"
echo "  训练完成!"
echo "============================================"
echo ""
echo "  模型文件:"
echo "    PyTorch: runs/chicken_behavior/weights/best.pt"
echo "    ONNX:    runs/chicken_behavior/weights/best.onnx"
echo ""
echo "  训练曲线: runs/chicken_behavior/results.png"
echo "  混淆矩阵: runs/chicken_behavior/confusion_matrix.png"
echo ""
echo "  下载 best.pt 文件放到本地项目的"
echo "  backend/models_weights/chicken_behavior_best.pt"
echo "============================================"
