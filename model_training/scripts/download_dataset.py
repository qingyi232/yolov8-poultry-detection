"""
快速下载数据集脚本 (无需API Key)
直接从Roboflow公开链接下载Cornell University鸡只姿态数据集
"""

import os
import sys
import zipfile
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent
DATASET_DIR = BASE_DIR / "dataset"


def download_with_roboflow_api():
    """使用roboflow库下载 (需要API Key)"""
    print("正在使用Roboflow API下载数据集...")
    print("如果没有API Key，请按以下步骤手动下载:")
    print()
    print("  1. 打开浏览器访问:")
    print("     https://universe.roboflow.com/cornell-university-gxjqt/chicken-pose-all/dataset/1")
    print()
    print("  2. 点击 'Download Dataset' 按钮")
    print("  3. 格式选择 'YOLOv8'")
    print("  4. 点击 'Continue' 下载zip文件")
    print("  5. 将zip文件解压到以下目录:")
    print(f"     {DATASET_DIR / 'roboflow_raw'}")
    print()

    try:
        from roboflow import Roboflow

        api_key = input("请输入Roboflow API Key (回车跳过): ").strip()
        if not api_key:
            print("跳过自动下载")
            return False

        rf = Roboflow(api_key=api_key)
        project = rf.workspace("cornell-university-gxjqt").project("chicken-pose-all")
        version = project.version(1)
        dataset = version.download("yolov8", location=str(DATASET_DIR / "roboflow_raw"))
        print(f"\n下载成功! 数据集位于: {DATASET_DIR / 'roboflow_raw'}")
        return True

    except ImportError:
        print("提示: 安装roboflow库可以自动下载: pip install roboflow")
        return False
    except Exception as e:
        print(f"下载失败: {e}")
        return False


def check_manual_download():
    """检查是否已手动下载"""
    raw_dir = DATASET_DIR / "roboflow_raw"
    if raw_dir.exists():
        # 检查是否有train目录
        for subdir in raw_dir.iterdir():
            if subdir.is_dir() and 'train' in subdir.name.lower():
                return True
        # 检查是否直接有train目录
        if (raw_dir / 'train').exists():
            return True
    return False


def setup_from_manual_download():
    """从手动下载的数据设置数据集"""
    raw_dir = DATASET_DIR / "roboflow_raw"

    # 查找zip文件
    zip_files = list(DATASET_DIR.glob('*.zip')) + list(BASE_DIR.glob('*.zip'))
    if zip_files:
        print(f"找到zip文件: {zip_files[0]}")
        print("正在解压...")
        with zipfile.ZipFile(zip_files[0], 'r') as zf:
            zf.extractall(raw_dir)
        print("解压完成!")
        return True

    if check_manual_download():
        print(f"检测到已下载的数据集: {raw_dir}")
        return True

    return False


