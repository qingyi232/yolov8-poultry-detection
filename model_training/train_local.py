"""
Windows 本地训练脚本 (双击运行)
如果你有NVIDIA显卡，可以直接在本地训练
"""
import subprocess
import sys
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)))

print("=" * 50)
print("  YOLOv8 鸡只行为检测 - 本地训练")
print("=" * 50)

# 检查环境
try:
    import torch
    gpu = torch.cuda.is_available()
    if gpu:
        print(f"  GPU: {torch.cuda.get_device_name(0)}")
        print(f"  显存: {torch.cuda.get_device_properties(0).total_mem / 1024**3:.1f} GB")
    else:
        print("  GPU: 未检测到NVIDIA显卡，将使用CPU训练")
        print("  提示: CPU训练较慢，建议租云GPU")
except:
    gpu = False
    print("  PyTorch未安装或不支持CUDA")

print()

# 检查数据集
train_dir = os.path.join("dataset", "images", "train")
if os.path.exists(train_dir):
    count = len([f for f in os.listdir(train_dir) if f.endswith(('.jpg', '.png'))])
    print(f"  训练集: {count} 张图片")
else:
    count = 0
    print("  训练集: 空")

if count < 10:
    print()
    print("  数据集不足! 请先准备数据:")
    print("  python scripts/download_dataset.py")
    print()
    input("按回车退出...")
    sys.exit(1)

print()
device = "0" if gpu else "cpu"
epochs = 100 if gpu else 30  # CPU训练减少轮数
batch = 16 if gpu else 4     # CPU训练减少批大小

print(f"  训练配置:")
print(f"    设备: {'GPU' if gpu else 'CPU'}")
print(f"    轮数: {epochs}")
print(f"    批大小: {batch}")
print()

confirm = input("开始训练? (Y/n): ").strip().lower()
if confirm == 'n':
    sys.exit(0)

print()
print("开始训练...")
print("-" * 50)

from ultralytics import YOLO

model = YOLO("yolov8n.pt")
results = model.train(
    data="chicken_behavior.yaml",
    epochs=epochs,
    batch=batch,
    imgsz=640,
    device=device,
    workers=0 if sys.platform == "win32" else 4,
    project="runs",
    name="chicken_behavior",
    exist_ok=True,
    patience=30,
    save=True,
    save_period=10,
    plots=True,
    hsv_h=0.015,
    hsv_s=0.7,
    hsv_v=0.4,
    degrees=10.0,
    translate=0.1,
    scale=0.5,
    fliplr=0.5,
    mosaic=1.0,
    mixup=0.1,
)

print()
print("=" * 50)
print("  训练完成!")
print(f"  模型保存在: runs/chicken_behavior/weights/best.pt")
print("=" * 50)

# 复制到后端
import shutil
dst_dir = os.path.join("..", "backend", "models_weights")
os.makedirs(dst_dir, exist_ok=True)
src = os.path.join("runs", "chicken_behavior", "weights", "best.pt")
dst = os.path.join(dst_dir, "chicken_behavior_best.pt")
if os.path.exists(src):
    shutil.copy2(src, dst)
    print(f"  已复制到后端: {dst}")

print()
input("按回车退出...")
