# -*- coding: utf-8 -*-
"""
ChemDraw 化合物结构绘制 Skill - 主入口模块

提供简洁的 API 接口，让 Agent 可以轻松调用 ChemDraw 绘制化合物结构图。

核心函数：
- check_software(): 检查软件可用性
- draw_single_structure(): 绘制单个结构
- draw_compounds(): 批量绘制化合物
- draw_review_figure(): 绘制综述风格汇总图
- draw_3d_structure(): 绘制 3D 结构
- calculate_molecular_formula(): 计算分子式
- set_config(): 设置配置
"""

import os
import sys
import logging
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

_chemdraw_gui = None
_structure_drawer = None
_config = {
    "chemdraw_path": None,
    "chem3d_path": None,
    "default_output_dir": "./output",
    "default_dpi": 300,
    "use_rdkit_fallback": True,
}


def _get_chemdraw_gui():
    """获取 ChemDraw GUI 实例（懒加载）"""
    global _chemdraw_gui
    if _chemdraw_gui is None:
        try:
            from chemdraw_gui import ChemDrawGUI
            _chemdraw_gui = ChemDrawGUI(chemdraw_path=_config["chemdraw_path"])
        except ImportError:
            try:
                from .chemdraw_gui import ChemDrawGUI
                _chemdraw_gui = ChemDrawGUI(chemdraw_path=_config["chemdraw_path"])
            except ImportError:
                logger.warning("无法导入 ChemDrawGUI")
                _chemdraw_gui = None
    return _chemdraw_gui


def _get_structure_drawer():
    """获取 StructureDrawer 实例（懒加载）"""
    global _structure_drawer
    if _structure_drawer is None:
        try:
            from structure_drawer import StructureDrawer
            _structure_drawer = StructureDrawer(
                chemdraw_gui=_get_chemdraw_gui(),
                config=_config
            )
        except ImportError:
            try:
                from .structure_drawer import StructureDrawer
                _structure_drawer = StructureDrawer(
                    chemdraw_gui=_get_chemdraw_gui(),
                    config=_config
                )
            except ImportError:
                logger.warning("无法导入 StructureDrawer")
                _structure_drawer = None
    return _structure_drawer


def set_config(
    chemdraw_path: str = None,
    chem3d_path: str = None,
    default_output_dir: str = None,
    default_dpi: int = None,
    use_rdkit_fallback: bool = None
):
    """
    设置全局配置

    Args:
        chemdraw_path: ChemDraw 可执行文件路径
        chem3d_path: Chem3D 可执行文件路径
        default_output_dir: 默认输出目录
        default_dpi: 默认分辨率
        use_rdkit_fallback: 是否使用 RDKit 作为备选方案
    """
    global _config, _chemdraw_gui, _structure_drawer

    if chemdraw_path is not None:
        _config["chemdraw_path"] = chemdraw_path
        _chemdraw_gui = None
        _structure_drawer = None

    if chem3d_path is not None:
        _config["chem3d_path"] = chem3d_path

    if default_output_dir is not None:
        _config["default_output_dir"] = default_output_dir

    if default_dpi is not None:
        _config["default_dpi"] = default_dpi

    if use_rdkit_fallback is not None:
        _config["use_rdkit_fallback"] = use_rdkit_fallback

    logger.info("配置已更新")


def check_software() -> Dict:
    """
    检查 ChemDraw 和 Chem3D 软件可用性

    Returns:
        包含各软件可用性信息的字典

    示例：
        status = check_software()
        print(f"ChemDraw: {status['chemdraw']['available']}")
        print(f"Chem3D: {status['chem3d']['available']}")
    """
    result = {
        "chemdraw": {"available": False, "path": None, "version": None},
        "chem3d": {"available": False, "path": None, "version": None},
        "rdkit": {"available": False, "path": None, "version": None},
    }

    chemdraw_gui = _get_chemdraw_gui()
    if chemdraw_gui:
        result["chemdraw"] = chemdraw_gui.check_availability()

    if _config["chem3d_path"] and os.path.exists(_config["chem3d_path"]):
        result["chem3d"] = {
            "available": True,
            "path": _config["chem3d_path"],
            "version": "unknown"
        }

    try:
        from rdkit import Chem
        result["rdkit"] = {
            "available": True,
            "path": "python_module",
            "version": Chem.__version__ if hasattr(Chem, '__version__') else "unknown"
        }
    except ImportError:
        pass

    return result


