# -*- coding: utf-8 -*-
"""
数据库查询模块
"""

import re
import requests
from urllib.parse import quote


def pubchem_properties(name_or_smiles: str) -> dict | None:
    """从PubChem查询化合物属性"""
    try:
        if _is_smiles(name_or_smiles):
            url = (
                f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/smiles/"
                f"{quote(name_or_smiles, safe='')}/property/"
                f"MolecularFormula,MolecularWeight,XLogP,TPSA,HBondDonorCount,"
                f"HBondAcceptorCount,CanonicalSMILES,IUPACName/JSON"
            )
        else:
            url = (
                f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/"
                f"{quote(name_or_smiles, safe='')}/property/"
                f"MolecularFormula,MolecularWeight,XLogP,TPSA,HBondDonorCount,"
                f"HBondAcceptorCount,CanonicalSMILES,IUPACName/JSON"
            )

        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        props_list = resp.json().get("PropertyTable", {}).get("Properties", [])
        return props_list[0] if props_list else None
    except Exception:
        return None


def pubchem_synonyms(name_or_smiles: str) -> tuple[str | None, list]:
    """从PubChem查询同义词和CAS号"""
    cid = _get_cid(name_or_smiles)
    if not cid:
        return None, []

    try:
        url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{cid}/synonyms/JSON"
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        info = resp.json().get("InformationList", {}).get("Information", [])
        if not info:
            return None, []

        synonyms = info[0].get("Synonym", [])
        cas = next((s for s in synonyms if _is_cas(s)), None)
        return cas, synonyms
    except Exception:
        return None, []


def _get_cid(name_or_smiles: str) -> str | None:
    """获取PubChem CID"""
    try:
        if _is_smiles(name_or_smiles):
            url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/smiles/{quote(name_or_smiles, safe='')}/cids/JSON"
        else:
            url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{quote(name_or_smiles, safe='')}/cids/JSON"

        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        cids = resp.json().get("IdentifierList", {}).get("CID", [])
        return str(cids[0]) if cids else None
    except Exception:
        return None


def _is_smiles(s: str) -> bool:
    """判断是否为SMILES"""
    if " " in s:
        return False
    return bool(re.search(r"[=()\[\]#@/\\]", s) or re.search(r"[a-z]\d", s))


def _is_cas(s: str) -> bool:
    """判断是否为CAS号"""
    return bool(re.match(r"^\d{2,7}-\d{2}-\d$", s))
