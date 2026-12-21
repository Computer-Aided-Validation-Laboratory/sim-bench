# simbench

A library of realistic benchmark meshes for synthetic image metrology, digital image correlation, and uncertainty quantification.

## Installation

```bash
pip install -e .
```

## Available Cases

| `--sim` | Dims | Materials | Mesh Types | UV Mode |
| :--- | :---: | :--- | :--- | :--- |
| `platenotch2d` | 2D | `elastic`, `plastic` | `tri3`, `tri6`, `quad4`, `quad8`, `quad9` | Planar |
| `platenotch3d` | 3D | `elastic`, `plastic` | `tri3`, `tri6`, `quad4`, `quad8`, `quad9` | Planar |
| `platehole2d` | 2D | `elastic`, `plastic` | `tri3`, `tri6`, `quad4`, `quad8`, `quad9` | Planar |
| `platehole3d` | 3D | `elastic`, `plastic` | `tri3`, `tri6`, `quad4`, `quad8`, `quad9` | Planar |
| `cylinder` | 3D | `elastic`, `plastic` | `tri3`, `tri6`, `quad4`, `quad8`, `quad9` | Cylindrical |
| `dumbbell` | 3D | `elastic`, `plastic` | `tri3`, `tri6`, `quad4`, `quad8`, `quad9` | Cylindrical |
| `notchround` | 3D | `elastic`, `plastic` | `tri3`, `tri6`, `quad4`, `quad8`, `quad9` | Cylindrical |

## CLI Usage

List available simulations and bundled Exodus files:

```bash
simbench list
```

Solve a model with Gmsh and `rabbit-fem` (default output: `./out/<base>_<dim>d_<elas|plas>_<mesh>_meshref<M>.e`):

```bash
simbench solve \
  --sim=platenotch3d \
  --material=elastic \
  --mesh=tri6 \
  --meshsize=2.0 \
  --meshref=4 \
  --n-threads=4
```

Optional flags for `solve`:
- `--fields=none|strain|stress|stress_strain` — include stress/strain outputs (default: `none`, displacements + reaction force only)
- `--out=./path/to/out/` — override output directory
- `--to-riley` — also export Riley CSVs into `<out>/<exodus_stem>/`

Solve all simulations across all materials and element types:

```bash
simbench solveall --n-threads=4 --material=elasplas --meshref=2
```

Optional flags for `solveall`:
- `--material=elas|plas|elasplas` — filter material models (default: `elasplas`)
- `--meshref=N` — override `mesh_ref` across all `.geo` files
- `--fields=none|strain|stress|stress_strain` — include stress/strain outputs (default: `none`)
- `--out=./path/to/out/` — output directory for `.e` files (default: `./out/`)
- `--to-riley` — also export Riley CSVs into `<out>/<exodus_stem>/`

Copy a bundled Exodus (`.e`) file:

```bash
simbench getexodus --sim=platenotch3d --material=elastic --mesh=tri6 --out=./exodus/
```

Export an Exodus file to Riley-ready CSVs (`coords.csv`, `connect.csv`, `field_disp_*.csv`, `uvs.csv`):

```bash
simbench toriley --sim=platenotch2d --out=./csvs/
# Or from a custom solved Exodus file:
simbench toriley --sim=platenotch3d --exodus=./out/platenotch_3d_elas_tri6.e --out=./csvs/
```
