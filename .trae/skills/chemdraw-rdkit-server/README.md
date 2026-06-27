# ChemDraw RDKit Server

基于 RDKit 的化学结构绘制 MCP 服务器，支持 Claude Desktop / TRAE / Codex。

## 功能

- **生成分子结构图** - 从名称或 SMILES 生成 2D 结构图
- **绘制反应式** - 反应物 + 产物 + 条件
- **批量生成分子** - 一次处理多个分子
- **绘制光谱图** - IR, NMR, UV-Vis, MS 等 10 种类型
- **生成 3D 构象** - ETKDG 算法 + 分子力学优化
- **比较分子结构** - 高亮差异部分
- **计算理化性质** - 分子量, logP, TPSA, Lipinski 五规则
- **查询 PubChem** - 获取化合物属性和 CAS 号

## 安装

```bash
pip install chemdraw-rdkit-server
```

或者从源码安装：

```bash
git clone https://github.com/king12q/chemdraw-rdkit-server.git
cd chemdraw-rdkit-server
pip install -e .
```

## 配置

### Claude Desktop

在 `claude_desktop_config.json` 中添加：

```json
{
  "mcpServers": {
    "chemdraw-rdkit": {
      "command": "chemdraw-rdkit-server"
    }
  }
}
```

### TRAE / Codex

在 MCP 配置中添加相同配置。

## 使用示例

### Python 代码调用

```python
from chemdraw_rdkit_server.server import generate_molecule, calculate_lipinski

# 生成分子结构
result = generate_molecule(
    name_or_smiles="aspirin",
    label="阿司匹林",
    formats=["png", "svg"]
)

# 计算 Lipinski 五规则
lipinski = calculate_lipinski("CC(=O)Oc1ccccc1C(=O)O")
print(f"Passes: {lipinski['passes']}")
```

### MCP 工具调用

在 Claude/TRAE 中直接调用：

```
Draw the structure of aspirin and calculate its Lipinski properties
```

## 依赖

- Python >= 3.8
- RDKit >= 2023.3.0
- matplotlib >= 3.5.0
- Pillow >= 9.0.0
- requests >= 2.28.0
- mcp >= 1.0.0

## 许可证

Apache-2.0
