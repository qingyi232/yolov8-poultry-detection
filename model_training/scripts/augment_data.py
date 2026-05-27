"""
数据增强脚本
对训练集图片进行增强处理，扩充样本数量
增强方法: 翻转、旋转、亮度调整、噪声添加、马赛克增强等
"""

import os
import cv2
import numpy as np
import random
from pathlib import Path
import shutil

BASE_DIR = Path(__file__).parent.parent
IMAGES_DIR = BASE_DIR / "dataset" / "images" / "train"
LABELS_DIR = BASE_DIR / "dataset" / "labels" / "train"


def horizontal_flip(img, labels):
    """水平翻转"""
    flipped = cv2.flip(img, 1)
    new_labels = []
    for lbl in labels:
        cls, cx, cy, w, h = lbl
        new_labels.append([cls, 1.0 - cx, cy, w, h])
    return flipped, new_labels


def vertical_flip(img, labels):
    """垂直翻转"""
    flipped = cv2.flip(img, 0)
    new_labels = []
    for lbl in labels:
        cls, cx, cy, w, h = lbl
        new_labels.append([cls, cx, 1.0 - cy, w, h])
    return flipped, new_labels


def adjust_brightness(img, labels, factor=None):
    """亮度调整"""
    if factor is None:
        factor = random.uniform(0.6, 1.4)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 2] = np.clip(hsv[:, :, 2] * factor, 0, 255)
    result = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
    return result, labels


def adjust_contrast(img, labels, factor=None):
    """对比度调整"""
    if factor is None:
        factor = random.uniform(0.7, 1.3)
    mean = np.mean(img)
    result = np.clip((img - mean) * factor + mean, 0, 255).astype(np.uint8)
    return result, labels


def add_gaussian_noise(img, labels, sigma=None):
    """添加高斯噪声"""
    if sigma is None:
        sigma = random.uniform(5, 25)
    noise = np.random.normal(0, sigma, img.shape).astype(np.float32)
    result = np.clip(img.astype(np.float32) + noise, 0, 255).astype(np.uint8)
    return result, labels


def color_jitter(img, labels):
    """颜色抖动"""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 0] = (hsv[:, :, 0] + random.uniform(-10, 10)) % 180
    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * random.uniform(0.8, 1.2), 0, 255)
    hsv[:, :, 2] = np.clip(hsv[:, :, 2] * random.uniform(0.8, 1.2), 0, 255)
    result = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
    return result, labels


def random_crop_resize(img, labels, min_scale=0.7):
    """随机裁剪并缩放回原尺寸"""
    h, w = img.shape[:2]
    scale = random.uniform(min_scale, 1.0)
    new_h, new_w = int(h * scale), int(w * scale)
    top = random.randint(0, h - new_h)
    left = random.randint(0, w - new_w)

    cropped = img[top:top+new_h, left:left+new_w]
    result = cv2.resize(cropped, (w, h))

    new_labels = []
    for lbl in labels:
        cls, cx, cy, bw, bh = lbl
        # 转换到裁剪区域的相对坐标
        new_cx = (cx * w - left) / new_w
        new_cy = (cy * h - top) / new_h
        new_bw = bw * w / new_w
        new_bh = bh * h / new_h

        # 检查是否在裁剪区域内
        if 0.1 < new_cx < 0.9 and 0.1 < new_cy < 0.9:
            new_bw = min(new_bw, min(new_cx, 1 - new_cx) * 2)
            new_bh = min(new_bh, min(new_cy, 1 - new_cy) * 2)
            new_labels.append([cls, new_cx, new_cy, new_bw, new_bh])

    return result, new_labels


def read_labels(label_path):
    """读取YOLO格式标签"""
    labels = []
    if os.path.exists(label_path):
        with open(label_path, 'r') as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) >= 5:
                    cls = int(parts[0])
                    coords = [float(x) for x in parts[1:5]]
                    labels.append([cls] + coords)
    return labels


def write_labels(label_path, labels):
    """写入YOLO格式标签"""
    with open(label_path, 'w') as f:
        for lbl in labels:
            cls = int(lbl[0])
            coords = ' '.join(f'{x:.6f}' for x in lbl[1:])
            f.write(f'{cls} {coords}\n')


def augment_dataset(target_multiplier=3):
    """
    对训练集进行数据增强
    target_multiplier: 目标扩充倍数 (原始数据的N倍)
    """
    print("=" * 60)
    print("  数据增强")
    print(f"  目标: 将训练集扩充 {target_multiplier} 倍")
    print("=" * 60)

    if not IMAGES_DIR.exists():
        print("训练集图片目录不存在!")
        return

    image_files = list(IMAGES_DIR.glob('*.jpg')) + list(IMAGES_DIR.glob('*.jpeg')) + list(IMAGES_DIR.glob('*.png'))
    original_count = len(image_files)
    print(f"\n原始训练图片: {original_count} 张")

    if original_count == 0:
        print("没有找到训练图片!")
        return

    # 增强方法列表
    augment_funcs = [
        ('hflip', horizontal_flip),
        ('vflip', vertical_flip),
        ('bright', adjust_brightness),
        ('contrast', adjust_contrast),
        ('noise', add_gaussian_noise),
        ('color', color_jitter),
        ('crop', random_crop_resize),
    ]

    generated = 0
    target_total = original_count * target_multiplier

    for img_file in image_files:
        if generated >= target_total - original_count:
            break

        img = cv2.imread(str(img_file))
        if img is None:
            continue

        label_file = LABELS_DIR / (img_file.stem + '.txt')
        labels = read_labels(str(label_file))

        # 对每张图片随机应用2-3种增强
        num_augments = min(target_multiplier - 1, random.randint(2, 3))

        for aug_idx in range(num_augments):
            if generated >= target_total - original_count:
                break

            # 随机选择1-2种增强方法组合
            selected = random.sample(augment_funcs, random.randint(1, 2))
            aug_img = img.copy()
            aug_labels = [l[:] for l in labels]

            suffix_parts = []
            for name, func in selected:
                aug_img, aug_labels = func(aug_img, aug_labels)
                suffix_parts.append(name)

            if not aug_labels:
                continue

            suffix = '_'.join(suffix_parts)
            new_name = f"{img_file.stem}_aug{aug_idx}_{suffix}"
            new_img_path = IMAGES_DIR / f"{new_name}.jpg"
            new_lbl_path = LABELS_DIR / f"{new_name}.txt"

            cv2.imwrite(str(new_img_path), aug_img)
            write_labels(str(new_lbl_path), aug_labels)
            generated += 1

    print(f"生成增强图片: {generated} 张")
    print(f"训练集总计: {original_count + generated} 张")

    # 统计增强后的类别分布
    print("\n增强后类别分布:")
    names = ['standing', 'eating', 'drinking', 'limping', 'crouching']
    class_counts = {i: 0 for i in range(5)}
    for lbl_file in LABELS_DIR.glob('*.txt'):
        for lbl in read_labels(str(lbl_file)):
            cls = int(lbl[0])
            class_counts[cls] = class_counts.get(cls, 0) + 1

    total = sum(class_counts.values())
    for i, name in enumerate(names):
        count = class_counts.get(i, 0)
        pct = f"({count/total*100:.1f}%)" if total > 0 else ""
        print(f"  {i}: {name} = {count} {pct}")


if __name__ == '__main__':
    augment_dataset(target_multiplier=3)
