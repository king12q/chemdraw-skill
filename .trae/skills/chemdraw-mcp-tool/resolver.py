# -*- coding: utf-8 -*-
"""
分子名称/SMILES解析模块

支持从化合物名称（通过OPSIN离线解析或PubChem在线查询）或SMILES字符串解析为RDKit分子对象。
"""

import functools
import logging
import os
import re
import shutil
import subprocess
import tempfile
import warnings
from urllib.parse import quote

import requests
from rdkit import Chem, RDLogger

logger = logging.getLogger(__name__)

RDLogger.DisableLog("rdApp.error")

_SMILES_CHARS = re.compile(r"[=()[\]#@/\\]")
_SMILES_RING = re.compile(r"[a-z]\d")
_STEREO_PREFIX = re.compile(r"^\([RSEZrsez±+\-]\)-")


def is_smiles(input_str: str) -> bool:
    """
    判断输入是否看起来像SMILES字符串

    Args:
        input_str: 输入字符串

    Returns:
        是否像SMILES
    """
    if " " in input_str:
        return False
    if _STEREO_PREFIX.match(input_str):
        return False
    return bool(_SMILES_CHARS.search(input_str) or _SMILES_RING.search(input_str))


def validate_smiles(smiles: str) -> Chem.Mol | None:
    """
    验证SMILES字符串并返回分子对象

    Args:
        smiles: SMILES字符串

    Returns:
        RDKit分子对象，失败返回None
    """
    return Chem.MolFromSmiles(smiles)


_PUBCHEM_URL = (
    "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name"
    "/{name}/property/IsomericSMILES/JSON"
)
_NCI_CIR_URL = "https://cactus.nci.nih.gov/chemical/structure/{name}/smiles"


def _pubchem_lookup(name: str) -> str | None:
    """通过PubChem查询化合物SMILES"""
    try:
        resp = requests.get(
            _PUBCHEM_URL.format(name=quote(name, safe="")), timeout=10
        )
        resp.raise_for_status()
        props_list = resp.json().get("PropertyTable", {}).get("Properties", [])
        if not props_list:
            return None
        props = props_list[0]
        return props.get("SMILES") or props.get("IsomericSMILES")
    except Exception:
        return None


def _nci_cir_lookup(name: str) -> str | None:
    """通过NCI CIR查询化合物SMILES"""
    try:
        resp = requests.get(
            _NCI_CIR_URL.format(name=quote(name, safe="")), timeout=10
        )
        if resp.status_code != 200:
            return None
        smiles = resp.text.strip().split("\n")[0]
        if smiles and validate_smiles(smiles):
            return smiles
        return None
    except Exception:
        return None


_JAVA_CANDIDATES = (
    "java",
    r"C:\Program Files\Java\jdk*\bin\java.exe",
    r"C:\Program Files\Eclipse Adoptium\jdk*\bin\java.exe",
    r"C:\Program Files\Microsoft\jdk*\bin\java.exe",
)


@functools.cache
def _java_runtime_available() -> bool:
    """检查Java运行时是否可用"""
    import glob

    for pattern in _JAVA_CANDIDATES:
        if pattern == "java":
            java = shutil.which("java")
            if java:
                candidates = [java]
            else:
                continue
        else:
            candidates = glob.glob(pattern)

        for java in candidates:
            if not os.path.exists(java):
                continue
            try:
                ok = (
                    subprocess.run(
                        [java, "-version"], capture_output=True, timeout=10
                    ).returncode
                    == 0
                )
            except Exception:
                continue
            if ok:
                bin_dir = os.path.dirname(java)
                path = os.environ.get("PATH", "")
                if bin_dir not in path.split(os.pathsep):
                    os.environ["PATH"] = bin_dir + os.pathsep + path
                return True
    return False


def _opsin_lookup(name: str) -> str | None:
    """
    通过OPSIN离线解析系统IUPAC名称

    Args:
        name: IUPAC名称

    Returns:
        SMILES字符串，失败返回None
    """
    if not _java_runtime_available():
        return None

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            from py2opsin import py2opsin

            tmp_fpath = os.path.join(
                tempfile.gettempdir(), f"py2opsin_input_{os.getpid()}.txt"
            )
            smiles = py2opsin(name, output_format="SMILES", tmp_fpath=tmp_fpath)
        except Exception:
            return None

    if not isinstance(smiles, str) or not smiles:
        return None
    if validate_smiles(smiles) is None:
        return None
    return smiles


def resolve_name(name: str) -> str:
    """
    通过多级回退将化合物名称解析为SMILES

    解析顺序：
    1. OPSIN（离线，基于规则 - 系统IUPAC名称）
    2. PubChem直接查询
    3. NCI CIR查询

    Args:
        name: 化合物名称

    Returns:
        SMILES字符串

    Raises:
        ValueError: 无法解析时抛出
    """
    if smiles := _opsin_lookup(name):
        return smiles
    if smiles := _pubchem_lookup(name):
        return smiles
    if smiles := _nci_cir_lookup(name):
        return smiles

    raise ValueError(
        f"无法将 '{name}' 解析为SMILES结构。"
        f"请使用英文/IUPAC名称或直接提供SMILES。"
    )


def resolve(input_str: str) -> tuple[str, Chem.Mol]:
    """
    解析输入字符串为SMILES和RDKit分子对象

    优先尝试SMILES解析，失败则尝试名称解析。

    Args:
        input_str: SMILES字符串或化合物名称

    Returns:
        (smiles, mol) 元组

    Raises:
        ValueError: 无法解析时抛出
    """
    candidate = input_str.strip()
    if " " not in candidate and not _STEREO_PREFIX.match(candidate):
        mol = validate_smiles(candidate)
        if mol is not None:
            return candidate, mol
        if is_smiles(candidate):
            logger.info(
                "看起来像SMILES但解析失败，尝试名称解析: %r",
                input_str,
            )

    smiles = resolve_name(input_str)
    mol = validate_smiles(smiles)
    if mol is None:
        raise ValueError(f"无效的SMILES: {smiles}")
    return smiles, mol