def create_sample_dataset():
    """
    如果无法下载Roboflow数据集，创建一个小型示例数据集
    用于验证训练流程是否正确
    """
    print()
    print("=" * 60)
    print("创建示例数据集 (用于验证训练流程)")
    print("=" * 60)

    import numpy as np

    try:
        import cv2
    except ImportError:
        print("需要安装opencv: pip install opencv-python")
        return False

    # 为每个类别生成模拟图片
    names = ['standing', 'eating', 'drinking', 'limping', 'crouching']
    colors = [
        (34, 139, 34),    # 绿色 - standing
        (0, 165, 255),    # 橙色 - eating
        (255, 191, 0),    # 蓝色 - drinking
        (0, 140, 255),    # 橙红 - limping
        (0, 0, 255),      # 红色 - crouching
    ]

    for split, count in [('train', 50), ('val', 15), ('test', 5)]:
        img_dir = DATASET_DIR / "images" / split
        lbl_dir = DATASET_DIR / "labels" / split
        img_dir.mkdir(parents=True, exist_ok=True)
        lbl_dir.mkdir(parents=True, exist_ok=True)

        for i in range(count):
            # 生成640x640的模拟养殖场图片
            img = np.ones((640, 640, 3), dtype=np.uint8) * 200  # 浅灰背景

            # 添加地面纹理
            for y in range(0, 640, 20):
                cv2.line(img, (0, y), (640, y), (190, 185, 175), 1)

            # 随机放置2-5只"鸡"
            num_chickens = random.randint(2, 5)
            labels = []

            for j in range(num_chickens):
                cls = random.randint(0, 4)
                cx = random.uniform(0.15, 0.85)
                cy = random.uniform(0.15, 0.85)
                w = random.uniform(0.08, 0.18)
                h = random.uniform(0.08, 0.18)

                # 画一个椭圆代表鸡
                px = int(cx * 640)
                py = int(cy * 640)
                pw = int(w * 640 / 2)
                ph = int(h * 640 / 2)

                color = colors[cls]
                cv2.ellipse(img, (px, py), (pw, ph), 0, 0, 360, color, -1)
                cv2.ellipse(img, (px, py), (pw, ph), 0, 0, 360, (0, 0, 0), 1)

                # 添加标签文字
                cv2.putText(img, names[cls][:3], (px-15, py+5),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.3, (255, 255, 255), 1)

                labels.append(f"{cls} {cx:.6f} {cy:.6f} {w:.6f} {h:.6f}")

            # 保存图片和标签
            img_path = img_dir / f"sample_{split}_{i:04d}.jpg"
            lbl_path = lbl_dir / f"sample_{split}_{i:04d}.txt"

            cv2.imwrite(str(img_path), img)
            with open(lbl_path, 'w') as f:
                f.write('\n'.join(labels) + '\n')

        print(f"  {split}: 生成 {count} 张模拟图片")

    print("\n示例数据集创建完成!")
    print("注意: 这只是模拟数据，用于验证训练流程")
    print("实际训练请使用真实的鸡只图片数据集")
    return True


import random

def main():
    print("=" * 60)
    print("  YOLOv8 鸡只行为检测 - 数据集下载工具")
    print("=" * 60)
    print()
    print("数据来源: Roboflow - Cornell University Chicken Pose Dataset")
    print("原始类别: eat/drink, moving, rest (3类)")
    print("目标类别: standing, eating, drinking, limping, crouching (5类)")
    print()

    # 检查是否已有数据
    train_dir = DATASET_DIR / "images" / "train"
    if train_dir.exists() and len(list(train_dir.glob('*.*'))) > 10:
        count = len(list(train_dir.glob('*.*')))
        print(f"检测到已有训练数据: {count} 张图片")
        choice = input("是否重新下载? (y/N): ").strip().lower()
        if choice != 'y':
            print("使用现有数据集")
            return

    # 尝试方法1: 检查手动下载
    if setup_from_manual_download():
        print("\n找到已下载的数据集，开始转换...")
        from prepare_dataset import convert_roboflow_labels, generate_limping_crouching_labels, print_dataset_stats
        convert_roboflow_labels(DATASET_DIR / "roboflow_raw")
        generate_limping_crouching_labels()
        print_dataset_stats()
        return

    # 尝试方法2: Roboflow API下载
    if download_with_roboflow_api():
        print("\n下载成功，开始转换...")
        from prepare_dataset import convert_roboflow_labels, generate_limping_crouching_labels, print_dataset_stats
        convert_roboflow_labels(DATASET_DIR / "roboflow_raw")
        generate_limping_crouching_labels()
        print_dataset_stats()
        return

    # 方法3: 创建示例数据集
    print()
    print("无法自动下载Roboflow数据集")
    print("选项:")
    print("  1. 手动下载后重新运行此脚本")
    print("  2. 创建模拟示例数据集 (用于验证训练流程)")
    print()
    choice = input("选择 (1/2, 默认2): ").strip()

    if choice == '1':
        print("\n请手动下载数据集后重新运行此脚本")
        print("下载地址: https://universe.roboflow.com/cornell-university-gxjqt/chicken-pose-all/dataset/1")
    else:
        create_sample_dataset()
        print("\n现在可以运行训练脚本验证流程:")
        print("  python scripts/train.py --epochs 10 --batch 8")


if __name__ == '__main__':
    main()
