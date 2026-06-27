# -*- coding: utf-8 -*-
"""
正文分析模块

自动分析综述论文正文，识别需要配图和表格的位置。
"""

import re
from dataclasses import dataclass, field
from typing import List


FIGURE_PATTERNS = {
    "chemical_structure": [
        r"化学结构", r"结构式", r"分子结构", r"结构如图", r"结构示于图",
        r"化合物.{1,10}的结构", r"主要活性成分", r"代表性化合物",
        r"结构见图", r"结构如下",
    ],
    "reaction_scheme": [
        r"合成路线", r"生物合成途径", r"反应式", r"合成过程",
        r"生物合成路径", r"代谢途径",
    ],
    "mechanism": [
        r"作用机制", r"信号通路", r"作用靶点", r"调控网络",
        r"分子机制", r"作用模式", r"机制见图", r"机制示意",
        r"信号转导", r"通路图",
    ],
    "flowchart": [
        r"研究流程", r"技术路线", r"实验设计", r"研究框架",
        r"研究思路", r"技术路径",
    ],
    "plant_morphology": [
        r"植物形态", r"药材性状", r"基原植物", r"原植物",
        r"植物图", r"药材图",
    ],
    "publication_trend": [
        r"发文量", r"年度分布", r"年发表", r"文献计量",
        r"发表趋势", r"年度趋势",
    ],
    "compound_classification": [
        r"化合物类型", r"结构类型", r"分类统计", r"类型分布",
        r"化学成分分类",
    ],
    "activity_distribution": [
        r"活性类型", r"药理活性分布", r"活性分类",
    ],
}


TABLE_PATTERNS = {
    "compound_summary": [
        r"化合物.{0,5}汇总", r"如表.{1,3}所示", r"总结于表",
        r"化合物及其活性", r"化学成分及其", r"主要化合物",
        r"已分离的化合物", r"分离鉴定",
    ],
    "activity_comparison": [
        r"活性对比", r"活性比较", r"IC50", r"半数抑制",
        r"活性数据", r"药效比较",
    ],
    "literature_summary": [
        r"文献来源", r"研究概况", r"已报道的研究",
        r"研究总结", r"文献汇总",
    ],
}


@dataclass
class FigureRequirement:
    """图片需求"""
    figure_type: str
    description: str
    context: str
    position: int
    section: str = ""
    compound_names: List[str] = field(default_factory=list)


@dataclass
class TableRequirement:
    """表格需求"""
    table_type: str
    description: str
    context: str
    position: int
    section: str = ""


def analyze_manuscript(markdown_text: str) -> dict:
    """
    分析综述论文正文，识别配图和表格需求

    Args:
        markdown_text: Markdown 格式的论文正文

    Returns:
        包含 figures 和 tables 列表的字典
    """
    figures = []
    tables = []

    sections = _split_sections(markdown_text)

    for section_title, section_content, section_start in sections:
        paragraphs = _split_paragraphs(section_content)
        offset = section_start

        for para in paragraphs:
            para_start = offset + section_content.index(para)

            for fig_type, patterns in FIGURE_PATTERNS.items():
                for pattern in patterns:
                    if re.search(pattern, para):
                        compounds = _extract_compound_names(para)
                        figures.append(FigureRequirement(
                            figure_type=fig_type,
                            description=para.strip()[:100],
                            context=para.strip(),
                            position=para_start,
                            section=section_title,
                            compound_names=compounds,
                        ))
                        break

            for tbl_type, patterns in TABLE_PATTERNS.items():
                for pattern in patterns:
                    if re.search(pattern, para):
                        tables.append(TableRequirement(
                            table_type=tbl_type,
                            description=para.strip()[:100],
                            context=para.strip(),
                            position=para_start,
                            section=section_title,
                        ))
                        break

    figures.sort(key=lambda x: x.position)
    tables.sort(key=lambda x: x.position)

    return {
        "figures": figures,
        "tables": tables,
        "total_figures": len(figures),
        "total_tables": len(tables),
    }


def _split_sections(text: str) -> List[tuple]:
    """按章节拆分文本"""
    sections = []
    pattern = r'^(#{1,3})\s+(.+)$'
    matches = list(re.finditer(pattern, text, re.MULTILINE))

    if not matches:
        return [("正文", text, 0)]

    for i, match in enumerate(matches):
        title = match.group(2)
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        content = text[start:end]
        sections.append((title.strip(), content, start))

    return sections


def _split_paragraphs(text: str) -> List[str]:
    """拆分为段落"""
    paragraphs = re.split(r'\n\s*\n', text)
    return [p.strip() for p in paragraphs if p.strip() and not p.strip().startswith('#')]


def _extract_compound_names(text: str) -> List[str]:
    """从文本中提取可能的化合物名称"""
    compounds = []

    patterns = [
        r'([A-Z][a-z]+[-\s]?[a-z]*acid)',
        r'([A-Z][a-z]+in)',
        r'([A-Z][a-z]+ol)',
        r'([A-Z][a-z]+one)',
        r'([αβγδ]-?[A-Z][a-z]+)',
    ]

    for pattern in patterns:
        matches = re.findall(pattern, text)
        compounds.extend(matches)

    common_compounds = [
        "quercetin", "kaempferol", "apigenin", "luteolin",
        "resveratrol", "curcumin", "berberine", "ginsenoside",
        "salvianolic acid", "tanshinone", "artemisinin",
        "epigallocatechin", "EGCG", "rutin", "hesperidin",
    ]
    for comp in common_compounds:
        if re.search(re.escape(comp), text, re.IGNORECASE):
            compounds.append(comp)

    return list(set(compounds))[:5]
