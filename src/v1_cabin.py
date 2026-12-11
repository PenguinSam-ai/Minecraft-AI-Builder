"""Generate a V1 9x9 cozy winter cabin schematic (Sponge Schematic v2)."""

from dataclasses import dataclass
from pathlib import Path
import nbtlib
from nbtlib import ByteArray, Compound, Int, IntArray, Short

# Minecraft 1.20.1 DataVersion (broadly compatible across 1.20+ and 1.21+)
DATA_VERSION = 3465

# Core cabin block states
AIR = "minecraft:air"
COBBLESTONE = "minecraft:cobblestone"
SPRUCE_PLANKS = "minecraft:spruce_planks"
SPRUCE_LOG_Y = "minecraft:spruce_log[axis=y]"
SPRUCE_LOG_Z = "minecraft:spruce_log[axis=z]"
SPRUCE_SLAB_BOTTOM = "minecraft:spruce_slab[type=bottom]"
SPRUCE_SLAB_TOP = "minecraft:spruce_slab[type=top]"
STAIR_EAST = "minecraft:spruce_stairs[facing=east,half=bottom,shape=straight]"
STAIR_WEST = "minecraft:spruce_stairs[facing=west,half=bottom,shape=straight]"

# Window panes pre-connected along their wall axis so they render cleanly in Litematica
GLASS_PANE_EW = "minecraft:glass_pane[east=true,west=true]"
GLASS_PANE_NS = "minecraft:glass_pane[north=true,south=true]"

# Two-block-tall front door (matching facing, hinge, and open=false)
DOOR_LOWER = "minecraft:spruce_door[facing=south,half=lower,hinge=left,open=false]"
DOOR_UPPER = "minecraft:spruce_door[facing=south,half=upper,hinge=left,open=false]"

BlockGrid = dict[tuple[int, int, int], str]


def trapdoor(facing: str, *, open_vertical: bool) -> str:
    """Return a spruce trapdoor block state for window trim or shutters."""
    open_state = "true" if open_vertical else "false"
    return f"minecraft:spruce_trapdoor[facing={facing},half=bottom,open={open_state}]"


