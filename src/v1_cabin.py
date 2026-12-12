"""Generate a building schematic (.schem) from defaults or a validated JSON spec."""

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Any
import nbtlib
from nbtlib import ByteArray, Compound, Int, IntArray, Short

try:
    from build_spec import CabinSpec, load_spec_file
    from primitives import (
        AIR,
        STONE_TEXTURES,
        BlockGrid,
        build_beam_frame,
        build_corner_pillars,
        build_domed_roof,
        build_flat_roof_deck,
        build_forge_station,
        build_interior_floor_with_ladder,
        build_masked_platform,
        build_masked_shell,
        build_pitched_roof,
        build_platform,
        build_railing_ring,
        build_side_wing,
        build_stacked_crown,
        build_wall_shell,
        compute_bay_centers,
        compute_bay_dividers,
        footprint_mask,
        furnish_room_layer,
        mask_perimeter,
        pick_textured_block,
        place_barrel,
        place_trapdoor_planter,
        resolve_curved_glass,
        select_radial_anchors,
    )
except ImportError:
    from src.build_spec import CabinSpec, load_spec_file
    from src.primitives import (
        AIR,
        STONE_TEXTURES,
        BlockGrid,
        build_beam_frame,
        build_corner_pillars,
        build_domed_roof,
        build_flat_roof_deck,
        build_forge_station,
        build_interior_floor_with_ladder,
        build_masked_platform,
        build_masked_shell,
        build_pitched_roof,
        build_platform,
        build_railing_ring,
        build_side_wing,
        build_stacked_crown,
        build_wall_shell,
        compute_bay_centers,
        compute_bay_dividers,
        footprint_mask,
        furnish_room_layer,
        mask_perimeter,
        pick_textured_block,
        place_barrel,
        place_trapdoor_planter,
        resolve_curved_glass,
        select_radial_anchors,
    )

# Minecraft 1.20.1 DataVersion (broadly compatible across 1.20+ and 1.21+)
DATA_VERSION = 3465

FOUNDATION_WALL_MAP = {
    "cobblestone": "minecraft:cobblestone_wall",
    "stone_bricks": "minecraft:stone_brick_wall",
    "mossy_cobblestone": "minecraft:mossy_cobblestone_wall",
    "deepslate_bricks": "minecraft:deepslate_brick_wall",
}

<<<<<<< Updated upstream
=======
FOUNDATION_SLAB_MAP = {
    "cobblestone": "minecraft:cobblestone_slab[type=bottom]",
    "stone_bricks": "minecraft:stone_brick_slab[type=bottom]",
    "mossy_cobblestone": "minecraft:mossy_cobblestone_slab[type=bottom]",
    "deepslate_bricks": "minecraft:deepslate_brick_slab[type=bottom]",
}

AWNING_COLOR_MAP = {
    "red_white": (
        "minecraft:red_wool",
        "minecraft:white_wool",
        "minecraft:red_carpet",
        "minecraft:white_carpet",
    ),
    "pink_white": (
        "minecraft:pink_wool",
        "minecraft:white_wool",
        "minecraft:pink_carpet",
        "minecraft:white_carpet",
    ),
    "blue_white": (
        "minecraft:light_blue_wool",
        "minecraft:white_wool",
        "minecraft:light_blue_carpet",
        "minecraft:white_carpet",
    ),
    "yellow_white": (
        "minecraft:yellow_wool",
        "minecraft:white_wool",
        "minecraft:yellow_carpet",
        "minecraft:white_carpet",
    ),
    "green_white": (
        "minecraft:green_wool",
        "minecraft:white_wool",
        "minecraft:green_carpet",
        "minecraft:white_carpet",
    ),
}

POTTED_FLOWERS = (
    "minecraft:potted_pink_tulip",
    "minecraft:potted_poppy",
    "minecraft:potted_cornflower",
    "minecraft:potted_oxeye_daisy",
)

BlockGrid = dict[tuple[int, int, int], str]

>>>>>>> Stashed changes

@dataclass(frozen=True)
class CabinMaterials:
    """Resolved Minecraft block states derived from a CabinSpec."""

<<<<<<< Updated upstream
    foundation_palette: tuple[str, ...]
    wall_material: str
    chimney_cap: str
    planks: str
    roof_planks: str
    fence: str
    beam_x: str
    beam_y: str
    beam_z: str
=======
    foundation: str
    foundation_slab: str
    chimney_cap: str
    planks: str
    log_y: str
    log_z: str
    fence: str
