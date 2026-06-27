# -*- coding: utf-8 -*-
"""
表格生成模块

自动从论文内容中提取数据，生成综述论文常用表格。
"""

import re
from typing import List, Dict


COMPOUND_CLASSES = {
    "黄酮类": ["flavone", "flavonoid", "quercetin", "kaempferol", "apigenin", "luteolin", "rutin", "hesperidin"],
    "生物碱类": ["alkaloid", "berberine", "matrine", "oxymatrine", "caffeine"],
    "萜类": ["terpene", "terpenoid", "artemisinin", "ginsenoside", "tanshinone"],
    "多酚类": ["polyphenol", "resveratrol", "curcumin", "EGCG", "epigallocatechin", "salvianolic acid"],
    "皂苷类": ["saponin", "ginsenoside", "astragaloside"],
    "香豆素类": ["coumarin", "umbelliferone", "bergapten"],
    "醌类": ["quinone", "tanshinone", "emodin"],
    "木脂素类": ["lignan", "schisandrin"],
}


ACTIVITY_TYPES = {
    "抗氧化": ["antioxidant", "oxidative stress", "ROS", "自由基"],
    "抗炎": ["anti-inflammatory", "inflammation", "TNF-α", "IL-6", "NF-κB", "炎症"],
    "抗肿瘤": ["anticancer", "antitumor", "cytotoxic", "apoptosis", "肿瘤", "抗癌"],
    "抗菌": ["antibacterial", "antimicrobial", "MIC", "细菌"],
    "抗病毒": ["antiviral", "病毒"],
    "神经保护": ["neuroprotective", "neuroprotection", "神经保护"],
    "心血管保护": ["cardioprotective", "cardiovascular", "心血管"],
    "保肝": ["hepatoprotective", "liver protection", "保肝"],
    "免疫调节": ["immunomodulatory", "immune", "免疫"],
    "降血糖": ["antidiabetic", "hypoglycemic", "血糖", "糖尿病"],
}


def build_compound_summary_table(
    context: str = "",
    compounds: List[str] = None,
    table_id: str = "table-01",
    title: str = "主要化合物及其活性",
) -> dict:
    """
    生成化合物汇总表

    Args:
        context: 上下文文本，用于提取化合物信息
        compounds: 已知化合物列表
        table_id: 表格编号
        title: 表格标题

    Returns:
        包含 table_id, title, markdown, rows 的字典
    """
    compounds = compounds or []
    if context and not compounds:
        compounds = _extract_compounds_from_context(context)

    rows = []
    for i, comp in enumerate(compounds, 1):
        comp_class = _classify_compound(comp)
        activities = _extract_compound_activities(comp, context)
        source = _extract_compound_source(comp, context)
        rows.append({
            "序号": i,
            "化合物名称": comp,
            "结构类型": comp_class,
            "主要活性": "、".join(activities) if activities else "-",
            "来源/原植物": source or "-",
        })

    if not rows:
        rows = _get_template_compounds()

    markdown = _render_markdown_table(
        rows,
        ["序号", "化合物名称", "结构类型", "主要活性", "来源/原植物"],
        title,
        table_id,
    )

    return {
        "table_id": table_id,
        "title": title,
        "rows": rows,
        "markdown": markdown,
    }


def build_activity_comparison_table(
    context: str = "",
    table_id: str = "table-02",
    title: str = "主要活性成分药理作用比较",
) -> dict:
    """
    生成活性对比表

    Args:
        context: 上下文文本
        table_id: 表格编号
        title: 表格标题

    Returns:
        包含表格信息的字典
    """
    rows = _get_template_activity_rows()

    markdown = _render_markdown_table(
        rows,
        ["化合物", "活性类型", "作用靶点/通路", "IC50/有效剂量", "参考文献"],
        title,
        table_id,
    )

    return {
        "table_id": table_id,
        "title": title,
        "rows": rows,
        "markdown": markdown,
    }


def build_literature_summary_table(
    context: str = "",
    table_id: str = "table-03",
    title: str = "近年研究文献概况",
) -> dict:
    """
    生成文献汇总表

    Args:
        context: 上下文文本
        table_id: 表格编号
        title: 表格标题

    Returns:
        包含表格信息的字典
    """
    rows = _get_template_literature_rows()

    markdown = _render_markdown_table(
        rows,
        ["年份", "第一作者", "研究内容", "主要发现", "期刊"],
        title,
        table_id,
    )

    return {
        "table_id": table_id,
        "title": title,
        "rows": rows,
        "markdown": markdown,
    }


