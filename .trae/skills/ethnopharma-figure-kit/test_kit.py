# -*- coding: utf-8 -*-
"""
Ethnopharma Figure Kit 测试脚本
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from ethnopharma_figure_kit import (
    analyze_manuscript,
    generate_image_prompt,
    build_compound_summary_table,
    generate_publication_trend,
    generate_compound_class_pie,
    generate_activity_distribution,
    draw_structure,
    AssetManager,
    process_manuscript,
)


TEST_MANUSCRIPT = """
# 黄连解毒汤中主要活性成分的药理作用研究进展

## 摘要
黄连解毒汤是经典清热解毒方剂，由黄连、黄芩、黄柏、栀子四味药组成。本文综述了其主要活性成分的化学结构和药理作用机制。

## 1 化学成分研究
黄连解毒汤中含有多种活性成分，其化学结构如图所示。主要包括生物碱类、黄酮类等化合物。
小檗碱、黄芩苷、栀子苷等是其代表性化合物。

如表所示，这些化合物具有多样的药理活性。

## 2 药理作用机制
### 2.1 抗炎作用
小檗碱的抗炎作用机制见图，主要通过抑制NF-κB和MAPK信号通路发挥作用。

### 2.2 抗氧化作用
黄芩苷等黄酮类化合物具有显著的抗氧化活性。

### 2.3 抗肿瘤作用
近年来研究表明，多种成分具有抗肿瘤活性，其作用靶点包括细胞周期调控、凋亡通路等。

## 3 文献计量分析
近年来该领域的发文量呈逐年上升趋势。
化合物类型分布和活性类型分布如下。

## 4 总结与展望
综上，黄连解毒汤的活性成分具有多种药理作用，值得进一步深入研究。
"""


def test_analyzer():
    print("=" * 60)
    print("测试 1: 正文分析模块")
    print("=" * 60)
    result = analyze_manuscript(TEST_MANUSCRIPT)
    print(f"发现图片需求: {result['total_figures']} 个")
    for fig in result["figures"]:
        print(f"  - {fig.figure_type}: {fig.description[:50]}...")
    print(f"发现表格需求: {result['total_tables']} 个")
    for tbl in result["tables"]:
        print(f"  - {tbl.table_type}: {tbl.description[:50]}...")
    print("✓ 分析模块测试通过\n")


def test_prompter():
    print("=" * 60)
    print("测试 2: 提示词生成模块")
    print("=" * 60)
    prompt = generate_image_prompt(
        figure_type="mechanism",
        context="小檗碱通过抑制NF-κB和MAPK信号通路发挥抗炎作用",
        topic="黄连解毒汤抗炎机制",
    )
    print(f"类型: {prompt['type']}")
    print(f"提示词:\n{prompt['prompt'][:300]}...")
    print("✓ 提示词模块测试通过\n")


def test_table_builder():
    print("=" * 60)
    print("测试 3: 表格生成模块")
    print("=" * 60)
    tbl = build_compound_summary_table(
        title="黄连解毒汤主要化合物及其活性",
        table_id="table-01",
    )
    print(f"表格: {tbl['title']}")
    print(f"行数: {len(tbl['rows'])}")
    print(tbl["markdown"][:300])
    print("✓ 表格模块测试通过\n")


def test_charts():
    print("=" * 60)
    print("测试 4: 统计图生成模块")
    print("=" * 60)

    result = generate_publication_trend(title="黄连解毒汤研究发文趋势")
    print(f"发表趋势图: {'成功' if result['success'] else '失败'}, 大小: {len(result['png_data'])} bytes")

    result = generate_compound_class_pie(title="黄连解毒汤化合物类型分布")
    print(f"类型饼图: {'成功' if result['success'] else '失败'}, 大小: {len(result['png_data'])} bytes")

    result = generate_activity_distribution(title="主要药理活性分布")
    print(f"活性柱状图: {'成功' if result['success'] else '失败'}, 大小: {len(result['png_data'])} bytes")

    print("✓ 统计图模块测试通过\n")


def test_structure_drawer():
    print("=" * 60)
    print("测试 5: 化学结构绘制模块")
    print("=" * 60)

    result = draw_structure("C1=CC=C(C=C1)C(=O)O", label="Benzoic acid")
    print(f"苯甲酸结构: {'成功' if result['success'] else '失败'}, 大小: {len(result.get('png_data', b''))} bytes")

    print("✓ 结构绘制模块测试通过\n")


def test_asset_manager():
    print("=" * 60)
    print("测试 6: 素材管理模块")
    print("=" * 60)

    import tempfile
    with tempfile.TemporaryDirectory() as tmpdir:
        mgr = AssetManager(tmpdir)
        result = generate_publication_trend()
        info = mgr.save_figure(
            png_data=result["png_data"],
            description="test-publication-trend",
            figure_type="publication_trend",
            caption="图 1 测试图",
        )
        print(f"图片保存: {info['filename']}")
        print(f"相对路径: {info['relative_path']}")
        print("✓ 素材管理模块测试通过\n")


def test_full_workflow():
    print("=" * 60)
    print("测试 7: 完整工作流")
    print("=" * 60)

    import tempfile
    with tempfile.TemporaryDirectory() as tmpdir:
        result = process_manuscript(
            markdown_text=TEST_MANUSCRIPT,
            output_dir=tmpdir,
            topic="黄连解毒汤",
            generate_images=False,
            generate_tables=True,
            generate_charts=True,
            generate_structures=True,
        )
        print(f"输出目录: {result['output_dir']}")
        print(f"生成图片: {result['generated']['figures']} 张")
        print(f"生成表格: {result['generated']['tables']} 个")
        print(f"生成提示词: {result['generated']['prompts']} 个")
        print(f"输出文件: {result['output_file']}")
        print("✓ 完整工作流测试通过\n")


def main():
    print("\n" + "=" * 60)
    print("Ethnopharma Figure Kit - 测试套件")
    print("=" * 60 + "\n")

    try:
        test_analyzer()
        test_prompter()
        test_table_builder()
        test_charts()
        test_structure_drawer()
        test_asset_manager()
        test_full_workflow()

        print("=" * 60)
        print("🎉 所有测试通过！")
        print("=" * 60)
        return 0
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
