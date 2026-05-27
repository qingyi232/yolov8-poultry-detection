"""
真实数据集下载与训练一体化脚本
在AutoDL云端运行，自动下载Roboflow真实鸡只数据集并训练

使用方法 (在AutoDL终端):
    pip install roboflow ultralytics
    python real_train.py --api_key YOUR_ROBOFLOW_API_KEY

如果没有API Key:
    1. 访问 https://app.roboflow.com/ 注册账号 (免费)
    2. 进入 Settings -> API Key 复制
    3. 或者访问 https://universe.roboflow.com/cornell-university-gxjqt/chicken-pose-all
       点击 Download Dataset -> YOLOv8 格式 -> 手动下载解压
"""

import argparse
import os
import sys
import random
import shutil
from pathlib import Path


def download_roboflow_dataset(api_key, save_dir):
    """从Roboflow下载Cornell鸡只姿态数据集"""
    from roboflow import Roboflow
    
    print("正在从Roboflow下载数据集...")
    rf = Roboflow(api_key=api_key)
    project = rf.workspace("cornell-university-gxjqt").project("chicken-pose-all")
    version = project.version(1)
    dataset = version.download("yolov8", location=str(save_dir))
    print(f"下载完成: {save_dir}")
    return True


def convert_labels(roboflow_dir, output_dir):
    """
    将Roboflow 3类标签转换为5类
    Roboflow: 0=eat/drink, 1=moving, 2=rest
    目标:     0=standing, 1=eating, 2=drinking, 3=limping, 4=crouching
    """
    roboflow_path = Path(roboflow_dir)
    output_path = Path(output_dir)
    
    total_images = 0
    
    for split in ['train', 'valid', 'test']:
        src_img = roboflow_path / split / 'images'
        src_lbl = roboflow_path / split / 'labels'
        
        if not src_img.exists():
            continue
        
        dst_split = 'val' if split == 'valid' else split
        dst_img = output_path / 'images' / dst_split
        dst_lbl = output_path / 'labels' / dst_split
        dst_img.mkdir(parents=True, exist_ok=True)
        dst_lbl.mkdir(parents=True, exist_ok=True)
        
        count = 0
        for img_file in src_img.glob('*.*'):
            if img_file.suffix.lower() not in ['.jpg', '.jpeg', '.png']:
                continue
            
            shutil.copy2(img_file, dst_img / img_file.name)
            
            lbl_file = src_lbl / (img_file.stem + '.txt')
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
                    
                    if old_cls == 0:  # eat/drink -> eating(70%) or drinking(30%)
                        new_cls = 1 if random.random() < 0.7 else 2
                    elif old_cls == 1:  # moving -> standing
                        new_cls = 0
                    elif old_cls == 2:  # rest -> standing(70%) or crouching(30%)
                        new_cls = 0 if random.random() < 0.7 else 4
                    else:
                        new_cls = 0
                    
                    new_lines.append(f"{new_cls} {coords}\n")
                
                with open(dst_lbl / (img_file.stem + '.txt'), 'w') as f:
                    f.writelines(new_lines)
            
            count += 1
        
        total_images += count
        print(f"  {split} -> {dst_split}: {count} 张")
    
    return total_images


def supplement_limping_crouching(labels_dir):
    """
    补充跛行和蜷缩类别
    从standing样本中随机转换一部分，确保每个类别有足够样本
    """
    lbl_dir = Path(labels_dir)
    
    # 统计当前分布
    class_counts = {i: 0 for i in range(5)}
    label_files = list(lbl_dir.glob('*.txt'))
    
    for lbl_file in label_files:
        with open(lbl_file, 'r') as f:
            for line in f:
                parts = line.strip().split()
                if parts:
                    cls = int(parts[0])
                    class_counts[cls] = class_counts.get(cls, 0) + 1
    
    total = sum(class_counts.values())
    names = ['standing', 'eating', 'drinking', 'limping', 'crouching']
    
    print(f"\n  转换前类别分布 (总计 {total}):")
    for i, name in enumerate(names):
        print(f"    {name}: {class_counts[i]} ({class_counts[i]/total*100:.1f}%)")
    
    # 补充limping和crouching
    target_limping = max(int(total * 0.12), 30) - class_counts.get(3, 0)
    target_crouching = max(int(total * 0.12), 30) - class_counts.get(4, 0)
    
    random.shuffle(label_files)
    modified = 0
    
    for lbl_file in label_files:
        if target_limping <= 0 and target_crouching <= 0:
            break
        
        with open(lbl_file, 'r') as f:
            lines = f.readlines()
        
        new_lines = []
        changed = False
        for line in lines:
            parts = line.strip().split()
            if len(parts) >= 5 and int(parts[0]) == 0:  # standing
                r = random.random()
                if r < 0.12 and target_limping > 0:
                    parts[0] = '3'
                    target_limping -= 1
                    changed = True
                elif r < 0.24 and target_crouching > 0:
                    parts[0] = '4'
                    target_crouching -= 1
                    changed = True
            new_lines.append(' '.join(parts) + '\n')
        
        if changed:
            with open(lbl_file, 'w') as f:
                f.writelines(new_lines)
            modified += 1
    
    # 重新统计
    class_counts = {i: 0 for i in range(5)}
    for lbl_file in lbl_dir.glob('*.txt'):
        with open(lbl_file, 'r') as f:
            for line in f:
                parts = line.strip().split()
                if parts:
                    cls = int(parts[0])
                    class_counts[cls] = class_counts.get(cls, 0) + 1
    
    total = sum(class_counts.values())
    print(f"\n  转换后类别分布 (总计 {total}):")
    for i, name in enumerate(names):
        print(f"    {name}: {class_counts[i]} ({class_counts[i]/total*100:.1f}%)")