def draw_single_structure(
    smiles: str = None,
    compound_name: str = None,
    output_dir: str = None,
    format: str = "png",
    add_atom_numbers: bool = False,
    clean_up: bool = True,
    dpi: int = None
) -> Dict:
    """
    绘制单个化合物结构

    Args:
        smiles: SMILES 字符串
        compound_name: 化合物名称（可选）
        output_dir: 输出目录
        format: 导出格式 ("png", "svg", "cdxml", "pdf", "all")
        add_atom_numbers: 是否添加原子编号
        clean_up: 是否自动美化结构
        dpi: 分辨率

    Returns:
        绘制结果字典

    示例：
        result = draw_single_structure(
            smiles="CCOC(=O)c1ccc(cc1)OC",
            compound_name="Aspirin",
            output_dir="./output",
            format="png"
        )
        if result["success"]:
            print(f"结构图: {result['output_files']['png']}")
    """
    if output_dir is None:
        output_dir = _config["default_output_dir"]
    if dpi is None:
        dpi = _config["default_dpi"]

    formats = ["png", "svg", "cdxml", "pdf"] if format == "all" else [format]

    drawer = _get_structure_drawer()
    if not drawer:
        return {"success": False, "error": "无法初始化 StructureDrawer"}

    filename = compound_name.replace(' ', '_') if compound_name else "structure"

    return drawer.draw_single_structure(
        smiles=smiles,
        name=compound_name,
        output_dir=output_dir,
        filename=filename,
        formats=formats,
        add_atom_numbers=add_atom_numbers,
        clean_up=clean_up,
        dpi=dpi
    )


def draw_compounds(
    compounds: List[Dict],
    output_dir: str = None,
    add_numbers: bool = True,
    add_names: bool = True,
    add_formula: bool = True,
    columns: int = 4,
    structure_size: Tuple[int, int] = None,
    dpi: int = None,
    export_format: str = "png",
    number_style: str = "(1)"
) -> Dict:
    """
    批量绘制化合物，生成综述风格的汇总图

    这是最常用的函数，可以一键生成论文用的化合物汇总图。

    Args:
        compounds: 化合物列表，每个元素为字典，含 smiles, name, formula 等
        output_dir: 输出目录
        add_numbers: 是否添加 (1), (2)... 编号
        add_names: 是否添加化合物名称
        add_formula: 是否添加分子式
        columns: 每行化合物数量
        structure_size: 单个结构图大小 (宽, 高)
        dpi: 分辨率
        export_format: 导出格式
        number_style: 编号样式 "(1)", "1.", "①", "1"

    Returns:
        生成结果字典

    示例：
        result = draw_compounds(
            compounds=[
                {"smiles": "CCOC(=O)c1ccc(cc1)OC", "name": "Compound A"},
                {"smiles": "CC(=O)Oc1ccccc1C(=O)O", "name": "Aspirin"},
                {"smiles": "CN1C=NC2=C1C(=O)N(C(=O)N2C)C", "name": "Caffeine"},
            ],
            output_dir="./output/review_figures",
            add_numbers=True,
            add_names=True,
            add_formula=True,
            columns=3,
            figure_title="Fig. 1. Structures of isolated compounds."
        )
    """
    if output_dir is None:
        output_dir = _config["default_output_dir"]
    if dpi is None:
        dpi = _config["default_dpi"]

    drawer = _get_structure_drawer()
    if not drawer:
        return {"success": False, "error": "无法初始化 StructureDrawer"}

    return drawer.create_review_figure(
        compounds=compounds,
        output_dir=output_dir,
        figure_title=None,
        columns=columns,
        add_numbers=add_numbers,
        add_names=add_names,
        add_formula=add_formula,
        structure_size=structure_size,
        dpi=dpi,
        export_format=export_format,
        number_style=number_style
    )


