# ChemDraw RDKit Server

This is an MCP server that provides molecular structure drawing tools using RDKit.

## Available Tools

### generate_molecule
Draw a 2D molecular structure from name or SMILES.
- Input: name_or_smiles (English/IUPAC name or SMILES string)
- Options: label, formats (png/svg), annotate_stereo
- Returns: SVG preview, properties, file paths

### generate_reaction
Draw a reaction scheme with reactants, products, and conditions.
- Input: reactants[], products[], conditions, name
- Returns: SVG preview, file paths

### batch_generate_molecules
Batch generate multiple molecular structures.
- Input: molecules[], formats
- Returns: Success/failed counts and results

### generate_spectrum
Draw a schematic spectrum from peak list.
- Input: spectrum_type, peaks[], title
- Types: ir, nir, raman, uv_vis, fluorescence, ord, cd, nmr_1h, nmr_13c, ms
- Returns: SVG preview, file paths

### generate_3d_structure
Generate 3D molecular conformer.
- Input: name_or_smiles, name, optimize
- Returns: Atom/bond data, SDF file path

### compare_molecules
Compare multiple molecules side by side.
- Input: molecules[], labels[], name
- Returns: SVG preview, file paths

### calculate_properties
Calculate physicochemical properties.
- Input: SMILES string
- Returns: formula, MW, logP, TPSA, HBD, HBA, etc.

### calculate_lipinski
Calculate Lipinski's Rule of Five.
- Input: SMILES string
- Returns: MW, logP, HBD, HBA, violations, passes

### lookup_properties
Query PubChem for compound properties.
- Input: name_or_smiles
- Returns: Properties, CAS number, synonyms

## Usage

Start the server:
```bash
chemdraw-rdkit-server
```

Or import directly:
```python
from chemdraw_rdkit_server.server import generate_molecule
result = generate_molecule("aspirin")
```

## Important Notes

1. Use English/IUPAC names, not localized names (e.g., "aspirin" not "阿司匹林")
2. SMILES strings are always safe to use
3. Spectrum tool draws given peaks, does not predict spectra
4. Works fully offline without ChemDraw installation
