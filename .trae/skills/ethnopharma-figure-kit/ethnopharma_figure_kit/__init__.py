# -*- coding: utf-8 -*-
"""
Ethnopharma Figure Kit - 民族药学综述论文配图助手
"""

__version__ = "1.0.0"

from .analyzer import analyze_manuscript, FigureRequirement, TableRequirement
from .prompter import generate_image_prompt, generate_all_prompts
from .table_builder import build_compound_summary_table, build_activity_comparison_table, build_literature_summary_table
from .chart_generator import (
    generate_publication_trend,
    generate_compound_class_pie,
    generate_activity_distribution,
)
from .structure_drawer import draw_structure, draw_reaction_scheme, draw_multi_structures
from .asset_manager import AssetManager
from .insertor import insert_assets_into_manuscript
from .workflow import process_manuscript, analyze_only, generate_prompts_only
