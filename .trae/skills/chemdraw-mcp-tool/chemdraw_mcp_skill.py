# -*- coding: utf-8 -*-
"""
ChemDraw MCP Tool - TRAE/Codex Skill 主入口模块

基于RDKit的化学结构绘制工具，提供分子结构、反应式、光谱图、3D结构等生成功能。
完全离线工作（除数据库查询外），无需ChemDraw安装。
"""

import os
import sys
import re
import logging
from pathlib import Path

_skill_dir = Path(__file__).parent
if str(_skill_dir) not in sys.path:
    sys.path.insert(0, str(_skill_dir))

logger = logging.getLogger(__name__)

_config = {
    "output_dir": "./chemdraw_output",
    "default_formats": ["png", "svg"],
    "default_dpi": 150,
}


def set_config(
    output_dir: str = None,
    default_formats: list = None,
    default_dpi: int = None,
):
    """
    设置全局配置

    Args:
        output_dir: 默认输出目录
        default_formats: 默认导出格式列表
        default_dpi: 默认分辨率
    """
    global _config
    if output_dir is not None:
        _config["output_dir"] = output_dir
    if default_formats is not None:
        _config["default_formats"] = default_formats
    if default_dpi is not None:
        _config["default_dpi"] = default_dpi


def get_config() -> dict:
    """获取当前配置"""
    return _config.copy()


def _slugify(text: str) -> str:
    """将文本转换为安全的文件名"""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    return text or "molecule"


def _get_output_dir(subdir: str = "") -> Path:
    """获取输出目录"""
    base = Path(_config["output_dir"])
    if subdir:
        base = base / subdir
    base.mkdir(parents=True, exist_ok=True)
    return base


def generate_molecule(
    name_or_smiles: str,
    label: str = "",
    formats: list = None,
    output_dir: str = None,
    annotate_stereo: bool = False,
    dpi: int = None,
) -> dict:
    """
    生成2D分子结构图

    从名称或SMILES字符串生成高质量的2D分子结构图像，支持PNG和SVG格式。
    完全离线工作，使用RDKit渲染。

    Args:
        name_or_smiles: 化合物名称（英文/IUPAC）或SMILES字符串
        label: 显示名称（可本地化，显示在结构下方）
        formats: 输出格式列表，可选 "png", "svg"
            默认为 ["png", "svg"]
        output_dir: 输出目录
        annotate_stereo: 是否标注立体化学描述符(R/S, E/Z)
        dpi: PNG分辨率

    Returns:
        结果字典
    """
    try:
        import resolver
        import generator
        import image_export

        if formats is None:
            formats = _config["default_formats"]
        if dpi is None:
            dpi = _config["default_dpi"]
        if output_dir is None:
            output_dir = str(_get_output_dir("molecules"))

        smiles, mol = resolver.resolve(name_or_smiles)
        mol = generator.generate_2d(mol)

        display_name = label or name_or_smiles
        slug = _slugify(display_name)

        artifacts = {}
        if "png" in formats:
            artifacts["png"] = image_export.render_molecule_png(
                mol, legend=display_name, annotate_stereo=annotate_stereo
            )
        if "svg" in formats:
            artifacts["svg"] = image_export.render_molecule_svg(
                mol, legend=display_name, annotate_stereo=annotate_stereo
            )

        base_path = Path(output_dir) / slug
        files = image_export.write_files(base_path, artifacts)

        properties = calculate_properties(smiles)

        return {
            "success": True,
            "name": display_name,
            "smiles": smiles,
            "properties": properties,
            "molecular_formula": properties.get("formula", ""),
            "molecular_weight": properties.get("molecular_weight", 0.0),
            "files": files,
            "output_dir": output_dir,
        }

    except Exception as e:
        logger.error(f"生成分子结构失败: {e}")
        return {
            "success": False,
            "name": name_or_smiles,
            "error": str(e),
        }


