---
name: "chemdraw-mcp-tool"
description: "基于RDKit的化学结构绘制工具，支持分子结构、反应式、光谱图、3D构象、分子比较等功能，完全离线工作无需ChemDraw。Use for drawing chemical structures, reaction schemes, spectra, 3D conformers, and comparing molecules."
---

# ChemDraw MCP Tool - 化学结构绘制工具

## 概述

基于 RDKit 的化学结构绘制工具，将分子名称或 SMILES 转换为高质量的 2D 结构图、反应式、光谱图、3D 构象等。**完全离线工作**，无需安装 ChemDraw 软件。

该工具由 chemdraw-mcp (Claude MCP 服务器) 改写而来，适配为 TRAE/Codex Skill 格式。

---

## 核心功能

| 功能 | 函数 | 说明 |
|------|------|------|
| 🧪 **分子结构绘制** | `generate_molecule` | 从名称/SMILES生成2D结构图(PNG/SVG) |
| ⚗️ **反应式绘制** | `generate_reaction` | 绘制化学反应式，含反应物、产物、条件 |
| 📦 **批量生成** | `batch_generate` | 一次生成多个分子结构图 |
| 🌈 **光谱图绘制** | `generate_spectrum` | 绘制IR/NMR/UV-Vis/MS等示意图谱 |
| 🔬 **3D构象生成** | `generate_3d` | 生成3D分子构象，导出SDF |
| 🔍 **分子比较** | `compare_molecules` | 2-4个分子并排比较，高亮差异(MCS) |
| 📊 **性质计算** | `calculate_properties` | 计算分子量、logP、TPSA等理化性质 |
| 💊 **类药性评估** | `calculate_lipinski` | Lipinski五规则评估 |
| 🌐 **数据库查询** | `lookup_properties` | 从PubChem查询化合物属性 |

---

## 快速开始

### 导入方式

```python
from chemdraw_mcp_tool import (
    generate_molecule,
    generate_reaction,
    generate_spectrum,
    generate_3d,
    compare_molecules,
    calculate_properties,
    calculate_lipinski,
    lookup_properties,
    batch_generate,
    check_dependencies,
    set_config,
)
```

### 检查依赖

```python
status = check_dependencies()
print(f"RDKit: {status['rdkit']['available']}")
print(f"Matplotlib: {status['matplotlib']['available']}")
```

---

## 核心 API 详解

### 1. generate_molecule() - 生成2D分子结构图

**最常用的函数**，从化合物名称或 SMILES 生成高质量结构图。

```python
result = generate_molecule(
    name_or_smiles="aspirin",      # 化合物名称或SMILES
    label="阿司匹林",                # 显示名称（可本地化）
    formats=["png", "svg"],         # 输出格式
    output_dir="./output",          # 输出目录
    annotate_stereo=False,          # 是否标注立体化学
    dpi=300,                        # 分辨率
)
```

**返回结果：**
```python
{
    "success": True,
    "name": "阿司匹林",
    "smiles": "CC(=O)Oc1ccccc1C(=O)O",
    "properties": {
        "formula": "C9H8O4",
        "molecular_weight": 180.16,
        "logP": 1.31,
        "tpsa": 63.6,
        "hbd": 1,
        "hba": 3,
    },
    "molecular_formula": "C9H8O4",
    "molecular_weight": 180.16,
    "files": {
        "png": "./output/aspirin.png",
        "svg": "./output/aspirin.svg"
    },
}
```

**使用示例：**
```python
# 从名称生成
result = generate_molecule("caffeine", label="咖啡因")

# 从SMILES生成
result = generate_molecule("CN1C=NC2=C1C(=O)N(C(=O)N2C)C", label="Caffeine")

# 标注立体化学
result = generate_molecule("CC(C)Cc1ccc(cc1)C(C)C(=O)O", 
                           label="Ibuprofen", 
                           annotate_stereo=True)
```

---

### 2. generate_reaction() - 生成化学反应式

绘制包含反应物、产物和反应条件的化学反应式。

```python
result = generate_reaction(
    reactants=["CCO", "CC(=O)O"],      # 反应物列表
    products=["CCOC(=O)C", "O"],        # 产物列表
    conditions="H2SO4, reflux",         # 反应条件
    name="Fischer esterification",      # 反应名称
    formats=["png", "svg"],
    output_dir="./output/reactions",
)
```

**示例：Fischer 酯化反应**
```python
result = generate_reaction(
    reactants=["ethanol", "acetic acid"],
    products=["ethyl acetate", "water"],
    conditions="H₂SO₄ (cat.), Δ",
    name="Fischer esterification of ethanol"
)
```

---

### 3. generate_spectrum() - 绘制光谱图

支持多种光谱类型，从峰列表绘制示意图谱。

**支持的光谱类型：**
- `ir` - 红外光谱（透射模式，波数倒序）
- `nir` - 近红外光谱
- `raman` - 拉曼光谱
- `uv_vis` - 紫外-可见光谱
- `fluorescence` - 荧光光谱
- `ord` - 旋光色散（Cotton效应）
- `cd` - 圆二色谱
- `nmr_1h` - 氢核磁共振谱
- `nmr_13c` - 碳核磁共振谱
- `ms` - 质谱（棒状图）

```python
result = generate_spectrum(
    spectrum_type="ir",
    peaks=[
        {"position": 1750, "intensity": 0.9, "label": "C=O stretch"},
        {"position": 1600, "intensity": 0.6, "label": "C=C aromatic"},
        {"position": 3000, "intensity": 0.4, "label": "C-H"},
        {"position": 2500, "intensity": 0.3, "label": "O-H (broad)"},
    ],
    title="Aspirin IR spectrum",
    formats=["png", "svg"],
    dpi=150,
)
```