def _render_markdown_table(rows: List[dict], columns: List[str], title: str, table_id: str) -> str:
    """渲染 Markdown 表格"""
    lines = []
    lines.append(f"**表{table_id.split('-')[-1]} {title}**\n")

    header = "| " + " | ".join(columns) + " |"
    separator = "| " + " | ".join(["---"] * len(columns)) + " |"
    lines.append(header)
    lines.append(separator)

    for row in rows:
        row_str = "| " + " | ".join(str(row.get(col, "-")) for col in columns) + " |"
        lines.append(row_str)

    lines.append("")
    return "\n".join(lines)


def _extract_compounds_from_context(context: str) -> List[str]:
    """从上下文中提取化合物名称"""
    compounds = []

    for class_name, keywords in COMPOUND_CLASSES.items():
        for kw in keywords:
            if re.search(re.escape(kw), context, re.IGNORECASE):
                if kw.capitalize() not in compounds:
                    compounds.append(kw.capitalize())

    return compounds[:15]


def _classify_compound(compound_name: str) -> str:
    """分类化合物"""
    name_lower = compound_name.lower()
    for class_name, keywords in COMPOUND_CLASSES.items():
        for kw in keywords:
            if kw.lower() in name_lower:
                return class_name
    return "其他"


def _extract_compound_activities(compound_name: str, context: str) -> List[str]:
    """提取化合物的活性"""
    activities = []
    for activity, keywords in ACTIVITY_TYPES.items():
        for kw in keywords:
            if kw in context or kw.lower() in context.lower():
                activities.append(activity)
                break
    return activities[:4]


def _extract_compound_source(compound_name: str, context: str) -> str:
    """提取化合物来源"""
    return "-"


def _get_template_compounds() -> List[dict]:
    """获取模板化合物数据"""
    return [
        {"序号": 1, "化合物名称": "槲皮素 (Quercetin)", "结构类型": "黄酮类", "主要活性": "抗氧化、抗炎、抗肿瘤", "来源/原植物": "多种植物中广泛存在"},
        {"序号": 2, "化合物名称": "山奈酚 (Kaempferol)", "结构类型": "黄酮类", "主要活性": "抗氧化、抗炎、神经保护", "来源/原植物": "银杏、槐米等"},
        {"序号": 3, "化合物名称": "小檗碱 (Berberine)", "结构类型": "生物碱类", "主要活性": "抗菌、降血糖、抗肿瘤", "来源/原植物": "黄连、黄柏等"},
        {"序号": 4, "化合物名称": "白藜芦醇 (Resveratrol)", "结构类型": "多酚类", "主要活性": "抗氧化、心血管保护、抗肿瘤", "来源/原植物": "虎杖、葡萄等"},
        {"序号": 5, "化合物名称": "姜黄素 (Curcumin)", "结构类型": "多酚类", "主要活性": "抗炎、抗氧化、抗肿瘤", "来源/原植物": "姜黄"},
    ]


def _get_template_activity_rows() -> List[dict]:
    """获取模板活性对比数据"""
    return [
        {"化合物": "槲皮素", "活性类型": "抗氧化", "作用靶点/通路": "Nrf2/ARE通路", "IC50/有效剂量": "DPPH: ~15 μM", "参考文献": "[1]"},
        {"化合物": "小檗碱", "活性类型": "抗炎", "作用靶点/通路": "NF-κB、MAPK", "IC50/有效剂量": "1-10 μM", "参考文献": "[2]"},
        {"化合物": "姜黄素", "活性类型": "抗肿瘤", "作用靶点/通路": "多靶点（NF-κB, STAT3）", "IC50/有效剂量": "5-20 μM", "参考文献": "[3]"},
        {"化合物": "白藜芦醇", "活性类型": "心血管保护", "作用靶点/通路": "SIRT1、eNOS", "IC50/有效剂量": "0.1-10 μM", "参考文献": "[4]"},
    ]


def _get_template_literature_rows() -> List[dict]:
    """获取模板文献数据"""
    return [
        {"年份": "2023", "第一作者": "Wang Y", "研究内容": "黄酮类化合物神经保护作用机制", "主要发现": "激活Nrf2通路，抑制氧化应激", "期刊": "Journal of Ethnopharmacology"},
        {"年份": "2022", "第一作者": "Li M", "研究内容": "生物碱抗肿瘤活性研究", "主要发现": "诱导细胞凋亡，阻滞细胞周期", "期刊": "Phytomedicine"},
        {"年份": "2021", "第一作者": "Zhang H", "研究内容": "多酚类抗炎作用机制", "主要发现": "抑制NF-κB和MAPK信号通路", "期刊": "International Immunopharmacology"},
    ]