def generate_reaction(
    reactants: list,
    products: list,
    conditions: str = "",
    name: str = "reaction",
    formats: list = None,
    output_dir: str = None,
) -> dict:
    """
    生成化学反应式

    Args:
        reactants: 反应物列表，每个元素为SMILES或化合物名称
        products: 产物列表，每个元素为SMILES或化合物名称
        conditions: 反应条件文本
        name: 反应名称
        formats: 输出格式列表
        output_dir: 输出目录

    Returns:
        结果字典
    """
    try:
        import resolver
        import generator
        import image_export

        if formats is None:
            formats = _config["default_formats"]
        if output_dir is None:
            output_dir = str(_get_output_dir("reactions"))

        reactant_mols = []
        for r in reactants:
            _, mol = resolver.resolve(r)
            reactant_mols.append(generator.generate_2d(mol))

        product_mols = []
        for p in products:
            _, mol = resolver.resolve(p)
            product_mols.append(generator.generate_2d(mol))

        slug = _slugify(name)
        artifacts = {}

        if "png" in formats:
            artifacts["png"] = image_export.render_reaction_png(
                reactant_mols, product_mols, conditions=conditions
            )
        if "svg" in formats:
            artifacts["svg"] = image_export.render_reaction_svg(
                reactant_mols, product_mols, conditions=conditions
            )

        base_path = Path(output_dir) / slug
        files = image_export.write_files(base_path, artifacts)

        return {
            "success": True,
            "name": name,
            "conditions": conditions,
            "reactants": reactants,
            "products": products,
            "files": files,
            "output_dir": output_dir,
        }

    except Exception as e:
        logger.error(f"生成反应式失败: {e}")
        return {
            "success": False,
            "name": name,
            "error": str(e),
        }


def batch_generate(
    molecules: list,
    output_dir: str = None,
    formats: list = None,
    annotate_stereo: bool = False,
) -> dict:
    """
    批量生成分子结构图

    Args:
        molecules: 分子列表，每个元素可以是字符串或字典
        output_dir: 输出目录
        formats: 输出格式列表
        annotate_stereo: 是否标注立体化学

    Returns:
        结果字典
    """
    if output_dir is None:
        output_dir = str(_get_output_dir("batch"))
    if formats is None:
        formats = _config["default_formats"]

    results = []
    failed = []

    for mol_input in molecules:
        if isinstance(mol_input, dict):
            name_or_smiles = mol_input.get("name_or_smiles", "")
            label = mol_input.get("label", "")
        else:
            name_or_smiles = mol_input
            label = ""

        result = generate_molecule(
            name_or_smiles=name_or_smiles,
            label=label,
            formats=formats,
            output_dir=output_dir,
            annotate_stereo=annotate_stereo,
        )

        if result["success"]:
            results.append(result)
        else:
            failed.append({"input": name_or_smiles, "error": result["error"]})

    return {
        "success": len(failed) == 0,
        "total": len(molecules),
        "succeeded": len(results),
        "failed_count": len(failed),
        "results": results,
        "failed": failed,
        "output_dir": output_dir,
    }


def generate_spectrum(
    spectrum_type: str,
    peaks: list,
    title: str = "",
    formats: list = None,
    output_dir: str = None,
    dpi: int = None,
) -> dict:
    """
    绘制示意图谱

    支持的光谱类型：ir, nir, raman, uv_vis, fluorescence, ord, cd, nmr_1h, nmr_13c, ms

    Args:
        spectrum_type: 光谱类型
        peaks: 峰列表，每个峰包含 position, intensity, width, label
        title: 图谱标题
        formats: 输出格式列表
        output_dir: 输出目录
        dpi: PNG分辨率

    Returns:
        结果字典
    """
    try:
        import spectrum

        if formats is None:
            formats = _config["default_formats"]
        if dpi is None:
            dpi = _config["default_dpi"]
        if output_dir is None:
            output_dir = str(_get_output_dir("spectra"))

        valid_fmts = [f for f in formats if f != "cdxml"]

        slug = _slugify(title or spectrum_type)
        artifacts = {}

        if "png" in valid_fmts:
            artifacts["png"] = spectrum.render_spectrum_png(
                spectrum_type, peaks, title=title, dpi=dpi
            )
        if "svg" in valid_fmts:
            artifacts["svg"] = spectrum.render_spectrum_svg(
                spectrum_type, peaks, title=title
            )

        base_path = Path(output_dir) / slug
        files = spectrum.write_files(base_path, artifacts)

        return {
            "success": True,
            "spectrum_type": spectrum_type,
            "name": title,
            "peaks_count": len(peaks),
            "files": files,
            "output_dir": output_dir,
        }

    except Exception as e:
        logger.error(f"生成光谱图失败: {e}")
        return {
            "success": False,
            "spectrum_type": spectrum_type,
            "error": str(e),
        }


