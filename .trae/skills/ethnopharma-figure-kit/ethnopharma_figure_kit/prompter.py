# -*- coding: utf-8 -*-
"""
图片提示词生成模块

为不同类型的图片生成专业的 Image 2 提示词。
针对天然药化/民族药学领域优化。
"""

import re
from typing import List


STYLE_GUIDE = {
    "scientific": {
        "style": "scientific illustration, academic journal style, clean and professional",
        "color": "neutral color palette, black and white with color accents",
        "quality": "high resolution, sharp details, publication quality",
    },
    "mechanism": {
        "style": "biological mechanism diagram, molecular pathway illustration, scientific schematic",
        "color": "color-coded pathways, clear arrows, labeled components",
        "quality": "professional scientific illustration, clear labels, publication-ready",
    },
    "botanical": {
        "style": "botanical illustration, detailed plant drawing, scientific botanical art",
        "color": "natural colors, realistic plant morphology",
        "quality": "high detail, accurate botanical representation",
    },
}


FIGURE_PROMPT_TEMPLATES = {
    "chemical_structure": {
        "type": "rdkit",
        "description": "化学结构图，使用 RDKit 生成",
    },
    "reaction_scheme": {
        "type": "rdkit",
        "description": "反应式/合成路线图，使用 RDKit 生成",
    },
    "mechanism": {
        "type": "image2",
        "template": (
            "{style}\n"
            "主题：{topic}\n"
            "内容：展示{subject}的作用机制，包括：{components}\n"
            "要求：\n"
            "- 清晰的分子/细胞/信号通路示意图\n"
            "- 用箭头表示作用方向和调控关系\n"
            "- 关键蛋白/基因用英文缩写标注\n"
            "- 上下行调控用不同颜色区分（上调红色，下调绿色）\n"
            "- 专业的学术期刊风格\n"
            "画面风格：{quality}"
        ),
        "style_key": "mechanism",
    },
    "flowchart": {
        "type": "image2",
        "template": (
            "{style}\n"
            "主题：{topic}\n"
            "内容：展示研究技术路线和实验设计流程图\n"
            "要求：\n"
            "- 清晰的流程图，从左到右或从上到下\n"
            "- 用方框表示关键步骤\n"
            "- 用箭头表示流程方向\n"
            "- 包含：文献检索→筛选→提取→分析的主要环节\n"
            "- 简洁专业的学术风格\n"
            "画面风格：{quality}"
        ),
        "style_key": "scientific",
    },
    "plant_morphology": {
        "type": "image2",
        "template": (
            "{style}\n"
            "主题：{topic}\n"
            "内容：展示{plant_name}的植物形态\n"
            "要求：\n"
            "- 完整植株图，包括根、茎、叶、花/果实\n"
            "- 科学准确的植物形态\n"
            "- 白底背景，适合学术出版\n"
            "- 标注主要部位（根、茎、叶、花）\n"
            "画面风格：{quality}"
        ),
        "style_key": "botanical",
    },
    "publication_trend": {
        "type": "matplotlib",
        "description": "文献发表趋势图，使用 matplotlib 生成折线图",
    },
    "compound_classification": {
        "type": "matplotlib",
        "description": "化合物类型分布饼图，使用 matplotlib 生成",
    },
    "activity_distribution": {
        "type": "matplotlib",
        "description": "药理活性分布柱状图，使用 matplotlib 生成",
    },
}


def generate_image_prompt(
    figure_type: str,
    context: str = "",
    topic: str = "",
    compound_names: List[str] = None,
) -> dict:
    """
    生成图片提示词

    Args:
        figure_type: 图片类型
        context: 上下文文本
        topic: 论文主题
        compound_names: 化合物名称列表

    Returns:
        包含 type 和 prompt/content 的字典
    """
    template = FIGURE_PROMPT_TEMPLATES.get(figure_type)
    if not template:
        return {"type": "image2", "prompt": _generic_prompt(context, topic)}

    if template["type"] == "rdkit":
        return {
            "type": "rdkit",
            "figure_type": figure_type,
            "compound_names": compound_names or [],
            "description": template["description"],
        }

    if template["type"] == "matplotlib":
        return {
            "type": "matplotlib",
            "figure_type": figure_type,
            "description": template["description"],
        }

    style = STYLE_GUIDE.get(template["style_key"], STYLE_GUIDE["scientific"])

    subject = _extract_subject(context) or topic or "天然药物"
    components = _extract_components(context)

    plant_name = ""
    if figure_type == "plant_morphology":
        plant_name = _extract_plant_name(context) or topic or "药用植物"

    prompt = template["template"].format(
        style=style["style"],
        topic=topic or "民族药学研究",
        subject=subject,
        components=components,
        plant_name=plant_name,
        quality=style["quality"],
    )

    return {
        "type": "image2",
        "figure_type": figure_type,
        "prompt": prompt,
        "style": style,
    }


def generate_all_prompts(
    figures: list,
    topic: str = "",
) -> List[dict]:
    """批量生成所有图片的提示词"""
    prompts = []
    for i, fig in enumerate(figures, 1):
        prompt = generate_image_prompt(
            figure_type=fig.figure_type,
            context=fig.context,
            topic=topic,
            compound_names=fig.compound_names,
        )
        prompt["figure_id"] = f"fig-{i:02d}"
        prompt["section"] = fig.section
        prompts.append(prompt)
    return prompts


def _generic_prompt(context: str, topic: str) -> str:
    """通用提示词"""
    return (
        f"scientific illustration, academic journal style\n"
        f"主题：{topic or '民族药学研究'}\n"
        f"相关内容：{context[:100]}\n"
        f"要求：专业、清晰、适合学术出版\n"
        f"high resolution, publication quality"
    )


def _extract_subject(context: str) -> str:
    """从上下文中提取主题"""
    patterns = [
        r'([A-Za-z\s]+)的作用机制',
        r'([A-Za-z\u4e00-\u9fa5\s]+)通过',
        r'([A-Za-z\u4e00-\u9fa5\s]+)调控',
    ]
    for pattern in patterns:
        match = re.search(pattern, context)
        if match:
            return match.group(1).strip()
    return ""


def _extract_components(context: str) -> str:
    """提取机制图的组成部分"""
    components = []

    keywords = {
        "NF-κB": "NF-κB pathway",
        "MAPK": "MAPK signaling",
        "PI3K/Akt": "PI3K/Akt pathway",
        "Nrf2": "Nrf2 pathway",
        "凋亡": "apoptosis pathway",
        "炎症": "inflammatory response",
        "氧化应激": "oxidative stress",
        "细胞周期": "cell cycle regulation",
    }

    for cn, en in keywords.items():
        if cn in context:
            components.append(en)

    if not components:
        components = [
            "target molecules",
            "signaling pathways",
            "cellular responses",
            "therapeutic effects",
        ]

    return ", ".join(components[:5])


def _extract_plant_name(context: str) -> str:
    """提取植物名称"""
    latin_pattern = r'([A-Z][a-z]+\s[a-z]+)'
    match = re.search(latin_pattern, context)
    if match:
        return match.group(1)
    return ""
