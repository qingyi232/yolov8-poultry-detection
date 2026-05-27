"""
模型评估与测试脚本
对训练好的模型进行全面评估，生成评估报告
"""

import argparse
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent


def evaluate(model_path=None):
    """评估模型性能"""
    from ultralytics import YOLO

    if model_path is None:
        model_path = BASE_DIR / "runs" / "chicken_behavior" / "weights" / "best.pt"

    if not Path(model_path).exists():
        print(f"模型文件不存在: {model_path}")
        return

    dataset_yaml = str(BASE_DIR / "chicken_behavior.yaml")
    model = YOLO(str(model_path))

    print("=" * 60)
    print("  模型评估")
    print(f"  模型: {model_path}")
    print("=" * 60)

    # 验证集评估
    print("\n正在评估...")
    metrics = model.val(data=dataset_yaml, plots=True, save_json=True)

    print(f"\n{'='*40}")
    print(f"  mAP@0.5:      {metrics.box.map50:.4f}")
    print(f"  mAP@0.5:0.95:  {metrics.box.map:.4f}")
    print(f"  精确率 (P):    {metrics.box.mp:.4f}")
    print(f"  召回率 (R):    {metrics.box.mr:.4f}")
    print(f"{'='*40}")

    # 各类别性能
    names = ['standing', 'eating', 'drinking', 'limping', 'crouching']
    zh_names = ['直立', '采食', '饮水', '跛行', '蜷缩']

    print(f"\n各类别性能:")
    print(f"{'类别':<12} {'mAP50':>8} {'mAP50-95':>10} {'精确率':>8} {'召回率':>8}")
    print("-" * 50)

    if hasattr(metrics.box, 'maps') and len(metrics.box.maps) >= 5:
        for i, (name, zh) in enumerate(zip(names, zh_names)):
            ap50 = metrics.box.maps[i] if i < len(metrics.box.maps) else 0
            print(f"{zh}({name})" + " " * (12 - len(zh) - len(name) - 2) + f"{ap50:>8.4f}")

    print(f"\n评估结果已保存到: {BASE_DIR / 'runs'}")


def test_single_image(model_path, image_path):
    """测试单张图片"""
    from ultralytics import YOLO
    import cv2

    model = YOLO(str(model_path))
    results = model(image_path, conf=0.5)

    names = ['standing', 'eating', 'drinking', 'limping', 'crouching']
    zh_names = ['直立', '采食', '饮水', '跛行', '蜷缩']

    print(f"\n检测结果 ({image_path}):")
    for result in results:
        boxes = result.boxes
        if boxes is None or len(boxes) == 0:
            print("  未检测到目标")
            continue

        for i in range(len(boxes)):
            cls = int(boxes.cls[i].item())
            conf = float(boxes.conf[i].item())
            x1, y1, x2, y2 = boxes.xyxy[i].tolist()
            name = zh_names[cls] if cls < len(zh_names) else f"class_{cls}"
            print(f"  {name}: 置信度={conf:.4f}, 位置=({x1:.0f},{y1:.0f},{x2:.0f},{y2:.0f})")

    # 保存标注后的图片
    result_img = results[0].plot()
    output_path = str(Path(image_path).stem) + "_result.jpg"
    cv2.imwrite(output_path, result_img)
    print(f"\n标注图片已保存: {output_path}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='模型评估')
    parser.add_argument('--model', type=str, default=None, help='模型路径')
    parser.add_argument('--image', type=str, default=None, help='测试图片路径')
    args = parser.parse_args()

    if args.image:
        model_path = args.model or str(BASE_DIR / "runs" / "chicken_behavior" / "weights" / "best.pt")
        test_single_image(model_path, args.image)
    else:
        evaluate(args.model)