def generate_3d(
    name_or_smiles: str,
    name: str = "",
    output_dir: str = None,
    optimize: bool = True,
    export_sdf: bool = True,
) -> dict:
    """
    生成3D分子构象

    Args:
        name_or_smiles: 化合物名称或SMILES
        name: 显示名称
        output_dir: 输出目录
        optimize: 是否进行分子力学优化
        export_sdf: 是否导出SDF文件

    Returns:
        结果字典
    """
    try:
        import resolver
        import threed

        if output_dir is None:
            output_dir = str(_get_output_dir("3d"))

        smiles, mol = resolver.resolve(name_or_smiles)
        mol_3d = threed.generate_3d_conformer(mol, optimize=optimize)

        display_name = name or name_or_smiles
        slug = _slugify(display_name)

        atoms = threed.get_3d_atom_data(mol_3d)
        bonds = threed.get_3d_bond_data(mol_3d)

        files = {}
        if export_sdf:
            sdf_path = os.path.join(output_dir, f"{slug}.sdf")
            threed.export_sdf(mol_3d, sdf_path)
            files["sdf"] = sdf_path

        properties = calculate_properties(smiles)

        return {
            "success": True,
            "name": display_name,
            "smiles": smiles,
            "atoms": atoms,
            "bonds": bonds,
            "properties": properties,
            "files": files,
            "optimized": optimize,
            "output_dir": output_dir,
        }

    except Exception as e:
        logger.error(f"生成3D结构失败: {e}")
        return {
            "success": False,
            "name": name_or_smiles,
            "error": str(e),
        }


def compare_molecules(
    molecules: list,
    labels: list = None,
    formats: list = None,
    output_dir: str = None,
    name: str = "comparison",
) -> dict:
    """
    比较多个分子结构（2-4个），高亮差异

    Args:
        molecules: 分子列表（2-4个）
        labels: 每个分子的标签列表
        formats: 输出格式列表
        output_dir: 输出目录
        name: 比较图名称

    Returns:
        结果字典
    """
    try:
        import resolver
        import generator
        import image_export

        if len(molecules) < 2 or len(molecules) > 4:
            raise ValueError("需要2-4个分子进行比较")

        if formats is None:
            formats = _config["default_formats"]
        if output_dir is None:
            output_dir = str(_get_output_dir("comparisons"))

        mols = []
        for m in molecules:
            _, mol = resolver.resolve(m)
            mols.append(generator.generate_2d(mol))

        slug = _slugify(name)
        artifacts = {}

        if "png" in formats:
            artifacts["png"] = image_export.render_comparison_png(mols, labels=labels)
        if "svg" in formats:
            artifacts["svg"] = image_export.render_comparison_svg(mols, labels=labels)

        base_path = Path(output_dir) / slug
        files = image_export.write_files(base_path, artifacts)

        return {
            "success": True,
            "name": name,
            "molecules": molecules,
            "files": files,
            "output_dir": output_dir,
        }

    except Exception as e:
        logger.error(f"生成比较图失败: {e}")
        return {
            "success": False,
            "name": name,
            "error": str(e),
        }


