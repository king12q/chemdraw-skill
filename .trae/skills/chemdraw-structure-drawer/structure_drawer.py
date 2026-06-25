# -*- coding: utf-8 -*-
"""
化合物结构图生成器
支持批量绘制、编号标注、分子式显示、综述风格排版
"""

import os
import re
import json
import logging
import tempfile
from typing import Dict, List, Optional, Tuple
from pathlib import Path

logger = logging.getLogger(__name__)


class StructureDrawer:
    """化合物结构图生成器"""

    def __init__(self, chemdraw_gui=None, config: Dict = None):
        self.chemdraw_gui = chemdraw_gui
        self.config = config or {}
        self._rdkit_chem = None
        self._rdkit_draw = None
        self._rdkit_descriptors = None
        self._rdkit_mol_descriptors = None
        self._rdkit_available = self._check_rdkit()

    def _check_rdkit(self) -> bool:
        """检查 RDKit 是否可用"""
        try:
            from rdkit import Chem
            from rdkit.Chem import Draw, Descriptors, rdMolDescriptors
            self._rdkit_chem = Chem
            self._rdkit_draw = Draw
            self._rdkit_descriptors = Descriptors
            self._rdkit_mol_descriptors = rdMolDescriptors
            return True
        except ImportError:
            return False

    def calculate_molecular_formula(self, smiles: str) -> Optional[str]:
        """
        计算分子式

        Args:
            smiles: SMILES 字符串

        Returns:
            分子式字符串，如 "C24H30O3"
        """
        if self._rdkit_available and smiles:
            try:
                mol = self._rdkit_chem.MolFromSmiles(smiles)
                if mol:
                    return self._rdkit_mol_descriptors.CalcMolFormula(mol)
            except Exception as e:
                logger.warning(f"RDKit 计算分子式失败: {e}")
        return None

    def calculate_molecular_weight(self, smiles: str) -> Optional[float]:
        """计算分子量"""
        if self._rdkit_available and smiles:
            try:
                mol = self._rdkit_chem.MolFromSmiles(smiles)
                if mol:
                    return round(self._rdkit_descriptors.MolWt(mol), 2)
            except Exception as e:
                logger.warning(f"RDKit 计算分子量失败: {e}")
        return None

    def draw_with_rdkit(
        self,
        smiles: str,
        output_path: str,
        size: Tuple[int, int] = (400, 300),
        add_atom_numbers: bool = False
    ) -> bool:
        """
        使用 RDKit 绘制结构（备选方案）

        Args:
            smiles: SMILES 字符串
            output_path: 输出路径
            size: 图片大小
            add_atom_numbers: 是否添加原子编号

        Returns:
            是否成功
        """
        if not self._rdkit_available:
            return False

        try:
            mol = self._rdkit_chem.MolFromSmiles(smiles)
            if mol is None:
                logger.error(f"无效的 SMILES: {smiles}")
                return False

            if add_atom_numbers:
                return self._draw_with_atom_numbers(mol, output_path, size)

            img = self._rdkit_draw.MolToImage(mol, size=size)
            img.save(output_path)
            logger.info(f"RDKit 绘制结构: {output_path}")
            return True
        except Exception as e:
            logger.error(f"RDKit 绘制失败: {e}")
            return False

    def _draw_with_atom_numbers(self, mol, output_path: str, size: Tuple[int, int]) -> bool:
        """使用 RDKit 绘制带原子编号的结构"""
        try:
            from rdkit.Chem import rdMolDraw2D
            from PIL import Image
            import io

            width, height = size
            drawer = rdMolDraw2D.MolDraw2DCairo(width, height)
            drawer.DrawMolecule(mol)
            drawer.FinishDrawing()

            img_data = drawer.GetDrawingText()
            img = Image.open(io.BytesIO(img_data))
            img.save(output_path)
            return True
        except Exception as e:
            logger.error(f"绘制原子编号失败: {e}")
            return False

    def draw_single_structure(
        self,
        smiles: str = None,
        name: str = None,
        output_dir: str = None,
        filename: str = "structure",
        formats: List[str] = None,
        add_atom_numbers: bool = False,
        clean_up: bool = True,
        dpi: int = 300,
        use_rdkit_fallback: bool = False
    ) -> Dict:
        """
        绘制单个化合物结构

        使用 ChemDraw COM 接口绘制，质量最高。
        可选：RDKit 作为备选方案（默认禁用）
        """
        if output_dir is None:
            output_dir = tempfile.gettempdir()
        if formats is None:
            formats = ["png"]

        os.makedirs(output_dir, exist_ok=True)
        output_files = {}

        if self.chemdraw_gui and self.chemdraw_gui.check_availability()["com_available"]:
            result = self.chemdraw_gui.create_structure_image(
                smiles=smiles,
                name=name,
                output_dir=output_dir,
                filename=filename,
                formats=formats,
                add_atom_numbers=add_atom_numbers,
                clean_up=clean_up,
                dpi=dpi
            )
            if result["success"]:
                output_files = result["output_files"]
                formula = result.get("molecular_formula") or (self.calculate_molecular_formula(smiles) if smiles else None)
                weight = result.get("molecular_weight") or (self.calculate_molecular_weight(smiles) if smiles else None)
                return {
                    "success": True,
                    "smiles": smiles,
                    "name": name,
                    "output_files": output_files,
                    "molecular_formula": formula,
                    "molecular_weight": weight,
                    "backend": "chemdraw_com"
                }

        if use_rdkit_fallback and self._rdkit_available and "png" in formats:
            png_path = os.path.join(output_dir, f"{filename}.png")
            if self.draw_with_rdkit(smiles, png_path, add_atom_numbers=add_atom_numbers):
                output_files["png"] = png_path
                formula = self.calculate_molecular_formula(smiles)
                weight = self.calculate_molecular_weight(smiles)
                return {
                    "success": True,
                    "smiles": smiles,
                    "name": name,
                    "output_files": output_files,
                    "molecular_formula": formula,
                    "molecular_weight": weight,
                    "backend": "rdkit"
                }

        return {
            "success": False,
            "smiles": smiles,
            "name": name,
            "output_files": {},
            "error": "ChemDraw 不可用，且未启用 RDKit 备选方案",
            "backend": None
        }

    def _format_number(self, index: int, style: str = "(1)") -> str:
        """格式化化合物编号"""
        if style == "(1)":
            return f"({index})"
        elif style == "1.":
            return f"{index}."
        elif style == "①":
            circled = "①②③④⑤⑥⑦⑧⑨⑩"
            if 1 <= index <= 10:
                return circled[index - 1]
            return f"({index})"
        elif style == "1":
            return str(index)
        else:
            return f"({index})"

    def create_review_figure(
        self,
        compounds: List[Dict],
        output_dir: str,
        figure_title: str = None,
        columns: int = 4,
        add_numbers: bool = True,
        add_names: bool = True,
        add_formula: bool = True,
        structure_size: Tuple[int, int] = None,
        dpi: int = 300,
        export_format: str = "png",
        number_style: str = "(1)"
    ) -> Dict:
        """
        创建综述风格的化合物汇总图

        Args:
            compounds: 化合物列表，每个元素为 dict，含 smiles, name, formula 等
            output_dir: 输出目录
            figure_title: 图标题
            columns: 每行化合物数量
            add_numbers: 是否添加编号
            add_names: 是否添加名称
            add_formula: 是否添加分子式
            structure_size: 单个结构图大小
            dpi: 分辨率
            export_format: 导出格式
            number_style: 编号样式

        Returns:
            生成结果
        """
        if structure_size is None:
            structure_size = (300, 250)

        os.makedirs(output_dir, exist_ok=True)
        individual_dir = os.path.join(output_dir, "individual")
        os.makedirs(individual_dir, exist_ok=True)

        individual_results = []

        for i, compound in enumerate(compounds):
            smiles = compound.get("smiles", "")
            name = compound.get("name", f"Compound {i+1}")
            formula = compound.get("formula")
            number = compound.get("number", i + 1)

            if not formula and smiles:
                formula = self.calculate_molecular_formula(smiles)

            safe_name = re.sub(r'[^a-zA-Z0-9_]', '_', name)
            filename = f"{i+1:02d}_{safe_name}"

            result = self.draw_single_structure(
                smiles=smiles,
                name=name,
                output_dir=individual_dir,
                filename=filename,
                formats=["png"],
                dpi=dpi
            )

            result["index"] = i
            result["compound_name"] = name
            result["formula"] = formula
            result["number"] = number
            individual_results.append(result)

        summary_path = self._compose_review_figure(
            individual_results=individual_results,
            output_dir=output_dir,
            figure_title=figure_title,
            columns=columns,
            add_numbers=add_numbers,
            add_names=add_names,
            add_formula=add_formula,
            structure_size=structure_size,
            dpi=dpi,
            number_style=number_style
        )

        data_file = os.path.join(output_dir, "compounds_data.json")
        self._save_compounds_data(compounds, individual_results, data_file)

        return {
            "success": True,
            "total_compounds": len(compounds),
            "summary_figure": summary_path,
            "individual_dir": individual_dir,
            "individual_results": individual_results,
            "data_file": data_file
        }

    def _compose_review_figure(
        self,
        individual_results: List[Dict],
        output_dir: str,
        figure_title: str = None,
        columns: int = 4,
        add_numbers: bool = True,
        add_names: bool = True,
        add_formula: bool = True,
        structure_size: Tuple[int, int] = (300, 250),
        dpi: int = 300,
        number_style: str = "(1)"
    ) -> Optional[str]:
        """
        使用 Pillow 合成综述风格的化合物汇总图
        将各个结构图 + 编号 + 名称 + 分子式 合成一张大图
        """
        try:
            from PIL import Image, ImageDraw, ImageFont
        except ImportError:
            logger.error("Pillow 未安装，无法合成汇总图")
            return None

        total = len(individual_results)
        rows = (total + columns - 1) // columns

        struct_w, struct_h = structure_size
        margin = 40
        label_height = 0
        if add_numbers:
            label_height += 25
        if add_names:
            label_height += 25
        if add_formula:
            label_height += 22

        cell_w = struct_w + margin * 2
        cell_h = struct_h + label_height + margin

        title_height = 60 if figure_title else 20

        total_w = cell_w * columns + margin
        total_h = title_height + cell_h * rows + margin

        img = Image.new('RGB', (total_w, total_h), 'white')
        draw = ImageDraw.Draw(img)

        try:
            font_title = ImageFont.truetype("arial.ttf", 16)
            font_label = ImageFont.truetype("arial.ttf", 12)
            font_formula = ImageFont.truetype("arial.ttf", 11)
        except:
            font_title = ImageFont.load_default()
            font_label = ImageFont.load_default()
            font_formula = ImageFont.load_default()

        if figure_title:
            bbox = draw.textbbox((0, 0), figure_title, font=font_title)
            text_w = bbox[2] - bbox[0]
            draw.text(((total_w - text_w) / 2, 20), figure_title, fill='black', font=font_title)

        for idx, result in enumerate(individual_results):
            row = idx // columns
            col = idx % columns

            x = margin + col * cell_w
            y = title_height + row * cell_h + margin

            png_path = result.get("output_files", {}).get("png")
            if png_path and os.path.exists(png_path):
                try:
                    struct_img = Image.open(png_path)
                    struct_img = struct_img.resize((struct_w, struct_h))

                    if struct_img.mode == 'RGBA':
                        background = Image.new('RGB', struct_img.size, 'white')
                        background.paste(struct_img, mask=struct_img.split()[3])
                        struct_img = background

                    img.paste(struct_img, (x + (cell_w - struct_w) // 2, y))
                except Exception as e:
                    logger.warning(f"粘贴结构图失败 {idx}: {e}")

            label_y = y + struct_h + 5

            if add_numbers:
                num_text = self._format_number(result.get("number", idx + 1), number_style)
                bbox = draw.textbbox((0, 0), num_text, font=font_label)
                text_w = bbox[2] - bbox[0]
                draw.text((x + (cell_w - text_w) / 2, label_y), num_text, fill='black', font=font_label)
                label_y += 22

            if add_names:
                name_text = result.get("compound_name", "")
                bbox = draw.textbbox((0, 0), name_text, font=font_label)
                text_w = bbox[2] - bbox[0]
                if text_w > cell_w - 20:
                    max_chars = int(len(name_text) * (cell_w - 40) / text_w)
                    name_text = name_text[:max_chars] + "..."
                    bbox = draw.textbbox((0, 0), name_text, font=font_label)
                    text_w = bbox[2] - bbox[0]
                draw.text((x + (cell_w - text_w) / 2, label_y), name_text, fill='black', font=font_label)
                label_y += 22

            if add_formula and result.get("formula"):
                formula_text = result["formula"]
                bbox = draw.textbbox((0, 0), formula_text, font=font_formula)
                text_w = bbox[2] - bbox[0]
                draw.text((x + (cell_w - text_w) / 2, label_y), formula_text, fill='black', font=font_formula)

        output_path = os.path.join(output_dir, "review_figure.png")
        img.save(output_path, dpi=(dpi, dpi))
        logger.info(f"综述图已生成: {output_path}")
        return output_path

    def _save_compounds_data(self, compounds: List[Dict], results: List[Dict], output_path: str):
        """保存化合物数据到 JSON"""
        data = []
        for i, (compound, result) in enumerate(zip(compounds, results)):
            data.append({
                "index": i + 1,
                "smiles": compound.get("smiles"),
                "name": compound.get("name"),
                "formula": result.get("formula") or compound.get("formula"),
                "molecular_weight": result.get("molecular_weight"),
                "output_files": result.get("output_files", {}),
                "success": result.get("success", False)
            })

        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            logger.info(f"化合物数据已保存: {output_path}")
        except Exception as e:
            logger.error(f"保存数据失败: {e}")

    def batch_draw(
        self,
        compounds: List[Dict],
        output_dir: str,
        formats: List[str] = None,
        add_atom_numbers: bool = False,
        dpi: int = 300
    ) -> Dict:
        """
        批量绘制化合物结构（每个结构单独文件）

        Args:
            compounds: 化合物列表
            output_dir: 输出目录
            formats: 导出格式
            add_atom_numbers: 是否添加原子编号
            dpi: 分辨率

        Returns:
            批量绘制结果
        """
        if formats is None:
            formats = ["png"]

        os.makedirs(output_dir, exist_ok=True)
        results = []

        for i, compound in enumerate(compounds):
            smiles = compound.get("smiles", "")
            name = compound.get("name", f"compound_{i+1}")

            safe_name = re.sub(r'[^a-zA-Z0-9_]', '_', name)
            filename = f"{i+1:02d}_{safe_name}"

            result = self.draw_single_structure(
                smiles=smiles,
                name=name,
                output_dir=output_dir,
                filename=filename,
                formats=formats,
                add_atom_numbers=add_atom_numbers,
                dpi=dpi
            )
            result["index"] = i
            result["compound_name"] = name
            results.append(result)

        success_count = sum(1 for r in results if r["success"])

        return {
            "success": success_count > 0,
            "total": len(compounds),
            "success_count": success_count,
            "failed_count": len(compounds) - success_count,
            "output_dir": output_dir,
            "results": results
        }