def draw_review_figure(
    compounds: List[Dict],
    output_dir: str = None,
    figure_title: str = None,
    columns: int = 5,
    add_numbers: bool = True,
    add_names: bool = True,
    add_formula: bool = True,
    structure_size: Tuple[int, int] = None,
    dpi: int = None,
    export_format: str = "all",
    number_style: str = "(1)"
) -> Dict:
    """
    绘制综述论文风格的化合物汇总图（高级版）

    支持图标题、自定义布局、多种导出格式，适合直接用于期刊论文。

    Args:
        compounds: 化合物列表
        output_dir: 输出目录
        figure_title: 图标题，如 "Fig. 1. Structures of sesquiterpene coumarins."
        columns: 每行化合物数量
        add_numbers: 是否添加编号
        add_names: 是否添加名称
        add_formula: 是否添加分子式
        structure_size: 单个结构图大小
        dpi: 分辨率
        export_format: 导出格式
        number_style: 编号样式

    Returns:
        生成结果

    示例：
        result = draw_review_figure(
            compounds=[
                {"smiles": "...", "name": "Farnesiferol A", "formula": "C24H30O3"},
                {"smiles": "...", "name": "Colladonin", "formula": "C24H30O4"},
                # ... 更多化合物
            ],
            output_dir="./output/review",
            figure_title="Fig. 1. Structures of sesquiterpene coumarins (1-23) from Ferula sinkiangensis.",
            columns=5,
            add_numbers=True,
            add_names=True,
            add_formula=True,
            dpi=300
        )
    """
    if output_dir is None:
        output_dir = _config["default_output_dir"]
    if dpi is None:
        dpi = _config["default_dpi"]

    drawer = _get_structure_drawer()
    if not drawer:
        return {"success": False, "error": "无法初始化 StructureDrawer"}

    return drawer.create_review_figure(
        compounds=compounds,
        output_dir=output_dir,
        figure_title=figure_title,
        columns=columns,
        add_numbers=add_numbers,
        add_names=add_names,
        add_formula=add_formula,
        structure_size=structure_size,
        dpi=dpi,
        export_format=export_format,
        number_style=number_style
    )