>>>>>>> Stashed changes
    slab_bottom: str
    slab_top: str
    roof_slab_bottom: str
    roof_slab_top: str
    stair_east: str
    stair_west: str
    trim_stair_east_top: str
    trim_stair_west_top: str
    door_lower: str
    door_upper: str
    glass_pane_ew: str
    glass_pane_ns: str
    lantern_hanging: str
    lantern_standing: str
    trim_wood: str

    def wall_block(self, x: int, y: int, z: int) -> str:
        """Resolve a wall block (textured stone, glass, or wood planks)."""
        if self.wall_material == "stone":
            return pick_textured_block(x, y, z, self.foundation_palette)
        if self.wall_material == "glass":
            return "minecraft:glass"
        return self.planks

    def stone_block(self, x: int, y: int, z: int) -> str:
        """Resolve a textured stone block from the foundation palette."""
        return pick_textured_block(x, y, z, self.foundation_palette)

    @classmethod
    def from_spec(cls, spec: CabinSpec) -> "CabinMaterials":
        p = spec.primary_wood
        t = spec.trim_wood
        r = spec.roof_material
        beam_prefix = f"stripped_{t}_log" if spec.stripped_logs else f"{t}_log"
        return cls(
<<<<<<< Updated upstream
            foundation_palette=STONE_TEXTURES[spec.foundation_block],
            wall_material=spec.wall_material,
            chimney_cap=FOUNDATION_WALL_MAP[spec.foundation_block],
            planks=f"minecraft:{p}_planks",
            roof_planks=f"minecraft:{r}_planks",
            fence=f"minecraft:{t}_fence",
            beam_x=f"minecraft:{beam_prefix}[axis=x]",
            beam_y=f"minecraft:{beam_prefix}[axis=y]",
            beam_z=f"minecraft:{beam_prefix}[axis=z]",
=======
            foundation=f"minecraft:{spec.foundation_block}",
            foundation_slab=FOUNDATION_SLAB_MAP[spec.foundation_block],
            chimney_cap=FOUNDATION_WALL_MAP[spec.foundation_block],
            planks=f"minecraft:{p}_planks",
            log_y=f"minecraft:{t}_log[axis=y]",
            log_z=f"minecraft:{t}_log[axis=z]",
            fence=f"minecraft:{t}_fence",
>>>>>>> Stashed changes
            slab_bottom=f"minecraft:{p}_slab[type=bottom]",
            slab_top=f"minecraft:{t}_slab[type=top]",
            roof_slab_bottom=f"minecraft:{r}_slab[type=bottom]",
            roof_slab_top=f"minecraft:{r}_slab[type=top]",
            stair_east=f"minecraft:{r}_stairs[facing=east,half=bottom,shape=straight]",
            stair_west=f"minecraft:{r}_stairs[facing=west,half=bottom,shape=straight]",
            trim_stair_east_top=f"minecraft:{r}_stairs[facing=east,half=top,shape=straight]",
            trim_stair_west_top=f"minecraft:{r}_stairs[facing=west,half=top,shape=straight]",
            door_lower=f"minecraft:{t}_door[facing=south,half=lower,hinge=left,open=false]",
            door_upper=f"minecraft:{t}_door[facing=south,half=upper,hinge=left,open=false]",
            glass_pane_ew="minecraft:glass_pane[east=true,west=true]",
            glass_pane_ns="minecraft:glass_pane[north=true,south=true]",
            lantern_hanging="minecraft:lantern[hanging=true]",
            lantern_standing="minecraft:lantern[hanging=false]",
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
    def porch_overhang(self) -> int:
        return 2 if self.spec.has_porch else 0

    @property
    def has_east_wing(self) -> bool:
        return self.spec.shape == "rect" and self.spec.wing_style in (
            "side_room",
            "greenhouse",
            "workshop",
        )

    @property
    def wing_depth(self) -> int:
        return 5 if self.has_east_wing else 0

    @property
    def x_margin(self) -> int:
        return max(self.side_trim_margin, self.balcony_overhang)

    @property
    def east_margin(self) -> int:
        return max(self.x_margin, self.wing_depth + self.roof_overhang)

    @property
    def z_margin(self) -> int:
        return max(self.roof_overhang, self.balcony_overhang, self.porch_overhang)

    @property
    def total_width(self) -> int:
        return self.x_margin + self.spec.width + self.east_margin

    @property
    def total_length(self) -> int:
        return self.spec.length + (2 * self.z_margin)

    @property
    def balcony_y(self) -> int:
        return max(3, self.spec.wall_height - 3)

    @property
    def second_floor_y(self) -> int:
        return max(4, self.spec.wall_height // 2)

    @property
    def roof_base_y(self) -> int:
        return self.spec.wall_height + 1

    @property
    def roof_peak_y(self) -> int:
        if self.spec.roof_style == "flat_roof":
            return self.roof_base_y + 1
        if self.spec.roof_style == "dome":
            return self.roof_base_y + (min(self.spec.width, self.spec.length) // 2)
        return self.roof_base_y + (self.spec.width // 2)

    @property
    def crown_base_y(self) -> int:
        if self.spec.roof_style == "flat_roof":
            return self.roof_base_y
        if self.spec.roof_style == "dome":
            return max(self.roof_base_y + 1, self.roof_peak_y - 1)
        return max(self.roof_base_y + 1, self.roof_peak_y - 2)

    @property
    def total_height(self) -> int:
        top_y = self.roof_peak_y
        if self.spec.wing_style == "tower_crown":
            top_y = max(top_y, self.crown_base_y + 5)
        if self.spec.has_forge:
            top_y = max(top_y, self.roof_peak_y + 2)
        elif self.spec.has_chimney:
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
    """Build the y=0 floor with beam corners, textured stone border, and plank interior."""
    build_platform(
        blocks,
        layout.x_start,
        layout.x_end,
        layout.z_start,
        layout.z_end,
        0,
        mat.planks,
        edge_palette=mat.foundation_palette,
        corner_block=mat.beam_y,
    )


def _resolve_window_positions(
    layout: CabinLayout,
    x_dividers: tuple[int, ...],
    z_dividers: tuple[int, ...],
) -> tuple[tuple[int, ...], tuple[int, ...], tuple[int, ...]]:
    """Compute centered window coordinates per wall, scaled for multi-bay walls."""
    center_x = (layout.x_start + layout.x_end) // 2
    center_z = (layout.z_start + layout.z_end) // 2
    rx1 = layout.x_end - 1

    if layout.spec.width >= 11:
        x_centers = compute_bay_centers(layout.x_start, layout.x_end, x_dividers)
        front_win_xs = tuple(x for x in x_centers if x != center_x)
        back_win_xs = x_centers
    elif layout.spec.width >= 9:
        front_win_xs = (center_x - 2, center_x + 2)
        back_win_xs = (center_x - 1, center_x, center_x + 1)
    else:
        front_win_xs = ()
        back_win_xs = (center_x,)

    if layout.spec.length >= 11:
        side_win_zs = compute_bay_centers(layout.z_start, layout.z_end, z_dividers)
    elif layout.spec.length >= 9:
        side_win_zs = (center_z - 1, center_z, center_z + 1)
    else:
        side_win_zs = (center_z,)

    # Keep the back-right interior ladder column solid on 2-story builds
    if layout.spec.stories == 2:
        back_win_xs = tuple(x for x in back_win_xs if x != rx1 - 1)

    return front_win_xs, back_win_xs, side_win_zs


def _shutter_positions(
    centers: tuple[int, ...], dividers: tuple[int, ...]
) -> tuple[int, ...]:
    """Place shutters flanking each contiguous window group, skipping bay dividers."""
    if not centers:
        return ()
    center_set = set(centers)
    divider_set = set(dividers)
    shutters: list[int] = []
    for pos in centers:
        for candidate in (pos - 1, pos + 1):
            if candidate not in center_set and candidate not in divider_set:
                shutters.append(candidate)
    return tuple(dict.fromkeys(shutters))


def add_ground_pad(blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials) -> None:
    """Add a 1-block blended stone/path border around the base so it grounds cleanly."""
    center_x = (layout.x_start + layout.x_end) // 2
    alt_stone = (
        "minecraft:stone_bricks"
        if layout.spec.foundation_block == "mossy_cobblestone"
        else "minecraft:mossy_cobblestone"
    )
    pad_palette = (mat.foundation, alt_stone, "minecraft:gravel")

    for x in range(layout.total_width):
        for z in range(layout.total_length):
            inside_base = (
                layout.x_start <= x <= layout.x_end
                and layout.z_start <= z <= layout.z_end
            )
            if inside_base:
                continue

            # Clean walkway right in front of the entrance/counter
            if z < layout.z_start and abs(x - center_x) <= 1:
                blocks[(x, 0, z)] = mat.foundation
            else:
                blocks[(x, 0, z)] = pad_palette[(x * 3 + z) % len(pad_palette)]


def add_window_framing(
    blocks: BlockGrid,
    layout: CabinLayout,
    mat: CabinMaterials,
    *,
    base_y: int = 1,
    include_north_center: bool = False,
) -> None:
    """Add recessed exterior sills, top awnings, and side shutters around windows."""
    rx0, rx1 = layout.x_start + 1, layout.x_end - 1
    rz0, rz1 = layout.z_start + 1, layout.z_end - 1
    center_x = (layout.x_start + layout.x_end) // 2
    x_dividers = compute_bay_dividers(layout.x_start, layout.x_end)
    z_dividers = compute_bay_dividers(layout.z_start, layout.z_end)
    front_win_xs, back_win_xs, side_win_zs = _resolve_window_positions(
        layout, x_dividers, z_dividers
    )
    if include_north_center and center_x not in front_win_xs:
        front_win_xs = tuple(sorted((*front_win_xs, center_x)))
    if base_y == 1 and layout.spec.has_forge and layout.spec.has_porch:
        front_win_xs = tuple(x for x in front_win_xs if x > layout.x_start + 3)

    place_awning = (base_y + 2) < layout.spec.wall_height and not (
        layout.spec.stories == 2 and base_y + 2 == layout.second_floor_y
    )

    def frame_z_wall(
        wall_z: int,
        outward_facing: str,
        window_xs: tuple[int, ...],
        shutter_xs: tuple[int, ...],
    ) -> None:
        trim_z = wall_z - 1 if outward_facing == "north" else wall_z + 1
        for x in window_xs:
            blocks[(x, base_y, trim_z)] = mat.slab_top
            if place_awning:
                blocks[(x, base_y + 2, trim_z)] = mat.trapdoor(
                    outward_facing, open_vertical=False
                )
        for x in shutter_xs:
            if rx0 < x < rx1:
                blocks[(x, base_y + 1, trim_z)] = mat.trapdoor(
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
            blocks[(trim_x, base_y, z)] = mat.slab_top
            if place_awning:
                blocks[(trim_x, base_y + 2, z)] = mat.trapdoor(
                    outward_facing, open_vertical=False
                )
        for z in shutter_zs:
            if rz0 < z < rz1:
                blocks[(trim_x, base_y + 1, z)] = mat.trapdoor(
                    outward_facing, open_vertical=True
                )

    frame_z_wall(
        rz0, "north", front_win_xs, _shutter_positions(front_win_xs, x_dividers)
    )
    frame_z_wall(rz1, "south", back_win_xs, _shutter_positions(back_win_xs, x_dividers))
    side_shutters = _shutter_positions(side_win_zs, z_dividers)
    frame_x_wall(rx0, "west", side_win_zs, side_shutters)
    frame_x_wall(rx1, "east", side_win_zs, side_shutters)

    # Add crisp recessed sills under mid-level lookout windows on tall towers
    if (
        base_y == 1
        and layout.spec.stories == 1
        and layout.spec.wall_height >= 8
        and (not layout.spec.has_balcony or 5 < layout.balcony_y - 1)
    ):
        center_z = (layout.z_start + layout.z_end) // 2
        blocks[(center_x, 4, layout.z_start)] = mat.slab_top
        blocks[(center_x, 4, layout.z_end)] = mat.slab_top
        blocks[(layout.x_start, 4, center_z)] = mat.slab_top
        blocks[(layout.x_end, 4, center_z)] = mat.slab_top


def _add_bay_dividers(
    blocks: BlockGrid,
    layout: CabinLayout,
    mat: CabinMaterials,
    x_dividers: tuple[int, ...],
    z_dividers: tuple[int, ...],
) -> None:
    """Place vertical timber bay pillars along walls 11+ blocks long."""
    for y in range(1, layout.spec.wall_height + 1):
        for dx in x_dividers:
            blocks[(dx, y, layout.z_start)] = mat.beam_y
            blocks[(dx, y, layout.z_end)] = mat.beam_y
        for dz in z_dividers:
            blocks[(layout.x_start, y, dz)] = mat.beam_y
            blocks[(layout.x_end, y, dz)] = mat.beam_y


<<<<<<< Updated upstream
def add_walls(blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials) -> None:
    """Build corner pillars, bay dividers, top/belt beams, and recessed walls."""
    x_dividers = compute_bay_dividers(layout.x_start, layout.x_end)
    z_dividers = compute_bay_dividers(layout.z_start, layout.z_end)

    # Outer structural frame: corner pillars + bay dividers + top horizontal beam plate
    build_corner_pillars(
        blocks,
        layout.x_start,
        layout.x_end,
        layout.z_start,
        layout.z_end,
        1,
        layout.spec.wall_height,
        mat.beam_y,
    )
    _add_bay_dividers(blocks, layout, mat, x_dividers, z_dividers)
    build_beam_frame(
        blocks,
        layout.x_start,
        layout.x_end,
        layout.z_start,
        layout.z_end,
        layout.spec.wall_height,
        beam_x=mat.beam_x,
        beam_z=mat.beam_z,
        corner_block=mat.beam_y,
    )
    if layout.spec.stories == 2:
        build_beam_frame(
            blocks,
            layout.x_start,
            layout.x_end,
            layout.z_start,
            layout.z_end,
            layout.second_floor_y,
            beam_x=mat.beam_x,
            beam_z=mat.beam_z,
            corner_block=mat.beam_y,
        )

    if layout.spec.wall_mode == "pillars":
        brace_y = layout.spec.wall_height - 1
        if brace_y >= 2:
            for z in (layout.z_start, layout.z_end):
                blocks[(layout.x_start + 1, brace_y, z)] = mat.fence
                blocks[(layout.x_end - 1, brace_y, z)] = mat.fence
            for x in (layout.x_start, layout.x_end):
                blocks[(x, brace_y, layout.z_start + 1)] = mat.fence
                blocks[(x, brace_y, layout.z_end - 1)] = mat.fence
        return

    rx0, rx1 = layout.x_start + 1, layout.x_end - 1
    rz0, rz1 = layout.z_start + 1, layout.z_end - 1
    wall_top = max(1, layout.spec.wall_height - 1)

    if layout.spec.wall_mode == "open_front":
        build_wall_shell(
            blocks,
            rx0,
            rx1,
            rz0,
            rz1,
            1,
            wall_top,
            mat.wall_block,
            open_sides=("north",),
        )
        return

    center_x = (layout.x_start + layout.x_end) // 2
    center_z = (layout.z_start + layout.z_end) // 2
    use_panes = layout.spec.window_style in ("framed_panes", "simple_panes")
    front_win_xs, back_win_xs, side_win_zs = _resolve_window_positions(
        layout, x_dividers, z_dividers
    )
    second_win_y = layout.second_floor_y + 2
    upper_front_win_xs = (
        tuple(sorted((*front_win_xs, center_x)))
        if layout.spec.stories == 2
        else ()
    )

    for y in range(1, wall_top + 1):
        is_ground_win_y = y == 2
        is_second_win_y = layout.spec.stories == 2 and y == second_win_y
        is_tower_mid_y = (
            layout.spec.stories == 1
            and layout.spec.wall_height >= 8
            and y == 5
            and (not layout.spec.has_balcony or y < layout.balcony_y - 1)
        )
        for x in range(rx0, rx1 + 1):
            for z in range(rz0, rz1 + 1):
                if not (x in (rx0, rx1) or z in (rz0, rz1)):
                    continue

                if z == rz0 and x == center_x and y == 1:
                    blocks[(x, y, z)] = mat.door_lower
                elif z == rz0 and x == center_x and y == 2:
                    blocks[(x, y, z)] = mat.door_upper
                elif z == rz0 and (
                    (is_ground_win_y and x in front_win_xs)
                    or (is_second_win_y and x in upper_front_win_xs)
                ):
                    blocks[(x, y, z)] = mat.glass_pane_ew if use_panes else AIR
                elif z == rz1 and x in back_win_xs and (is_ground_win_y or is_second_win_y):
                    blocks[(x, y, z)] = mat.glass_pane_ew if use_panes else AIR
                elif x in (rx0, rx1) and z in side_win_zs and (is_ground_win_y or is_second_win_y):
                    blocks[(x, y, z)] = mat.glass_pane_ns if use_panes else AIR
                elif is_tower_mid_y and z in (rz0, rz1) and x == center_x:
                    blocks[(x, y, z)] = mat.glass_pane_ew if use_panes else AIR
                elif is_tower_mid_y and x in (rx0, rx1) and z == center_z:
                    blocks[(x, y, z)] = mat.glass_pane_ns if use_panes else AIR
                else:
                    blocks[(x, y, z)] = mat.wall_block(x, y, z)

    if layout.spec.window_style == "framed_panes":
        add_window_framing(blocks, layout, mat, base_y=1)
        if layout.spec.stories == 2:
            add_window_framing(
                blocks,
                layout,
                mat,
                base_y=layout.second_floor_y + 1,
                include_north_center=True,
            )

    # Keep the doorway approach (on the recessed step and inside) explicitly clear
    for y in (1, 2):
        blocks[(center_x, y, rz0 - 1)] = AIR
        blocks[(center_x, y, rz0 + 1)] = AIR


def add_second_story(
    blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials
) -> None:
    """Build the wooden second-floor deck, interior beam joist, and climbable ladder."""
    rx0, rx1 = layout.x_start + 1, layout.x_end - 1
    rz0, rz1 = layout.z_start + 1, layout.z_end - 1
    build_interior_floor_with_ladder(
        blocks,
        rx0,
        rx1,
        rz0,
        rz1,
        layout.second_floor_y,
        deck_block=mat.planks,
        beam_block=mat.beam_x,
        ladder_x=rx1 - 1,
        ladder_z=rz1 - 1,
        ladder_facing="north",
        rail_block=mat.fence,
    )


def add_porch(blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials) -> None:
    """Add a 2-block ground-level front wooden porch with railings and corner lanterns."""
    porch_z0 = layout.z_start - 2
    porch_z1 = layout.z_start - 1
    center_x = (layout.x_start + layout.x_end) // 2

    build_platform(
        blocks,
        layout.x_start,
        layout.x_end,
        porch_z0,
        porch_z1,
        0,
        mat.planks,
        edge_palette=mat.foundation_palette,
        corner_block=mat.beam_y,
    )
    entry_xs = (
        (center_x - 1, center_x, center_x + 1)
        if layout.spec.width >= 11
        else (center_x,)
    )
    build_railing_ring(
        blocks,
        layout.x_start,
        layout.x_end,
        porch_z0,
        porch_z1,
        1,
        mat.fence,
        skip_sides=("south",),
        gap_points=[(ex, porch_z0) for ex in entry_xs],
    )

    for corner_x in (layout.x_start, layout.x_end):
        blocks[(corner_x, 2, porch_z0)] = mat.fence
        if not layout.spec.has_balcony or layout.balcony_y > 3:
            blocks[(corner_x, 3, porch_z0)] = "minecraft:lantern[hanging=false]"


def add_balcony(blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials) -> None:
    """Add an upper interior landing, wrap-around wooden balcony, railing, and doorway."""
    by = layout.balcony_y
    rx0, rx1 = layout.x_start + 1, layout.x_end - 1
    rz0, rz1 = layout.z_start + 1, layout.z_end - 1
=======
def add_enclosed_walls(
    blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials
) -> None:
    """Build enclosed walls for cabin and cottage styles."""
>>>>>>> Stashed changes
    center_x = (layout.x_start + layout.x_end) // 2
    center_z = (layout.z_start + layout.z_end) // 2
    use_panes = layout.spec.window_style in ("framed_panes", "simple_panes")
    is_cottage = layout.spec.building_style == "cottage"

    # Upper interior wooden floor at balcony level
    if rx1 - rx0 >= 2 and rz1 - rz0 >= 2:
        build_platform(blocks, rx0 + 1, rx1 - 1, rz0 + 1, rz1 - 1, by, mat.planks)

    # 2-block wrap-around wooden deck extending seamlessly from the recessed walls
    skip_east_wrap = layout.has_east_wing and by <= 6
    bx_start = layout.x_start - 2
    bx_end = layout.x_end if skip_east_wrap else layout.x_end + 2
    bz_start, bz_end = layout.z_start - 2, layout.z_end + 2
    for x in range(bx_start, bx_end + 1):
        for z in range(bz_start, bz_end + 1):
            inside_recessed = rx0 <= x <= rx1 and rz0 <= z <= rz1
            is_outer_pillar = x in (layout.x_start, layout.x_end) and z in (
                layout.z_start,
                layout.z_end,
            )
            if inside_recessed or is_outer_pillar:
                continue

            blocks[(x, by, z)] = mat.planks
            if (
                x not in (bx_start, bx_end)
                and z not in (bz_start, bz_end)
                and (
                    (
                        x in (layout.x_start - 1, layout.x_end + 1)
                        and z in (layout.z_start - 1, center_z, layout.z_end + 1)
                    )
                    or (
                        z in (layout.z_start - 1, layout.z_end + 1)
                        and x == center_x
                    )
                )
            ):
                blocks[(x, by - 1, z)] = mat.slab_top

<<<<<<< Updated upstream
    build_railing_ring(
        blocks,
        bx_start,
        bx_end,
        bz_start,
        bz_end,
        by + 1,
        mat.fence,
        skip_sides=("east",) if skip_east_wrap else (),
    )
    lx_corners = (bx_start,) if skip_east_wrap else (bx_start, bx_end)
    for lx in lx_corners:
        for lz in (bz_start, bz_end):
            blocks[(lx, by + 2, lz)] = "minecraft:lantern[hanging=false]"

    # Upper doorway onto the front balcony and lookout windows on the other 3 recessed walls
    if layout.spec.wall_mode == "enclosed":
        for y in (by + 1, by + 2):
            if y <= layout.spec.wall_height:
                blocks[(center_x, y, rz0)] = AIR
                blocks[(center_x, y, layout.z_start)] = AIR
=======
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
                elif is_cottage and y == 1:
                    # Cottage style uses a stone lower wall (wainscoting) under plank walls
                    blocks[(x, y, z)] = mat.foundation
                else:
                    blocks[(x, y, z)] = mat.planks

    if is_cottage and not layout.spec.has_ground_pad:
        # Stone doorstep stoop in front of the cottage doorway
        for x in (center_x - 1, center_x, center_x + 1):
            blocks[(x, 0, layout.z_start - 1)] = mat.foundation_slab

    if layout.spec.window_style == "framed_panes":
        add_window_framing(blocks, layout, mat)
>>>>>>> Stashed changes

        if by + 2 <= layout.spec.wall_height:
            pane_ew = mat.glass_pane_ew if use_panes else AIR
            pane_ns = mat.glass_pane_ns if use_panes else AIR
            blocks[(center_x, by + 2, rz1)] = pane_ew
            blocks[(rx0, by + 2, center_z)] = pane_ns
            blocks[(rx1, by + 2, center_z)] = pane_ns


def add_shop_stall_walls(
    blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials
) -> None:
    """Build an open-front market stall with fence posts, counter, and side entry."""
    center_z = (layout.z_start + layout.z_end) // 2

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
                    blocks[(x, y, z)] = mat.log_y if y == 1 else mat.fence
                elif z == layout.z_end:
                    blocks[(x, y, z)] = mat.foundation if y == 1 else mat.planks
                elif x == layout.x_end and z == center_z and y in (1, 2):
                    # Walk-in side entry for the shopkeeper
                    blocks[(x, y, z)] = AIR
                elif y == 1:
                    blocks[(x, y, z)] = mat.planks
                elif (
                    z == layout.z_start
                    and y == layout.spec.wall_height
                    and x in (layout.x_start + 1, layout.x_end - 1)
                ):
                    # Top fence brackets framing the open front beam
                    blocks[(x, y, z)] = mat.fence


def add_pitched_gable_roof(
    blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials
) -> None:
    """Add a pitched stair gable roof with 4-sided overhang, trim, and solid gables."""
    ridge_cap = (
        "minecraft:snow[layers=4]" if layout.spec.snow_roof else mat.roof_slab_bottom
    )
    build_pitched_roof(
        blocks,
        layout.x_start,
        layout.x_end,
        layout.z_start,
        layout.z_end,
        layout.roof_base_y,
        stair_east=mat.stair_east,
        stair_west=mat.stair_west,
        trim_stair_east_top=mat.trim_stair_east_top,
        trim_stair_west_top=mat.trim_stair_west_top,
        trim_slab_top=mat.roof_slab_top,
        gable_wall_block=mat.roof_planks,
        gable_tie_beam_block=mat.beam_x,
        ridge_beam_block=mat.beam_z,
        ridge_cap_block=ridge_cap,
        overhang=layout.roof_overhang,
        closed_gables=True,
    )


def add_striped_awning_roof(
    blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials
) -> None:
    """Add a two-tone striped wool market awning over the stall."""
    wool_a, wool_b, carpet_a, carpet_b = AWNING_COLOR_MAP[layout.spec.awning_colors]
    half_span = (layout.x_end - layout.x_start) // 2
    center_x = layout.x_start + half_span
    roof_z_start = layout.z_start - layout.roof_overhang
    roof_z_end = layout.z_end + layout.roof_overhang

    for step in range(half_span):
        y = layout.roof_base_y + step
        left_x = layout.x_start + step
        right_x = layout.x_end - step
        stripe_wool = wool_a if step % 2 == 0 else wool_b

        for z in range(roof_z_start, roof_z_end + 1):
            blocks[(left_x, y, z)] = stripe_wool
            blocks[(right_x, y, z)] = stripe_wool

        # Wooden gable trim beam at the base of the awning on the back/front wall lines
        if step == 0:
            for x in range(left_x + 1, right_x):
                blocks[(x, y, layout.z_end)] = mat.planks

    ridge_beam_y = layout.roof_base_y + half_span - 1
    ridge_cap_y = layout.roof_base_y + half_span
    center_wool = wool_a if half_span % 2 == 0 else wool_b
    center_carpet = carpet_a if half_span % 2 == 0 else carpet_b
    ridge_cap = "minecraft:snow[layers=4]" if layout.spec.snow_roof else center_carpet

    for z in range(roof_z_start, roof_z_end + 1):
        blocks[(center_x, ridge_beam_y, z)] = center_wool
        blocks[(center_x, ridge_cap_y, z)] = ridge_cap


def add_flat_roof(
    blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials
) -> None:
    """Add a flat plank roof deck with a raised slab rim and optional snow layer."""
    build_flat_roof_deck(
        blocks,
        layout.x_start,
        layout.x_end,
        layout.z_start,
        layout.z_end,
        layout.roof_base_y,
        deck_block=mat.roof_planks,
        rim_block=mat.roof_slab_bottom,
        overhang=layout.roof_overhang,
        snow_layer_block="minecraft:snow[layers=1]" if layout.spec.snow_roof else None,
    )

<<<<<<< Updated upstream

def add_exterior_details(
    blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials
) -> None:
    """Add organic greenery, trapdoor planters, barrels, and hanging entrance lanterns."""
    center_x = (layout.x_start + layout.x_end) // 2
    x_dividers = compute_bay_dividers(layout.x_start, layout.x_end)
    z_dividers = compute_bay_dividers(layout.z_start, layout.z_end)

    wing_z0 = wing_z1 = wing_door_z = -1
    if layout.has_east_wing:
        _, wing_z0, wing_z1, wing_door_z, _ = compute_wing_bounds(layout)

    # Organic leaf clusters tucked beside exterior corners
    if not layout.has_east_wing or layout.z_end - 1 > wing_z1 + 1:
        blocks[(layout.x_end + 1, 1, layout.z_end)] = "minecraft:oak_leaves[persistent=true]"
        blocks[(layout.x_end + 1, 2, layout.z_end)] = "minecraft:azalea_leaves[persistent=true]"
        blocks[(layout.x_end + 1, 1, layout.z_end - 1)] = "minecraft:azalea_leaves[persistent=true]"
    blocks[(layout.x_end, 1, layout.z_end + 1)] = "minecraft:oak_leaves[persistent=true]"

    if not layout.spec.has_porch:
        blocks[(layout.x_start - 1, 1, layout.z_start + 1)] = (
            "minecraft:oak_leaves[persistent=true]"
        )
        blocks[(layout.x_start - 1, 1, layout.z_start + 2)] = (
            "minecraft:azalea_leaves[persistent=true]"
        )

    # Barrels tucked cleanly at the back-left corner (and porch corner when present)
    place_barrel(blocks, layout.x_start - 1, 1, layout.z_end)
    place_barrel(blocks, layout.x_start - 1, 1, layout.z_end - 1)
    if layout.spec.has_porch:
        place_barrel(blocks, layout.x_end - 1, 1, layout.z_start - 1)

    # Trapdoor planters in recessed bays or along long-wall timber dividers
    if layout.spec.wall_mode == "pillars":
        place_trapdoor_planter(
            blocks,
            center_x,
            1,
            layout.z_end,
            foliage_block="minecraft:flowering_azalea_leaves[persistent=true]",
            trapdoor_block=mat.trapdoor("south", open_vertical=True),
            trapdoor_offset=(0, 1),
        )
    else:
        if x_dividers:
            south_offset = (0, 1) if layout.z_end + 2 < layout.total_length else (0, 0)
            for dx in x_dividers:
                place_trapdoor_planter(
                    blocks,
                    dx,
                    1,
                    layout.z_end + 1,
                    foliage_block="minecraft:azalea_leaves[persistent=true]",
                    trapdoor_block=mat.trapdoor("south", open_vertical=True),
                    trapdoor_offset=south_offset,
                )
        else:
            place_trapdoor_planter(
                blocks,
                layout.x_start + 1,
                1,
                layout.z_end,
                foliage_block="minecraft:azalea_leaves[persistent=true]",
                trapdoor_block=mat.trapdoor("south", open_vertical=True),
                trapdoor_offset=(0, 1),
=======
    use_awning = (
        layout.spec.building_style == "shop_stall"
        and layout.spec.awning_colors != "none"
    )
    if use_awning:
        wool_a, wool_b, _, _ = AWNING_COLOR_MAP[layout.spec.awning_colors]

    for x in range(layout.x_start, layout.x_end + 1):
        for z in range(roof_z_start, roof_z_end + 1):
            if use_awning:
                blocks[(x, deck_y, z)] = wool_a if (x - layout.x_start) % 2 == 0 else wool_b
            else:
                blocks[(x, deck_y, z)] = mat.planks

            is_rim = x in (layout.x_start, layout.x_end) or z in (
                roof_z_start,
                roof_z_end,
>>>>>>> Stashed changes
            )
        east_offset = (1, 0) if (not layout.has_east_wing and layout.x_end + 2 < layout.total_width) else (0, 0)
        for dz in z_dividers:
            if layout.has_east_wing and wing_z0 - 1 <= dz <= wing_z1 + 1:
                continue
            place_trapdoor_planter(
                blocks,
                layout.x_end + 1,
                1,
                dz,
                foliage_block="minecraft:oak_leaves[persistent=true]",
                trapdoor_block=mat.trapdoor("east", open_vertical=True),
                trapdoor_offset=east_offset,
            )
        if not layout.spec.has_porch:
            for planter_x in (layout.x_start + 1, layout.x_end - 1):
                place_trapdoor_planter(
                    blocks,
                    planter_x,
                    1,
                    layout.z_start,
                    foliage_block="minecraft:azalea_leaves[persistent=true]",
                    trapdoor_block=mat.trapdoor("north", open_vertical=True),
                    trapdoor_offset=(0, -1),
                )

    # Hanging lantern directly under the front gable keystone on non-balcony pitched roofs
    if layout.spec.roof_style == "pitched_gable" and not layout.spec.has_balcony:
        half_span = (layout.x_end - layout.x_start) // 2
        ridge_beam_y = layout.roof_base_y + half_span - 1
        blocks[(center_x, ridge_beam_y - 2, layout.z_start - layout.roof_overhang)] = (
            "minecraft:lantern[hanging=true]"
        )

    # Warm interior lanterns near windows/glass so enclosed builds glow naturally
    if layout.spec.wall_mode == "enclosed":
        rx0, rx1 = layout.x_start + 1, layout.x_end - 1
        rz0, rz1 = layout.z_start + 1, layout.z_end - 1
        center_z = (layout.z_start + layout.z_end) // 2
        if rx1 - rx0 >= 4 and rz1 - rz0 >= 4:
            blocks[(rx0 + 1, 1, center_z)] = "minecraft:lantern[hanging=false]"
            if not layout.has_east_wing or center_z != wing_door_z:
                blocks[(rx1 - 1, 1, center_z)] = "minecraft:lantern[hanging=false]"
            if layout.spec.stories == 2:
                blocks[(rx0 + 1, layout.second_floor_y + 1, center_z)] = (
                    "minecraft:lantern[hanging=false]"
                )
                blocks[(rx1 - 1, layout.second_floor_y + 1, center_z)] = (
                    "minecraft:lantern[hanging=false]"
                )
            if layout.spec.has_balcony:
                blocks[(rx0 + 1, layout.balcony_y + 1, center_z)] = (
                    "minecraft:lantern[hanging=false]"
                )


def add_forge(blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials) -> None:
    """Add a blacksmith forge station (hearth, blast furnace, anvil, and cauldron)."""
    if layout.spec.has_porch:
        forge_x = layout.x_start + 1
        forge_z = layout.z_start - 1
        build_forge_station(
            blocks,
            forge_x,
            1,
            forge_z,
            stone_block=mat.stone_block(forge_x, 3, forge_z),
            hood_wall_block=mat.chimney_cap,
            facing="north",
            anchor_z_offset=1,
        )
        blocks[(layout.x_end - 2, 1, forge_z)] = "minecraft:water_cauldron[level=3]"
    else:
        forge_x = layout.x_start + 2
        forge_z = layout.z_end - 2
        build_forge_station(
            blocks,
            forge_x,
            1,
            forge_z,
            stone_block=mat.stone_block(forge_x, 3, forge_z),
            hood_wall_block=mat.chimney_cap,
            facing="north",
            anchor_z_offset=-1,
        )
        blocks[(layout.x_end - 2, 1, forge_z)] = "minecraft:water_cauldron[level=3]"


def add_chimney(
    blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials
) -> None:
    """Add a textured stone chimney (standard or heavy 2-wide forge chimney)."""
    chimney_x = layout.x_start + 1
    chimney_z = layout.z_end - 1
    shaft_top_y = layout.roof_peak_y + (1 if layout.spec.has_forge else 0)

    stack_xs = (chimney_x, chimney_x + 1) if layout.spec.has_forge else (chimney_x,)
    for cx in stack_xs:
        for y in range(1, shaft_top_y + 1):
            blocks[(cx, y, chimney_z)] = mat.stone_block(cx, y, chimney_z)
    blocks[(chimney_x, shaft_top_y + 1, chimney_z)] = mat.chimney_cap
    if layout.spec.has_forge:
        blocks[(chimney_x + 1, shaft_top_y + 1, chimney_z)] = mat.chimney_cap


def build_shaped_structure(
    spec: CabinSpec, layout: CabinLayout, mat: CabinMaterials
) -> BlockGrid:
    """Build non-rectangular structures (circle, ring) from general geometric primitives."""
    blocks: BlockGrid = {}
    mask = footprint_mask(
        layout.x_start, layout.x_end, layout.z_start, layout.z_end, spec.shape
    )
    perimeter = mask_perimeter(mask)
    anchors = select_radial_anchors(
        layout.x_start, layout.x_end, layout.z_start, layout.z_end, perimeter
    )
    center_x = (layout.x_start + layout.x_end) // 2
    center_z = (layout.z_start + layout.z_end) // 2

    build_masked_platform(
        blocks,
        mask,
        perimeter,
        0,
        fill_block=mat.planks,
        edge_palette=mat.foundation_palette,
        anchor_points=anchors,
        anchor_block=mat.beam_y,
    )

    if spec.lighting == "warm":
        for lx, lz in (
            (center_x, center_z),
            (center_x - 2, center_z),
            (center_x + 2, center_z),
            (center_x, center_z - 2),
            (center_x, center_z + 2),
        ):
            if (lx, lz) in mask and (lx, lz) not in perimeter:
                blocks[(lx, 0, lz)] = "minecraft:shroomlight"

    mid_ring_y = (
        1
        if spec.frame_style == "stacked"
        else (layout.second_floor_y if spec.stories == 2 else None)
    )
    mid_ring_block = (
        mat.stone_block(center_x, 1, center_z)
        if spec.frame_style == "stacked"
        else mat.beam_x
    )
    def shaped_wall(x: int, y: int, z: int) -> str:
        if spec.wall_material == "glass":
            return resolve_curved_glass(
                x,
                z,
                perimeter,
                pane_ew=mat.glass_pane_ew,
                pane_ns=mat.glass_pane_ns,
            )
        return mat.wall_block(x, y, z)

    build_masked_shell(
        blocks,
        perimeter,
        1,
        spec.wall_height,
        wall_block=shaped_wall,
        anchor_points=anchors,
        pillar_block=mat.beam_y,
        top_ring_block=mat.roof_planks,
        mid_ring_y=mid_ring_y,
        mid_ring_block=mid_ring_block,
        pillars_only=(spec.wall_mode == "pillars"),
    )

    if spec.frame_style == "stacked" and spec.wall_height >= 5:
        mid_collar = spec.wall_height // 2
        for x, z in perimeter:
            if (x, z) not in anchors:
                blocks[(x, mid_collar, z)] = mat.roof_planks

    # Centered front entrance on the north cardinal edge
    if spec.wall_mode == "enclosed":
        blocks[(center_x, 1, layout.z_start)] = mat.door_lower
        blocks[(center_x, 2, layout.z_start)] = mat.door_upper
        for y in (1, 2):
            blocks[(center_x, y, layout.z_start - 1)] = AIR
            blocks[(center_x, y, layout.z_start + 1)] = AIR

    # Optional second-story interior deck & ladder on 2-story circular/ring builds
    if spec.stories == 2 and spec.wall_mode != "pillars":
        interior = mask - perimeter
        build_masked_platform(
            blocks,
            interior,
            set(),
            layout.second_floor_y,
            fill_block=mat.planks,
        )
        ladder_x, ladder_z = center_x, layout.z_end - 1
        if (ladder_x, ladder_z) in interior:
            blocks[(ladder_x, layout.second_floor_y, ladder_z)] = AIR
            for y in range(1, layout.second_floor_y + 1):
                blocks[(ladder_x, y, ladder_z)] = "minecraft:ladder[facing=north]"

    # Roof: circular flat deck or ribbed/glass dome
    if spec.roof_style == "flat_roof":
        build_masked_platform(
            blocks,
            mask,
            perimeter,
            layout.roof_base_y,
            fill_block=mat.roof_planks,
        )
        for x, z in perimeter:
            blocks[(x, layout.roof_base_y + 1, z)] = mat.roof_slab_bottom
    else:
        dome_block = "minecraft:glass" if spec.wall_material == "glass" else mat.roof_planks
        build_domed_roof(
            blocks,
            layout.x_start,
            layout.x_end,
            layout.z_start,
            layout.z_end,
            layout.roof_base_y,
            dome_block=dome_block,
            rib_block=mat.beam_y,
            eave_slab_block=mat.roof_slab_top,
            apex_cap_block=mat.roof_slab_bottom,
            overhang=layout.roof_overhang,
            use_ribs=(spec.frame_style == "ribs"),
            oculus_light_block="minecraft:shroomlight" if spec.lighting == "warm" else None,
            hanging_lantern_block=(
                "minecraft:lantern[hanging=true]" if spec.lighting == "warm" else None
            ),
        )

    # Warm interior & exterior lanterns near glass/windows, plus varied corner foliage
    if spec.lighting == "warm":
        interior = mask - perimeter
        for lx, lz in (
            (center_x - 3, center_z - 2),
            (center_x + 3, center_z - 2),
            (center_x - 3, center_z + 2),
            (center_x + 3, center_z + 2),
            (center_x - 2, center_z),
            (center_x + 2, center_z),
        ):
            if (lx, lz) in interior and (lx, 0, lz) in blocks and blocks[(lx, 0, lz)] != "minecraft:shroomlight":
                blocks[(lx, 1, lz)] = "minecraft:lantern[hanging=false]"

        # Grounded entrance step and stone plinths for exterior lanterns
        if spec.wall_mode == "enclosed":
            blocks[(center_x, 0, layout.z_start - 1)] = mat.planks
        for lx, lz in (
            (center_x - 1, layout.z_start - 1),
            (center_x + 1, layout.z_start - 1),
            (layout.x_start - 1, center_z),
            (layout.x_end + 1, center_z),
            (center_x, layout.z_end + 1),
        ):
            blocks[(lx, 0, lz)] = mat.stone_block(lx, 0, lz)
            blocks[(lx, 1, lz)] = "minecraft:lantern[hanging=false]"

    if (layout.x_end, layout.z_end) not in mask:
        blocks[(layout.x_end, 1, layout.z_end)] = "minecraft:oak_leaves[persistent=true]"
        blocks[(layout.x_end, 2, layout.z_end)] = "minecraft:azalea_leaves[persistent=true]"
    if (layout.x_end - 1, layout.z_end) not in mask:
        blocks[(layout.x_end - 1, 1, layout.z_end)] = "minecraft:flowering_azalea_leaves[persistent=true]"
    if (layout.x_start, layout.z_end) not in mask:
        place_barrel(blocks, layout.x_start, 1, layout.z_end)
    if (layout.x_start + 1, layout.z_end) not in mask:
        place_barrel(blocks, layout.x_start + 1, 1, layout.z_end)

    front_trap_offset = (0, -1) if layout.z_start - 1 >= 0 else (0, 0)
    if (layout.x_start, layout.z_start) not in mask:
        place_trapdoor_planter(
            blocks,
            layout.x_start,
            1,
            layout.z_start,
            foliage_block="minecraft:flowering_azalea_leaves[persistent=true]",
            trapdoor_block=mat.trapdoor("north", open_vertical=True),
            trapdoor_offset=front_trap_offset,
        )
    if (layout.x_end, layout.z_start) not in mask:
        place_trapdoor_planter(
            blocks,
            layout.x_end,
            1,
            layout.z_start,
            foliage_block="minecraft:azalea_leaves[persistent=true]",
            trapdoor_block=mat.trapdoor("north", open_vertical=True),
            trapdoor_offset=front_trap_offset,
        )

    if spec.furnishing_style != "none" and spec.wall_mode != "pillars":
        interior = mask - perimeter
        blocked = {(center_x, z) for z in range(layout.z_start, center_z)}
        if spec.stories == 2:
            blocked.update(
                {
                    (center_x, layout.z_end - 1),
                    (center_x, layout.z_end - 2),
                }
            )
        furnish_room_layer(
            blocks,
            interior,
            blocked,
            0,
            style=spec.furnishing_style,
            accent_color=spec.accent_color,
            center_x=center_x,
            center_z=center_z,
            is_upper_floor=False,
        )
        if spec.wing_style == "tower_crown":
            add_stacked_crown(blocks, layout, mat)

        if spec.stories == 2:
            furnish_room_layer(
                blocks,
                interior,
                blocked,
                layout.second_floor_y,
                style=spec.furnishing_style,
                accent_color=spec.accent_color,
                center_x=center_x,
                center_z=center_z,
                is_upper_floor=True,
            )

    if spec.wing_style == "tower_crown" and (spec.furnishing_style == "none" or spec.wall_mode == "pillars"):
        add_stacked_crown(blocks, layout, mat)

    return blocks


def compute_wing_bounds(layout: CabinLayout) -> tuple[int, int, int, int, int]:
    """Compute (wing_x1, wing_z0, wing_z1, door_z, wing_wall_top_y) for an east wing."""
    wing_x1 = layout.x_end + layout.wing_depth
    wing_z0 = layout.z_start + 1
    if layout.spec.length <= 7:
        wing_z1 = layout.z_end - 1
        door_z = wing_z0 + 1
    else:
        span = min(layout.spec.length - 3, max(4, (layout.spec.length // 2) + 1))
        if span % 2 == 1:
            span -= 1
        wing_z1 = min(layout.z_end - 1, wing_z0 + max(4, span))
        door_z = min((wing_z0 + wing_z1) // 2, layout.z_end - 4)

    if layout.spec.stories == 2:
        wing_wall_top_y = min(layout.spec.wall_height - 2, max(4, layout.second_floor_y))
    elif layout.spec.has_balcony:
        wing_wall_top_y = min(layout.spec.wall_height, max(3, layout.balcony_y - 2))
    else:
        wing_wall_top_y = layout.spec.wall_height

    return wing_x1, wing_z0, wing_z1, door_z, wing_wall_top_y


def add_side_wing(blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials) -> None:
    """Build an attached east-side architectural wing using modular primitives."""
    wing_x1, wing_z0, wing_z1, door_z, wing_wall_top_y = compute_wing_bounds(layout)
    wing_wall = (
        mat.foundation_palette[0]
        if layout.spec.wall_material == "stone"
        else mat.planks
    )
    build_side_wing(
        blocks,
        main_x_end=layout.x_end,
        wing_x1=wing_x1,
        z0=wing_z0,
        z1=wing_z1,
        wall_top_y=wing_wall_top_y,
        door_z=door_z,
        wing_style=layout.spec.wing_style,
        stories=layout.spec.stories,
        floor_block=mat.planks,
        foundation_palette=mat.foundation_palette,
        wall_block=wing_wall,
        pillar_block=mat.beam_y,
        beam_x=mat.beam_x,
        beam_z=mat.beam_z,
        roof_slab_bottom=mat.roof_slab_bottom,
        roof_planks=mat.roof_planks,
        stair_west=mat.stair_west,
        fence_block=mat.fence,
        trapdoor_east=mat.trapdoor("east", open_vertical=True),
        accent_color=layout.spec.accent_color,
        furnishing_style=layout.spec.furnishing_style,
        lighting=layout.spec.lighting,
    )


def add_stacked_crown(
    blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials
) -> None:
    """Build a stepped cupola/lantern crown anchored cleanly above the main roof."""
    center_x = (layout.x_start + layout.x_end) // 2
    center_z = (layout.z_start + layout.z_end) // 2
    half_span = 2 if min(layout.spec.width, layout.spec.length) >= 9 else 1
    crown_wall = (
        mat.foundation_palette[0]
        if layout.spec.wall_material == "stone"
        else mat.planks
    )
    build_stacked_crown(
        blocks,
        center_x=center_x,
        center_z=center_z,
        crown_base_y=layout.crown_base_y,
        anchor_y=layout.roof_base_y,
        half_span=half_span,
        floor_block=mat.planks,
        pillar_block=mat.beam_y,
        beam_x=mat.beam_x,
        beam_z=mat.beam_z,
        fence_block=mat.fence,
        wall_block=crown_wall,
        roof_planks=mat.roof_planks,
        roof_slab_bottom=mat.roof_slab_bottom,
        use_glass=(layout.spec.wall_material == "glass"),
    )


def add_interior_furnishings(blocks: BlockGrid, layout: CabinLayout) -> None:
    """Furnish ground and optional upper-story rooms while keeping paths clear."""
    if layout.spec.furnishing_style == "none" or layout.spec.wall_mode == "pillars":
        return

    rx0, rx1 = layout.x_start + 1, layout.x_end - 1
    rz0, rz1 = layout.z_start + 1, layout.z_end - 1
    ix0, ix1 = rx0 + 1, rx1 - 1
    iz0, iz1 = rz0 + 1, rz1 - 1
    if ix1 < ix0 or iz1 < iz0:
        return

    center_x = (layout.x_start + layout.x_end) // 2
    center_z = (layout.z_start + layout.z_end) // 2
    floor_cells = {
        (x, z) for x in range(ix0, ix1 + 1) for z in range(iz0, iz1 + 1)
    }

    blocked = {(center_x, z) for z in range(rz0, center_z)}
    if layout.spec.has_chimney or layout.spec.has_forge:
        blocked.add((layout.x_start + 1, layout.z_end - 1))
        if layout.spec.has_forge:
            blocked.add((layout.x_start + 2, layout.z_end - 1))
    if layout.spec.stories == 2:
        blocked.update({(rx1 - 1, rz1 - 1), (rx1 - 1, rz1 - 2)})
    if layout.has_east_wing:
        _, _, _, wing_door_z, _ = compute_wing_bounds(layout)
        blocked.update({(rx1 - 1, wing_door_z), (rx1, wing_door_z)})

    furnish_room_layer(
        blocks,
        floor_cells,
        blocked,
        0,
        style=layout.spec.furnishing_style,
        accent_color=layout.spec.accent_color,
        center_x=center_x,
        center_z=center_z,
        is_upper_floor=False,
    )

    if layout.spec.stories == 2:
        upper_blocked = {
            (rx1 - 1, rz1 - 1),
            (rx1 - 1, rz1 - 2),
            (rx1 - 2, rz1 - 1),
        }
        if layout.spec.has_chimney or layout.spec.has_forge:
            upper_blocked.add((layout.x_start + 1, layout.z_end - 1))
        furnish_room_layer(
            blocks,
            floor_cells,
            upper_blocked,
            layout.second_floor_y,
            style=layout.spec.furnishing_style,
            accent_color=layout.spec.accent_color,
            center_x=center_x,
            center_z=center_z,
            is_upper_floor=True,
        )


def add_props(blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials) -> None:
    """Add barrels, chests, crafting bench, and counter trim for lived-in depth."""
    if layout.spec.building_style == "shop_stall":
        # Carved wooden trapdoor paneling along the front counter face
        for x in range(layout.x_start + 2, layout.x_end - 1):
            blocks[(x, 1, layout.z_start - 1)] = mat.trapdoor(
                "north", open_vertical=True
            )

        # Counter corner barrel + outside display barrel
        blocks[(layout.x_start + 1, 1, layout.z_start)] = "minecraft:barrel[facing=up]"
        blocks[(layout.x_start, 1, layout.z_start - 1)] = "minecraft:barrel[facing=up]"

        # Back display storage: stacked barrels, chest, and crafting bench
        blocks[(layout.x_start + 1, 1, layout.z_end - 1)] = (
            "minecraft:barrel[facing=north]"
        )
        blocks[(layout.x_start + 1, 2, layout.z_end - 1)] = "minecraft:barrel[facing=up]"
        blocks[(layout.x_start + 2, 1, layout.z_end - 1)] = (
            "minecraft:chest[facing=north,type=single]"
        )
        blocks[(layout.x_end - 2, 1, layout.z_end - 1)] = "minecraft:crafting_table"
        return

    # Cabin / cottage interior & back-corner storage props
    blocks[(layout.x_end - 1, 1, layout.z_end - 1)] = (
        "minecraft:chest[facing=north,type=single]"
    )
    blocks[(layout.x_end - 2, 1, layout.z_end - 1)] = "minecraft:barrel[facing=up]"
    blocks[(layout.x_end - 1, 1, layout.z_end - 2)] = "minecraft:crafting_table"
    blocks[(layout.x_end, 1, layout.z_end + 1)] = "minecraft:barrel[facing=up]"


def add_greenery(blocks: BlockGrid, layout: CabinLayout) -> None:
    """Add potted flowers, flower boxes, and persistent leaf accents."""
    center_x = (layout.x_start + layout.x_end) // 2
    center_z = (layout.z_start + layout.z_end) // 2

    if layout.spec.building_style == "shop_stall":
        # Flower pots displayed along the front market counter
        for idx, x in enumerate(range(layout.x_start + 2, layout.x_end - 1)):
            blocks[(x, 2, layout.z_start)] = POTTED_FLOWERS[idx % len(POTTED_FLOWERS)]

        # Extra flower pot on the back-right crafting bench when props exist
        if layout.spec.has_props:
            blocks[(layout.x_end - 2, 2, layout.z_end - 1)] = POTTED_FLOWERS[2]

        # Leaf shrubs and climbing foliage framing the back and front-right corners
        blocks[(layout.x_end, 1, layout.z_start - 1)] = (
            "minecraft:flowering_azalea_leaves[persistent=true]"
        )
        blocks[(layout.x_start - 1, 1, layout.z_end)] = (
            "minecraft:oak_leaves[persistent=true]"
        )
        blocks[(layout.x_start - 1, 2, layout.z_end)] = (
            "minecraft:flowering_azalea_leaves[persistent=true]"
        )
        blocks[(layout.x_end + 1, 1, layout.z_end)] = (
            "minecraft:oak_leaves[persistent=true]"
        )
        blocks[(layout.x_end + 1, 2, layout.z_end)] = (
            "minecraft:flowering_azalea_leaves[persistent=true]"
        )
        return

    # Enclosed cabin/cottage: potted flower boxes on framed window sills
    if layout.spec.window_style == "framed_panes":
        for idx, x in enumerate((center_x - 2, center_x + 2)):
            blocks[(x, 2, layout.z_start - 1)] = POTTED_FLOWERS[idx % len(POTTED_FLOWERS)]
        for idx, x in enumerate((center_x - 1, center_x + 1)):
            blocks[(x, 2, layout.z_end + 1)] = POTTED_FLOWERS[
                (idx + 1) % len(POTTED_FLOWERS)
            ]
        for z in (center_z - 1, center_z + 1):
            blocks[(layout.x_start - 1, 2, z)] = POTTED_FLOWERS[0]
            blocks[(layout.x_end + 1, 2, z)] = POTTED_FLOWERS[2]

    # Corner leaf accents tucked outside the log corners (clear of windows and doors)
    for x in (0, layout.total_width - 1):
        for z in (layout.z_start, layout.z_end):
            blocks[(x, 1, z)] = "minecraft:flowering_azalea_leaves[persistent=true]"


def add_lanterns(
    blocks: BlockGrid, layout: CabinLayout, mat: CabinMaterials
) -> None:
    """Add warm hanging and/or counter lanterns without blocking paths."""
    center_x = (layout.x_start + layout.x_end) // 2
    center_z = (layout.z_start + layout.z_end) // 2

    if layout.spec.roof_style == "flat_roof":
        interior_hang_y = layout.roof_base_y - 1
    else:
        ridge_beam_y = layout.roof_peak_y - 1
        interior_hang_y = ridge_beam_y - 1
    blocks[(center_x, interior_hang_y, center_z)] = mat.lantern_hanging

    if layout.spec.building_style == "shop_stall":
        # Two warm lanterns hanging beneath the front roof corner eaves
        blocks[(layout.x_start, layout.spec.wall_height, layout.z_start - 1)] = (
            mat.lantern_hanging
        )
        blocks[(layout.x_end, layout.spec.wall_height, layout.z_start - 1)] = (
            mat.lantern_hanging
        )
        # Standing lantern on the left counter corner
        blocks[(layout.x_start + 1, 2, layout.z_start)] = mat.lantern_standing
        return

    porch_z = layout.z_start - 1
    if layout.spec.roof_style == "pitched_gable":
        blocks[(center_x, layout.roof_base_y, porch_z)] = mat.fence
    blocks[(center_x, layout.roof_base_y - 1, porch_z)] = mat.lantern_hanging


def build_cabin_from_spec(spec: CabinSpec) -> tuple[BlockGrid, CabinLayout]:
    """Assemble a complete building block grid and layout from a validated CabinSpec."""
    layout = CabinLayout(spec=spec)
    materials = CabinMaterials.from_spec(spec)
    if spec.shape in ("circle", "ring"):
        return build_shaped_structure(spec, layout, materials), layout

    blocks: BlockGrid = {}

    add_floor(blocks, layout, materials)
    if spec.has_ground_pad:
        add_ground_pad(blocks, layout, materials)

    if spec.building_style == "shop_stall":
        add_shop_stall_walls(blocks, layout, materials)
    else:
        add_enclosed_walls(blocks, layout, materials)

    if spec.stories == 2 and spec.wall_mode != "pillars":
        add_second_story(blocks, layout, materials)

    if spec.has_porch:
        add_porch(blocks, layout, materials)

    if spec.has_balcony:
        add_balcony(blocks, layout, materials)

    if spec.roof_style == "flat_roof":
        add_flat_roof(blocks, layout, materials)
    elif spec.building_style == "shop_stall" and spec.awning_colors != "none":
        add_striped_awning_roof(blocks, layout, materials)
    else:
        add_pitched_gable_roof(blocks, layout, materials)

    add_exterior_details(blocks, layout, materials)

    if layout.has_east_wing:
        add_side_wing(blocks, layout, materials)

    if spec.wing_style == "tower_crown":
        add_stacked_crown(blocks, layout, materials)

    if spec.has_forge:
        add_forge(blocks, layout, materials)

    if spec.has_chimney or spec.has_forge:
        add_chimney(blocks, layout, materials)

<<<<<<< Updated upstream
    add_interior_furnishings(blocks, layout)
=======
    if spec.has_props:
        add_props(blocks, layout, materials)

    if spec.has_greenery:
        add_greenery(blocks, layout)

    if spec.has_lanterns:
        add_lanterns(blocks, layout, materials)
>>>>>>> Stashed changes

    return blocks, layout


def build_cabin_from_dict(data: dict[str, Any]) -> tuple[BlockGrid, CabinLayout]:
    """Validate a JSON-style dictionary and build the corresponding building blocks."""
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
        description="Generate a Minecraft building schematic (.schem) from a JSON spec."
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