def calculate_properties(smiles: str) -> dict:
    """
    计算分子理化性质

    Args:
        smiles: SMILES字符串

    Returns:
        属性字典
    """
    try:
        from rdkit import Chem
        from rdkit.Chem import Descriptors, rdMolDescriptors

        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            return {}

        return {
            "formula": rdMolDescriptors.CalcMolFormula(mol),
            "molecular_weight": round(Descriptors.MolWt(mol), 2),
            "logP": round(Descriptors.MolLogP(mol), 2),
            "tpsa": round(Descriptors.TPSA(mol), 2),
            "hbd": Descriptors.NumHDonors(mol),
            "hba": Descriptors.NumHAcceptors(mol),
            "rotatable_bonds": Descriptors.NumRotatableBonds(mol),
            "num_atoms": mol.GetNumAtoms(),
            "num_rings": rdMolDescriptors.CalcNumRings(mol),
        }
    except ImportError:
        return {}
    except Exception:
        return {}


def calculate_lipinski(smiles: str) -> dict:
    """
    计算Lipinski类药性五规则

    Args:
        smiles: SMILES字符串

    Returns:
        Lipinski评估结果
    """
    try:
        from rdkit import Chem
        from rdkit.Chem import Descriptors

        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            return {"passes": False, "error": "无效的SMILES"}

        mw = Descriptors.MolWt(mol)
        logp = Descriptors.MolLogP(mol)
        hbd = Descriptors.NumHDonors(mol)
        hba = Descriptors.NumHAcceptors(mol)

        violations = 0
        if mw > 500:
            violations += 1
        if logp > 5:
            violations += 1
        if hbd > 5:
            violations += 1
        if hba > 10:
            violations += 1

        return {
            "molecular_weight": round(mw, 2),
            "logP": round(logp, 2),
            "h_bond_donors": hbd,
            "h_bond_acceptors": hba,
            "violations": violations,
            "passes": violations == 0,
        }
    except ImportError:
        return {"passes": False, "error": "RDKit不可用"}
    except Exception as e:
        return {"passes": False, "error": str(e)}


def lookup_properties(name_or_smiles: str) -> dict:
    """
    从PubChem查询化合物属性（需要网络）

    Args:
        name_or_smiles: 化合物名称或SMILES

    Returns:
        PubChem属性字典
    """
    try:
        import databases

        props = databases.pubchem_properties(name_or_smiles) or {}
        cas, synonyms = databases.pubchem_synonyms(name_or_smiles)

        return {
            "success": bool(props),
            "properties": props,
            "cas": cas,
            "synonyms": synonyms[:10] if synonyms else [],
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


def check_dependencies() -> dict:
    """
    检查所有依赖项是否可用

    Returns:
        各模块可用性状态
    """
    status = {
        "rdkit": {"available": False, "version": None},
        "matplotlib": {"available": False, "version": None},
        "pillow": {"available": False, "version": None},
        "requests": {"available": False, "version": None},
        "py2opsin": {"available": False, "version": None},
        "java_runtime": {"available": False},
    }

    try:
        from rdkit import Chem
        status["rdkit"]["available"] = True
        status["rdkit"]["version"] = (
            Chem.__version__ if hasattr(Chem, "__version__") else "unknown"
        )
    except ImportError:
        pass

    try:
        import matplotlib
        status["matplotlib"]["available"] = True
        status["matplotlib"]["version"] = matplotlib.__version__
    except ImportError:
        pass

    try:
        from PIL import Image
        status["pillow"]["available"] = True
    except ImportError:
        pass

    try:
        import requests
        status["requests"]["available"] = True
        status["requests"]["version"] = requests.__version__
    except ImportError:
        pass

    try:
        from py2opsin import py2opsin
        status["py2opsin"]["available"] = True
    except ImportError:
        pass

    try:
        import resolver
        status["java_runtime"]["available"] = resolver._java_runtime_available()
    except Exception:
        pass

    return status


__all__ = [
    "generate_molecule",
    "generate_reaction",
    "batch_generate",
    "generate_spectrum",
    "generate_3d",
    "compare_molecules",
    "calculate_properties",
    "calculate_lipinski",
    "lookup_properties",
    "set_config",
    "get_config",
    "check_dependencies",
]