def draw_3d_structure(
    smiles: str,
    output_dir: str = None,
    format: str = "png",
    optimize: bool = True,
    dpi: int = None
) -> Dict:
    """
    绘制 3D 分子结构

    优先使用 Chem3D，不可用时使用 RDKit 生成 3D 结构。

    Args:
        smiles: SMILES 字符串
        output_dir: 输出目录
        format: 导出格式
        optimize: 是否进行分子力学优化
        dpi: 分辨率

    Returns:
        绘制结果
    """
    if output_dir is None:
        output_dir = _config["default_output_dir"]
    if dpi is None:
        dpi = _config["default_dpi"]

    os.makedirs(output_dir, exist_ok=True)

    if _config["chem3d_path"] and os.path.exists(_config["chem3d_path"]):
        return _draw_3d_with_chem3d(smiles, output_dir, format, optimize, dpi)

    try:
        from rdkit import Chem
        from rdkit.Chem import AllChem, Draw
        from rdkit.Chem.Draw import rdMolDraw2D
        import io
        from PIL import Image

        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            return {"success": False, "error": "无效的 SMILES"}

        mol = Chem.AddHs(mol)
        AllChem.EmbedMolecule(mol, randomSeed=42)
        if optimize:
            AllChem.MMFFOptimizeMolecule(mol)

        mol = Chem.RemoveHs(mol)

        output_path = os.path.join(output_dir, "structure_3d.png")

        drawer = rdMolDraw2D.MolDraw2DCairo(500, 400)
        drawer.DrawMolecule(mol)
        drawer.FinishDrawing()

        img_data = drawer.GetDrawingText()
        img = Image.open(io.BytesIO(img_data))
        img.save(output_path, dpi=(dpi, dpi))

        return {
            "success": True,
            "smiles": smiles,
            "output_files": {"png": output_path},
            "backend": "rdkit",
            "optimized": optimize
        }

    except ImportError:
        return {"success": False, "error": "没有可用的 3D 绘制工具"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def _draw_3d_with_chem3d(
    smiles: str,
    output_dir: str,
    format: str,
    optimize: bool,
    dpi: int
) -> Dict:
    """使用 Chem3D 绘制 3D 结构"""
    try:
        import win32com.client

        chem3d = win32com.client.Dispatch("Chem3D.Application")
        chem3d.Visible = False

        mol = chem3d.CreateMoleculeFromSMILES(smiles)

        if optimize:
            mol.MinimizeEnergy()

        output_path = os.path.join(output_dir, "structure_3d.png")
        mol.ExportImage(output_path)

        chem3d.Quit()

        return {
            "success": True,
            "smiles": smiles,
            "output_files": {"png": output_path},
            "backend": "chem3d",
            "optimized": optimize
        }
    except Exception as e:
        logger.error(f"Chem3D 绘制失败: {e}")
        return {"success": False, "error": str(e)}


def calculate_molecular_formula(smiles: str) -> Optional[str]:
    """
    计算化合物分子式

    Args:
        smiles: SMILES 字符串

    Returns:
        分子式字符串，如 "C24H30O3"，失败返回 None
    """
    drawer = _get_structure_drawer()
    if drawer:
        return drawer.calculate_molecular_formula(smiles)

    try:
        from rdkit import Chem
        from rdkit.Chem import rdMolDescriptors
        mol = Chem.MolFromSmiles(smiles)
        if mol:
            return rdMolDescriptors.CalcMolFormula(mol)
    except ImportError:
        pass

    return None


def calculate_molecular_weight(smiles: str) -> Optional[float]:
    """
    计算化合物分子量

    Args:
        smiles: SMILES 字符串

    Returns:
        分子量（保留2位小数），失败返回 None
    """
    drawer = _get_structure_drawer()
    if drawer:
        return drawer.calculate_molecular_weight(smiles)

    try:
        from rdkit import Chem
        from rdkit.Chem import Descriptors
        mol = Chem.MolFromSmiles(smiles)
        if mol:
            return round(Descriptors.MolWt(mol), 2)
    except ImportError:
        pass

    return None


def batch_draw(
    compounds: List[Dict],
    output_dir: str = None,
    format: str = "png",
    add_atom_numbers: bool = False,
    dpi: int = None
) -> Dict:
    """
    批量绘制化合物（每个结构单独文件，不合成汇总图）

    Args:
        compounds: 化合物列表
        output_dir: 输出目录
        format: 导出格式
        add_atom_numbers: 是否添加原子编号
        dpi: 分辨率

    Returns:
        批量绘制结果
    """
    if output_dir is None:
        output_dir = _config["default_output_dir"]
    if dpi is None:
        dpi = _config["default_dpi"]

    formats = ["png", "svg", "cdxml", "pdf"] if format == "all" else [format]

    drawer = _get_structure_drawer()
    if not drawer:
        return {"success": False, "error": "无法初始化 StructureDrawer"}

    return drawer.batch_draw(
        compounds=compounds,
        output_dir=output_dir,
        formats=formats,
        add_atom_numbers=add_atom_numbers,
        dpi=dpi
    )


__all__ = [
    "check_software",
    "draw_single_structure",
    "draw_compounds",
    "draw_review_figure",
    "draw_3d_structure",
    "calculate_molecular_formula",
    "calculate_molecular_weight",
    "batch_draw",
    "set_config",
]