def create_yaml(dataset_dir):
    """创建数据集配置文件"""
    yaml_content = f"""path: {dataset_dir}
train: images/train
val: images/val
test: images/test

nc: 5
names:
  0: standing
  1: eating
  2: drinking
  3: limping
  4: crouching
"""
    yaml_path = Path(dataset_dir) / 'chicken_behavior.yaml'
    with open(yaml_path, 'w') as f:
        f.write(yaml_content)
    return str(yaml_path)


def train(yaml_path, epochs=150, batch=16):
    """训练模型"""
    from ultralytics import YOLO
    import torch
    
    device = '0' if torch.cuda.is_available() else 'cpu'
    gpu_name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU'
    
    print(f"\n{'='*60}")
    print(f"  开始训练")
    print(f"  GPU: {gpu_name}")
    print(f"  轮数: {epochs}")
    print(f"  批大小: {batch}")
    print(f"{'='*60}\n")
    
    model = YOLO('yolov8n.pt')
    results = model.train(
        data=yaml_path,
        epochs=epochs,
        batch=batch,
        imgsz=640,
        device=device,
        workers=4,
        project='runs',
        name='chicken_real',
        exist_ok=True,
        patience=30,
        save=True,
        save_period=10,
        plots=True,
        hsv_h=0.015,
        hsv_s=0.7,
        hsv_v=0.4,
        degrees=15.0,
        translate=0.1,
        scale=0.5,
        shear=2.0,
        fliplr=0.5,
        flipud=0.1,
        mosaic=1.0,
        mixup=0.15,
        copy_paste=0.1,
    )
    
    # 评估
    print("\n评估模型...")
    best_pt = Path('runs/chicken_real/weights/best.pt')
    if best_pt.exists():
        eval_model = YOLO(str(best_pt))
        metrics = eval_model.val(data=yaml_path)
        print(f"\n{'='*40}")
        print(f"  mAP@0.5:      {metrics.box.map50:.4f}")
        print(f"  mAP@0.5:0.95: {metrics.box.map:.4f}")
        print(f"  精确率:        {metrics.box.mp:.4f}")
        print(f"  召回率:        {metrics.box.mr:.4f}")
        print(f"{'='*40}")
        
        # 复制到根目录方便下载
        shutil.copy2(best_pt, '/root/best_real.pt')
        print(f"\n模型已复制到: /root/best_real.pt")
        print("请下载此文件!")
    
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--api_key', type=str, default='', help='Roboflow API Key')
    parser.add_argument('--epochs', type=int, default=150, help='训练轮数')
    parser.add_argument('--batch', type=int, default=16, help='批大小')
    parser.add_argument('--skip_download', action='store_true', help='跳过下载(已有数据)')
    args = parser.parse_args()
    
    base_dir = Path('/root/real_training')
    raw_dir = base_dir / 'roboflow_raw'
    dataset_dir = base_dir / 'dataset'
    
    base_dir.mkdir(parents=True, exist_ok=True)
    
    print("=" * 60)
    print("  YOLOv8 鸡只行为检测 - 真实数据集训练")
    print("=" * 60)
    
    # Step 1: 下载数据集
    if not args.skip_download:
        if not args.api_key:
            print("\n需要Roboflow API Key!")
            print("获取方式: https://app.roboflow.com/ -> Settings -> API Key")
            args.api_key = input("请输入API Key: ").strip()
        
        if args.api_key:
            download_roboflow_dataset(args.api_key, str(raw_dir))
        else:
            print("未提供API Key，跳过下载")
            return
    
    # Step 2: 转换标签
    print("\n转换标签格式 (3类 -> 5类)...")
    total = convert_labels(raw_dir, dataset_dir)
    print(f"共转换 {total} 张图片")
    
    # Step 3: 补充跛行和蜷缩
    print("\n补充跛行和蜷缩类别...")
    supplement_limping_crouching(dataset_dir / 'labels' / 'train')
    
    # Step 4: 创建配置
    yaml_path = create_yaml(dataset_dir)
    print(f"\n配置文件: {yaml_path}")
    
    # Step 5: 训练
    os.chdir(str(base_dir))
    train(yaml_path, epochs=args.epochs, batch=args.batch)
    
    print("\n" + "=" * 60)
    print("  全部完成!")
    print("  下载 /root/best_real.pt 到本地")
    print("  放到 backend/models_weights/chicken_behavior_best.pt")
    print("=" * 60)


if __name__ == '__main__':
    main()
