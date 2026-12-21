"""Package data access for bundled Exodus files and simulation decks."""

from __future__ import annotations

from importlib import resources
from pathlib import Path
import shutil

from simbench.catalog import get_sim_spec


def get_sim_dir(sim_tag: str) -> Path:
    """Return the package directory containing .geo and .i files."""
    spec = get_sim_spec(sim_tag)
    ref = resources.files("simbench").joinpath("sims", spec.sim_subdir)
    return Path(str(ref))


def get_meshes_dir() -> Path:
    """Return the package directory containing bundled Exodus files."""
    ref = resources.files("simbench").joinpath("meshes")
    return Path(str(ref))


def get_packaged_exodus(
    sim_tag: str,
    material: str,
    mesh_type: str,
    mesh_ref: int | None = None,
) -> Path:
    """Return the path to a bundled Exodus file, raising if missing."""
    spec = get_sim_spec(sim_tag)
    exo_name = spec.exodus_filename(material, mesh_type, mesh_ref)
    exo_path = get_meshes_dir() / exo_name
    if not exo_path.is_file():
        raise FileNotFoundError(
            f"Packaged Exodus file not found: {exo_name}. "
            f"Run 'simbench solve --sim={sim_tag} --material={material} "
            f"--mesh={mesh_type}' to generate it."
        )
    return exo_path


def copy_packaged_exodus(
    sim_tag: str,
    material: str,
    mesh_type: str,
    out_dir: Path,
    mesh_ref: int | None = None,
) -> Path:
    """Copy a bundled Exodus file to out_dir and return the destination."""
    src = get_packaged_exodus(sim_tag, material, mesh_type, mesh_ref)
    out_dir.mkdir(parents=True, exist_ok=True)
    dst = out_dir / src.name
    shutil.copy2(src, dst)
    return dst
