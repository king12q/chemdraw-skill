# -*- coding: utf-8 -*-
"""
素材管理模块

负责图片、表格等素材的保存、命名、目录管理。
"""

import re
import json
from pathlib import Path
from typing import Dict, List


class AssetManager:
    """素材管理器"""

    def __init__(self, base_dir: str | Path = None):
        """
        初始化素材管理器

        Args:
            base_dir: 基础目录，默认为当前目录下的 manuscript
        """
        if base_dir is None:
            base_dir = Path.cwd() / "manuscript"
        self.base_dir = Path(base_dir)
        self.figures_dir = self.base_dir / "figures"
        self.tables_dir = self.base_dir / "tables"
        self.prompts_dir = self.base_dir / "assets" / "prompts"

        self._ensure_dirs()
        self._figure_counter = 0
        self._table_counter = 0
        self._index = {"figures": [], "tables": []}

    def _ensure_dirs(self):
        """确保目录存在"""
        self.figures_dir.mkdir(parents=True, exist_ok=True)
        self.tables_dir.mkdir(parents=True, exist_ok=True)
        self.prompts_dir.mkdir(parents=True, exist_ok=True)

    def save_figure(
        self,
        png_data: bytes,
        description: str = "",
        figure_type: str = "generic",
        caption: str = "",
        section: str = "",
    ) -> dict:
        """
        保存图片素材

        Args:
            png_data: PNG 二进制数据
            description: 描述
            figure_type: 图片类型
            caption: 图注
            section: 所属章节

        Returns:
            包含文件路径和信息的字典
        """
        self._figure_counter += 1
        fig_id = f"fig-{self._figure_counter:02d}"

        slug = self._slugify(description or figure_type)
        filename = f"{fig_id}_{slug}.png"
        filepath = self.figures_dir / filename

        filepath.write_bytes(png_data)

        info = {
            "id": fig_id,
            "filename": filename,
            "path": str(filepath),
            "relative_path": f"figures/{filename}",
            "type": figure_type,
            "description": description,
            "caption": caption or f"图 {self._figure_counter}. {description}",
            "section": section,
        }

        self._index["figures"].append(info)
        self._save_index()

        return info

    def save_table(
        self,
        markdown_content: str,
        title: str = "",
        table_type: str = "generic",
        section: str = "",
    ) -> dict:
        """
        保存表格素材

        Args:
            markdown_content: Markdown 格式表格内容
            title: 表格标题
            table_type: 表格类型
            section: 所属章节

        Returns:
            包含文件路径和信息的字典
        """
        self._table_counter += 1
        tbl_id = f"table-{self._table_counter:02d}"

        slug = self._slugify(title or table_type)
        filename = f"{tbl_id}_{slug}.md"
        filepath = self.tables_dir / filename

        filepath.write_text(markdown_content, encoding="utf-8")

        info = {
            "id": tbl_id,
            "filename": filename,
            "path": str(filepath),
            "relative_path": f"tables/{filename}",
            "type": table_type,
            "title": title,
            "section": section,
        }

        self._index["tables"].append(info)
        self._save_index()

        return info

    def save_prompt(
        self,
        prompt: str,
        figure_id: str,
        prompt_type: str = "image2",
    ) -> str:
        """
        保存提示词备份

        Args:
            prompt: 提示词内容
            figure_id: 图片编号
            prompt_type: 提示词类型

        Returns:
            文件路径
        """
        filename = f"{figure_id}_prompt.txt"
        filepath = self.prompts_dir / filename
        filepath.write_text(prompt, encoding="utf-8")
        return str(filepath)

    def get_figure_markdown(self, figure_info: dict) -> str:
        """获取图片的 Markdown 引用格式"""
        caption = figure_info.get("caption", "")
        rel_path = figure_info.get("relative_path", "")
        return f"\n![{caption}]({rel_path})\n\n*{caption}*\n\n"

    def get_table_markdown(self, table_info: dict) -> str:
        """获取表格的 Markdown 内容"""
        filepath = Path(table_info["path"])
        return filepath.read_text(encoding="utf-8")

    def list_figures(self) -> List[dict]:
        """列出所有图片"""
        return self._index["figures"]

    def list_tables(self) -> List[dict]:
        """列出所有表格"""
        return self._index["tables"]

    def set_counters(self, fig_count: int = 0, table_count: int = 0):
        """设置计数器起始值"""
        self._figure_counter = fig_count
        self._table_counter = table_count

    def _save_index(self):
        """保存索引文件"""
        index_path = self.base_dir / "assets_index.json"
        index_path.write_text(
            json.dumps(self._index, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    @staticmethod
    def _slugify(text: str) -> str:
        """转换为安全的文件名"""
        text = text.lower().strip()
        text = re.sub(r"[^\w\s\u4e00-\u9fa5-]", "", text)
        text = re.sub(r"[\s_]+", "-", text)
        return text[:30] or "asset"
