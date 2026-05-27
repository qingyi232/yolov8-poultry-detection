"""
YOLOv8 鸡只行为检测模型训练脚本

训练流程:
1. 加载YOLOv8预训练权重
2. 使用自定义数据集训练
3. 评估模型性能
4. 导出最优模型

五种行为: 直立(standing), 采食(eating), 饮水(drinking), 跛行(limping), 蜷缩(crouching)

使用方法:
    python scripts/train.py                    # 默认训练
    python scripts/train.py --model yolov8s    # 使用yolov8s
    python scripts/train.py --epochs 200       # 训练200轮
    python scripts/train.py --resume           # 断点续训
"""

import argparse
import os
import sys
from pathlib import Path

# 添加项目根目录到路径
BASE_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(BASE_DIR))


def parse_args():
    parser = argparse.ArgumentParser(description='YOLOv8 鸡只行为检测训练')
    parser.add_argument('--model', type=str, default='yolov8n',
                        choices=['yolov8n', 'yolov8s', 'yolov8m', 'yolov8l'],
                        help='模型版本 (默认: yolov8n)')
    parser.add_argument('--epochs', type=int, default=100,
                        help='训练轮数 (默认: 100)')
    parser.add_argument('--batch', type=int, default=16,
                        help='批大小 (默认: 16)')
    parser.add_argument('--imgsz', type=int, default=640,
                        help='输入图片尺寸 (默认: 640)')
    parser.add_argument('--lr', type=float, default=0.01,
                        help='初始学习率 (默认: 0.01)')
    parser.add_argument('--device', type=str, default='',
                        help='训练设备 (默认: 自动选择, 可选: 0, cpu)')
    parser.add_argument('--workers', type=int, default=4,
                        help='数据加载线程数 (默认: 4)')
    parser.add_argument('--resume', action='store_true',
                        help='断点续训')
    parser.add_argument('--patience', type=int, default=30,
                        help='早停耐心值 (默认: 30)')
    parser.add_argument('--name', type=str, default='chicken_behavior',
                        help='实验名称')
    return parser.parse_args()


def check_dataset():
    """检查数据集是否准备就绪"""
    dataset_yaml = BASE_DIR / "chicken_behavior.yaml"
    train_dir = BASE_DIR / "dataset" / "images" / "train"
    val_dir = BASE_DIR / "dataset" / "images" / "val"

    if not dataset_yaml.exists():
        print("错误: 数据集配置文件不存在!")
        print(f"  期望路径: {dataset_yaml}")
        return False

    train_count = len(list(train_dir.glob('*.*'))) if train_dir.exists() else 0
    val_count = len(list(val_dir.glob('*.*'))) if val_dir.exists() else 0

    print(f"数据集检查:")
    print(f"  配置文件: {dataset_yaml} ✓")
    print(f"  训练集: {train_count} 张图片")
    print(f"  验证集: {val_count} 张图片")

    if train_count == 0:
        print("\n错误: 训练集为空! 请先运行 prepare_dataset.py")
        return False

    if val_count == 0:
        print("\n警告: 验证集为空，将从训练集中自动划分")

    return True


