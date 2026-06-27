# -*- coding: utf-8 -*-
"""
2D分子坐标生成模块
"""

from rdkit import Chem
from rdkit.Chem import AllChem


def generate_2d(mol: Chem.Mol) -> Chem.Mol:
    """为分子生成2D坐标"""
    mol_copy = Chem.RWMol(mol)
    AllChem.Compute2DCoords(mol_copy)
    return mol_copy.GetMol()
