"""
LabelImg 标注工具使用指南与辅助脚本

本脚本提供:
1. LabelImg安装指引
2. 预定义标签文件生成
3. 标注数据格式验证
4. 数据集划分工具 (7:2:1)
"""

import os
import random
import shutil
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent
DATASET_DIR = BASE_DIR / "dataset"


def create_predefined_classes():
    """创建LabelImg预定义标签文件"""
    classes_file = BASE_DIR / "predefined_classes.txt"
    classes = ['standing', 'eating', 'drinking', 'limping', 'crouching']

    with open(classes_file, 'w', encoding='utf-8') as f:
        for cls in classes:
            f.write(cls + '\n')

    print(f"预定义标签文件已创建: {classes_file}")
    print(f"类别列表: {classes}")
    print()
    print("使用方法:")
    print("  1. 安装LabelImg: pip install labelImg")
    print("  2. 启动: labelImg")
    print("  3. 打开图片目录: Open Dir -> 选择图片文件夹")
    print("  4. 设置保存目录: Change Save Dir -> 选择标签保存文件夹")
    print("  5. 切换为YOLO格式: 左侧 PascalVOC -> 点击切换为 YOLO")
    print(f"  6. 加载预定义标签: 编辑 -> 加载预定义标签 -> 选择 {classes_file}")
    print()
    print("标注快捷键:")
    print("  W - 创建矩形框")
    print("  D - 下一张图片")
    print("  A - 上一张图片")
    print("  Ctrl+S - 保存标注")
    print("  Del - 删除选中的框")

    return classes_file


def create_classes_txt():
    """在数据集目录创建classes.txt"""
    for split in ['train', 'val', 'test']:
        lbl_dir = DATASET_DIR / "labels" / split
        lbl_dir.mkdir(parents=True, exist_ok=True)

    classes_file = DATASET_DIR / "classes.txt"
    classes = ['standing', 'eating', 'drinking', 'limping', 'crouching']
    with open(classes_file, 'w') as f:
        for cls in classes:
            f.write(cls + '\n')
    print(f"classes.txt 已创建: {classes_file}")


def validate_labels(label_dir):
    """验证标注数据格式是否正确"""
    label_path = Path(label_dir)
    if not label_path.exists():
        print(f"目录不存在: {label_path}")
        return

    print(f"\n验证标注数据: {label_path}")
    print("-" * 40)

    total_files = 0
    total_objects = 0
    errors = 0
    class_counts = {i: 0 for i in range(5)}
    names = ['standing', 'eating', 'drinking', 'limping', 'crouching']

    for lbl_file in sorted(label_path.glob('*.txt')):
        if lbl_file.name == 'classes.txt':
            continue
        total_files += 1

        with open(lbl_file, 'r') as f:
            for line_num, line in enumerate(f, 1):
                parts = line.strip().split()
                if not parts:
                    continue

                if len(parts) != 5:
                    print(f"  错误 [{lbl_file.name}:{line_num}]: 字段数量不正确 ({len(parts)}个，应为5个)")
                    errors += 1
                    continue

                try:
                    cls = int(parts[0])
                    cx, cy, w, h = [float(x) for x in parts[1:]]

                    if cls < 0 or cls > 4:
                        print(f"  错误 [{lbl_file.name}:{line_num}]: 类别ID超出范围 ({cls})")
                        errors += 1
                        continue

                    if not (0 <= cx <= 1 and 0 <= cy <= 1 and 0 < w <= 1 and 0 < h <= 1):
                        print(f"  警告 [{lbl_file.name}:{line_num}]: 坐标超出[0,1]范围")

                    class_counts[cls] += 1
                    total_objects += 1

                except ValueError:
                    print(f"  错误 [{lbl_file.name}:{line_num}]: 数值格式错误")
                    errors += 1

    print(f"\n统计结果:")
    print(f"  标签文件: {total_files}")
    print(f"  目标总数: {total_objects}")
    print(f"  错误数量: {errors}")
    print(f"\n类别分布:")
    for i, name in enumerate(names):
        count = class_counts[i]
        pct = f"({count/total_objects*100:.1f}%)" if total_objects > 0 else ""
        print(f"  {i}: {name} = {count} {pct}")

    if errors == 0:
        print("\n✓ 所有标注数据格式正确!")
    else:
        print(f"\n✗ 发现 {errors} 个错误，请修正后重新验证")


def split_dataset(source_img_dir, source_lbl_dir, train_ratio=0.7, val_ratio=0.2, test_ratio=0.1):
    """
    将标注好的数据集按比例划分为训练集、验证集和测试集
    比例: 7:2:1
    """
    src_img = Path(source_img_dir)
    src_lbl = Path(source_lbl_dir)

    if not src_img.exists():
        print(f"图片目录不存在: {src_img}")
        return

    # 获取所有有标签的图片
    image_files = []
    for ext in ['*.jpg', '*.jpeg', '*.png', '*.bmp']:
        for img_file in src_img.glob(ext):
            lbl_file = src_lbl / (img_file.stem + '.txt')
            if lbl_file.exists():
                image_files.append(img_file)

    if not image_files:
        print("未找到带标签的图片!")
        return

    print(f"\n找到 {len(image_files)} 张带标签的图片")

    # 随机打乱
    random.shuffle(image_files)

    # 计算划分数量
    total = len(image_files)
    train_count = int(total * train_ratio)
    val_count = int(total * val_ratio)
    test_count = total - train_count - val_count

    splits = {
        'train': image_files[:train_count],
        'val': image_files[train_count:train_count + val_count],
        'test': image_files[train_count + val_count:]
    }

    # 复制文件
    for split_name, files in splits.items():
        dst_img = DATASET_DIR / "images" / split_name
        dst_lbl = DATASET_DIR / "labels" / split_name
        dst_img.mkdir(parents=True, exist_ok=True)
        dst_lbl.mkdir(parents=True, exist_ok=True)

        for img_file in files:
            shutil.copy2(img_file, dst_img / img_file.name)
            lbl_file = src_lbl / (img_file.stem + '.txt')
            if lbl_file.exists():
                shutil.copy2(lbl_file, dst_lbl / lbl_file.name)

        print(f"  {split_name}: {len(files)} 张 ({len(files)/total*100:.1f}%)")

    print(f"\n数据集划分完成! 保存到: {DATASET_DIR}")


def main():
    print("=" * 60)
    print("  LabelImg 标注辅助工具")
    print("=" * 60)
    print()
    print("功能选择:")
    print("  1. 创建预定义标签文件 (用于LabelImg)")
    print("  2. 验证标注数据格式")
    print("  3. 划分数据集 (7:2:1)")
    print("  4. 全部执行")
    print()

    choice = input("请选择 (1/2/3/4, 默认4): ").strip() or '4'

    if choice in ['1', '4']:
        create_predefined_classes()
        create_classes_txt()

    if choice in ['2', '4']:
        for split in ['train', 'val', 'test']:
            lbl_dir = DATASET_DIR / "labels" / split
            if lbl_dir.exists() and list(lbl_dir.glob('*.txt')):
                validate_labels(lbl_dir)

    if choice == '3':
        print("\n请输入原始图片目录路径:")
        img_dir = input("图片目录: ").strip()
        print("请输入原始标签目录路径:")
        lbl_dir = input("标签目录: ").strip()
        if img_dir and lbl_dir:
            split_dataset(img_dir, lbl_dir)


if __name__ == '__main__':
    main()
