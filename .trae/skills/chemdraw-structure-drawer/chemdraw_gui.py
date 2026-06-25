# -*- coding: utf-8 -*-
"""
ChemDraw 自动化控制模块
优先使用 COM 接口，GUI 自动化作为备选
"""

import os
import time
import logging
import tempfile
from typing import Dict, Optional, List, Tuple
from pathlib import Path

logger = logging.getLogger(__name__)


class ChemDrawGUI:
    """ChemDraw 自动化控制器（基于 COM 接口）"""

    def __init__(self, chemdraw_path: str = None):
        self.chemdraw_path = chemdraw_path or self._find_chemdraw()
        self._com_app = None
        self._com_doc = None
        self.is_running = False

    def _find_chemdraw(self) -> Optional[str]:
        """自动查找 ChemDraw 安装路径"""
        search_paths = [
            r"C:\Program Files\PerkinElmerInformatics\ChemOffice2022\ChemDraw\ChemDraw.exe",
            r"C:\Program Files\PerkinElmerInformatics\ChemOffice2021\ChemDraw\ChemDraw.exe",
            r"C:\Program Files\ChemOffice2022\ChemDraw\ChemDraw.exe",
            r"C:\Program Files (x86)\ChemOffice2022\ChemDraw\ChemDraw.exe",
            r"C:\Program Files\ChemOffice2021\ChemDraw\ChemDraw.exe",
            r"C:\Program Files (x86)\ChemOffice2021\ChemDraw\ChemDraw.exe",
            r"C:\Program Files\ChemOffice2020\ChemDraw\ChemDraw.exe",
            r"C:\Program Files (x86)\ChemOffice2020\ChemDraw\ChemDraw.exe",
            r"D:\Program Files\ChemOffice2022\ChemDraw\ChemDraw.exe",
        ]
        for path in search_paths:
            if os.path.exists(path):
                logger.info(f"找到 ChemDraw: {path}")
                return path
        logger.warning("未找到 ChemDraw")
        return None

    def check_availability(self) -> Dict:
        """检查 ChemDraw 是否可用"""
        if self.is_running and self._com_app:
            return {
                "available": True,
                "path": self.chemdraw_path,
                "version": self._detect_version(),
                "com_available": True
            }

        com_available = False
        try:
            import win32com.client
            app = win32com.client.Dispatch("ChemDraw.Application")
            com_available = True
            try:
                app.Quit()
            except:
                pass
        except Exception:
            com_available = False

        path_available = self.chemdraw_path is not None and os.path.exists(self.chemdraw_path)

        return {
            "available": com_available or path_available,
            "path": self.chemdraw_path,
            "version": self._detect_version() if com_available else "unknown",
            "com_available": com_available
        }

    def _detect_version(self) -> str:
        """检测 ChemDraw 版本"""
        if self.is_running and self._com_app:
            try:
                name = self._com_app.name
                if "22" in name:
                    return "2022"
                elif "21" in name:
                    return "2021"
                elif "20" in name:
                    return "2020"
                return name
            except:
                pass

        if self.chemdraw_path:
            path_lower = self.chemdraw_path.lower()
            if "2022" in path_lower:
                return "2022"
            elif "2021" in path_lower:
                return "2021"
            elif "2020" in path_lower:
                return "2020"
        return "unknown"

    def launch(self, visible: bool = False) -> bool:
        """启动 ChemDraw（通过 COM 接口）"""
        if self.is_running and self._com_app:
            return True

        try:
            import win32com.client
            self._com_app = win32com.client.Dispatch("ChemDraw.Application")
            self._com_app.Visible = visible
            self.is_running = True
            logger.info("ChemDraw COM 接口连接成功")
            return True
        except Exception as e:
            logger.error(f"连接 ChemDraw COM 接口失败: {e}")
            return False

    def close(self):
        """关闭 ChemDraw"""
        try:
            if self._com_app:
                self._com_app.Quit()
        except Exception as e:
            logger.error(f"关闭 ChemDraw 失败: {e}")
        finally:
            self._com_app = None
            self._com_doc = None
            self.is_running = False
            logger.info("ChemDraw 已关闭")

    def new_document(self) -> bool:
        """新建文档"""
        if not self.is_running:
            if not self.launch():
                return False

        try:
            self._com_doc = self._com_app.Documents.Add()
            logger.info("新建文档成功")
            return True
        except Exception as e:
            logger.error(f"新建文档失败: {e}")
            return False

    def draw_from_smiles(self, smiles: str) -> bool:
        """从 SMILES 字符串绘制结构"""
        if not self.is_running:
            if not self.launch():
                return False

        if self._com_doc is None:
            if not self.new_document():
                return False

        try:
            import pyperclip
            pyperclip.copy(smiles)
            time.sleep(0.2)
            self._com_doc.Paste()
            time.sleep(0.5)
            logger.info(f"从 SMILES 绘制结构成功: {smiles[:50]}...")
            return True
        except Exception as e:
            logger.error(f"从 SMILES 绘制失败: {e}")
            return False

    def draw_from_name(self, name: str) -> bool:
        """从化合物名称绘制结构"""
        if not self.is_running:
            if not self.launch():
                return False

        if self._com_doc is None:
            if not self.new_document():
                return False

        try:
            import pyperclip
            pyperclip.copy(name)
            time.sleep(0.2)
            self._com_doc.Paste()
            time.sleep(1)
            logger.info(f"从名称绘制结构: {name}")
            return True
        except Exception as e:
            logger.error(f"从名称绘制失败: {e}")
            return False

    def clean_up_structure(self) -> bool:
        """自动美化结构 (Clean Up Structure)"""
        try:
            if self._com_doc and self._com_doc.Objects.Count > 0:
                self._com_doc.Objects.Clean()
                logger.info("结构美化完成")
                return True
            return False
        except Exception as e:
            logger.error(f"结构美化失败: {e}")
            return False

    def select_all(self) -> bool:
        """全选"""
        try:
            if self._com_doc:
                self._com_doc.Selection.Objects.Select()
                return True
            return False
        except Exception as e:
            logger.error(f"全选失败: {e}")
            return False

    def get_molecular_formula(self) -> Optional[str]:
        """获取当前选中结构的分子式"""
        try:
            if self._com_doc and self._com_doc.Objects.Count > 0:
                return self._com_doc.Objects.Formula
        except Exception as e:
            logger.error(f"获取分子式失败: {e}")
        return None

    def get_molecular_weight(self) -> Optional[float]:
        """获取当前选中结构的分子量"""
        try:
            if self._com_doc and self._com_doc.Objects.Count > 0:
                return round(float(self._com_doc.Objects.MolecularWeight), 2)
        except Exception as e:
            logger.error(f"获取分子量失败: {e}")
        return None

    def export_png(self, output_path: str, dpi: int = 300) -> bool:
        """导出 PNG 图片"""
        return self._save_as(output_path, "png")

    def export_svg(self, output_path: str) -> bool:
        """导出 SVG 矢量图"""
        return self._save_as(output_path, "svg")

    def export_bmp(self, output_path: str) -> bool:
        """导出 BMP 图片"""
        return self._save_as(output_path, "bmp")

    def export_jpg(self, output_path: str) -> bool:
        """导出 JPEG 图片"""
        return self._save_as(output_path, "jpg")

    def export_tif(self, output_path: str) -> bool:
        """导出 TIFF 图片"""
        return self._save_as(output_path, "tif")

    def export_gif(self, output_path: str) -> bool:
        """导出 GIF 图片"""
        return self._save_as(output_path, "gif")

    def export_emf(self, output_path: str) -> bool:
        """导出 EMF 矢量图"""
        return self._save_as(output_path, "emf")

    def export_cdxml(self, output_path: str) -> bool:
        """导出 CDXML (ChemDraw XML)"""
        return self._save_as(output_path, "cdxml")

    def export_cdx(self, output_path: str) -> bool:
        """导出 CDX (ChemDraw 二进制)"""
        return self._save_as(output_path, "cdx")

    def export_mol(self, output_path: str) -> bool:
        """导出 MOL 文件"""
        return self._save_as(output_path, "mol")

    def export_sdf(self, output_path: str) -> bool:
        """导出 SDF 文件"""
        return self._save_as(output_path, "sdf")

    def _save_as(self, output_path: str, fmt: str) -> bool:
        """保存文件（COM 接口方式）"""
        if not self._com_doc:
            return False

        try:
            self._com_doc.SaveAs(output_path)
            time.sleep(0.5)

            if os.path.exists(output_path):
                logger.info(f"{fmt.upper()} 已导出: {output_path}")
                return True
            else:
                logger.warning(f"导出文件不存在: {output_path}")
                return False
        except Exception as e:
            logger.error(f"导出 {fmt.upper()} 失败: {e}")
            return False

    def save_as(self, output_path: str) -> bool:
        """保存为 ChemDraw 文件"""
        return self._save_as(output_path, "cdx")

    def set_visible(self, visible: bool = True):
        """设置 ChemDraw 窗口是否可见"""
        try:
            if self._com_app:
                self._com_app.Visible = visible
        except Exception as e:
            logger.error(f"设置可见性失败: {e}")

    def clear_document(self) -> bool:
        """清空当前文档"""
        try:
            if self._com_doc:
                self._com_doc.Objects.Clear()
                return True
            return False
        except Exception as e:
            logger.error(f"清空文档失败: {e}")
            return False

    def create_structure_image(
        self,
        smiles: str = None,
        name: str = None,
        output_dir: str = None,
        filename: str = "structure",
        formats: List[str] = None,
        add_atom_numbers: bool = False,
        clean_up: bool = True,
        dpi: int = 300,
        reuse_document: bool = True
    ) -> Dict:
        """
        创建结构图片（完整流程）

        Args:
            smiles: SMILES 字符串
            name: 化合物名称（优先用 SMILES）
            output_dir: 输出目录
            filename: 文件名（不含扩展名）
            formats: 导出格式列表 ["png", "svg", "cdxml", "pdf", "bmp", "emf"]
            add_atom_numbers: 是否添加原子编号
            clean_up: 是否自动美化
            dpi: 分辨率
            reuse_document: 是否复用当前文档（True=清空后重用，False=新建文档）

        Returns:
            绘制结果
        """
        if output_dir is None:
            output_dir = tempfile.gettempdir()

        if formats is None:
            formats = ["png"]

        os.makedirs(output_dir, exist_ok=True)
        output_files = {}

        try:
            if not self.is_running:
                if not self.launch(visible=False):
                    return {"success": False, "error": "无法启动 ChemDraw", "output_files": {}}

            if reuse_document and self._com_doc:
                self.clear_document()
                time.sleep(0.2)
            else:
                self.new_document()
                time.sleep(0.3)

            if smiles:
                if not self.draw_from_smiles(smiles):
                    return {"success": False, "error": "绘制结构失败", "output_files": {}}
            elif name:
                if not self.draw_from_name(name):
                    return {"success": False, "error": "从名称绘制失败", "output_files": {}}
            else:
                return {"success": False, "error": "需要提供 SMILES 或名称", "output_files": {}}

            if clean_up:
                self.clean_up_structure()
                time.sleep(0.3)

            formula = self.get_molecular_formula()
            weight = self.get_molecular_weight()

            for fmt in formats:
                output_path = os.path.join(output_dir, f"{filename}.{fmt}")
                success = self._save_as(output_path, fmt)
                if success:
                    output_files[fmt] = output_path

            return {
                "success": len(output_files) > 0,
                "smiles": smiles,
                "name": name,
                "output_files": output_files,
                "output_dir": output_dir,
                "molecular_formula": formula,
                "molecular_weight": weight,
                "backend": "chemdraw_com"
            }

        except Exception as e:
            logger.error(f"创建结构图片失败: {e}")
            return {"success": False, "error": str(e), "output_files": output_files}

    def take_screenshot(self, output_path: str = None) -> str:
        """截取当前屏幕"""
        try:
            import pyautogui
            screenshot = pyautogui.screenshot()

            if output_path is None:
                output_path = os.path.join(tempfile.gettempdir(), f"chemdraw_screenshot_{int(time.time())}.png")

            screenshot.save(output_path)
            logger.info(f"截图已保存: {output_path}")
            return output_path
        except Exception as e:
            logger.error(f"截图失败: {e}")
            return None
