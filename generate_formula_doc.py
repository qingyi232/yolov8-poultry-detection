"""生成YOLOv8鸡只行为检测系统公式文档"""

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
import os


def set_cell_shading(cell, color):
    shading = cell._element.get_or_add_tcPr()
    shd = shading.makeelement(qn('w:shd'), {
        qn('w:val'): 'clear',
        qn('w:color'): 'auto',
        qn('w:fill'): color
    })
    shading.append(shd)


def add_formula(doc, formula_text, is_center=True):
    p = doc.add_paragraph()
    if is_center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(formula_text)
    run.font.size = Pt(11)
    run.font.name = 'Cambria Math'
    run.font.italic = True
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    return p


def create_doc():
    doc = Document()

    style = doc.styles['Normal']
    style.font.name = '宋体'
    style.font.size = Pt(12)
    style.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    # ==================== 标题 ====================
    title = doc.add_heading('基于YOLOv8养殖场鸡只行为检测系统——核心公式说明', level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_paragraph('')

    # ==================== 一、损失函数 ====================
    doc.add_heading('一、损失函数（Loss Functions）', level=1)

    p = doc.add_paragraph()
    run = p.add_run('本系统使用 YOLOv8 目标检测框架，其总损失函数由三部分组成，代码中设置的权重分别为：')
    run.font.size = Pt(12)

    add_formula(doc, 'L_total = 7.5 × L_box + 0.5 × L_cls + 1.5 × L_DFL')

    # --- 1.1 CIoU Loss ---
    doc.add_heading('1.1 CIoU Loss（Complete IoU 损失）— 边界框回归', level=2)

    p = doc.add_paragraph()
    run = p.add_run('CIoU 损失用于优化预测边界框与真实边界框之间的匹配程度，综合考虑了重叠面积、中心点距离和宽高比三个因素。')
    run.font.size = Pt(12)

    doc.add_heading('(1) IoU（交并比）', level=3)
    p = doc.add_paragraph()
    run = p.add_run('IoU 衡量两个边界框的重叠程度：')
    run.font.size = Pt(12)
    add_formula(doc, 'IoU = |B_pred ∩ B_gt| / |B_pred ∪ B_gt|')
    p = doc.add_paragraph()
    run = p.add_run('其中 B_pred 为预测框，B_gt 为真实框，∩ 表示交集面积，∪ 表示并集面积。')
    run.font.size = Pt(12)

    doc.add_heading('(2) CIoU 完整公式', level=3)
    add_formula(doc, 'L_CIoU = 1 - IoU + ρ²(b, b_gt) / c² + αv')

    p = doc.add_paragraph()
    run = p.add_run('各项含义：')
    run.font.size = Pt(12)
    run.bold = True

    items = [
        ('ρ²(b, b_gt)', '预测框中心点 b 与真实框中心点 b_gt 之间的欧氏距离的平方'),
        ('c²', '能同时包含预测框和真实框的最小闭包矩形的对角线长度的平方'),
        ('v', '宽高比一致性参数：v = (4/π²) × (arctan(w_gt/h_gt) - arctan(w/h))²'),
        ('α', '权衡参数：α = v / ((1 - IoU) + v)'),
    ]
    for term, desc in items:
        p = doc.add_paragraph(style='List Bullet')
        run = p.add_run(f'{term}')
        run.bold = True
        run.font.size = Pt(12)
        run2 = p.add_run(f'：{desc}')
        run2.font.size = Pt(12)

    # --- 1.2 BCE Loss ---
    doc.add_heading('1.2 BCE Loss（二元交叉熵损失）— 分类', level=2)

    p = doc.add_paragraph()
    run = p.add_run('用于5种鸡只行为分类（直立standing、采食eating、饮水drinking、跛行limping、蜷缩crouching）：')
    run.font.size = Pt(12)

    add_formula(doc, 'L_cls = -(1/N) × Σᵢ [yᵢ × log(ŷᵢ) + (1 - yᵢ) × log(1 - ŷᵢ)]')

    p = doc.add_paragraph()
    run = p.add_run('其中：')
    run.font.size = Pt(12)
    items = [
        ('N', '样本数量'),
        ('yᵢ', '第 i 个样本的真实标签（0 或 1）'),
        ('ŷᵢ', '模型对第 i 个样本的预测概率'),
    ]
    for term, desc in items:
        p = doc.add_paragraph(style='List Bullet')
        run = p.add_run(f'{term}')
        run.bold = True
        run.font.size = Pt(12)
        run2 = p.add_run(f'：{desc}')
        run2.font.size = Pt(12)

    # --- 1.3 DFL ---
    doc.add_heading('1.3 DFL（Distribution Focal Loss）— 分布焦点损失', level=2)

    p = doc.add_paragraph()
    run = p.add_run('DFL 是 YOLOv8 的核心创新之一。它将边界框的位置回归问题建模为离散概率分布预测，而非直接回归坐标值，从而显著提高定位精度。')
    run.font.size = Pt(12)

    add_formula(doc, 'L_DFL = -((y_{i+1} - y) × log(Sᵢ) + (y - yᵢ) × log(S_{i+1}))')

    p = doc.add_paragraph()
    run = p.add_run('其中：')
    run.font.size = Pt(12)
    items = [
        ('y', '真实的边界框坐标值'),
        ('yᵢ, y_{i+1}', '离散化后 y 两侧最近的整数值'),
        ('Sᵢ, S_{i+1}', '模型预测的对应离散位置的概率（经 Softmax）'),
    ]
    for term, desc in items:
        p = doc.add_paragraph(style='List Bullet')
        run = p.add_run(f'{term}')
        run.bold = True
        run.font.size = Pt(12)
        run2 = p.add_run(f'：{desc}')
        run2.font.size = Pt(12)

    # ==================== 二、优化器 ====================
    doc.add_heading('二、优化器与学习率策略', level=1)

    doc.add_heading('2.1 SGD with Momentum（随机梯度下降 + 动量）', level=2)

    p = doc.add_paragraph()
    run = p.add_run('模型训练使用 SGD 优化器，动量加速收敛：')
    run.font.size = Pt(12)

    add_formula(doc, 'vₜ = μ × v_{t-1} + gₜ')
    add_formula(doc, 'θₜ = θ_{t-1} - lr × vₜ - λ × θ_{t-1}')

    p = doc.add_paragraph()
    run = p.add_run('本系统参数设置：')
    run.font.size = Pt(12)

    table = doc.add_table(rows=4, cols=3)
    table.style = 'Light Grid Accent 1'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers = ['参数', '符号', '值']
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = h
        cell.paragraphs[0].runs[0].bold = True
    data = [
        ['初始学习率', 'lr₀', '0.01'],
        ['动量', 'μ', '0.937'],
        ['权重衰减', 'λ', '0.0005'],
    ]
    for r, row_data in enumerate(data):
        for c, val in enumerate(row_data):
            table.rows[r + 1].cells[c].text = val

    doc.add_paragraph('')

    doc.add_heading('2.2 Cosine Annealing（余弦退火学习率调度）', level=2)

    p = doc.add_paragraph()
    run = p.add_run('学习率按余弦函数从初始值平滑衰减到最终值：')
    run.font.size = Pt(12)

    add_formula(doc, 'lrₜ = lr_final + ½ × (lr₀ - lr_final) × (1 + cos(t/T × π))')

    p = doc.add_paragraph()
    run = p.add_run('其中 lr_final = lr₀ × lrf = 0.01 × 0.01 = 0.0001，T 为总训练轮数。')
    run.font.size = Pt(12)

    doc.add_heading('2.3 Warmup（预热阶段）', level=2)

    p = doc.add_paragraph()
    run = p.add_run('训练前 3 个 epoch 进行学习率线性预热，避免初始阶段不稳定：')
    run.font.size = Pt(12)

    add_formula(doc, 'lr_warmup = lr_bias + (lr₀ - lr_bias) × (t / warmup_epochs)')

    p = doc.add_paragraph()
    run = p.add_run('其中 lr_bias = 0.1（warmup 起始学习率），warmup_epochs = 3。')
    run.font.size = Pt(12)

    # ==================== 三、评估指标 ====================
    doc.add_heading('三、模型评估指标', level=1)

    doc.add_heading('3.1 IoU（Intersection over Union，交并比）', level=2)
    add_formula(doc, 'IoU = Area(B_pred ∩ B_gt) / Area(B_pred ∪ B_gt)')
    p = doc.add_paragraph()
    run = p.add_run('IoU > 0.5 时判定为正确检测（True Positive）。')
    run.font.size = Pt(12)

    doc.add_heading('3.2 Precision（精确率）', level=2)
    add_formula(doc, 'P = TP / (TP + FP)')
    p = doc.add_paragraph()
    run = p.add_run('表示模型检测出的目标中，真正正确的比例。TP = 真阳性，FP = 假阳性。')
    run.font.size = Pt(12)

    doc.add_heading('3.3 Recall（召回率）', level=2)
    add_formula(doc, 'R = TP / (TP + FN)')
    p = doc.add_paragraph()
    run = p.add_run('表示所有真实目标中，被正确检测出来的比例。FN = 假阴性（漏检）。')
    run.font.size = Pt(12)

    doc.add_heading('3.4 AP（Average Precision，平均精度）', level=2)
    add_formula(doc, 'AP = ∫₀¹ P(R) dR')
    p = doc.add_paragraph()
    run = p.add_run('即 Precision-Recall 曲线下的面积，综合衡量某一类别的检测性能。')
    run.font.size = Pt(12)

    doc.add_heading('3.5 mAP（mean Average Precision，平均精度均值）', level=2)
    add_formula(doc, 'mAP = (1/N_classes) × Σᵢ APᵢ')
    p = doc.add_paragraph()
    run = p.add_run('本系统评估两个 mAP 指标：')
    run.font.size = Pt(12)
    items = [
        'mAP@0.5：IoU 阈值为 0.5 时的 mAP',
        'mAP@0.5:0.95：IoU 阈值从 0.5 到 0.95（步长 0.05）取平均，更严格的评估标准',
    ]
    for item in items:
        p = doc.add_paragraph(style='List Bullet')
        run = p.add_run(item)
        run.font.size = Pt(12)

    doc.add_heading('3.6 F1-Score', level=2)
    add_formula(doc, 'F1 = 2 × P × R / (P + R)')
    p = doc.add_paragraph()
    run = p.add_run('精确率和召回率的调和平均值，兼顾两者的综合指标。')
    run.font.size = Pt(12)

    # ==================== 四、NMS ====================
    doc.add_heading('四、NMS（Non-Maximum Suppression，非极大值抑制）', level=1)

    p = doc.add_paragraph()
    run = p.add_run('推理阶段的后处理算法，用于消除重叠的冗余检测框，保留最优结果：')
    run.font.size = Pt(12)

    add_formula(doc, '若 IoU(Bᵢ, Bⱼ) > θ_NMS 且 score(Bⱼ) < score(Bᵢ)，则抑制 Bⱼ')

    p = doc.add_paragraph()
    run = p.add_run('算法流程：')
    run.font.size = Pt(12)
    run.bold = True
    steps = [
        '将所有检测框按置信度得分从高到低排序',
        '选取得分最高的检测框，加入最终结果',
        '计算该框与其余所有框的 IoU',
        '删除 IoU 大于阈值 θ_NMS 的重叠框',
        '重复步骤 2-4，直到所有检测框被处理',
    ]
    for i, step in enumerate(steps):
        p = doc.add_paragraph(style='List Number')
        run = p.add_run(step)
        run.font.size = Pt(12)

    # ==================== 五、数据增强 ====================
    doc.add_heading('五、数据增强公式', level=1)

    p = doc.add_paragraph()
    run = p.add_run('训练过程中使用了多种数据增强技术来提升模型泛化能力：')
    run.font.size = Pt(12)

    doc.add_heading('5.1 HSV 颜色空间增强', level=2)
    add_formula(doc, "H' = H × (1 + random(-0.015, 0.015))")
    add_formula(doc, "S' = S × (1 + random(-0.7, 0.7))")
    add_formula(doc, "V' = V × (1 + random(-0.4, 0.4))")
    p = doc.add_paragraph()
    run = p.add_run('分别对色调(H)、饱和度(S)、明度(V)进行随机扰动，模拟不同光照条件。')
    run.font.size = Pt(12)

    doc.add_heading('5.2 Mosaic 马赛克增强', level=2)
    p = doc.add_paragraph()
    run = p.add_run('将 4 张训练图片随机缩放后拼接为 1 张大图，概率为 100%。这使得模型在一次前向传播中看到更多目标和背景变化，等效扩充数据集 4 倍。')
    run.font.size = Pt(12)

    doc.add_heading('5.3 MixUp 混合增强', level=2)
    add_formula(doc, 'I_mix = λ × I₁ + (1 - λ) × I₂')
    add_formula(doc, 'Label_mix = λ × Label₁ + (1 - λ) × Label₂')
    p = doc.add_paragraph()
    run = p.add_run('其中 λ 从 Beta 分布采样，概率为 10%~15%。两张图片按比例混合，标签同样加权混合。')
    run.font.size = Pt(12)

    doc.add_heading('5.4 几何变换', level=2)
    table = doc.add_table(rows=7, cols=3)
    table.style = 'Light Grid Accent 1'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers = ['增强类型', '参数', '说明']
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = h
        cell.paragraphs[0].runs[0].bold = True
    geo_data = [
        ['旋转 (degrees)', '10°~15°', '随机旋转 ±10°~15°'],
        ['平移 (translate)', '0.1', '随机平移图片宽/高的 ±10%'],
        ['缩放 (scale)', '0.5', '随机缩放比例 [0.5, 1.5]'],
        ['剪切 (shear)', '2.0°', '随机剪切变换 ±2°'],
        ['水平翻转 (fliplr)', '0.5', '50% 概率水平翻转'],
        ['垂直翻转 (flipud)', '0.1', '10% 概率垂直翻转'],
    ]
    for r, row_data in enumerate(geo_data):
        for c, val in enumerate(row_data):
            table.rows[r + 1].cells[c].text = val

    doc.add_paragraph('')

    doc.add_heading('5.5 Copy-Paste 复制粘贴增强', level=2)
    p = doc.add_paragraph()
    run = p.add_run('以 10% 概率将某张图片中的目标实例随机复制粘贴到另一张图片中，增加目标密度和多样性。')
    run.font.size = Pt(12)

    # ==================== 六、网络结构 ====================
    doc.add_heading('六、YOLOv8 网络结构核心组件', level=1)

    doc.add_heading('6.1 C2f 模块（Cross Stage Partial with 2 Convolutions, fused）', level=2)
    p = doc.add_paragraph()
    run = p.add_run('YOLOv8 骨干网络的核心特征提取模块，融合了 CSPNet 和更多梯度流路径。其特点是将输入特征分成两部分，一部分经过多个 Bottleneck 模块提取深层特征，另一部分直接跳跃连接，最终拼接融合，既保证了特征提取深度又减少了计算量。')
    run.font.size = Pt(12)

    doc.add_heading('6.2 SPPF（Spatial Pyramid Pooling - Fast）', level=2)
    p = doc.add_paragraph()
    run = p.add_run('空间金字塔池化快速版，通过串联多个 5×5 最大池化层（等效于不同大小的池化核），将不同尺度的空间特征融合，使模型能感知不同大小的目标。')
    run.font.size = Pt(12)

    doc.add_heading('6.3 FPN + PAN（特征金字塔 + 路径聚合网络）', level=2)
    p = doc.add_paragraph()
    run = p.add_run('多尺度特征融合结构：')
    run.font.size = Pt(12)
    items = [
        'FPN（自顶向下）：将高层语义信息传递到低层，增强小目标检测能力',
        'PAN（自底向上）：将底层定位信息传递到高层，增强大目标检测精度',
        '三个检测头分别在 P3(80×80)、P4(40×40)、P5(20×20) 三个尺度上输出预测',
    ]
    for item in items:
        p = doc.add_paragraph(style='List Bullet')
        run = p.add_run(item)
        run.font.size = Pt(12)

    doc.add_heading('6.4 Anchor-Free 检测头', level=2)
    p = doc.add_paragraph()
    run = p.add_run('YOLOv8 采用无锚框（Anchor-Free）检测方式，直接预测目标的中心点坐标和宽高，无需预定义锚框尺寸。检测头采用解耦头（Decoupled Head）设计，分类和回归任务分别由独立的卷积分支处理，减少任务冲突。')
    run.font.size = Pt(12)

    # ==================== 七、推理公式 ====================
    doc.add_heading('七、推理阶段关键公式', level=1)

    doc.add_heading('7.1 置信度过滤', level=2)
    add_formula(doc, '保留条件：confidence(Bᵢ) ≥ θ_conf')
    p = doc.add_paragraph()
    run = p.add_run('本系统默认置信度阈值 θ_conf = 0.15，低于此阈值的检测结果被过滤。')
    run.font.size = Pt(12)

    doc.add_heading('7.2 Sigmoid 激活函数', level=2)
    add_formula(doc, 'σ(x) = 1 / (1 + e^(-x))')
    p = doc.add_paragraph()
    run = p.add_run('用于将网络输出映射到 [0,1] 区间，作为分类置信度和目标存在概率。')
    run.font.size = Pt(12)

    doc.add_heading('7.3 坐标解码', level=2)
    p = doc.add_paragraph()
    run = p.add_run('YOLOv8 的边界框坐标通过 DFL 分布预测后解码为实际像素坐标：')
    run.font.size = Pt(12)
    add_formula(doc, 'x_center = grid_x + Σᵢ (i × softmax(logits_x)ᵢ)')
    add_formula(doc, 'y_center = grid_y + Σᵢ (i × softmax(logits_y)ᵢ)')
    add_formula(doc, 'width = Σᵢ (i × softmax(logits_w)ᵢ)')
    add_formula(doc, 'height = Σᵢ (i × softmax(logits_h)ᵢ)')

    doc.add_paragraph('')
    doc.add_paragraph('')

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run('— 文档结束 —')
    run.font.size = Pt(14)
    run.font.color.rgb = RGBColor(128, 128, 128)

    output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'YOLOv8鸡只行为检测系统_公式说明文档.docx')
    doc.save(output_path)
    print(f"文档已生成: {output_path}")
    return output_path


if __name__ == '__main__':
    create_doc()
