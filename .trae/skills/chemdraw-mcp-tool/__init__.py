# -*- coding: utf-8 -*-
"""
ChemDraw MCP Tool - TRAE/Codex Skill

基于RDKit的化学结构绘制工具，提供分子结构、反应式、光谱图、3D结构等生成功能。
"""

from .chemdraw_mcp_skill import (
    generate_molecule,
    generate_reaction,
    batch_generate,
    generate_spectrum,
    generate_3d,
    compare_molecules,
    calculate_properties,
    calculate_lipinski,
    lookup_properties,
    set_config,
    get_config,
    check_dependencies,
)

__version__ = "1.0.0"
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
