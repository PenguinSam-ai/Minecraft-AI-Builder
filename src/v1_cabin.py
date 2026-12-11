"""Generate a cabin schematic (.schem) from defaults or a validated JSON spec."""

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Any
import nbtlib
from nbtlib import ByteArray, Compound, Int, IntArray, Short

try:
    from build_spec import CabinSpec, load_spec_file
except ImportError:
    from src.build_spec import CabinSpec, load_spec_file

# Minecraft 1.20.1 DataVersion (broadly compatible across 1.20+ and 1.21+)
DATA_VERSION = 3465
AIR = "minecraft:air"

FOUNDATION_WALL_MAP = {
    "cobblestone": "minecraft:cobblestone_wall",
    "stone_bricks": "minecraft:stone_brick_wall",
    "mossy_cobblestone": "minecraft:mossy_cobblestone_wall",
    "deepslate_bricks": "minecraft:deepslate_brick_wall",
}

BlockGrid = dict[tuple[int, int, int], str]


@dataclass(frozen=True)
class CabinMaterials:
    """Resolved Minecraft block states derived from a CabinSpec."""

    foundation: str
    wall: str
    chimney_cap: str
    planks: str
    fence: str
    log_y: str
    log_z: str
    slab_bottom: str
    slab_top: str
    stair_east: str
    stair_west: str
    door_lower: str
    door_upper: str
    glass_pane_ew: str
    glass_pane_ns: str
    trim_wood: str

    @classmethod
    def from_spec(cls, spec: CabinSpec) -> "CabinMaterials":
        p = spec.primary_wood
        t = spec.trim_wood
        foundation = f"minecraft:{spec.foundation_block}"
        planks = f"minecraft:{p}_planks"
        wall = foundation if spec.wall_material == "stone" else planks
        return cls(
            foundation=foundation,
            wall=wall,
            chimney_cap=FOUNDATION_WALL_MAP[spec.foundation_block],
            planks=planks,
            fence=f"minecraft:{t}_fence",
            log_y=f"minecraft:{t}_log[axis=y]",
            log_z=f"minecraft:{t}_log[axis=z]",
            slab_bottom=f"minecraft:{p}_slab[type=bottom]",
            slab_top=f"minecraft:{t}_slab[type=top]",
            stair_east=f"minecraft:{p}_stairs[facing=east,half=bottom,shape=straight]",
            stair_west=f"minecraft:{p}_stairs[facing=west,half=bottom,shape=straight]",
            door_lower=f"minecraft:{t}_door[facing=south,half=lower,hinge=left,open=false]",
            door_upper=f"minecraft:{t}_door[facing=south,half=upper,hinge=left,open=false]",
            glass_pane_ew="minecraft:glass_pane[east=true,west=true]",
            glass_pane_ns="minecraft:glass_pane[north=true,south=true]",
            trim_wood=t,
        )

    def trapdoor(self, facing: str, *, open_vertical: bool) -> str:
        open_state = "true" if open_vertical else "false"
        return (
            f"minecraft:{self.trim_wood}_trapdoor"
            f"[facing={facing},half=bottom,open={open_state}]"
        )


