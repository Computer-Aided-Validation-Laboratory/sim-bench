"""Catalog of benchmark simulations and their mesh/material metadata."""

from __future__ import annotations

from dataclasses import dataclass

VALID_MESHES: tuple[str, ...] = (
    "tri3",
    "tri6",
    "quad4",
    "quad8",
    "quad9",
)
VALID_MATERIALS: tuple[str, ...] = ("elastic", "plastic")
MATERIAL_SHORT: dict[str, str] = {
    "elastic": "elas",
    "plastic": "plas",
}
VALID_FIELDS: tuple[str, ...] = (
    "none",
    "strain",
    "stress",
    "stress_strain",
)

MESH_ORDER: dict[str, int] = {
    "tri3": 1,
    "tri6": 2,
    "quad4": 1,
    "quad8": 2,
    "quad9": 2,
}


@dataclass(frozen=True)
class SimSpec:
    """Metadata describing a benchmark simulation case."""

    tag: str
    base_name: str
    dims: int
    sim_subdir: str
    uv_mode: str
    materials: dict[str, str]
    default_mesh: str = "tri6"
    default_mesh_size: float = 2.0
    default_mesh_ref: int = 2

    def geo_filename(self, mesh_type: str) -> str:
        """Return the .geo filename for the given surface mesh type."""
        return f"{self.base_name}_{self.dims}d_{mesh_type}.geo"

    def msh_filename(self, mesh_type: str) -> str:
        """Return the .msh filename for the given surface mesh type."""
        return f"{self.base_name}_{self.dims}d_{mesh_type}.msh"

    def exodus_stem(
        self,
        material: str,
        mesh_type: str,
        mesh_ref: int | None = None,
    ) -> str:
        """Return the base stem for the Exodus output file."""
        mat_short = MATERIAL_SHORT[material]
        ref = self.default_mesh_ref if mesh_ref is None else mesh_ref
        return (
            f"{self.base_name}_{self.dims}d_{mat_short}_"
            f"{mesh_type}_meshref{ref}"
        )

    def exodus_filename(
        self,
        material: str,
        mesh_type: str,
        mesh_ref: int | None = None,
    ) -> str:
        """Return the .e Exodus filename."""
        return f"{self.exodus_stem(material, mesh_type, mesh_ref)}.e"

    def moose_filename(self, material: str) -> str:
        """Return the MOOSE .i filename for the given material."""
        if material not in self.materials:
            raise ValueError(
                f"Material '{material}' not supported for '{self.tag}'."
            )
        return self.materials[material]


SIM_CATALOG: dict[str, SimSpec] = {
    "platenotch2d": SimSpec(
        tag="platenotch2d",
        base_name="platenotch",
        dims=2,
        sim_subdir="plates",
        uv_mode="planar",
        materials={
            "elastic": "platenotch2d_elas.i",
            "plastic": "platenotch2d_plas.i",
        },
        default_mesh="tri6",
        default_mesh_size=2.0,
        default_mesh_ref=4,
    ),
    "platenotch3d": SimSpec(
        tag="platenotch3d",
        base_name="platenotch",
        dims=3,
        sim_subdir="plates",
        uv_mode="planar",
        materials={
            "elastic": "platenotch3d_elas.i",
            "plastic": "platenotch3d_plas.i",
        },
        default_mesh="tri6",
        default_mesh_size=2.0,
        default_mesh_ref=2,
    ),
    "platehole2d": SimSpec(
        tag="platehole2d",
        base_name="platehole",
        dims=2,
        sim_subdir="plates",
        uv_mode="planar",
        materials={
            "elastic": "platehole2d_elas.i",
            "plastic": "platehole2d_plas.i",
        },
        default_mesh="quad8",
        default_mesh_size=2.0,
        default_mesh_ref=4,
    ),
    "platehole3d": SimSpec(
        tag="platehole3d",
        base_name="platehole",
        dims=3,
        sim_subdir="plates",
        uv_mode="planar",
        materials={
            "elastic": "platehole3d_elas.i",
            "plastic": "platehole3d_plas.i",
        },
        default_mesh="quad8",
        default_mesh_size=2.0,
        default_mesh_ref=2,
    ),
    "cylinder": SimSpec(
        tag="cylinder",
        base_name="cylinder",
        dims=3,
        sim_subdir="cylinder",
        uv_mode="cylinder",
        materials={
            "elastic": "cylinder_elas.i",
            "plastic": "cylinder_plas.i",
        },
        default_mesh="tri6",
        default_mesh_size=5.0,
        default_mesh_ref=1,
    ),
    "dumbbell": SimSpec(
        tag="dumbbell",
        base_name="dumbbell",
        dims=3,
        sim_subdir="dumbbells",
        uv_mode="cylinder",
        materials={
            "elastic": "dumbbell_elas.i",
            "plastic": "dumbbell_plas.i",
        },
        default_mesh="tri6",
        default_mesh_size=3.0,
        default_mesh_ref=1,
    ),
    "notchround": SimSpec(
        tag="notchround",
        base_name="notchround",
        dims=3,
        sim_subdir="notchround",
        uv_mode="cylinder",
        materials={
            "elastic": "notchround_elas.i",
            "plastic": "notchround_plas.i",
        },
        default_mesh="tri6",
        default_mesh_size=2.5,
        default_mesh_ref=1,
    ),
}


def get_sim_spec(sim_tag: str) -> SimSpec:
    """Look up a SimSpec by tag, raising ValueError if unknown."""
    if sim_tag not in SIM_CATALOG:
        valid = ", ".join(sorted(SIM_CATALOG))
        raise ValueError(
            f"Unknown simulation '{sim_tag}'. Valid options: {valid}"
        )
    return SIM_CATALOG[sim_tag]
