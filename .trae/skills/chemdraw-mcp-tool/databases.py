# -*- coding: utf-8 -*-
"""
数据库查询模块

支持从PubChem、ChEBI、KEGG等数据库查询化合物信息。
"""

import requests
from urllib.parse import quote


def pubchem_properties(name_or_smiles: str) -> dict | None:
    """
    从PubChem查询化合物基本属性

    Args:
        name_or_smiles: 化合物名称或SMILES

    Returns:
        属性字典，失败返回None
    """
    try:
        if _is_smiles(name_or_smiles):
            url = (
                f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/smiles/"
                f"{quote(name_or_smiles, safe='')}/property/"
                f"MolecularFormula,MolecularWeight,XLogP,TPSA,HBondDonorCount,"
                f"HBondAcceptorCount,CanonicalSMILES,IsomericSMILES,IUPACName/JSON"
            )
        else:
            url = (
                f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/"
                f"{quote(name_or_smiles, safe='')}/property/"
                f"MolecularFormula,MolecularWeight,XLogP,TPSA,HBondDonorCount,"
                f"HBondAcceptorCount,CanonicalSMILES,IsomericSMILES,IUPACName/JSON"
            )

        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        props_list = resp.json().get("PropertyTable", {}).get("Properties", [])
        if props_list:
            return props_list[0]
        return None
    except Exception:
        return None


def pubchem_synonyms(name_or_smiles: str) -> tuple[str | None, list[str]]:
    """
    从PubChem查询化合物同义词和CAS号

    Args:
        name_or_smiles: 化合物名称或SMILES

    Returns:
        (CAS号, 同义词列表)
    """
    cid = _get_cid(name_or_smiles)
    if not cid:
        return None, []

    try:
        url = (
            f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/"
            f"{cid}/synonyms/JSON"
        )
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        info = resp.json().get("InformationList", {}).get("Information", [])
        if not info:
            return None, []

        synonyms = info[0].get("Synonym", [])
        cas = None
        for syn in synonyms:
            if _is_cas_number(syn):
                cas = syn
                break

        return cas, synonyms
    except Exception:
        return None, []


def pubchem_safety(name_or_smiles: str) -> dict | None:
    """
    从PubChem查询GHS安全信息

    Args:
        name_or_smiles: 化合物名称或SMILES

    Returns:
        安全信息字典，失败返回None
    """
    cid = _get_cid(name_or_smiles)
    if not cid:
        return None

    try:
        url = (
            f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/"
            f"{cid}/safety/JSON"
        )
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception:
        return None


def chebi_lookup(name: str) -> dict | None:
    """
    从ChEBI查询化合物信息

    Args:
        name: 化合物名称

    Returns:
        ChEBI信息字典，失败返回None
    """
    try:
        url = (
            f"https://www.ebi.ac.uk/chebi/searchId.do?chebiName="
            f"{quote(name, safe='')}"
        )
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            return {"name": name, "url": url}
        return None
    except Exception:
        return None


def kegg_find(query: str, database: str = "compound") -> list[dict]:
    """
    在KEGG数据库中搜索化合物

    Args:
        query: 搜索查询
        database: 数据库类型 (compound, drug, etc.)

    Returns:
        搜索结果列表
    """
    try:
        url = f"https://rest.kegg.jp/find/{database}/{quote(query, safe='')}"
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()

        results = []
        for line in resp.text.strip().split("\n"):
            if line:
                parts = line.split("\t")
                if len(parts) >= 2:
                    results.append({
                        "entry": parts[0],
                        "name": parts[1],
                    })
        return results
    except Exception:
        return []


def kegg_compound(entry: str) -> dict | None:
    """
    从KEGG查询化合物详细信息

    Args:
        entry: KEGG条目ID (如 C00001)

    Returns:
        化合物信息字典，失败返回None
    """
    try:
        url = f"https://rest.kegg.jp/get/{entry}"
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        return {"entry": entry, "data": resp.text}
    except Exception:
        return None


def uniprot_search(query: str, limit: int = 5) -> list[dict]:
    """
    在UniProt中搜索蛋白质

    Args:
        query: 搜索查询
        limit: 结果数量限制

    Returns:
        搜索结果列表
    """
    try:
        url = (
            f"https://rest.uniprot.org/uniprotkb/search?query="
            f"{quote(query, safe='')}&size={limit}"
        )
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        results = []
        for item in data.get("results", []):
            results.append({
                "accession": item.get("primaryAccession", ""),
                "name": item.get("proteinDescription", {})
                    .get("recommendedName", {})
                    .get("fullName", {})
                    .get("value", ""),
                "gene": item.get("genes", [{}])[0].get("geneName", {}).get("value", ""),
                "organism": item.get("organism", {})
                    .get("scientificName", ""),
            })
        return results
    except Exception:
        return []


def _get_cid(name_or_smiles: str) -> str | None:
    """获取PubChem CID"""
    try:
        if _is_smiles(name_or_smiles):
            url = (
                f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/smiles/"
                f"{quote(name_or_smiles, safe='')}/cids/JSON"
            )
        else:
            url = (
                f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/"
                f"{quote(name_or_smiles, safe='')}/cids/JSON"
            )

        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        cids = resp.json().get("IdentifierList", {}).get("CID", [])
        return str(cids[0]) if cids else None
    except Exception:
        return None


def _is_smiles(s: str) -> bool:
    """简单判断是否为SMILES"""
    import re
    if " " in s:
        return False
    return bool(re.search(r"[=()\[\]#@/\\]", s) or re.search(r"[a-z]\d", s))


def _is_cas_number(s: str) -> bool:
    """判断是否为CAS号"""
    import re
    return bool(re.match(r"^\d{2,7}-\d{2}-\d$", s))