@dataclass(frozen=True)
class CabinLayout:
    """Computed 3D bounds for a CabinSpec including overhangs, balconies, and trim margins."""

    spec: CabinSpec
    roof_overhang: int = 1
    side_trim_margin: int = 1

    @property
    def balcony_overhang(self) -> int:
        return 2 if self.spec.has_balcony else 0

    @property
    def x_margin(self) -> int:
        return max(self.side_trim_margin, self.balcony_overhang)

    @property
    def z_margin(self) -> int:
        return max(self.roof_overhang, self.balcony_overhang)

    @property
    def total_width(self) -> int:
        return self.spec.width + (2 * self.x_margin)

    @property
    def total_length(self) -> int:
        return self.spec.length + (2 * self.z_margin)

    @property
    def balcony_y(self) -> int:
        return max(3, self.spec.wall_height - 3)

    @property
    def roof_base_y(self) -> int:
        return self.spec.wall_height + 1

    @property
    def roof_peak_y(self) -> int:
        if self.spec.roof_style == "flat_roof":
            return self.roof_base_y + 1
        return self.roof_base_y + (self.spec.width // 2)

    @property
    def total_height(self) -> int:
        top_y = self.roof_peak_y
        if self.spec.has_chimney:
            top_y = max(top_y, self.roof_peak_y + 1)
        return top_y + 1

    @property
    def x_start(self) -> int:
        return self.x_margin

    @property
    def x_end(self) -> int:
        return self.x_start + self.spec.width - 1

    @property
    def z_start(self) -> int:
        return self.z_margin

    @property
    def z_end(self) -> int:
        return self.z_start + self.spec.length - 1


def add_floor(blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials) -> None:
    """Build the y=0 floor with log corners, foundation border, and plank interior."""
    for x in range(layout.x_start, layout.x_end + 1):
        for z in range(layout.z_start, layout.z_end + 1):
            is_corner = x in (layout.x_start, layout.x_end) and z in (
                layout.z_start,
                layout.z_end,
            )
            is_edge = x in (layout.x_start, layout.x_end) or z in (
                layout.z_start,
                layout.z_end,
            )
            if is_corner:
                blocks[(x, 0, z)] = mat.log_y
            elif is_edge:
                blocks[(x, 0, z)] = mat.foundation
            else:
                blocks[(x, 0, z)] = mat.planks


def add_window_framing(
    blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials
) -> None:
    """Add exterior sills, top awnings, and side shutters around windows."""
    center_x = (layout.x_start + layout.x_end) // 2
    center_z = (layout.z_start + layout.z_end) // 2

    def frame_z_wall(
        wall_z: int,
        outward_facing: str,
        window_xs: tuple[int, ...],
        shutter_xs: tuple[int, ...],
    ) -> None:
        trim_z = wall_z - 1 if outward_facing == "north" else wall_z + 1
        for x in window_xs:
            blocks[(x, 1, trim_z)] = mat.slab_top
            blocks[(x, 3, trim_z)] = mat.trapdoor(outward_facing, open_vertical=False)
        for x in shutter_xs:
            if layout.x_start < x < layout.x_end:
                blocks[(x, 2, trim_z)] = mat.trapdoor(
                    outward_facing, open_vertical=True
                )

    def frame_x_wall(
        wall_x: int,
        outward_facing: str,
        window_zs: tuple[int, ...],
        shutter_zs: tuple[int, ...],
    ) -> None:
        trim_x = wall_x - 1 if outward_facing == "west" else wall_x + 1
        for z in window_zs:
            blocks[(trim_x, 1, z)] = mat.slab_top
            blocks[(trim_x, 3, z)] = mat.trapdoor(outward_facing, open_vertical=False)
        for z in shutter_zs:
            if layout.z_start < z < layout.z_end:
                blocks[(trim_x, 2, z)] = mat.trapdoor(
                    outward_facing, open_vertical=True
                )

    frame_z_wall(
        layout.z_start,
        "north",
        window_xs=(center_x - 2, center_x + 2),
        shutter_xs=(center_x - 3, center_x - 1, center_x + 1, center_x + 3),
    )
    frame_z_wall(
        layout.z_end,
        "south",
        window_xs=(center_x - 1, center_x, center_x + 1),
        shutter_xs=(center_x - 2, center_x + 2),
    )
    side_windows = (center_z - 1, center_z, center_z + 1)
    side_shutters = (center_z - 2, center_z + 2)
    frame_x_wall(layout.x_start, "west", side_windows, side_shutters)
    frame_x_wall(layout.x_end, "east", side_windows, side_shutters)


def add_walls(blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials) -> None:
    """Build walls with log corners, a two-block door, and configured windows."""
    center_x = (layout.x_start + layout.x_end) // 2
    center_z = (layout.z_start + layout.z_end) // 2
    use_panes = layout.spec.window_style in ("framed_panes", "simple_panes")

    for y in range(1, layout.spec.wall_height + 1):
        for x in range(layout.x_start, layout.x_end + 1):
            for z in range(layout.z_start, layout.z_end + 1):
                is_corner = x in (layout.x_start, layout.x_end) and z in (
                    layout.z_start,
                    layout.z_end,
                )
                is_wall = x in (layout.x_start, layout.x_end) or z in (
                    layout.z_start,
                    layout.z_end,
                )
                if not is_wall:
                    continue

                if is_corner:
                    blocks[(x, y, z)] = mat.log_y
                elif z == layout.z_start and x == center_x and y == 1:
                    blocks[(x, y, z)] = mat.door_lower
                elif z == layout.z_start and x == center_x and y == 2:
                    blocks[(x, y, z)] = mat.door_upper
                elif (
                    z == layout.z_start
                    and x in (center_x - 2, center_x + 2)
                    and y == 2
                ):
                    blocks[(x, y, z)] = mat.glass_pane_ew if use_panes else AIR
                elif (
                    z == layout.z_end
                    and x in (center_x - 1, center_x, center_x + 1)
                    and y == 2
                ):
                    blocks[(x, y, z)] = mat.glass_pane_ew if use_panes else AIR
                elif (
                    x in (layout.x_start, layout.x_end)
                    and z in (center_z - 1, center_z, center_z + 1)
                    and y == 2
                ):
                    blocks[(x, y, z)] = mat.glass_pane_ns if use_panes else AIR
                elif (
                    layout.spec.wall_height >= 8
                    and y == 5
                    and (not layout.spec.has_balcony or y < layout.balcony_y - 1)
                    and z in (layout.z_start, layout.z_end)
                    and x == center_x
                ):
                    blocks[(x, y, z)] = mat.glass_pane_ew if use_panes else AIR
                elif (
                    layout.spec.wall_height >= 8
                    and y == 5
                    and (not layout.spec.has_balcony or y < layout.balcony_y - 1)
                    and x in (layout.x_start, layout.x_end)
                    and z == center_z
                ):
                    blocks[(x, y, z)] = mat.glass_pane_ns if use_panes else AIR
                else:
                    blocks[(x, y, z)] = mat.wall

    if layout.spec.window_style == "framed_panes":
        add_window_framing(blocks, layout, mat)

    # Keep the doorway approach (just outside and inside the door) explicitly clear
    for y in (1, 2):
        blocks[(center_x, y, layout.z_start - 1)] = AIR
        blocks[(center_x, y, layout.z_start + 1)] = AIR


def add_balcony(blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials) -> None:
    """Add an upper interior landing, wrap-around wooden balcony, railing, and doorway."""
    by = layout.balcony_y
    center_x = (layout.x_start + layout.x_end) // 2
    center_z = (layout.z_start + layout.z_end) // 2
    use_panes = layout.spec.window_style in ("framed_panes", "simple_panes")

    # Upper interior wooden floor at balcony level
    for x in range(layout.x_start + 1, layout.x_end):
        for z in range(layout.z_start + 1, layout.z_end):
            blocks[(x, by, z)] = mat.planks

    # 2-block wrap-around wooden deck with outer fence railing and slab supports
    bx_start, bx_end = layout.x_start - 2, layout.x_end + 2
    bz_start, bz_end = layout.z_start - 2, layout.z_end + 2
    for x in range(bx_start, bx_end + 1):
        for z in range(bz_start, bz_end + 1):
            inside_tower = (
                layout.x_start <= x <= layout.x_end
                and layout.z_start <= z <= layout.z_end
            )
            if inside_tower:
                continue

            blocks[(x, by, z)] = mat.planks
            if x in (bx_start, bx_end) or z in (bz_start, bz_end):
                blocks[(x, by + 1, z)] = mat.fence
            elif (
                x in (layout.x_start - 1, layout.x_end + 1)
                and z in (layout.z_start - 1, center_z, layout.z_end + 1)
            ) or (
                z in (layout.z_start - 1, layout.z_end + 1) and x == center_x
            ):
                blocks[(x, by - 1, z)] = mat.slab_top

    # Upper doorway onto the front balcony and lookout windows on the other 3 walls
    for y in (by + 1, by + 2):
        if y <= layout.spec.wall_height:
            blocks[(center_x, y, layout.z_start)] = AIR

    if by + 2 <= layout.spec.wall_height:
        pane_ew = mat.glass_pane_ew if use_panes else AIR
        pane_ns = mat.glass_pane_ns if use_panes else AIR
        blocks[(center_x, by + 2, layout.z_end)] = pane_ew
        blocks[(layout.x_start, by + 2, center_z)] = pane_ns
        blocks[(layout.x_end, by + 2, center_z)] = pane_ns


def add_pitched_gable_roof(
    blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials
) -> None:
    """Add a pitched stair gable roof with log-framed gables and a ridge cap."""
    half_span = (layout.x_end - layout.x_start) // 2
    center_x = layout.x_start + half_span
    roof_z_start = layout.z_start - layout.roof_overhang
    roof_z_end = layout.z_end + layout.roof_overhang

    for step in range(half_span):
        y = layout.roof_base_y + step
        left_x = layout.x_start + step
        right_x = layout.x_end - step

        for z in range(roof_z_start, roof_z_end + 1):
            blocks[(left_x, y, z)] = mat.stair_east
            blocks[(right_x, y, z)] = mat.stair_west

        for gable_z in (layout.z_start, layout.z_end):
            for x in range(left_x + 1, right_x):
                is_gable_edge = x in (left_x + 1, right_x - 1)
                blocks[(x, y, gable_z)] = mat.log_y if is_gable_edge else mat.planks

    ridge_beam_y = layout.roof_base_y + half_span - 1
    ridge_cap_y = layout.roof_base_y + half_span
    ridge_cap = "minecraft:snow[layers=4]" if layout.spec.snow_roof else mat.slab_bottom
    for z in range(roof_z_start, roof_z_end + 1):
        blocks[(center_x, ridge_beam_y, z)] = mat.log_z
        blocks[(center_x, ridge_cap_y, z)] = ridge_cap


def add_flat_roof(
    blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials
) -> None:
    """Add a flat plank roof deck with a raised slab rim and optional snow layer."""
    roof_z_start = layout.z_start - layout.roof_overhang
    roof_z_end = layout.z_end + layout.roof_overhang
    deck_y = layout.roof_base_y
    rim_y = deck_y + 1

    for x in range(layout.x_start, layout.x_end + 1):
        for z in range(roof_z_start, roof_z_end + 1):
            blocks[(x, deck_y, z)] = mat.planks
            is_rim = x in (layout.x_start, layout.x_end) or z in (
                roof_z_start,
                roof_z_end,
            )
            if is_rim:
                blocks[(x, rim_y, z)] = mat.slab_bottom
            elif layout.spec.snow_roof:
                blocks[(x, rim_y, z)] = "minecraft:snow[layers=1]"


def add_chimney(
    blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials
) -> None:
    """Add a stone chimney in the back-left corner rising cleanly above the roof."""
    chimney_x = layout.x_start + 1
    chimney_z = layout.z_end - 1
    shaft_top_y = layout.roof_peak_y

    for y in range(1, shaft_top_y + 1):
        blocks[(chimney_x, y, chimney_z)] = mat.foundation
    blocks[(chimney_x, shaft_top_y + 1, chimney_z)] = mat.chimney_cap


def build_cabin_from_spec(spec: CabinSpec) -> tuple[BlockGrid, CabinLayout]:
    """Assemble a complete cabin block grid and layout from a validated CabinSpec."""
    layout = CabinLayout(spec=spec)
    materials = CabinMaterials.from_spec(spec)
    blocks: BlockGrid = {}

    add_floor(blocks, layout, materials)
    add_walls(blocks, layout, materials)

    if spec.has_balcony:
        add_balcony(blocks, layout, materials)

    if spec.roof_style == "flat_roof":
        add_flat_roof(blocks, layout, materials)
    else:
        add_pitched_gable_roof(blocks, layout, materials)

    if spec.has_chimney:
        add_chimney(blocks, layout, materials)

    return blocks, layout


def build_cabin_from_dict(data: dict[str, Any]) -> tuple[BlockGrid, CabinLayout]:
    """Validate a JSON-style dictionary and build the corresponding cabin blocks."""
    spec = CabinSpec.from_dict(data)
    return build_cabin_from_spec(spec)


def encode_varints(values: list[int]) -> list[int]:
    """Encode non-negative palette indices as signed-byte varints for Sponge v2."""
    encoded: list[int] = []
    for value in values:
        while True:
            byte = value & 0x7F
            value >>= 7
            if value != 0:
                byte |= 0x80
            # nbtlib.ByteArray stores signed 8-bit integers (-128..127)
            encoded.append(byte - 256 if byte >= 128 else byte)
            if value == 0:
                break
    return encoded


def save_schematic(
    blocks: BlockGrid,
    width: int,
    height: int,
    length: int,
    output_path: Path,
) -> None:
    """Write the block dictionary as a gzipped Sponge Schematic v2 (.schem) file."""
    palette: dict[str, int] = {AIR: 0}
    block_indices: list[int] = []

    # Sponge v2 stores blocks in Y -> Z -> X order
    for y in range(height):
        for z in range(length):
            for x in range(width):
                block_state = blocks.get((x, y, z), AIR)
                if block_state not in palette:
                    palette[block_state] = len(palette)
                block_indices.append(palette[block_state])

    nbt_palette = Compound({name: Int(idx) for name, idx in palette.items()})

    schematic = Compound(
        {
            "Version": Int(2),
            "DataVersion": Int(DATA_VERSION),
            "Width": Short(width),
            "Height": Short(height),
            "Length": Short(length),
            "Offset": IntArray([0, 0, 0]),
            "Metadata": Compound(
                {
                    "WEOffsetX": Int(-(width // 2)),
                    "WEOffsetY": Int(0),
                    "WEOffsetZ": Int(-(length // 2)),
                }
            ),
            "PaletteMax": Int(len(palette)),
            "Palette": nbt_palette,
            "BlockData": ByteArray(encode_varints(block_indices)),
        }
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    nbt_file = nbtlib.File(schematic, gzipped=True, root_name="Schematic")
    nbt_file.save(output_path)


def generate_schematic_from_spec(spec: CabinSpec, output_path: Path) -> CabinLayout:
    """Build and write a .schem file from a validated CabinSpec."""
    blocks, layout = build_cabin_from_spec(spec)
    save_schematic(
        blocks,
        width=layout.total_width,
        height=layout.total_height,
        length=layout.total_length,
        output_path=output_path,
    )
    return layout


def generate_schematic_from_dict(
    data: dict[str, Any], output_path: Path
) -> CabinLayout:
    """Validate a JSON dictionary and write a .schem file."""
    spec = CabinSpec.from_dict(data)
    return generate_schematic_from_spec(spec, output_path)


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    default_out = repo_root / "schematics" / "v1_cabin.schem"

    parser = argparse.ArgumentParser(
        description="Generate a Minecraft cabin schematic (.schem) from a JSON spec."
    )
    parser.add_argument(
        "--spec",
        type=Path,
        default=None,
        help="Path to a JSON spec file. Uses V1 cabin defaults when omitted.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=default_out,
        help=f"Output .schem file path (default: {default_out}).",
    )
    args = parser.parse_args()

    spec = load_spec_file(args.spec) if args.spec else CabinSpec()
    layout = generate_schematic_from_spec(spec, args.out)
    print(
        f"Created schematic: {args.out} "
        f"({layout.total_width}x{layout.total_height}x{layout.total_length})"
    )


if __name__ == "__main__":
    main()