**NMR 谱示例：**
```python
result = generate_spectrum(
    spectrum_type="nmr_1h",
    peaks=[
        {"position": 2.3, "intensity": 1.0, "label": "CH₃"},
        {"position": 7.0, "intensity": 0.8, "label": "aromatic H"},
        {"position": 7.4, "intensity": 0.6, "label": "aromatic H"},
        {"position": 11.0, "intensity": 0.3, "label": "COOH"},
    ],
    title="Aspirin ¹H NMR"
)
```

---

### 4. generate_3d() - 生成3D分子构象

使用 ETKDG 算法生成 3D 构象，可选分子力学优化。

```python
result = generate_3d(
    name_or_smiles="aspirin",
    name="阿司匹林",
    output_dir="./output/3d",
    optimize=True,       # 分子力学优化
    export_sdf=True,     # 导出SDF文件
)
```

**返回结果包含：**
- `atoms`: 原子3D坐标列表
- `bonds`: 键连接列表
- `files.sdf`: SDF文件路径
- `properties`: 理化性质

---

### 5. compare_molecules() - 分子比较

将 2-4 个分子并排显示，高亮差异部分，公共骨架保持中性。

```python
result = compare_molecules(
    molecules=["aspirin", "ibuprofen", "naproxen"],
    labels=["Aspirin", "Ibuprofen", "Naproxen"],
    name="NSAID comparison",
    formats=["png", "svg"],
)
```

---

### 6. batch_generate() - 批量生成

一次生成多个分子结构图，适用于批量处理。

```python
result = batch_generate(
    molecules=[
        {"name_or_smiles": "aspirin", "label": "阿司匹林"},
        {"name_or_smiles": "caffeine", "label": "咖啡因"},
        {"name_or_smiles": "paracetamol", "label": "对乙酰氨基酚"},
        "ibuprofen",  # 也可以直接传字符串
    ],
    output_dir="./output/batch",
    formats=["png", "svg"],
)
```

**返回结果：**
```python
{
    "success": True,
    "total": 4,
    "succeeded": 3,
    "failed_count": 1,
    "results": [...],     # 成功的结果列表
    "failed": [...],      # 失败的列表
}
```

---

### 7. calculate_properties() - 计算理化性质

```python
props = calculate_properties("CC(=O)Oc1ccccc1C(=O)O")
# 返回：
# {
#     "formula": "C9H8O4",
#     "molecular_weight": 180.16,
#     "logP": 1.31,
#     "tpsa": 63.6,
#     "hbd": 1,
#     "hba": 3,
#     "rotatable_bonds": 3,
#     "num_atoms": 21,
#     "num_rings": 1,
# }
```

---

### 8. calculate_lipinski() - Lipinski五规则

```python
result = calculate_lipinski("CC(=O)Oc1ccccc1C(=O)O")
# 返回：
# {
#     "molecular_weight": 180.16,
#     "logP": 1.31,
#     "h_bond_donors": 1,
#     "h_bond_acceptors": 3,
#     "violations": 0,
#     "passes": True,
# }
```

---

### 9. lookup_properties() - 数据库查询

从 PubChem 查询化合物属性（需要网络连接）。

```python
result = lookup_properties("aspirin")
# 返回 PubChem 属性、CAS号、同义词等
```

---

## 名称解析机制

化合物名称解析采用多级回退策略：

1. **优先 SMILES 解析** - 任何能被 RDKit 解析的字符串优先当作 SMILES
2. **OPSIN (离线)** - 系统 IUPAC 名称的规则解析（需要 Java 运行时）
3. **PubChem (在线)** - 英文名称和常用同义词查询
4. **NCI CIR (在线)** - 备用查询服务

**重要提示：** 请使用**英文或 IUPAC 名称**，本地化名称（如中文）可能无法解析。使用 `label` 参数显示本地化名称。

---

## 配置选项

```python
set_config(
    output_dir="./chemdraw_output",     # 默认输出目录
    default_formats=["png", "svg"],     # 默认导出格式
    default_dpi=150,                    # 默认分辨率
)
```

---

## 输出文件结构

```
chemdraw_output/
  ├── molecules/           # 单个分子结构图
  │   ├── aspirin.png
  │   └── aspirin.svg
  ├── reactions/           # 反应式
  │   └── fischer-esterification.png
  ├── spectra/             # 光谱图
  │   └── aspirin-ir-spectrum.png
  ├── 3d/                  # 3D结构
  │   └── aspirin.sdf
  ├── batch/               # 批量生成
  └── comparisons/         # 分子比较图
```

---

## 技术依赖

### 必需依赖
- **Python**: 3.8+
- **rdkit**: 分子处理和2D/3D渲染
- **matplotlib**: 光谱图绘制
- **Pillow**: 图像处理
- **requests**: 网络请求（数据库查询）

### 可选依赖
- **py2opsin**: 离线 IUPAC 名称解析（需要 Java 运行时）
- **Java 运行时**: OPSIN 功能所需

---

## 安装依赖

```bash
pip install rdkit matplotlib Pillow requests
# 可选：
pip install py2opsin
```

---

## 注意事项

1. **名称使用英文**: 名称解析优先使用英文/IUPAC 名称，中文名称可能无法解析
2. **SMILES 总是安全**: 直接使用 SMILES 字符串可确保正确解析
3. **光谱为示意图**: `generate_spectrum` 根据提供的峰列表绘图，不进行光谱预测
4. **完全离线**: 除数据库查询功能外，所有功能完全离线工作
5. **无需 ChemDraw**: 本工具使用 RDKit 渲染，不依赖 ChemDraw 软件

---

## 版本信息

- **Version**: 1.0.0
- **基于**: chemdraw-mcp v0.2.0
- **核心引擎**: RDKit
- **适配平台**: TRAE / Codex
