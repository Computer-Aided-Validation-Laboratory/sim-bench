"""Export Exodus simulation outputs to Riley-ready CSV datasets."""

from __future__ import annotations

from pathlib import Path
import numpy as np
import riley

from simbench.catalog import get_sim_spec


def _map_surface_to_volume_indices(
    vol_coords: np.ndarray,
    surf_coords: np.ndarray,
) -> np.ndarray:
    """Map each surface node coordinate back to its volume node index."""
    coord_to_idx: dict[tuple[float, ...], int] = {}
    for node_idx, coord in enumerate(vol_coords):
        key = tuple(float(val) for val in coord)
        if key in coord_to_idx:
            raise ValueError("Duplicate node coordinate in volume mesh.")
        coord_to_idx[key] = node_idx

    surf_node_idxs = np.empty(surf_coords.shape[0], dtype=np.int64)
    for ii, coord in enumerate(surf_coords):
        key = tuple(float(val) for val in coord)
        if key not in coord_to_idx:
            raise ValueError(
                f"Surface coordinate {key} not found in volume mesh."
            )
        surf_node_idxs[ii] = coord_to_idx[key]
    return surf_node_idxs


def _fallback_cylinder_uvs(
    coords: np.ndarray,
    uv_span_max: float,
) -> np.ndarray:
    """Compute simple cylindrical UVs around the Y axis."""
    theta = np.arctan2(coords[:, 0], coords[:, 2])
    u_coord = (theta / (2.0 * np.pi) + 0.5) % 1.0
    y_min = float(np.min(coords[:, 1]))
    y_max = float(np.max(coords[:, 1]))
    y_span = max(y_max - y_min, 1e-12)
    v_coord = (coords[:, 1] - y_min) / y_span
    margin = 0.5 * (1.0 - uv_span_max)
    u_scaled = margin + uv_span_max * u_coord
    v_scaled = margin + uv_span_max * v_coord
    return np.column_stack((u_scaled, v_scaled))


def exodus_to_riley(
    exodus_path: Path,
    sim_tag: str,
    output_dir: Path,
    texture_size: tuple[int, int] = (2464, 2056),
    uv_span_max: float = 0.9,
) -> Path:
    """Extract Riley-ready CSVs (coords, connect, displacements, UVs)."""
    spec = get_sim_spec(sim_tag)
    disp_keys = (
        ("disp_x", "disp_y")
        if spec.dims == 2
        else ("disp_x", "disp_y", "disp_z")
    )

    print(f"[simbench] Loading Exodus: {exodus_path}")
    sim = riley.load_exodus(exodus_path, disp_keys=disp_keys)
    if sim.disp is None or len(sim.disp) < spec.dims:
        raise ValueError(
            f"Exodus file missing {spec.dims}D displacement fields."
        )

    block = next(iter(sim.elem_blocks.values()))
    convention = riley.ConnectConvention(
        block.elem_type,
        riley.EConnectAxis.ROW,
        1,
        node_order=riley.ENodeOrder.EXODUS,
    )
    mesh = riley.convert_mesh(sim.coords, block.connect, convention)
    riley.verify_mesh(mesh)

    if spec.dims == 3:
        surface = riley.extract_surface(mesh)
        riley.verify_mesh(surface)
        node_idxs = _map_surface_to_volume_indices(
            mesh.coords, surface.coords
        )
        out_coords = surface.coords
        out_connect = surface.connect
    else:
        node_idxs = np.arange(mesh.coords.shape[0], dtype=np.int64)
        out_coords = mesh.coords
        out_connect = mesh.connect

    if spec.uv_mode == "cylinder":
        if hasattr(riley, "split_mesh_cylinder_uvs"):
            (
                out_coords,
                out_connect,
                uvs,
                split_to_surf,
            ) = riley.split_mesh_cylinder_uvs(
                out_coords,
                out_connect,
                texture_size,
                axis=(0.0, 1.0, 0.0),
                origin=(0.0, 0.0, 0.0),
                seam_direction=(0.0, 0.0, -1.0),
                uv_span_max=uv_span_max,
            )
            node_idxs = node_idxs[split_to_surf]
        else:
            uvs = _fallback_cylinder_uvs(out_coords, uv_span_max)
    else:
        coords_3d = out_coords
        if coords_3d.shape[1] == 2:
            zeros = np.zeros((coords_3d.shape[0], 1), dtype=np.float64)
            coords_3d = np.hstack((coords_3d, zeros))
        uvs = riley.project_uvs_planar_centered(
            coords_3d,
            texture_size=texture_size,
            uv_span_max=uv_span_max,
        )

    output_dir.mkdir(parents=True, exist_ok=True)
    np.savetxt(output_dir / "coords.csv", out_coords, delimiter=",")
    np.savetxt(
        output_dir / "connect.csv",
        out_connect,
        delimiter=",",
        fmt="%d",
    )
    np.savetxt(
        output_dir / "field_disp_x.csv",
        sim.disp[0][node_idxs],
        delimiter=",",
    )
    np.savetxt(
        output_dir / "field_disp_y.csv",
        sim.disp[1][node_idxs],
        delimiter=",",
    )
    if spec.dims == 3:
        np.savetxt(
            output_dir / "field_disp_z.csv",
            sim.disp[2][node_idxs],
            delimiter=",",
        )
    np.savetxt(output_dir / "uvs.csv", uvs, delimiter=",")

    print(f"[simbench] Saved Riley CSV datasets to {output_dir}")
    return output_dir
