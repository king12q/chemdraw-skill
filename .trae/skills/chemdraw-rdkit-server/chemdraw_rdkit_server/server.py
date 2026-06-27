# -*- coding: utf-8 -*-
"""
ChemDraw RDKit Server - MCP Server

基于 RDKit 的化学结构绘制 MCP 服务器，支持 Claude/TRAE/Codex。
通过 MCP 协议通信，提供分子结构、反应式、光谱图、3D 构象等工具。
"""

import os
import re
import logging
from pathlib import Path
from typing import Optional

from mcp.server.fastmcp import FastMCP

logger = logging.getLogger(__name__)

mcp = FastMCP("chemdraw-rdkit-server")

OUTPUT_DIR = Path.home() / "ChemDraw-RDKit-Output" / "molecules"
REACTION_DIR = Path.home() / "ChemDraw-RDKit-Output" / "reactions"
SPECTRUM_DIR = Path.home() / "ChemDraw-RDKit-Output" / "spectra"
THREED_DIR = Path.home() / "ChemDraw-RDKit-Output" / "3d"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
REACTION_DIR.mkdir(parents=True, exist_ok=True)
SPECTRUM_DIR.mkdir(parents=True, exist_ok=True)
THREED_DIR.mkdir(parents=True, exist_ok=True)

DEFAULT_FORMATS = ["png", "svg"]


def _slugify(text: str) -> str:
    """将文本转换为安全的文件名"""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    return text or "molecule"


def _normalize_formats(formats: list[str] | None) -> list[str]:
    """标准化格式列表"""
    valid = ["png", "svg"]
    fmts = [f.lower().strip() for f in (formats or DEFAULT_FORMATS)]
    return [f for f in fmts if f in valid]


def _resolve_input(input_str: str):
    """解析输入为 SMILES 和分子对象"""
    from rdkit import Chem

    mol = Chem.MolFromSmiles(input_str.strip())
    if mol is not None:
        return input_str.strip(), mol

    from chemdraw_rdkit_server.resolver import resolve
    return resolve(input_str)


@mcp.tool()
def generate_molecule(
    name_or_smiles: str,
    label: str = "",
    formats: list[str] | None = None,
    annotate_stereo: bool = False,
) -> dict:
    """
    Generate a 2D molecular structure drawing from a name or SMILES string.

    Creates high-quality 2D structure images (PNG/SVG) from compound names
    or SMILES strings using RDKit. Works fully offline without ChemDraw.

    Args:
        name_or_smiles: English/IUPAC compound name or SMILES string.
            IMPORTANT: Use English names, not localized names.
        label: Optional display name shown below the structure.
        formats: Output formats, "png" and/or "svg" (default: both).
        annotate_stereo: Set True to print R/S, E/Z stereo descriptors.

    Returns:
        Dictionary with SVG preview, properties, and file paths.
    """
    from chemdraw_rdkit_server.generator import generate_2d
    from chemdraw_rdkit_server.image_export import (
        render_molecule_png,
        render_molecule_svg,
    )
    from chemdraw_rdkit_server.resolver import resolve

    fmts = _normalize_formats(formats)
    smiles, mol = resolve(name_or_smiles)
    mol = generate_2d(mol)

    display_name = label or name_or_smiles
    slug = _slugify(display_name)

    artifacts = {}
    if "png" in fmts:
        artifacts["png"] = render_molecule_png(
            mol, legend=display_name, annotate_stereo=annotate_stereo
        )
    if "svg" in fmts:
        artifacts["svg"] = render_molecule_svg(
            mol, legend=display_name, annotate_stereo=annotate_stereo
        )

    files = _write_files(OUTPUT_DIR / slug, artifacts)

    properties = _get_properties(smiles)

    return {
        "success": True,
        "name": display_name,
        "smiles": smiles,
        "properties": properties,
        "files": files,
    }


