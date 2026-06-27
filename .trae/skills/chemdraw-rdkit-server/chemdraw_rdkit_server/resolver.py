# -*- coding: utf-8 -*-
"""
分子名称/SMILES解析模块

支持从化合物名称或SMILES字符串解析为RDKit分子对象。
"""

import re
import requests
from urllib.parse import quote
from rdkit import Chem, RDLogger

RDLogger.DisableLog("rdApp.error")


def _is_smiles(s: str) -> bool:
    """简单判断是否为SMILES"""
    if " " in s:
        return False
    return bool(re.search(r"[=()\[\]#@/\\]", s) or re.search(r"[a-z]\d", s))


def resolve(input_str: str) -> tuple[str, Chem.Mol]:
    """
    解析输入字符串为SMILES和分子对象

    优先尝试SMILES解析，失败则尝试名称解析（PubChem）。

    Args:
        input_str: SMILES字符串或化合物名称

    Returns:
        (smiles, mol) 元组

    Raises:
        ValueError: 无法解析时抛出
    """
    candidate = input_str.strip()
    mol = Chem.MolFromSmiles(candidate)
    if mol is not None:
        return candidate, mol

    smiles = _pubchem_lookup(input_str)
    if smiles:
        mol = Chem.MolFromSmiles(smiles)
        if mol is not None:
            return smiles, mol

    raise ValueError(
        f"Could not resolve '{input_str}' to a SMILES structure. "
        f"Use an English/IUPAC name or provide the SMILES directly."
    )


def _pubchem_lookup(name: str) -> str | None:
    """通过PubChem查询化合物SMILES"""
    try:
        url = (
            f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/"
            f"{quote(name, safe='')}/property/IsomericSMILES/JSON"
        )
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        props_list = resp.json().get("PropertyTable", {}).get("Properties", [])
        if not props_list:
            return None
        return props_list[0].get("IsomericSMILES")
    except Exception:
        return None