@dataclass(frozen=True)
class CabinConfig:
    """Layout settings for the 9x9 cabin footprint, roof overhang, and trim margin."""

    cabin_width: int = 9
    cabin_length: int = 9
    wall_height: int = 3
    roof_overhang: int = 1
    side_trim_margin: int = 1

    @property
    def total_width(self) -> int:
        return self.cabin_width + (2 * self.side_trim_margin)

    @property
    def total_length(self) -> int:
        return self.cabin_length + (2 * self.roof_overhang)

    @property
    def total_height(self) -> int:
        # Floor (1) + walls + pitched roof layers up to ridge slab cap
        roof_layers = (self.cabin_width // 2) + 1
        return 1 + self.wall_height + roof_layers

    @property
    def x_start(self) -> int:
        return self.side_trim_margin

    @property
    def x_end(self) -> int:
        return self.x_start + self.cabin_width - 1

    @property
    def z_start(self) -> int:
        return self.roof_overhang

    @property
    def z_end(self) -> int:
        return self.z_start + self.cabin_length - 1


def add_floor(blocks: BlockGrid, config: CabinConfig) -> None:
    """Build the y=0 floor with log corners, cobblestone border, and plank interior."""
    for x in range(config.x_start, config.x_end + 1):
        for z in range(config.z_start, config.z_end + 1):
            is_corner = x in (config.x_start, config.x_end) and z in (
                config.z_start,
                config.z_end,
            )
            is_edge = x in (config.x_start, config.x_end) or z in (
                config.z_start,
                config.z_end,
            )
            if is_corner:
                blocks[(x, 0, z)] = SPRUCE_LOG_Y
            elif is_edge:
                blocks[(x, 0, z)] = COBBLESTONE
            else:
                blocks[(x, 0, z)] = SPRUCE_PLANKS


def add_window_framing(blocks: BlockGrid, config: CabinConfig) -> None:
    """Add exterior sills, top awnings, and side shutters around all windows."""
    center_x = (config.x_start + config.x_end) // 2
    center_z = (config.z_start + config.z_end) // 2

    def frame_z_wall(
        wall_z: int,
        outward_facing: str,
        window_xs: tuple[int, ...],
        shutter_xs: tuple[int, ...],
    ) -> None:
        trim_z = wall_z - 1 if outward_facing == "north" else wall_z + 1
        for x in window_xs:
            blocks[(x, 1, trim_z)] = SPRUCE_SLAB_TOP
            blocks[(x, 3, trim_z)] = trapdoor(outward_facing, open_vertical=False)
        for x in shutter_xs:
            blocks[(x, 2, trim_z)] = trapdoor(outward_facing, open_vertical=True)

    def frame_x_wall(
        wall_x: int,
        outward_facing: str,
        window_zs: tuple[int, ...],
        shutter_zs: tuple[int, ...],
    ) -> None:
        trim_x = wall_x - 1 if outward_facing == "west" else wall_x + 1
        for z in window_zs:
            blocks[(trim_x, 1, z)] = SPRUCE_SLAB_TOP
            blocks[(trim_x, 3, z)] = trapdoor(outward_facing, open_vertical=False)
        for z in shutter_zs:
            blocks[(trim_x, 2, z)] = trapdoor(outward_facing, open_vertical=True)

    # Front wall: two 1-wide windows flanking the doorway
    frame_z_wall(
        config.z_start,
        "north",
        window_xs=(center_x - 2, center_x + 2),
        shutter_xs=(center_x - 3, center_x - 1, center_x + 1, center_x + 3),
    )
    # Back wall: centered 3-wide window
    frame_z_wall(
        config.z_end,
        "south",
        window_xs=(center_x - 1, center_x, center_x + 1),
        shutter_xs=(center_x - 2, center_x + 2),
    )
    # Left and right walls: centered 3-wide windows
    side_windows = (center_z - 1, center_z, center_z + 1)
    side_shutters = (center_z - 2, center_z + 2)
    frame_x_wall(config.x_start, "west", side_windows, side_shutters)
    frame_x_wall(config.x_end, "east", side_windows, side_shutters)


def add_walls(blocks: BlockGrid, config: CabinConfig) -> None:
    """Build walls with spruce log corners, glass pane windows, and a spruce door."""
    center_x = (config.x_start + config.x_end) // 2
    center_z = (config.z_start + config.z_end) // 2

    for y in range(1, config.wall_height + 1):
        for x in range(config.x_start, config.x_end + 1):
            for z in range(config.z_start, config.z_end + 1):
                is_corner = x in (config.x_start, config.x_end) and z in (
                    config.z_start,
                    config.z_end,
                )
                is_wall = x in (config.x_start, config.x_end) or z in (
                    config.z_start,
                    config.z_end,
                )
                if not is_wall:
                    continue

                if is_corner:
                    blocks[(x, y, z)] = SPRUCE_LOG_Y
                elif z == config.z_start and x == center_x and y == 1:
                    blocks[(x, y, z)] = DOOR_LOWER
                elif z == config.z_start and x == center_x and y == 2:
                    blocks[(x, y, z)] = DOOR_UPPER
                elif (
                    z == config.z_start
                    and x in (center_x - 2, center_x + 2)
                    and y == 2
                ):
                    blocks[(x, y, z)] = GLASS_PANE_EW
                elif (
                    z == config.z_end
                    and x in (center_x - 1, center_x, center_x + 1)
                    and y == 2
                ):
                    blocks[(x, y, z)] = GLASS_PANE_EW
                elif (
                    x in (config.x_start, config.x_end)
                    and z in (center_z - 1, center_z, center_z + 1)
                    and y == 2
                ):
                    blocks[(x, y, z)] = GLASS_PANE_NS
                else:
                    blocks[(x, y, z)] = SPRUCE_PLANKS

    add_window_framing(blocks, config)

    # Keep the doorway approach (just outside and inside the door) explicitly clear
    for y in (1, 2):
        blocks[(center_x, y, config.z_start - 1)] = AIR
        blocks[(center_x, y, config.z_start + 1)] = AIR


def add_pitched_gable_roof(
    blocks: BlockGrid,
    x_start: int,
    x_end: int,
    z_start: int,
    z_end: int,
    base_y: int,
    overhang: int = 1,
) -> None:
    """Add a pitched stair gable roof with log-framed gables and a slab ridge cap."""
    half_span = (x_end - x_start) // 2
    center_x = x_start + half_span
    roof_z_start = z_start - overhang
    roof_z_end = z_end + overhang

    # Sloped stair layers stepping inward from left and right eaves
    for step in range(half_span):
        y = base_y + step
        left_x = x_start + step
        right_x = x_end - step

        for z in range(roof_z_start, roof_z_end + 1):
            blocks[(left_x, y, z)] = STAIR_EAST
            blocks[(right_x, y, z)] = STAIR_WEST

        # On front and back wall planes, frame angled gable edges with logs and fill planks
        for gable_z in (z_start, z_end):
            for x in range(left_x + 1, right_x):
                is_gable_edge = x in (left_x + 1, right_x - 1)
                blocks[(x, y, gable_z)] = SPRUCE_LOG_Y if is_gable_edge else SPRUCE_PLANKS

    # Continuous timber ridge beam + half-slab ridge cap along the roof peak
    ridge_beam_y = base_y + half_span - 1
    ridge_cap_y = base_y + half_span
    for z in range(roof_z_start, roof_z_end + 1):
        blocks[(center_x, ridge_beam_y, z)] = SPRUCE_LOG_Z
        blocks[(center_x, ridge_cap_y, z)] = SPRUCE_SLAB_BOTTOM


def build_cabin_blocks(config: CabinConfig) -> BlockGrid:
    """Assemble the complete cabin block grid from floor, walls, and roof helpers."""
    blocks: BlockGrid = {}
    add_floor(blocks, config)
    add_walls(blocks, config)
    add_pitched_gable_roof(
        blocks,
        x_start=config.x_start,
        x_end=config.x_end,
        z_start=config.z_start,
        z_end=config.z_end,
        base_y=config.wall_height + 1,
        overhang=config.roof_overhang,
    )
    return blocks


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


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    output_path = repo_root / "schematics" / "v1_cabin.schem"

    config = CabinConfig()
    blocks = build_cabin_blocks(config)
    save_schematic(
        blocks,
        width=config.total_width,
        height=config.total_height,
        length=config.total_length,
        output_path=output_path,
    )
    print(
        f"Created schematic: {output_path} "
        f"({config.total_width}x{config.total_height}x{config.total_length})"
    )


if __name__ == "__main__":
    main()