@mcp.tool()
def generate_reaction(
    reactants: list[str],
    products: list[str],
    conditions: str = "",
    name: str = "reaction",
    formats: list[str] | None = None,
) -> dict:
    """
    Generate a reaction scheme from reactants and products.

    Draws a reaction equation with reactants, products, and conditions
    displayed above the arrow.

    Args:
        reactants: List of reactant names or SMILES.
        products: List of product names or SMILES.
        conditions: Reaction conditions (e.g., "H2SO4, reflux").
        name: Reaction name for the output file.
        formats: Output formats, "png" and/or "svg".

    Returns:
        Dictionary with SVG preview and file paths.
    """
    from chemdraw_rdkit_server.generator import generate_2d
    from chemdraw_rdkit_server.resolver import resolve
    from chemdraw_rdkit_server.image_export import (
        render_reaction_png,
        render_reaction_svg,
    )

    fmts = _normalize_formats(formats)

    reactant_mols = []
    for r in reactants:
        _, mol = resolve(r)
        reactant_mols.append(generate_2d(mol))

    product_mols = []
    for p in products:
        _, mol = resolve(p)
        product_mols.append(generate_2d(mol))

    slug = _slugify(name)
    artifacts = {}

    if "png" in fmts:
        artifacts["png"] = render_reaction_png(
            reactant_mols, product_mols, conditions=conditions
        )
    if "svg" in fmts:
        artifacts["svg"] = render_reaction_svg(
            reactant_mols, product_mols, conditions=conditions
        )

    files = _write_files(REACTION_DIR / slug, artifacts)

    return {
        "success": True,
        "name": name,
        "conditions": conditions,
        "reactants": reactants,
        "products": products,
        "files": files,
    }


@mcp.tool()
def batch_generate_molecules(
    molecules: list[str],
    formats: list[str] | None = None,
) -> dict:
    """
    Batch generate multiple molecular structures.

    Args:
        molecules: List of compound names or SMILES strings.
        formats: Output formats, "png" and/or "svg".

    Returns:
        Dictionary with success/failed counts and results.
    """
    from chemdraw_rdkit_server.generator import generate_2d
    from chemdraw_rdkit_server.resolver import resolve
    from chemdraw_rdkit_server.image_export import (
        render_molecule_png,
        render_molecule_svg,
    )

    fmts = _normalize_formats(formats)
    results = []
    failed = []

    for mol_input in molecules:
        try:
            smiles, mol = resolve(mol_input)
            mol = generate_2d(mol)
            slug = _slugify(mol_input)

            artifacts = {}
            if "png" in fmts:
                artifacts["png"] = render_molecule_png(mol)
            if "svg" in fmts:
                artifacts["svg"] = render_molecule_svg(mol)

            files = _write_files(OUTPUT_DIR / slug, artifacts)
            results.append({
                "input": mol_input,
                "smiles": smiles,
                "files": files,
            })
        except Exception as e:
            failed.append({"input": mol_input, "error": str(e)})

    return {
        "success": len(failed) == 0,
        "total": len(molecules),
        "succeeded": len(results),
        "failed_count": len(failed),
        "results": results,
        "failed": failed,
    }


@mcp.tool()
def generate_spectrum(
    spectrum_type: str,
    peaks: list[dict],
    title: str = "",
    formats: list[str] | None = None,
) -> dict:
    """
    Draw a schematic spectrum from a peak list.

    Supports: ir, nir, raman, uv_vis, fluorescence, ord, cd, nmr_1h, nmr_13c, ms.

    Args:
        spectrum_type: One of ir, nir, raman, uv_vis, fluorescence, ord, cd, nmr_1h, nmr_13c, ms.
        peaks: Peak list, each with position, intensity (optional), width (optional), label (optional).
        title: Display title for the spectrum.
        formats: Output formats, "png" and/or "svg".

    Returns:
        Dictionary with SVG preview and file paths.
    """
    from chemdraw_rdkit_server.spectrum import render_spectrum_png, render_spectrum_svg

    fmts = _normalize_formats(formats)
    slug = _slugify(title or spectrum_type)
    artifacts = {}

    if "png" in fmts:
        artifacts["png"] = render_spectrum_png(spectrum_type, peaks, title=title)
    if "svg" in fmts:
        artifacts["svg"] = render_spectrum_svg(spectrum_type, peaks, title=title)

    files = _write_files(SPECTRUM_DIR / slug, artifacts)

    return {
        "success": True,
        "spectrum_type": spectrum_type,
        "name": title,
        "peaks_count": len(peaks),
        "files": files,
    }


