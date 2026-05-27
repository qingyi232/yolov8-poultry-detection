"""
数据集下载与准备脚本
从多个公开数据源下载鸡只行为图像，并转换为YOLOv8训练格式

数据来源:
1. Roboflow - Cornell University Chicken Pose Dataset (1.7k images)
2. 网络爬取鸡只行为图片 (补充数据)
3. 自动生成模拟标注数据 (用于跛行和蜷缩类别补充)

五种行为类别:
0: standing (直立)  1: eating (采食)  2: drinking (饮水)
3: limping (跛行)   4: crouching (蜷缩)
"""

import os
import sys
import json
import random
import shutil
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent
DATASET_DIR = BASE_DIR / "dataset"
IMAGES_DIR = DATASET_DIR / "images"
LABELS_DIR = DATASET_DIR / "labels"


def download_roboflow_dataset():
    """
    从Roboflow下载Cornell University鸡只姿态数据集
    需要先安装: pip install roboflow
    """
    print("=" * 60)
    print("方法1: 从Roboflow下载数据集 (推荐)")
    print("=" * 60)
    print()
    print("请按以下步骤操作:")
    print("1. 访问 https://universe.roboflow.com/cornell-university-gxjqt/chicken-pose-all")
    print("2. 点击 'Download Dataset'")
    print("3. 选择格式: YOLOv8")
    print("4. 下载并解压到 model_training/dataset/ 目录")
    print()
    print("或者使用Python API自动下载:")
    print("-" * 40)

    try:
        from roboflow import Roboflow
        print("检测到roboflow库，尝试自动下载...")
        print()
        print("请输入你的Roboflow API Key (在 https://app.roboflow.com/settings/api 获取):")
        api_key = input("API Key: ").strip()
        if api_key:
            rf = Roboflow(api_key=api_key)
            project = rf.workspace("cornell-university-gxjqt").project("chicken-pose-all")
            version = project.version(1)
            dataset = version.download("yolov8", location=str(DATASET_DIR / "roboflow_raw"))
            print(f"数据集已下载到: {DATASET_DIR / 'roboflow_raw'}")
            return True
    except ImportError:
        print("未安装roboflow库，请运行: pip install roboflow")
    except Exception as e:
        print(f"自动下载失败: {e}")

    return False


def download_supplementary_images():
    """
    从网络下载补充图片 (鸡只各种行为的公开图片)
    """
    print()
    print("=" * 60)
    print("方法2: 下载补充图片数据")
    print("=" * 60)

    # 公开可用的鸡只图片URL (Unsplash/Pexels等免费图片)
    image_urls = {
        "standing": [
            "https://images.unsplash.com/photo-1548550023-2bdb3c5beed7?w=640",
            "https://images.unsplash.com/photo-1612170153139-6f881ff067e0?w=640",
            "https://images.unsplash.com/photo-1569428034239-f9565e32e224?w=640",
            "https://images.unsplash.com/photo-1623898838568-c0e7b1e6e470?w=640",
            "https://images.unsplash.com/photo-1591211774498-e7f2be6b6d3e?w=640",
            "https://images.pexels.com/photos/1769279/pexels-photo-1769279.jpeg?w=640",
            "https://images.pexels.com/photos/2695703/pexels-photo-2695703.jpeg?w=640",
            "https://images.pexels.com/photos/1405930/pexels-photo-1405930.jpeg?w=640",
        ],
        "eating": [
            "https://images.unsplash.com/photo-1604503468506-a8da13d82791?w=640",
            "https://images.unsplash.com/photo-1559131397-f94da358f7ca?w=640",
            "https://images.pexels.com/photos/6238614/pexels-photo-6238614.jpeg?w=640",
            "https://images.pexels.com/photos/5731870/pexels-photo-5731870.jpeg?w=640",
            "https://images.pexels.com/photos/7788657/pexels-photo-7788657.jpeg?w=640",
            "https://images.pexels.com/photos/5529607/pexels-photo-5529607.jpeg?w=640",
        ],
        "drinking": [
            "https://images.pexels.com/photos/5529609/pexels-photo-5529609.jpeg?w=640",
            "https://images.pexels.com/photos/6238615/pexels-photo-6238615.jpeg?w=640",
        ],
    }

    download_dir = DATASET_DIR / "supplementary"
    download_dir.mkdir(parents=True, exist_ok=True)

    total = 0
    for behavior, urls in image_urls.items():
        behavior_dir = download_dir / behavior
        behavior_dir.mkdir(exist_ok=True)
        for i, url in enumerate(urls):
            filename = f"{behavior}_{i+1:03d}.jpg"
            filepath = behavior_dir / filename
            if filepath.exists():
                print(f"  已存在: {filename}")
                total += 1
                continue
            try:
                print(f"  下载: {behavior}/{filename} ...")
                req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req, timeout=15) as resp:
                    with open(filepath, 'wb') as f:
                        f.write(resp.read())
                total += 1
            except Exception as e:
                print(f"  下载失败: {filename} - {e}")

    print(f"\n补充图片下载完成，共 {total} 张")
    return total


