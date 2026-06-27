# -*- coding: utf-8 -*-
"""
3D分子生成模块
"""

from pathlib import Path

from rdkit import Chem
from rdkit.Chem import AllChem


def generate_3d_conformer(mol: Chem.Mol, optimize: bool = True) -> Chem.Mol:
    """为分子生成3D构象"""
    mol = Chem.AddHs(mol)

    for attempt in range(10):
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
    else:
        raise ValueError("Could not generate 3D conformer")

    if optimize:
        try:
            AllChem.MMFFOptimizeMolecule(mol)
        except Exception:
            AllChem.UFFOptimizeMolecule(mol)

    return Chem.RemoveHs(mol)


def get_3d_atom_data(mol: Chem.Mol) -> list:
    """获取3D原子数据"""
    conf = mol.GetConformer()
    return [
        {
            "idx": i,
            "element": mol.GetAtomWithIdx(i).GetSymbol(),
            "x": round(conf.GetAtomPosition(i).x, 4),
            "y": round(conf.GetAtomPosition(i).y, 4),
            "z": round(conf.GetAtomPosition(i).z, 4),
        }
        for i in range(mol.GetNumAtoms())
    ]


def get_3d_bond_data(mol: Chem.Mol) -> list:
    """获取3D键数据"""
    return [
        {
            "atom1": bond.GetBeginAtomIdx(),
            "atom2": bond.GetEndAtomIdx(),
            "bondType": bond.GetBondTypeAsDouble(),
        }
        for bond in mol.GetBonds()
    ]


def export_sdf(mol: Chem.Mol, filepath: str) -> str:
    """导出SDF文件"""
    Path(filepath).parent.mkdir(parents=True, exist_ok=True)
    writer = Chem.SDWriter(filepath)
    writer.write(mol)
    writer.close()
    return filepath