def train(args):
    """执行训练"""
    try:
        from ultralytics import YOLO
    except ImportError:
        print("错误: 未安装ultralytics库!")
        print("请运行: pip install ultralytics")
        sys.exit(1)

    # 检查数据集
    if not check_dataset():
        print("\n请先准备数据集: python scripts/prepare_dataset.py")
        sys.exit(1)

    dataset_yaml = str(BASE_DIR / "chicken_behavior.yaml")
    project_dir = str(BASE_DIR / "runs")

    print()
    print("=" * 60)
    print("  YOLOv8 鸡只行为检测模型训练")
    print("=" * 60)
    print(f"  模型: {args.model}")
    print(f"  轮数: {args.epochs}")
    print(f"  批大小: {args.batch}")
    print(f"  图片尺寸: {args.imgsz}")
    print(f"  学习率: {args.lr}")
    print(f"  设备: {args.device or '自动'}")
    print(f"  实验名称: {args.name}")
    print("=" * 60)
    print()

    # 加载模型
    if args.resume:
        # 断点续训
        last_pt = Path(project_dir) / args.name / "weights" / "last.pt"
        if last_pt.exists():
            print(f"从断点恢复训练: {last_pt}")
            model = YOLO(str(last_pt))
        else:
            print("未找到断点文件，从头开始训练")
            model = YOLO(f"{args.model}.pt")
    else:
        # 加载预训练权重
        print(f"加载预训练模型: {args.model}.pt")
        model = YOLO(f"{args.model}.pt")

    # 开始训练
    results = model.train(
        data=dataset_yaml,
        epochs=args.epochs,
        batch=args.batch,
        imgsz=args.imgsz,
        lr0=args.lr,
        lrf=0.01,                    # 最终学习率 = lr0 * lrf
        momentum=0.937,
        weight_decay=0.0005,
        warmup_epochs=3.0,
        warmup_momentum=0.8,
        warmup_bias_lr=0.1,
        box=7.5,                     # box损失权重
        cls=0.5,                     # 分类损失权重
        dfl=1.5,                     # DFL损失权重
        hsv_h=0.015,                 # HSV-Hue增强
        hsv_s=0.7,                   # HSV-Saturation增强
        hsv_v=0.4,                   # HSV-Value增强
        degrees=10.0,                # 旋转角度
        translate=0.1,               # 平移
        scale=0.5,                   # 缩放
        shear=2.0,                   # 剪切
        perspective=0.0,             # 透视
        flipud=0.1,                  # 上下翻转概率
        fliplr=0.5,                  # 左右翻转概率
        mosaic=1.0,                  # 马赛克增强
        mixup=0.1,                   # MixUp增强
        copy_paste=0.1,              # Copy-Paste增强
        device=args.device or None,
        workers=args.workers,
        project=project_dir,
        name=args.name,
        exist_ok=True,
        patience=args.patience,
        save=True,
        save_period=10,              # 每10轮保存一次
        plots=True,
        verbose=True,
    )

    print()
    print("=" * 60)
    print("  训练完成!")
    print("=" * 60)

    # 模型评估
    print("\n正在评估模型...")
    best_pt = Path(project_dir) / args.name / "weights" / "best.pt"
    if best_pt.exists():
        eval_model = YOLO(str(best_pt))
        metrics = eval_model.val(data=dataset_yaml)
        print(f"\n评估结果:")
        print(f"  mAP50:    {metrics.box.map50:.4f}")
        print(f"  mAP50-95: {metrics.box.map:.4f}")
        print(f"  精确率:   {metrics.box.mp:.4f}")
        print(f"  召回率:   {metrics.box.mr:.4f}")

    # 导出模型
    print("\n导出模型...")
    export_model(best_pt)

    return results


def export_model(model_path):
    """导出模型为多种格式"""
    from ultralytics import YOLO

    if not Path(model_path).exists():
        print(f"模型文件不存在: {model_path}")
        return

    model = YOLO(str(model_path))

    # 导出ONNX格式 (通用部署)
    print("  导出ONNX格式...")
    model.export(format='onnx', imgsz=640, simplify=True)

    # 复制best.pt到backend目录
    backend_model_dir = BASE_DIR.parent / "backend" / "models_weights"
    backend_model_dir.mkdir(exist_ok=True)

    import shutil
    dst = backend_model_dir / "chicken_behavior_best.pt"
    shutil.copy2(model_path, dst)
    print(f"  模型已复制到后端: {dst}")

    print("\n模型导出完成!")
    print(f"  PyTorch: {model_path}")
    print(f"  ONNX:    {model_path.with_suffix('.onnx')}")
    print(f"  后端部署: {dst}")


if __name__ == '__main__':
    args = parse_args()
    train(args)