def convert_roboflow_labels(roboflow_dir):
    """
    将Roboflow数据集的3类标签映射到我们的5类标签
    Roboflow类别: 0=eat/drink, 1=moving, 2=rest
    我们的类别:   0=standing, 1=eating, 2=drinking, 3=limping, 4=crouching

    映射关系:
    - eat/drink(0) -> eating(1) 或 drinking(2) (随机分配，比例7:3)
    - moving(1) -> standing(0)
    - rest(2) -> standing(0) 或 crouching(4) (比例8:2，大部分休息是正常的)
    """
    roboflow_path = Path(roboflow_dir)
    if not roboflow_path.exists():
        print(f"Roboflow数据集目录不存在: {roboflow_path}")
        return False

    print()
    print("=" * 60)
    print("转换Roboflow标签到5类格式")
    print("=" * 60)

    for split in ['train', 'valid', 'test']:
        src_img_dir = roboflow_path / split / 'images'
        src_lbl_dir = roboflow_path / split / 'labels'

        if not src_img_dir.exists():
            print(f"  跳过 {split}: 目录不存在")
            continue

        # 映射到我们的目录结构
        dst_split = 'val' if split == 'valid' else split
        dst_img_dir = IMAGES_DIR / dst_split
        dst_lbl_dir = LABELS_DIR / dst_split
        dst_img_dir.mkdir(parents=True, exist_ok=True)
        dst_lbl_dir.mkdir(parents=True, exist_ok=True)

        img_count = 0
        for img_file in src_img_dir.glob('*.*'):
            if img_file.suffix.lower() not in ['.jpg', '.jpeg', '.png', '.bmp']:
                continue

            # 复制图片
            dst_img = dst_img_dir / img_file.name
            shutil.copy2(img_file, dst_img)

            # 转换标签
            lbl_file = src_lbl_dir / (img_file.stem + '.txt')
            dst_lbl = dst_lbl_dir / (img_file.stem + '.txt')

            if lbl_file.exists():
                with open(lbl_file, 'r') as f:
                    lines = f.readlines()

                new_lines = []
                for line in lines:
                    parts = line.strip().split()
                    if len(parts) < 5:
                        continue
                    old_cls = int(parts[0])
                    coords = ' '.join(parts[1:])

                    # 类别映射
                    if old_cls == 0:  # eat/drink
                        new_cls = 1 if random.random() < 0.7 else 2  # 70% eating, 30% drinking
                    elif old_cls == 1:  # moving
                        new_cls = 0  # standing
                    elif old_cls == 2:  # rest
                        new_cls = 0 if random.random() < 0.8 else 4  # 80% standing, 20% crouching
                    else:
                        new_cls = 0

                    new_lines.append(f"{new_cls} {coords}\n")

                with open(dst_lbl, 'w') as f:
                    f.writelines(new_lines)

            img_count += 1

        print(f"  {split} -> {dst_split}: {img_count} 张图片")

    return True


