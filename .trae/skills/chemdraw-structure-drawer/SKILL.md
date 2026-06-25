---
name: "chemdraw-structure-drawer"
description: "通过COM接口控制ChemDraw/Chem3D绘制化合物结构图，支持批量绘制、编号标注、分子式显示，生成综述论文用化合物汇总图。Invoke when user needs to draw chemical compound structures, create review-style compound figures with numbering/names/formulas, or batch-generate structure images for papers."
---

# ChemDraw 化合物结构绘制工具

## 核心功能

通过 **COM 接口**（win32com）直接控制电脑上安装的 ChemDraw 软件，自动绘制高质量化合物结构图，适用于学术论文、综述的化合物汇总图。

### 支持的软件
| 软件 | 版本 | 功能 |
|------|------|------|
| **ChemDraw** | 2020+ | 从 SMILES/名称绘制结构、自动美化、原子编号、导出 CDXML/PNG/SVG/BMP/JPEG/TIFF/EMF |
| **Chem3D** | 2020+ | 3D结构生成、分子力学优化、导出3D结构图 |

### 核心能力
- ✅ **单结构绘制**：从 SMILES 或化合物名称绘制单个结构
- ✅ **批量绘制**：一次性绘制多个化合物，自动排版布局
- ✅ **编号标注**：自动添加 (1), (2), (3)... 化合物编号
- ✅ **名称标注**：在结构下方添加化合物名称
- ✅ **分子式标注**：自动计算并显示分子式 CₓHᵧO_z
- ✅ **多种格式导出**：PNG / SVG / BMP / JPEG / TIFF / EMF / CDXML / SDF / MOL
- ✅ **综述风格图**：生成类似期刊论文的化合物汇总图
- ✅ **COM 接口驱动**：稳定、快速、后台运行，无需操作界面

---

## 快速开始

### 最常用调用方式

```python
from chemdraw_skill import draw_compounds, check_software

# 检查软件可用性
status = check_software()
print(f"ChemDraw: {status['chemdraw']['available']}")
print(f"COM接口: {status['chemdraw']['com_available']}")

# 绘制单个化合物
result = draw_single_structure(
    smiles="CCO",
    compound_name="乙醇",
    output_dir="./output"
)

# 批量绘制综述用化合物图（最常用）
result = draw_review_figure(
    compounds=[
        {"smiles": "CC(=O)Oc1ccccc1C(=O)O", "name": "Aspirin"},
        {"smiles": "CN1C=NC2=C1C(=O)N(C(=O)N2C)C", "name": "Caffeine"},
        {"smiles": "CC(=O)Nc1ccc(cc1)O", "name": "Paracetamol"},
    ],
    output_dir="./output/review_figures",
    figure_title="Fig. 1. Structures of tested compounds.",
    add_numbers=True,
    add_names=True,
    add_formula=True,
    columns=3,
    dpi=300
)
```

---

## Agent 标准工作流程

### 场景 1：绘制单个化合物结构

```
用户提供 SMILES / 化合物名称
    │
    ▼
[Step 1] 调用 check_software() 检查 ChemDraw 可用性
    │
    ▼
[Step 2] 调用 draw_single_structure() 绘制单个结构
  - 通过 COM 接口连接 ChemDraw
  - 从 SMILES 绘制结构
  - 自动美化 (Clean Up)
  - 导出 PNG/SVG/CDXML 等格式
    │
    ▼
[Step 3] 返回结构图文件路径 + 分子式 + 分子量
```

### 场景 2：批量绘制综述用化合物图（最常用）

```
用户提供化合物列表（SMILES + 名称）
    │
    ▼
[Step 1] 调用 check_software()
    │
    ▼
[Step 2] 调用 draw_review_figure() 生成综述图
  - 逐个绘制化合物结构（COM接口，后台运行）
  - 自动添加 (1), (2), (3)... 编号
  - 添加化合物名称
  - 添加分子式
  - 按行列排版布局
  - 添加图标题
  - 导出高分辨率图片
    │
    ▼
[Step 3] 返回汇总图 + 单个结构文件 + 数据JSON
```

### 场景 3：生成 3D 结构图

```
用户需要 3D 分子模型
    │
    ▼
[Step 1] 调用 draw_3d_structure()
  - 使用 Chem3D 或 RDKit 生成 3D 结构
  - 分子力学优化
  - 导出 3D 结构图
```

---

## 核心 API 接口

### 主入口函数

```python
from chemdraw_skill import (
    draw_single_structure,    # 绘制单个结构
    draw_compounds,           # 批量绘制化合物
    draw_review_figure,       # 绘制综述风格化合物图
    draw_3d_structure,        # 绘制 3D 结构
    check_software,           # 检查软件可用性
    calculate_molecular_formula,   # 计算分子式
    calculate_molecular_weight,    # 计算分子量
    batch_draw,               # 批量绘制
    set_config,               # 设置配置
)
```

---

### 1. check_software() - 检查软件可用性

```python
status = check_software()
# 返回:
# {
#     "chemdraw": {
#         "available": True,
#         "path": "C:/.../ChemDraw.exe",
#         "version": "2022",
#         "com_available": True
#     },
#     "chem3d": {...},
#     "rdkit": {...}
# }
```

---

### 2. draw_single_structure() - 绘制单个结构

