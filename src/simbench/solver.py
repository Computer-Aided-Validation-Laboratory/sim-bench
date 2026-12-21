"""Gmsh meshing and rabbit-fem MOOSE solving for simbench cases."""

from __future__ import annotations

from pathlib import Path
import re
import shutil
import tempfile
import time

from pyvale.mooseherder import GmshRunner, MooseRunner

from simbench.catalog import (
    MESH_ORDER,
    VALID_FIELDS,
    VALID_MATERIALS,
    VALID_MESHES,
    get_sim_spec,
)
from simbench.data import get_sim_dir


def _build_field_list(dims: int, fields: str) -> str:
    """Build the MOOSE generate_output string for the requested fields."""
    if fields == "none":
        return ""

    if dims == 2:
        strain_vars = "strain_xx strain_yy strain_zz strain_xy"
        stress_vars = "vonmises_stress stress_xx stress_yy stress_zz stress_xy"
    else:
        strain_vars = (
            "strain_xx strain_yy strain_zz strain_xy strain_yz strain_xz"
        )
        stress_vars = (
            "vonmises_stress stress_xx stress_yy stress_zz "
            "stress_xy stress_yz stress_xz"
        )

    if fields == "strain":
        return strain_vars
    if fields == "stress":
        return stress_vars
    if fields == "stress_strain":
        return f"{strain_vars} {stress_vars}"
    raise ValueError(f"Unsupported fields option: {fields}")


def _patch_geo_text(
    geo_text: str,
    msh_name: str,
    mesh_size: float | None,
    mesh_ref: int | None,
    n_threads: int,
) -> str:
    """Patch mesh parameters inside a .geo script."""
    text = re.sub(
        r'file_name\s*=\s*"[^"]*";',
        f'file_name = "{msh_name}";',
        geo_text,
    )
    if mesh_ref is not None:
        text = re.sub(
            r"(?m)^mesh_ref\s*=\s*[^;]+;",
            f"mesh_ref = {mesh_ref};",
            text,
        )
    if mesh_size is not None:
        text = re.sub(
            r"(?m)^mesh_size\s*=\s*[^;]+;",
            f"mesh_size = {mesh_size};",
            text,
        )
    text = re.sub(
        r"(?m)^num_threads\s*=\s*[^;]+;",
        f"num_threads = {n_threads};",
        text,
    )
    return text


def _patch_moose_text(
    moose_text: str,
    msh_name: str,
    dims: int,
    fields: str,
) -> str:
    """Patch mesh file and optional generate_output in a MOOSE .i deck."""
    text = re.sub(r"(?m)^meshFile\s*=.*$\n?", "", moose_text)
    text = re.sub(r"(?m)^simName\s*=.*$\n?", "", text)
    text = re.sub(
        r"(type\s*=\s*FileMesh\s*\n\s*file\s*=\s*)'[^']+'",
        f"\\1'{msh_name}'",
        text,
    )
    gen_out = _build_field_list(dims, fields)
    if gen_out:
        text = re.sub(
            r"(material_output_order\s*=\s*\w+)",
            f"\\1\n        generate_output = '{gen_out}'",
            text,
            count=1,
        )
    return text


def solve_sim(
    sim_tag: str,
    material: str = "elastic",
    mesh_type: str | None = None,
    mesh_size: float | None = None,
    mesh_ref: int | None = None,
    n_threads: int = 4,
    fields: str = "none",
    out_dir: Path | None = None,
) -> Path:
    """Generate the Gmsh mesh and solve the MOOSE model via rabbit-fem."""
    spec = get_sim_spec(sim_tag)
    if material not in VALID_MATERIALS:
        raise ValueError(f"Invalid material '{material}'.")
    if fields not in VALID_FIELDS:
        raise ValueError(f"Invalid fields '{fields}'.")

    chosen_mesh = mesh_type or spec.default_mesh
    if chosen_mesh not in VALID_MESHES:
        raise ValueError(f"Invalid mesh type '{chosen_mesh}'.")

    sim_dir = get_sim_dir(sim_tag)
    geo_src = sim_dir / spec.geo_filename(chosen_mesh)
    moose_src = sim_dir / spec.moose_filename(material)
    msh_name = spec.msh_filename(chosen_mesh)
    chosen_ref = spec.default_mesh_ref if mesh_ref is None else mesh_ref
    exodus_stem = spec.exodus_stem(material, chosen_mesh, chosen_ref)

    if out_dir is None:
        out_dir = Path("out")
    out_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="simbench-solve-") as tmp:
        tmp_root = Path(tmp)
        work_dir = tmp_root / "inputs"
        work_dir.mkdir(parents=True, exist_ok=True)

        # Copy all .i files from sim_dir so !include directives resolve.
        for inc_file in sim_dir.glob("*.i"):
            shutil.copy2(inc_file, work_dir / inc_file.name)

        # Patch and run Gmsh.
        geo_work = work_dir / geo_src.name
        geo_patched = _patch_geo_text(
            geo_src.read_text(),
            msh_name=msh_name,
            mesh_size=mesh_size,
            mesh_ref=mesh_ref,
            n_threads=n_threads,
        )
        geo_work.write_text(geo_patched)

        gmsh_runner = GmshRunner(
            geo_file=geo_work,
            mesh_dims=spec.dims,
            mesh_order=MESH_ORDER[chosen_mesh],
            output_file_name=msh_name,
        )
        print(f"[simbench] Running Gmsh: {geo_src.name} -> {msh_name}")
        t0 = time.perf_counter()
        gmsh_out_dir = tmp_root / "gmsh_out"
        gmsh_runner.run(output_dir=gmsh_out_dir)
        msh_path = gmsh_out_dir / msh_name
        shutil.copy2(msh_path, work_dir / msh_name)
        print(f"[simbench] Gmsh finished in {time.perf_counter() - t0:.2f}s")

        # Patch and run MOOSE (rabbit-fem).
        moose_work = work_dir / moose_src.name
        moose_patched = _patch_moose_text(
            moose_src.read_text(),
            msh_name=msh_name,
            dims=spec.dims,
            fields=fields,
        )
        moose_work.write_text(moose_patched)

        moose_runner = MooseRunner(
            n_tasks=None,
            n_threads=n_threads,
            output_file_base=exodus_stem,
        )
        print(
            f"[simbench] Running MOOSE ({material}, threads={n_threads}): "
            f"{moose_src.name}"
        )
        t1 = time.perf_counter()
        moose_out_dir = tmp_root / "moose_out"
        try:
            moose_runner.run(
                moose_work,
                output_dir=moose_out_dir,
                input_root=work_dir,
            )
        except RuntimeError:
            log_file = moose_out_dir / "run.log"
            if log_file.is_file():
                tail = log_file.read_text()[-2000:]
                print(f"[simbench] MOOSE run.log tail:\n{tail}")
            raise
        print(f"[simbench] MOOSE finished in {time.perf_counter() - t1:.2f}s")

        exo_src = moose_out_dir / f"{exodus_stem}.e"
        exo_dst = out_dir / f"{exodus_stem}.e"
        shutil.copy2(exo_src, exo_dst)

    print(f"[simbench] Saved Exodus output: {exo_dst}")
    return exo_dst