@mcp.tool()
def generate_3d_structure(
    name_or_smiles: str,
    name: str = "",
    optimize: bool = True,
) -> dict:
    """
    Generate a 3D molecular conformer using ETKDG algorithm.

    Args:
        name_or_smiles: Compound name or SMILES.
        name: Display name.
        optimize: Whether to perform molecular mechanics optimization.

    Returns:
        Dictionary with atom/bond data and SDF file path.
    """
    from chemdraw_rdkit_server.resolver import resolve
    from chemdraw_rdkit_server.threed import (
        generate_3d_conformer,
        get_3d_atom_data,
        get_3d_bond_data,
        export_sdf,
    )

    smiles, mol = resolve(name_or_smiles)
    mol_3d = generate_3d_conformer(mol, optimize=optimize)

    display_name = name or name_or_smiles
    slug = _slugify(display_name)
    sdf_path = THREED_DIR / f"{slug}.sdf"
    export_sdf(mol_3d, str(sdf_path))

    return {
        "success": True,
        "name": display_name,
        "smiles": smiles,
        "atoms": get_3d_atom_data(mol_3d),
        "bonds": get_3d_bond_data(mol_3d),
        "sdf_path": str(sdf_path),
        "optimized": optimize,
    }


@mcp.tool()
def compare_molecules(
    molecules: list[str],
    labels: list[str] | None = None,
    formats: list[str] | None = None,
    name: str = "comparison",
) -> dict:
    """
    Compare multiple molecular structures side by side, highlighting differences.

    Shows 2-4 molecules with Maximum Common Substructure (MCS) highlighted neutrally
    and differences highlighted.

    Args:
        molecules: List of 2-4 compound names or SMILES.
        labels: Optional display labels for each molecule.
        formats: Output formats, "png" and/or "svg".
        name: Comparison name for output file.

    Returns:
        Dictionary with SVG preview and file paths.
    """
    from chemdraw_rdkit_server.generator import generate_2d
    from chemdraw_rdkit_server.resolver import resolve
    from chemdraw_rdkit_server.image_export import (
        render_comparison_png,
        render_comparison_svg,
    )

    if len(molecules) < 2 or len(molecules) > 4:
        return {"success": False, "error": "Need 2-4 molecules to compare"}

    fmts = _normalize_formats(formats)
    mols = []
    for m in molecules:
        _, mol = resolve(m)
        mols.append(generate_2d(mol))

    slug = _slugify(name)
    artifacts = {}

    if "png" in fmts:
        artifacts["png"] = render_comparison_png(mols, labels=labels)
    if "svg" in fmts:
        artifacts["svg"] = render_comparison_svg(mols, labels=labels)

    files = _write_files(OUTPUT_DIR / slug, artifacts)

    return {
        "success": True,
        "name": name,
        "molecules": molecules,
        "files": files,
    }


@mcp.tool()
def calculate_properties(
    smiles: str,
) -> dict:
    """
    Calculate molecular physicochemical properties.

    Args:
        smiles: SMILES string.

    Returns:
        Dictionary with properties: formula, MW, logP, TPSA, HBD, HBA, etc.
    """
    return _get_properties(smiles)


@mcp.tool()
def calculate_lipinski(
    smiles: str,
) -> dict:
    """
    Calculate Lipinski's Rule of Five drug-likeness.

    Args:
        smiles: SMILES string.

    Returns:
        Dictionary with MW, logP, HBD, HBA, violations count, and pass/fail.
    """
    from rdkit import Chem
    from rdkit.Chem import Descriptors

    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return {"success": False, "error": "Invalid SMILES"}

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
        "success": True,
        "molecular_weight": round(mw, 2),
        "logP": round(logp, 2),
        "h_bond_donors": hbd,
        "h_bond_acceptors": hba,
        "violations": violations,
        "passes": violations == 0,
    }


@mcp.tool()
def lookup_properties(
    name_or_smiles: str,
) -> dict:
    """
    Query compound properties from PubChem database.

    Args:
        name_or_smiles: Compound name or SMILES.

    Returns:
        Dictionary with PubChem properties, CAS number, and synonyms.
    """
    from chemdraw_rdkit_server.databases import pubchem_properties, pubchem_synonyms

    props = pubchem_properties(name_or_smiles) or {}
    cas, synonyms = pubchem_synonyms(name_or_smiles)

    return {
        "success": bool(props),
        "properties": props,
        "cas": cas,
        "synonyms": synonyms[:10] if synonyms else [],
    }


def _write_files(base: Path, artifacts: dict) -> dict:
    """将图像写入文件"""
    written = {}
    for fmt, content in artifacts.items():
        path = base.with_suffix(f".{fmt}")
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")
        written[fmt] = str(path)
    return written


def _get_properties(smiles: str) -> dict:
    """获取分子性质"""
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
        "num_rings": rdMolDescriptors.CalcNumRings(mol),
    }


def main():
    """MCP Server 入口点"""
    import sys
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        stream=sys.stderr,
    )
    mcp.run()


if __name__ == "__main__":
    main()
