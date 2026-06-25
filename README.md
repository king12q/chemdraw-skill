# ChemDraw Structure Drawer Skill

通过 COM 接口控制本地 ChemDraw/Chem3D 绘制化合物结构图，支持批量绘制、编号标注、分子式显示，生成综述论文用化合物汇总图。

## 功能特点

- 通过 **COM 接口**（win32com）直接控制 ChemDraw
- 支持 **ChemDraw 2020+** 版本
- 支持 **Chem3D** 3D 结构绘制
- 单结构绘制：PNG / SVG / BMP / JPEG / TIFF / EMF / CDXML 等格式
- 批量绘制综述风格化合物图（带编号、名称、分子式）
- 分子式和分子量自动计算
- **完全使用本地 ChemDraw，不依赖 RDKit**

## 安装

```bash
pip install -r requirements.txt
```

## 依赖

- Python 3.8+
- pywin32 (COM 接口)
- Pillow (图像处理)
- pyperclip (剪贴板操作)

## 使用示例

```python
from chemdraw_skill import draw_review_figure, check_software

# 检查软件可用性
status = check_software()

# 生成综述风格化合物图
result = draw_review_figure(
    compounds=[
        {"smiles": "CC(=O)Oc1ccccc1C(=O)O", "name": "Aspirin"},
        {"smiles": "CN1C=NC2=C1C(=O)N(C(=O)N2C)C", "name": "Caffeine"},
    ],
    output_dir="./output",
    figure_title="Fig. 1. Structures of tested compounds.",
    columns=4,
    dpi=300
)
```

## 核心 API

| 函数 | 说明 |
|------|------|
| `check_software()` | 检查 ChemDraw/Chem3D 可用性 |
| `draw_single_structure()` | 绘制单个化合物结构 |
| `draw_review_figure()` | 生成综述风格化合物汇总图 |
| `calculate_molecular_formula()` | 计算分子式 |
| `calculate_molecular_weight()` | 计算分子量 |

## 导出格式

PNG / SVG / BMP / JPEG / TIFF / EMF / CDXML / CDX / SDF / MOL

## License

MIT
