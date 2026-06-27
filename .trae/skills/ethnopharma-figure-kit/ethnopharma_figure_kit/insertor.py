# -*- coding: utf-8 -*-
"""
正文插入模块

将图片和表格自动插入到 Markdown 正文的对应位置。
"""

import re
from typing import List, Dict


def insert_assets_into_manuscript(
    markdown_text: str,
    figures: List[dict] = None,
    tables: List[dict] = None,
    asset_manager=None,
) -> str:
    """
    将图片和表格插入到正文对应位置

    Args:
        markdown_text: 原始 Markdown 正文
        figures: 图片信息列表
        tables: 表格信息列表
        asset_manager: 素材管理器（可选）

    Returns:
        插入后的 Markdown 文本
    """
    figures = figures or []
    tables = tables or []

    result = markdown_text

    fig_positions = _find_figure_positions(result)
    tbl_positions = _find_table_positions(result)

    all_insertions = []

    for i, fig in enumerate(figures):
        pos_info = fig_positions[i] if i < len(fig_positions) else None
        md = _format_figure_markdown(fig)
        if pos_info:
            all_insertions.append((pos_info["position"], md, "figure"))
        else:
            result += "\n\n" + md

    for i, tbl in enumerate(tables):
        pos_info = tbl_positions[i] if i < len(tbl_positions) else None
        md = _format_table_markdown(tbl, asset_manager)
        if pos_info:
            all_insertions.append((pos_info["position"], md, "table"))
        else:
            result += "\n\n" + md

    all_insertions.sort(key=lambda x: x[0], reverse=True)

    for pos, md, _ in all_insertions:
        result = result[:pos] + md + result[pos:]

    return result


def _find_figure_positions(text: str) -> List[dict]:
    """查找图片插入位置"""
    positions = []

    patterns = [
        r'(如图[0-9一二三四五六七八九十]+所示?)',
        r'(见图[0-9一二三四五六七八九十]+)',
        r'(如图所示?)',
        r'(结构如图)',
        r'(机制见图)',
        r'(\(图[0-9]+\))',
        r'(chemical structure is shown in Figure)',
        r'(as shown in Figure)',
    ]

    for pattern in patterns:
        for match in re.finditer(pattern, text):
            positions.append({
                "position": match.end(),
                "match": match.group(0),
            })

    if not positions:
        para_ends = [m.end() for m in re.finditer(r'化学结构[^\n]*\n\n', text)]
        for pos in para_ends:
            positions.append({"position": pos, "match": ""})

    positions.sort(key=lambda x: x["position"])
    return positions


def _find_table_positions(text: str) -> List[dict]:
    """查找表格插入位置"""
    positions = []

    patterns = [
        r'(如表[0-9一二三四五六七八九十]+所示?)',
        r'(见表[0-9一二三四五六七八九十]+)',
        r'(如表所示?)',
        r'(总结于表)',
        r'(\(表[0-9]+\))',
        r'(summarized in Table)',
        r'(as shown in Table)',
    ]

    for pattern in patterns:
        for match in re.finditer(pattern, text):
            positions.append({
                "position": match.end(),
                "match": match.group(0),
            })

    if not positions:
        para_ends = [m.end() for m in re.finditer(r'化合物[^\n]*\n\n', text)]
        for pos in para_ends[:2]:
            positions.append({"position": pos, "match": ""})

    positions.sort(key=lambda x: x["position"])
    return positions


def _format_figure_markdown(fig_info: dict) -> str:
    """格式化图片 Markdown"""
    caption = fig_info.get("caption", "")
    rel_path = fig_info.get("relative_path", "")
    fig_id = fig_info.get("id", "")

    return (
        f"\n\n<div align=\"center\">\n\n"
        f"![{caption}]({rel_path})\n\n"
        f"*{caption}*\n\n"
        f"</div>\n\n"
    )


def _format_table_markdown(table_info: dict, asset_manager=None) -> str:
    """格式化表格 Markdown"""
    if asset_manager:
        try:
            filepath = Path(table_info["path"])
            return "\n\n" + filepath.read_text(encoding="utf-8") + "\n\n"
        except Exception:
            pass

    title = table_info.get("title", "")
    table_id = table_info.get("id", "")

    return (
        f"\n\n**表 {table_id} {title}**\n\n"
        f"*(表格内容见附件)*\n\n"
    )


from pathlib import Path
