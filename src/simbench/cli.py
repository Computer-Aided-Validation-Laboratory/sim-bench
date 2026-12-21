"""Command-line interface for simbench."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from simbench.catalog import (
    SIM_CATALOG,
    VALID_FIELDS,
    VALID_MATERIALS,
    VALID_MESHES,
    get_sim_spec,
)
from simbench.data import (
    copy_packaged_exodus,
    get_meshes_dir,
    get_packaged_exodus,
)
from simbench.riley_export import exodus_to_riley
from simbench.solver import solve_sim


def _cmd_list(_args: argparse.Namespace) -> int:
    """List available simulations and bundled Exodus files."""
    meshes_dir = get_meshes_dir()
    bundled = sorted(p.name for p in meshes_dir.glob("*.e"))

    print("Available simulations:")
    for tag, spec in SIM_CATALOG.items():
        mats = ", ".join(spec.materials.keys())
        print(
            f"  {tag:14s} ({spec.dims}D, uv={spec.uv_mode:8s}, "
            f"default_mesh={spec.default_mesh}, materials={mats})"
        )
    print(f"\nSupported --mesh types: {', '.join(VALID_MESHES)}")
    print(f"Supported --fields:     {', '.join(VALID_FIELDS)}")
    print(f"\nBundled Exodus files ({len(bundled)}):")
    if bundled:
        for name in bundled:
            print(f"  {name}")
    else:
        print("  (none yet)")
    return 0


def _cmd_solve(args: argparse.Namespace) -> int:
    """Solve a benchmark simulation with Gmsh and rabbit-fem."""
    out_dir = Path(args.out) if args.out else None
    exo_path = solve_sim(
        sim_tag=args.sim,
        material=args.material,
        mesh_type=args.mesh,
        mesh_size=args.meshsize,
        mesh_ref=args.meshref,
        n_threads=args.n_threads,
        fields=args.fields,
        out_dir=out_dir,
    )
    if args.to_riley:
        exodus_to_riley(
            exodus_path=exo_path,
            sim_tag=args.sim,
            output_dir=exo_path.parent / exo_path.stem,
        )
    return 0


def _cmd_solveall(args: argparse.Namespace) -> int:
    """Solve all catalog simulations across all materials and mesh types."""
    mat_filter: dict[str, tuple[str, ...]] = {
        "elas": ("elastic",),
        "plas": ("plastic",),
        "elasplas": ("elastic", "plastic"),
    }
    selected_mats = mat_filter[args.material]

    jobs: list[tuple[str, str, str]] = []
    for tag, spec in SIM_CATALOG.items():
        for material in spec.materials:
            if material not in selected_mats:
                continue
            for mesh_type in VALID_MESHES:
                jobs.append((tag, material, mesh_type))

    total = len(jobs)
    failures: list[tuple[str, str, str, str]] = []
    out_root = Path(args.out) if args.out else None

    for idx, (tag, material, mesh_type) in enumerate(jobs, start=1):
        print(
            f"\n[simbench] ({idx}/{total}) "
            f"sim={tag} material={material} mesh={mesh_type}"
        )
        try:
            exo_path = solve_sim(
                sim_tag=tag,
                material=material,
                mesh_type=mesh_type,
                mesh_ref=args.meshref,
                n_threads=args.n_threads,
                fields=args.fields,
                out_dir=out_root,
            )
            if args.to_riley:
                exodus_to_riley(
                    exodus_path=exo_path,
                    sim_tag=tag,
                    output_dir=exo_path.parent / exo_path.stem,
                )
        except Exception as exc:
            print(
                f"[simbench] FAILED ({tag}, {material}, {mesh_type}): {exc}"
            )
            failures.append((tag, material, mesh_type, str(exc)))

    print(
        f"\n[simbench] solveall finished: "
        f"{total - len(failures)}/{total} succeeded."
    )
    if failures:
        print("[simbench] Failures:")
        for tag, material, mesh_type, err in failures:
            print(f"  - {tag} ({material}, {mesh_type}): {err}")
        return 1
    return 0


def _cmd_getexodus(args: argparse.Namespace) -> int:
    """Copy a bundled Exodus file to the requested directory."""
    spec = get_sim_spec(args.sim)
    mesh_type = args.mesh or spec.default_mesh
    dst = copy_packaged_exodus(
        sim_tag=args.sim,
        material=args.material,
        mesh_type=mesh_type,
        out_dir=Path(args.out),
        mesh_ref=args.meshref,
    )
    print(f"[simbench] Copied Exodus file to {dst}")
    return 0


def _cmd_toriley(args: argparse.Namespace) -> int:
    """Convert an Exodus file to Riley-ready CSVs."""
    spec = get_sim_spec(args.sim)
    if args.exodus:
        exo_path = Path(args.exodus)
    else:
        mesh_type = args.mesh or spec.default_mesh
        exo_path = get_packaged_exodus(
            sim_tag=args.sim,
            material=args.material,
            mesh_type=mesh_type,
            mesh_ref=args.meshref,
        )
    out_dir = Path(args.out) / exo_path.stem
    exodus_to_riley(
        exodus_path=exo_path,
        sim_tag=args.sim,
        output_dir=out_dir,
    )
    return 0


def _infer_sim_tag(exodus_path: Path) -> str:
    """Infer the catalog sim_tag from an Exodus filename stem."""
    stem = exodus_path.stem
    for tag, spec in SIM_CATALOG.items():
        prefix = f"{spec.base_name}_{spec.dims}d_"
        if stem.startswith(prefix):
            return tag
    raise ValueError(
        f"Cannot infer simulation tag from Exodus filename '{exodus_path.name}'."
    )


def _cmd_torileyall(args: argparse.Namespace) -> int:
    """Convert all .e Exodus files in a directory to Riley CSVs."""
    src_dir = Path(args.path)
    if not src_dir.is_dir():
        raise FileNotFoundError(f"Directory not found: {src_dir}")

    out_parent = Path(args.out) if args.out else src_dir
    exo_files = sorted(src_dir.glob("*.e"))
    if not exo_files:
        print(f"[simbench] No .e files found in {src_dir}")
        return 0

    total = len(exo_files)
    failures: list[tuple[str, str]] = []
    for idx, exo_path in enumerate(exo_files, start=1):
        print(f"\n[simbench] ({idx}/{total}) {exo_path.name}")
        try:
            sim_tag = _infer_sim_tag(exo_path)
            exodus_to_riley(
                exodus_path=exo_path,
                sim_tag=sim_tag,
                output_dir=out_parent / exo_path.stem,
            )
        except Exception as exc:
            print(f"[simbench] FAILED ({exo_path.name}): {exc}")
            failures.append((exo_path.name, str(exc)))

    print(
        f"\n[simbench] torileyall finished: "
        f"{total - len(failures)}/{total} succeeded."
    )
    if failures:
        print("[simbench] Failures:")
        for name, err in failures:
            print(f"  - {name}: {err}")
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level argparse parser for simbench."""
    parser = argparse.ArgumentParser(
        prog="simbench",
        description=(
            "Synthetic Image Metrology Benchmark Meshes CLI "
            "(Gmsh, rabbit-fem, and Riley export)."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # list
    p_list = subparsers.add_parser(
        "list",
        help="List available simulations and bundled Exodus files.",
    )
    p_list.set_defaults(func=_cmd_list)

    # solve
    p_solve = subparsers.add_parser(
        "solve",
        help="Generate Gmsh mesh and solve FE model with rabbit-fem.",
    )
    p_solve.add_argument(
        "--sim",
        required=True,
        choices=sorted(SIM_CATALOG),
        help="Simulation tag (dims embedded).",
    )
    p_solve.add_argument(
        "--material",
        default="elastic",
        choices=VALID_MATERIALS,
        help="Constitutive model (default: elastic).",
    )
    p_solve.add_argument(
        "--mesh",
        default=None,
        choices=VALID_MESHES,
        help="Surface element type (tri3, tri6, quad4, quad8, quad9).",
    )
    p_solve.add_argument(
        "--meshsize",
        type=float,
        default=None,
        help="Override characteristic mesh_size in .geo file.",
    )
    p_solve.add_argument(
        "--meshref",
        type=int,
        default=None,
        help="Override mesh_ref factor in .geo file.",
    )
    p_solve.add_argument(
        "--fields",
        default="none",
        choices=VALID_FIELDS,
        help="Optional stress/strain output fields (default: none).",
    )
    p_solve.add_argument(
        "--n-threads",
        type=int,
        default=4,
        help="Number of threads for Gmsh and MOOSE (default: 4).",
    )
    p_solve.add_argument(
        "--out",
        default=None,
        help="Output directory for the .e file (default: ./out/).",
    )
    p_solve.add_argument(
        "--to-riley",
        action="store_true",
        help="Also export Riley CSVs into <out>/<exodus_stem>/ after solving.",
    )
    p_solve.set_defaults(func=_cmd_solve)

    # solveall
    p_all = subparsers.add_parser(
        "solveall",
        help="Solve all simulations across all materials and mesh types.",
    )
    p_all.add_argument(
        "--material",
        default="elasplas",
        choices=("elas", "plas", "elasplas"),
        help="Materials to solve: elas, plas, or elasplas (default: elasplas).",
    )
    p_all.add_argument(
        "--meshref",
        type=int,
        default=None,
        help="Override mesh_ref factor in all .geo files.",
    )
    p_all.add_argument(
        "--n-threads",
        type=int,
        default=4,
        help="Number of threads for Gmsh and MOOSE (default: 4).",
    )
    p_all.add_argument(
        "--fields",
        default="none",
        choices=VALID_FIELDS,
        help="Optional stress/strain output fields (default: none).",
    )
    p_all.add_argument(
        "--out",
        default=None,
        help="Output directory for all .e files (default: ./out/).",
    )
    p_all.add_argument(
        "--to-riley",
        action="store_true",
        help="Also export Riley CSVs after each solve.",
    )
    p_all.set_defaults(func=_cmd_solveall)

    # getexodus
    p_get = subparsers.add_parser(
        "getexodus",
        help="Retrieve a bundled Exodus (.e) file from package data.",
    )
    p_get.add_argument(
        "--sim",
        required=True,
        choices=sorted(SIM_CATALOG),
        help="Simulation tag.",
    )
    p_get.add_argument(
        "--material",
        default="elastic",
        choices=VALID_MATERIALS,
        help="Material model (default: elastic).",
    )
    p_get.add_argument(
        "--mesh",
        default=None,
        choices=VALID_MESHES,
        help="Surface element type (defaults to sim's default_mesh).",
    )
    p_get.add_argument(
        "--meshref",
        type=int,
        default=None,
        help="Refinement level (defaults to sim's default_mesh_ref).",
    )
    p_get.add_argument(
        "--out",
        required=True,
        help="Destination directory for the Exodus file.",
    )
    p_get.set_defaults(func=_cmd_getexodus)

    # toriley
    p_riley = subparsers.add_parser(
        "toriley",
        help="Convert an Exodus file to Riley-ready CSV datasets.",
    )
    p_riley.add_argument(
        "--sim",
        required=True,
        choices=sorted(SIM_CATALOG),
        help="Simulation tag.",
    )
    p_riley.add_argument(
        "--material",
        default="elastic",
        choices=VALID_MATERIALS,
        help="Material model when using bundled Exodus (default: elastic).",
    )
    p_riley.add_argument(
        "--mesh",
        default=None,
        choices=VALID_MESHES,
        help="Surface element type when using bundled Exodus.",
    )
    p_riley.add_argument(
        "--meshref",
        type=int,
        default=None,
        help="Refinement level when using bundled Exodus.",
    )
    p_riley.add_argument(
        "--exodus",
        default=None,
        help="Path to a custom .e file (overrides bundled Exodus).",
    )
    p_riley.add_argument(
        "--out",
        default="out",
        help=(
            "Parent output directory; CSVs are written to "
            "<out>/<exodus_stem>/ (default: ./out/)."
        ),
    )
    p_riley.set_defaults(func=_cmd_toriley)

    # torileyall
    p_rileyall = subparsers.add_parser(
        "torileyall",
        help="Convert all .e Exodus files in a directory to Riley CSVs.",
    )
    p_rileyall.add_argument(
        "--path",
        default="out",
        help="Directory containing .e Exodus files (default: ./out/).",
    )
    p_rileyall.add_argument(
        "--out",
        default=None,
        help=(
            "Parent output directory for CSV folders "
            "(default: same as --path)."
        ),
    )
    p_rileyall.set_defaults(func=_cmd_torileyall)

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
