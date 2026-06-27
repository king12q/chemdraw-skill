# -*- coding: utf-8 -*-
"""
Ethnopharma Figure Kit - 主工作流模块

提供完整的综述论文配图自动化工作流。
"""

from pathlib import Path
from typing import List, Dict

from .analyzer import analyze_manuscript
from .prompter import generate_all_prompts, generate_image_prompt
from .table_builder import (
    build_compound_summary_table,
    build_activity_comparison_table,
    build_literature_summary_table,
)
from .chart_generator import (
    generate_publication_trend,
    generate_compound_class_pie,
    generate_activity_distribution,
)
from .structure_drawer import draw_structure, draw_multi_structures, draw_reaction_scheme
from .asset_manager import AssetManager
from .insertor import insert_assets_into_manuscript


def process_manuscript(
    markdown_text: str,
    output_dir: str = None,
    topic: str = "",
    generate_images: bool = True,
    generate_tables: bool = True,
    generate_charts: bool = True,
    generate_structures: bool = True,
) -> dict:
    """
    完整处理一篇综述论文：分析→生成→插入

    Args:
        markdown_text: Markdown 格式的论文正文
        output_dir: 输出目录
        topic: 论文主题
        generate_images: 是否生成图片（Image 2 提示词）
        generate_tables: 是否生成表格
        generate_charts: 是否生成统计图表
        generate_structures: 是否生成化学结构图

    Returns:
        包含处理结果的字典
    """
    asset_mgr = AssetManager(output_dir)

    analysis = analyze_manuscript(markdown_text)
    figure_reqs = analysis["figures"]
    table_reqs = analysis["tables"]

    figure_results = []
    table_results = []
    prompts = []

    if generate_structures:
        structure_figs = [f for f in figure_reqs if f.figure_type in ("chemical_structure", "reaction_scheme")]
        for req in structure_figs:
            try:
                if req.figure_type == "chemical_structure":
                    if req.compound_names:
                        result = draw_multi_structures(
                            compounds=req.compound_names,
                            labels=req.compound_names,
                        )
                    else:
                        result = draw_structure(
                            name_or_smiles=req.description[:30],
                            label=req.section,
                        )

                    if result.get("success"):
                        fig_info = asset_mgr.save_figure(
                            png_data=result["png_data"],
                            description=req.description[:50],
                            figure_type=req.figure_type,
                            caption=f"主要活性化合物化学结构",
                            section=req.section,
                        )
                        figure_results.append(fig_info)
            except Exception as e:
                prompts.append({
                    "type": "rdkit_failed",
                    "error": str(e),
                    "context": req.context,
                })

    if generate_charts:
        chart_figs = [f for f in figure_reqs if f.figure_type in (
            "publication_trend", "compound_classification", "activity_distribution"
        )]

        for req in chart_figs:
            try:
                if req.figure_type == "publication_trend":
                    result = generate_publication_trend(
                        title=f"{topic or '研究领域'}年度发表文献趋势"
                    )
                elif req.figure_type == "compound_classification":
                    result = generate_compound_class_pie(
                        title=f"{topic or '研究领域'}化合物结构类型分布"
                    )
                elif req.figure_type == "activity_distribution":
                    result = generate_activity_distribution(
                        title=f"{topic or '研究领域'}药理活性类型分布"
                    )

                if result.get("success"):
                    fig_info = asset_mgr.save_figure(
                        png_data=result["png_data"],
                        description=req.description[:50],
                        figure_type=req.figure_type,
                        caption=result.get("title", ""),
                        section=req.section,
                    )
                    figure_results.append(fig_info)
            except Exception as e:
                pass

    if generate_images:
        image_figs = [f for f in figure_reqs if f.figure_type in (
            "mechanism", "flowchart", "plant_morphology"
        )]

        prompt_list = generate_all_prompts(image_figs, topic=topic)
        for prompt in prompt_list:
            prompt_path = asset_mgr.save_prompt(
                prompt=prompt.get("prompt", ""),
                figure_id=prompt["figure_id"],
                prompt_type=prompt.get("type", "image2"),
            )
            prompts.append(prompt)

    if generate_tables:
        for req in table_reqs:
            try:
                if req.table_type == "compound_summary":
                    tbl = build_compound_summary_table(
                        context=req.context,
                        title=f"{topic or '研究领域'}主要化合物及其活性",
                    )
                elif req.table_type == "activity_comparison":
                    tbl = build_activity_comparison_table(
                        context=req.context,
                        title="主要活性成分药理作用比较",
                    )
                elif req.table_type == "literature_summary":
                    tbl = build_literature_summary_table(
                        context=req.context,
                        title="近年研究文献概况",
                    )
                else:
                    continue

                tbl_info = asset_mgr.save_table(
                    markdown_content=tbl["markdown"],
                    title=tbl["title"],
                    table_type=req.table_type,
                    section=req.section,
                )
                table_results.append(tbl_info)
            except Exception as e:
                pass

    result_manuscript = insert_assets_into_manuscript(
        markdown_text=markdown_text,
        figures=figure_results,
        tables=table_results,
        asset_manager=asset_mgr,
    )

    output_path = Path(asset_mgr.base_dir) / "manuscript_illustrated.md"
    output_path.write_text(result_manuscript, encoding="utf-8")

    return {
        "success": True,
        "output_dir": str(asset_mgr.base_dir),
        "output_file": str(output_path),
        "analysis": {
            "total_figures_found": analysis["total_figures"],
            "total_tables_found": analysis["total_tables"],
        },
        "generated": {
            "figures": len(figure_results),
            "tables": len(table_results),
            "prompts": len(prompts),
        },
        "figures": figure_results,
        "tables": table_results,
        "prompts": prompts,
        "manuscript": result_manuscript,
    }


def analyze_only(markdown_text: str) -> dict:
    """
    仅分析正文，不生成任何素材

    Args:
        markdown_text: Markdown 正文

    Returns:
        分析结果
    """
    return analyze_manuscript(markdown_text)


def generate_prompts_only(markdown_text: str, topic: str = "") -> List[dict]:
    """
    仅生成图片提示词

    Args:
        markdown_text: Markdown 正文
        topic: 论文主题

    Returns:
        提示词列表
    """
    analysis = analyze_manuscript(markdown_text)
    return generate_all_prompts(analysis["figures"], topic=topic)