```python
result = draw_single_structure(
    smiles="CC(=O)Oc1ccccc1C(=O)O",   # SMILES 字符串
    compound_name="Aspirin",            # 化合物名称（可选）
    output_dir="./output",              # 输出目录
    format="png",                       # "png", "svg", "bmp", "jpg", "tif", "gif", "emf", "cdxml", "sdf", "mol", "all"
    add_atom_numbers=False,             # 是否添加原子编号
    clean_up=True,                      # 是否自动美化结构
    dpi=300,                            # 分辨率
)
```

**返回结果：**
```python
{
    "success": True,
    "smiles": "CC(=O)Oc1ccccc1C(=O)O",
    "name": "Aspirin",
    "output_files": {
        "png": "./output/aspirin.png",
        "svg": "./output/aspirin.svg",
        "cdxml": "./output/aspirin.cdxml"
    },
    "molecular_formula": "C9H8O4",
    "molecular_weight": 180.16,
    "backend": "chemdraw_com"
}
```

---

### 3. draw_review_figure() - 绘制综述风格化合物图（推荐）

```python
result = draw_review_figure(
    compounds=[
        {
            "smiles": "CC(=O)Oc1ccccc1C(=O)O",
            "name": "Aspirin",
            "formula": "C9H8O4",      # 可选，不传则自动计算
        },
        {
            "smiles": "CN1C=NC2=C1C(=O)N(C(=O)N2C)C",
            "name": "Caffeine",
        },
        # ... 更多化合物
    ],
    output_dir="./output/review_figure",
    figure_title="Fig. 1. Structures of tested compounds (1-8).",
    columns=4,               # 每行4个
    add_numbers=True,
    add_names=True,
    add_formula=True,
    structure_size=(250, 200),  # 单个结构图大小
    dpi=300,
    number_style="(1)",       # 编号样式
)
```

**返回结果：**
```python
{
    "success": True,
    "total_compounds": 8,
    "summary_figure": "./output/review_figure/review_figure.png",
    "individual_dir": "./output/review_figure/individual",
    "individual_results": [...],
    "data_file": "./output/review_figure/compounds_data.json"
}
```

---

### 4. batch_draw() - 批量绘制（每个结构单独文件）

```python
result = batch_draw(
    compounds=[
        {"smiles": "...", "name": "Compound A"},
        {"smiles": "...", "name": "Compound B"},
    ],
    output_dir="./output",
    format="png",
    add_atom_numbers=False,
    dpi=300
)
```

---

### 5. draw_3d_structure() - 绘制 3D 结构

```python
result = draw_3d_structure(
    smiles="CC(=O)Oc1ccccc1C(=O)O",
    output_dir="./output/3d",
    format="png",
    optimize=True,
)
```

---

### 6. calculate_molecular_formula() / calculate_molecular_weight()

```python
from chemdraw_skill import calculate_molecular_formula, calculate_molecular_weight

formula = calculate_molecular_formula("CC(=O)Oc1ccccc1C(=O)O")
# 返回: "C9H8O4"

weight = calculate_molecular_weight("CC(=O)Oc1ccccc1C(=O)O")
# 返回: 180.16
```

---

## 化合物数据格式

### compounds 列表元素格式

每个化合物是一个字典，支持以下字段：

| 字段 | 必需 | 说明 |
|------|------|------|
| `smiles` | 是 | SMILES 字符串 |
| `name` | 否 | 化合物名称 |
| `formula` | 否 | 分子式（不提供则自动计算） |
| `number` | 否 | 自定义编号（不提供则按顺序生成） |

**示例：**
```python
compounds = [
    {
        "smiles": "CC(=O)Oc1ccccc1C(=O)O",
        "name": "Aspirin",
        "formula": "C9H8O4"
    },
    {
        "smiles": "CN1C=NC2=C1C(=O)N(C(=O)N2C)C",
        "name": "Caffeine"
    },
]
```

---

## 支持的导出格式

| 格式 | 扩展名 | 说明 |
|------|--------|------|
| **PNG** | .png | 位图，透明背景，推荐用于论文 |
| **SVG** | .svg | 矢量图，无限缩放 |
| **BMP** | .bmp | 位图，无损 |
| **JPEG** | .jpg | 有损压缩位图 |
| **TIFF** | .tif | 高质量位图，出版级 |
| **GIF** | .gif | 动画支持 |
| **EMF** | .emf | Windows增强元文件，矢量图 |
| **CDXML** | .cdxml | ChemDraw XML 源文件 |
| **CDX** | .cdx | ChemDraw 二进制文件 |
| **SDF** | .sdf | 结构数据文件 |
| **MOL** | .mol | Molfile 格式 |

---

## 输出文件说明

### 综述图输出目录结构
```
review_figure/
  ├── review_figure.png       # 汇总图（高分辨率）
  ├── individual/             # 单个结构文件
  │   ├── 01_Aspirin.png
  │   ├── 02_Caffeine.png
  │   └── ...
  └── compounds_data.json     # 化合物数据汇总（含分子式、分子量等）
```

---

## 技术依赖

- **Python**: 3.8+
- **核心库**: pywin32 (win32com), pyperclip, Pillow
- **软件**: ChemDraw 2020+ (专业版/标准版均可)
- **可选库**: rdkit (3D结构备选方案)

---

## 版本信息

- **Version**: 1.0.0
- **支持软件**: ChemDraw 2020+ / Chem3D 2020+
- **技术方案**: COM 接口 (win32com.client)
- **核心能力**: 单结构绘制、批量绘制、综述图生成、分子式/分子量计算