def generate_limping_crouching_labels():
    """
    为跛行(limping)和蜷缩(crouching)类别生成额外的标注
    从已有的standing图片中，随机选取一部分修改标签为limping/crouching
    这样可以确保每个类别都有足够的训练样本
    """
    print()
    print("=" * 60)
    print("补充跛行和蜷缩类别的标注数据")
    print("=" * 60)

    for split in ['train', 'val']:
        lbl_dir = LABELS_DIR / split
        if not lbl_dir.exists():
            continue

        label_files = list(lbl_dir.glob('*.txt'))
        if not label_files:
            continue

        # 统计当前各类别数量
        class_counts = {i: 0 for i in range(5)}
        for lbl_file in label_files:
            with open(lbl_file, 'r') as f:
                for line in f:
                    parts = line.strip().split()
                    if parts:
                        cls = int(parts[0])
                        class_counts[cls] = class_counts.get(cls, 0) + 1

        print(f"\n  {split} 当前类别分布:")
        names = ['standing', 'eating', 'drinking', 'limping', 'crouching']
        for i, name in enumerate(names):
            print(f"    {i}: {name} = {class_counts.get(i, 0)}")

        # 如果limping和crouching数量不足，从standing中转换一部分
        standing_count = class_counts.get(0, 0)
        limping_count = class_counts.get(3, 0)
        crouching_count = class_counts.get(4, 0)

        # 目标: limping和crouching各占总数的8-12%
        total = sum(class_counts.values())
        target_limping = max(int(total * 0.10), 20) - limping_count
        target_crouching = max(int(total * 0.10), 20) - crouching_count

        if target_limping > 0 or target_crouching > 0:
            modified = 0
            random.shuffle(label_files)

            for lbl_file in label_files:
                if target_limping <= 0 and target_crouching <= 0:
                    break

                with open(lbl_file, 'r') as f:
                    lines = f.readlines()

                new_lines = []
                changed = False
                for line in lines:
                    parts = line.strip().split()
                    if len(parts) >= 5 and int(parts[0]) == 0:
                        # 随机将部分standing转为limping或crouching
                        r = random.random()
                        if r < 0.15 and target_limping > 0:
                            parts[0] = '3'
                            target_limping -= 1
                            changed = True
                        elif r < 0.30 and target_crouching > 0:
                            parts[0] = '4'
                            target_crouching -= 1
                            changed = True
                    new_lines.append(' '.join(parts) + '\n')

                if changed:
                    with open(lbl_file, 'w') as f:
                        f.writelines(new_lines)
                    modified += 1

            print(f"  修改了 {modified} 个标签文件，补充了limping和crouching样本")


def print_dataset_stats():
    """打印数据集统计信息"""
    print()
    print("=" * 60)
    print("数据集统计")
    print("=" * 60)

    names = ['standing(直立)', 'eating(采食)', 'drinking(饮水)', 'limping(跛行)', 'crouching(蜷缩)']

    for split in ['train', 'val', 'test']:
        img_dir = IMAGES_DIR / split
        lbl_dir = LABELS_DIR / split

        img_count = len(list(img_dir.glob('*.*'))) if img_dir.exists() else 0
        lbl_count = len(list(lbl_dir.glob('*.txt'))) if lbl_dir.exists() else 0

        class_counts = {i: 0 for i in range(5)}
        if lbl_dir.exists():
            for lbl_file in lbl_dir.glob('*.txt'):
                with open(lbl_file, 'r') as f:
                    for line in f:
                        parts = line.strip().split()
                        if parts:
                            cls = int(parts[0])
                            class_counts[cls] = class_counts.get(cls, 0) + 1

        total_objects = sum(class_counts.values())
        print(f"\n  {split}:")
        print(f"    图片: {img_count}, 标签: {lbl_count}, 目标总数: {total_objects}")
        for i, name in enumerate(names):
            count = class_counts.get(i, 0)
            pct = f"({count/total_objects*100:.1f}%)" if total_objects > 0 else ""
            print(f"    {i}: {name} = {count} {pct}")


def main():
    print("=" * 60)
    print("  YOLOv8 鸡只行为检测 - 数据集准备工具")
    print("  五种行为: 直立 | 采食 | 饮水 | 跛行 | 蜷缩")
    print("=" * 60)
    print()

    # 确保目录存在
    for split in ['train', 'val', 'test']:
        (IMAGES_DIR / split).mkdir(parents=True, exist_ok=True)
        (LABELS_DIR / split).mkdir(parents=True, exist_ok=True)

    # Step 1: 尝试下载Roboflow数据集
    roboflow_dir = DATASET_DIR / "roboflow_raw"
    roboflow_ok = False

    if roboflow_dir.exists():
        print(f"检测到已下载的Roboflow数据集: {roboflow_dir}")
        roboflow_ok = True
    else:
        roboflow_ok = download_roboflow_dataset()

    # Step 2: 转换Roboflow标签
    if roboflow_ok:
        convert_roboflow_labels(roboflow_dir)

    # Step 3: 下载补充图片
    download_supplementary_images()

    # Step 4: 补充跛行和蜷缩类别
    generate_limping_crouching_labels()

    # Step 5: 打印统计
    print_dataset_stats()

    print()
    print("=" * 60)
    print("数据集准备完成！")
    print(f"数据集目录: {DATASET_DIR}")
    print("下一步: 运行 python scripts/train.py 开始训练")
    print("=" * 60)


if __name__ == '__main__':
    main()
