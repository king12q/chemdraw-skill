# -*- coding: utf-8 -*-
"""
3D分子生成模块

使用RDKit生成3D构象，支持分子力学优化。
"""

from rdkit import Chem
from rdkit.Chem import AllChem, rdMolDescriptors


def generate_3d_conformer(
    mol: Chem.Mol,
    optimize: bool = True,
    force_field: str = "MMFF",
    max_attempts: int = 10,
) -> Chem.Mol:
    """
    为分子生成3D构象

    Args:
        mol: RDKit分子对象
        optimize: 是否进行分子力学优化
        force_field: 力场类型 ("MMFF" 或 "UFF")
        max_attempts: 最大尝试次数

    Returns:
        带有3D构象的分子对象

    Raises:
        ValueError: 无法生成3D构象时
    """
    mol = Chem.AddHs(mol)

    result = -1
    for attempt in range(max_attempts):
        try:
            params = AllChem.ETKDG()
            params.randomSeed = 42 + attempt
            result = AllChem.EmbedMolecule(mol, params)
            if result != -1:
                break
        except Exception:
            try:
                result = AllChem.EmbedMolecule(mol, randomSeed=42 + attempt)
                if result != -1:
                    break
            except Exception:
                continue

    if result == -1:
        raise ValueError("无法生成3D构象")

    if optimize:
        if force_field == "MMFF":
            try:
                AllChem.MMFFOptimizeMolecule(mol)
            except Exception:
                AllChem.UFFOptimizeMolecule(mol)
        else:
            AllChem.UFFOptimizeMolecule(mol)

    mol = Chem.RemoveHs(mol)
    return mol


def get_3d_atom_data(mol: Chem.Mol) -> list[dict]:
    """
    获取3D分子的原子数据

    Args:
        mol: 带有3D构象的分子对象

    Returns:
        原子数据列表，每个原子包含 element, x, y, z
    """
    conf = mol.GetConformer()
    atoms = []
    for i in range(mol.GetNumAtoms()):
        pos = conf.GetAtomPosition(i)
        atom = mol.GetAtomWithIdx(i)
        atoms.append({
            "idx": i,
            "element": atom.GetSymbol(),
            "x": pos.x,
            "y": pos.y,
            "z": pos.z,
        })
    return atoms


def get_3d_bond_data(mol: Chem.Mol) -> list[dict]:
    """
    获取3D分子的键数据

    Args:
        mol: RDKit分子对象

    Returns:
        键数据列表，每个键包含 atom1, atom2, bondType
    """
    bonds = []
    for bond in mol.GetBonds():
        bonds.append({
            "atom1": bond.GetBeginAtomIdx(),
            "atom2": bond.GetEndAtomIdx(),
            "bondType": bond.GetBondTypeAsDouble(),
        })
    return bonds


def export_sdf(mol: Chem.Mol, filepath: str) -> str:
    """
    导出分子为SDF文件

    Args:
        mol: RDKit分子对象
        filepath: 输出文件路径

    Returns:
        文件路径
    """
    from pathlib import Path
    Path(filepath).parent.mkdir(parents=True, exist_ok=True)

    writer = Chem.SDWriter(filepath)
    writer.write(mol)
    writer.close()
    return filepath
