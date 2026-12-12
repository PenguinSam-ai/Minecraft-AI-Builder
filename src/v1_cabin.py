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
        build_giant_mushroom,
        build_interior_floor_with_ladder,
        build_leaf_canopy,
        build_masked_platform,
        build_masked_shell,
        build_pitched_roof,
        build_platform,
        build_railing_ring,
        build_side_wing,
        build_stacked_crown,
        build_tapered_hollow_trunk,
        build_tree_trunk,
        build_voxel_chicken,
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
        build_giant_mushroom,
        build_interior_floor_with_ladder,
        build_leaf_canopy,
        build_masked_platform,
        build_masked_shell,
        build_pitched_roof,
        build_platform,
        build_railing_ring,
        build_side_wing,
        build_stacked_crown,
        build_tapered_hollow_trunk,
        build_tree_trunk,
        build_voxel_chicken,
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

@dataclass(frozen=True)
class CabinMaterials:
    """Resolved Minecraft block states derived from a CabinSpec."""

    foundation_palette: tuple[str, ...]
    foundation: str
    foundation_slab: str
    wall_material: str
    chimney_cap: str
    planks: str
    roof_planks: str
    fence: str
    beam_x: str
    beam_y: str
    beam_z: str
    log_y: str
    log_z: str
    wood_block: str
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
            foundation_palette=STONE_TEXTURES[spec.foundation_block],
            foundation=f"minecraft:{spec.foundation_block}",
            foundation_slab=FOUNDATION_SLAB_MAP[spec.foundation_block],
            wall_material=spec.wall_material,
            chimney_cap=FOUNDATION_WALL_MAP[spec.foundation_block],
            planks=f"minecraft:{p}_planks",
            roof_planks=f"minecraft:{r}_planks",
            fence=f"minecraft:{t}_fence",
            beam_x=f"minecraft:{beam_prefix}[axis=x]",
            beam_y=f"minecraft:{beam_prefix}[axis=y]",
            beam_z=f"minecraft:{beam_prefix}[axis=z]",
            log_y=f"minecraft:{t}_log[axis=y]",
            log_z=f"minecraft:{t}_log[axis=z]",
            wood_block=f"minecraft:{t}_wood",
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
        if self.spec.building_style == "chicken_base":
            return 3
        if self.spec.building_style == "tree_base":
            return 6
        if self.spec.building_style == "treehouse" and self.spec.has_hanging_patio:
            return 7
        base_margin = 3 if self.spec.building_style == "treehouse" else self.side_trim_margin
        return max(base_margin, self.balcony_overhang)

    @property
    def east_margin(self) -> int:
        if self.spec.building_style == "chicken_base":
            return 3
        if self.spec.building_style == "tree_base":
            return 6
        if self.spec.building_style == "treehouse" and self.spec.has_hanging_patio:
            return 4
        return max(self.x_margin, self.wing_depth + self.roof_overhang)

    @property
    def z_margin(self) -> int:
        if self.spec.building_style == "tree_base":
            return 5
        if self.spec.building_style == "chicken_base":
            return 4
        if self.spec.building_style == "treehouse" and self.spec.has_hanging_patio:
            return 4
        base_margin = 3 if self.spec.building_style == "treehouse" else self.roof_overhang
        return max(base_margin, self.balcony_overhang, self.porch_overhang)

    @property
    def total_width(self) -> int:
        if self.spec.building_style == "chicken_base":
            return max(15, self.x_margin + self.spec.width + self.east_margin)
        return self.x_margin + self.spec.width + self.east_margin

    @property
    def total_length(self) -> int:
        if self.spec.building_style == "chicken_base":
            return max(17, self.spec.length + (2 * self.z_margin))
        return self.spec.length + (2 * self.z_margin)

    @property
    def deck_y(self) -> int:
        return self.spec.elevation if self.spec.building_style == "treehouse" else 0

    @property
    def balcony_y(self) -> int:
        return max(3, self.spec.wall_height - 3)

    @property
    def second_floor_y(self) -> int:
        return max(4, self.spec.wall_height // 2)

    @property
    def roof_base_y(self) -> int:
        if self.spec.building_style == "tree_base":
            trunk_top = max(10, self.spec.wall_height)
            return trunk_top + 5
        return self.deck_y + self.spec.wall_height + 1

    @property
    def roof_peak_y(self) -> int:
        if self.spec.building_style == "tree_base":
            return self.roof_base_y + 5
        if self.spec.building_style == "treehouse":
            if self.spec.has_hanging_patio:
                return self.roof_base_y + (self.spec.width // 2)
            cabin_half = max(3, (self.spec.width - 4) // 2)
            return self.roof_base_y + cabin_half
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
        if self.spec.building_style == "chicken_base":
            return 17
        if self.spec.building_style == "tree_base":
            return self.roof_base_y + 6
        if self.spec.building_style == "treehouse":
            canopy_base = self.roof_peak_y if self.spec.has_hanging_patio else self.roof_base_y
            canopy_top_y = canopy_base + 5
            return max(canopy_top_y, self.roof_peak_y) + 1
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

    for x in range(max(0, layout.x_start - 1), min(layout.total_width, layout.x_end + 2)):
        for z in range(max(0, layout.z_start - 1), min(layout.total_length, layout.z_end + 2)):
            inside_base = (
                layout.x_start <= x <= layout.x_end
                and layout.z_start <= z <= layout.z_end
            )
            if inside_base or blocks.get((x, 0, z), AIR) != AIR:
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

    is_cottage = layout.spec.building_style == "cottage"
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
                elif is_cottage and y == 1:
                    # Cottage style uses stone lower wainscoting under plank walls
                    blocks[(x, y, z)] = mat.stone_block(x, y, z)
                else:
                    blocks[(x, y, z)] = mat.wall_block(x, y, z)

    if is_cottage and not layout.spec.has_ground_pad and not layout.spec.has_porch:
        # Stone doorstep stoop in front of the cottage doorway
        for x in (center_x - 1, center_x, center_x + 1):
            blocks[(x, 0, layout.z_start - 1)] = mat.foundation_slab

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
    center_x = (layout.x_start + layout.x_end) // 2
    center_z = (layout.z_start + layout.z_end) // 2
    use_panes = layout.spec.window_style in ("framed_panes", "simple_panes")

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
    """Add a flat plank roof deck (or striped awning canopy) with a raised slab rim."""
    use_awning = (
        layout.spec.building_style == "shop_stall"
        and layout.spec.awning_colors != "none"
    )
    if use_awning:
        wool_a, wool_b, _, _ = AWNING_COLOR_MAP[layout.spec.awning_colors]
        roof_z_start = layout.z_start - layout.roof_overhang
        roof_z_end = layout.z_end + layout.roof_overhang
        deck_y = layout.roof_base_y
        rim_y = deck_y + 1
        for x in range(layout.x_start, layout.x_end + 1):
            for z in range(roof_z_start, roof_z_end + 1):
                blocks[(x, deck_y, z)] = wool_a if (x - layout.x_start) % 2 == 0 else wool_b
                is_rim = x in (layout.x_start, layout.x_end) or z in (
                    roof_z_start,
                    roof_z_end,
                )
                if is_rim:
                    blocks[(x, rim_y, z)] = mat.roof_slab_bottom
                elif layout.spec.snow_roof:
                    blocks[(x, rim_y, z)] = "minecraft:snow[layers=1]"
        return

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

    # Enclosed cabin/cottage: potted flower boxes on recessed framed window sills
    if layout.spec.window_style == "framed_panes":
        rx0, rx1 = layout.x_start + 1, layout.x_end - 1
        rz0, rz1 = layout.z_start + 1, layout.z_end - 1
        for idx, x in enumerate((center_x - 2, center_x + 2)):
            if blocks.get((x, 2, rz0 - 1), AIR) == AIR:
                blocks[(x, 2, rz0 - 1)] = POTTED_FLOWERS[idx % len(POTTED_FLOWERS)]
        for idx, x in enumerate((center_x - 1, center_x + 1)):
            if blocks.get((x, 2, rz1 + 1), AIR) == AIR:
                blocks[(x, 2, rz1 + 1)] = POTTED_FLOWERS[
                    (idx + 1) % len(POTTED_FLOWERS)
                ]
        for z in (center_z - 1, center_z + 1):
            if blocks.get((rx0 - 1, 2, z), AIR) == AIR:
                blocks[(rx0 - 1, 2, z)] = POTTED_FLOWERS[0]
            if blocks.get((rx1 + 1, 2, z), AIR) == AIR:
                blocks[(rx1 + 1, 2, z)] = POTTED_FLOWERS[2]

    # Corner leaf accents tucked outside the log corners (clear of windows and doors)
    for x in (max(0, layout.x_start - 1), min(layout.total_width - 1, layout.x_end + 1)):
        for z in (layout.z_start, layout.z_end):
            if blocks.get((x, 1, z), AIR) == AIR:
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
    if not layout.spec.has_porch and not layout.spec.has_balcony:
        if layout.spec.roof_style == "pitched_gable":
            blocks[(center_x, layout.roof_base_y, porch_z)] = mat.fence
        blocks[(center_x, layout.roof_base_y - 1, porch_z)] = mat.lantern_hanging


def build_tree_base(
    spec: CabinSpec, layout: CabinLayout, mat: CabinMaterials
) -> BlockGrid:
    """Build a flared-root habitable hollow tree trunk with annex, branches, mushrooms, and canopy."""
    blocks: BlockGrid = {}
    center_x = (layout.x_start + layout.x_end) // 2
    center_z = (layout.z_start + layout.z_end) // 2
    trunk_top_y = max(10, spec.wall_height)
    crown_floor_y = trunk_top_y + 1
    warm_lights = spec.lighting == "warm" or spec.has_lanterns

    # 1. Surrounding mossy forest ground pad with scattered flora
    ground_palette = (
        "minecraft:grass_block",
        "minecraft:moss_block",
        "minecraft:moss_block",
        "minecraft:rooted_dirt",
        "minecraft:coarse_dirt",
    )
    for x in range(1, layout.total_width - 1):
        for z in range(1, layout.total_length - 1):
            blocks[(x, 0, z)] = pick_textured_block(x, 0, z, ground_palette)

    # 2. Flared root base tapering into a tall, hollow habitable trunk
    ground_interior, shaft_interior = build_tapered_hollow_trunk(
        blocks,
        center_x=center_x,
        center_z=center_z,
        trunk_height=trunk_top_y,
        wood_block=mat.wood_block,
        log_y=mat.log_y,
        floor_block=mat.planks,
    )

    # Recessed front doorway (z = center_z - 3) with stone steps & arched wood pediment
    door_z = center_z - 3
    for sx in (center_x - 1, center_x, center_x + 1):
        blocks[(sx, 0, door_z - 2)] = mat.stone_block(sx, 0, door_z - 2)
        blocks[(sx, 0, door_z - 1)] = mat.stone_block(sx, 0, door_z - 1)
    blocks[(center_x, 1, door_z - 2)] = "minecraft:cobblestone_slab[type=bottom]"
    blocks[(center_x, 1, door_z - 1)] = mat.foundation_slab
    blocks[(center_x, 0, door_z)] = mat.stone_block(center_x, 0, door_z)
    blocks[(center_x, 1, door_z)] = AIR
    blocks[(center_x, 2, door_z)] = AIR
    blocks[(center_x, 1, door_z + 1)] = mat.door_lower
    blocks[(center_x, 2, door_z + 1)] = mat.door_upper
    blocks[(center_x, 3, door_z)] = mat.slab_top
    blocks[(center_x - 1, 3, door_z)] = mat.stair_east
    blocks[(center_x + 1, 3, door_z)] = mat.stair_west
    blocks[(center_x, 4, door_z)] = mat.beam_x

    # Tall mid-trunk recessed vertical glass window above the entrance
    for wy in range(6, 9):
        blocks[(center_x, wy, door_z)] = mat.glass_pane_ew
    blocks[(center_x, 5, door_z - 1)] = mat.slab_top
    blocks[(center_x, 9, door_z - 1)] = mat.slab_bottom

    # 3. Left stone annex with sloped plank roof & slender brick chimney (when chimney/props enabled)
    if spec.has_chimney or spec.has_props:
        ax0, ax1 = center_x - 7, center_x - 4
        az0, az1 = center_z - 2, center_z + 2
        for x in range(ax0, ax1 + 1):
            for z in range(az0, az1 + 1):
                blocks[(x, 0, z)] = mat.stone_block(x, 0, z)
                is_wall = x in (ax0, ax1) or z in (az0, az1)
                if not is_wall:
                    continue
                for y in (1, 2):
                    if z == az0 and x == ax0 + 1 and y == 2:
                        blocks[(x, y, z)] = "minecraft:iron_bars"
                    else:
                        blocks[(x, y, z)] = mat.stone_block(x, y, z)
        # Connect annex interior cleanly into the ground trunk room
        for z in range(az0 + 1, az1):
            blocks[(center_x - 3, 1, z)] = AIR
            blocks[(center_x - 3, 2, z)] = AIR
            blocks[(center_x - 4, 1, z)] = AIR
            blocks[(center_x - 4, 2, z)] = AIR
        # Sloped wood stair roof leaning into the left trunk wall
        for step, sx in enumerate((ax0, ax0 + 1, ax0 + 2, ax0 + 3)):
            ry = 3 + (step // 2)
            for z in range(az0 - 1, az1 + 2):
                blocks[(sx, ry, z)] = mat.stair_east
        # Slender brick chimney rising beside the annex
        cx, cz = ax0 + 1, az1 - 1
        for y in range(1, trunk_top_y - 2):
            blocks[(cx, y, cz)] = "minecraft:bricks"
        blocks[(cx, trunk_top_y - 2, cz)] = "minecraft:brick_wall"
        blocks[(cx, trunk_top_y - 1, cz)] = "minecraft:campfire[lit=true,signal_fire=false,waterlogged=false]"

    # 4. Right-side upper branch arm + small cantilevered lookout deck with lanterns
    branch_y = trunk_top_y - 4
    for step in range(3, 8):
        by = branch_y + (step - 3) // 2
        blocks[(center_x + step, by, center_z)] = mat.beam_x
        if step in (5, 7) and warm_lights:
            blocks[(center_x + step, by - 1, center_z)] = "minecraft:chain[axis=y]"
            blocks[(center_x + step, by - 2, center_z)] = mat.lantern_hanging

    # Small hanging patio/platform tucked below the right branch
    py = branch_y - 3
    px0, px1 = center_x + 4, center_x + 6
    pz0, pz1 = center_z - 1, center_z + 1
    for x in range(px0, px1 + 1):
        for z in range(pz0, pz1 + 1):
            blocks[(x, py, z)] = mat.planks
            if x == px1 or z in (pz0, pz1):
                blocks[(x, py + 1, z)] = mat.fence
    blocks[(px1 - 1, py + 1, center_z)] = "minecraft:amethyst_cluster[facing=up]"
    if warm_lights:
        blocks[(px1, py + 2, pz0)] = mat.lantern_standing

    # 5. Ground details: giant red mushrooms, small mushrooms, ferns, and flowers
    if spec.has_greenery:
        build_giant_mushroom(blocks, center_x + 6, 1, center_z - 3, stem_height=2)
        build_giant_mushroom(blocks, center_x - 6, 1, center_z - 5, stem_height=1)
        for fx, fz, plant in (
            (center_x + 3, door_z - 2, "minecraft:red_mushroom"),
            (center_x - 3, door_z - 2, "minecraft:fern"),
            (center_x + 4, center_z + 3, "minecraft:poppy"),
            (center_x - 2, door_z - 3, "minecraft:sweet_berry_bush[age=3]"),
        ):
            if blocks.get((fx, 1, fz), AIR) == AIR:
                blocks[(fx, 1, fz)] = plant

    # 6. Interior furnishings + climbable ladder inside trunk up to the lookout crown
    ladder_z = center_z + 2
    for y in range(1, crown_floor_y + 1):
        blocks[(center_x, y, ladder_z)] = "minecraft:ladder[facing=north]"
    if spec.furnishing_style != "none":
        blocked = {(center_x, z) for z in range(door_z + 1, center_z + 1)}
        blocked.update({(center_x, ladder_z), (center_x, ladder_z - 1)})
        furnish_room_layer(
            blocks,
            ground_interior,
            blocked,
            0,
            style=spec.furnishing_style,
            accent_color=spec.accent_color,
            center_x=center_x,
            center_z=center_z,
            is_upper_floor=False,
        )

    # 7. Upper treetop glass/wood crown (radius=5) + wide overhanging leaf canopy
    crown_mask = footprint_mask(
        center_x - 5, center_x + 5, center_z - 5, center_z + 5, "circle"
    )
    crown_perim = mask_perimeter(crown_mask)
    crown_anchors = select_radial_anchors(
        center_x - 5, center_x + 5, center_z - 5, center_z + 5, crown_perim
    )
    build_masked_platform(
        blocks,
        crown_mask,
        crown_perim,
        crown_floor_y,
        fill_block=mat.planks,
        edge_palette=(mat.wood_block,),
        anchor_points=crown_anchors,
        anchor_block=mat.beam_y,
    )
    blocks[(center_x, crown_floor_y, ladder_z)] = AIR

    build_masked_shell(
        blocks,
        crown_perim,
        crown_floor_y + 1,
        crown_floor_y + 3,
        wall_block=lambda x, y, z: (
            mat.wood_block
            if y == crown_floor_y + 3
            else resolve_curved_glass(
                x, z, crown_perim, pane_ew=mat.glass_pane_ew, pane_ns=mat.glass_pane_ns
            )
        ),
        anchor_points=crown_anchors,
        pillar_block=mat.beam_y,
        top_ring_block=mat.wood_block,
    )

    # Corbel brace ring underneath the flared treetop lookout deck
    for bx, bz in (
        (center_x - 4, center_z),
        (center_x + 4, center_z),
        (center_x, center_z - 4),
        (center_x, center_z + 4),
    ):
        blocks[(bx, crown_floor_y - 1, bz)] = mat.wood_block

    if warm_lights:
        for lx, lz in ((center_x - 4, center_z - 2), (center_x + 4, center_z - 2)):
            blocks[(lx, crown_floor_y - 1, lz)] = "minecraft:chain[axis=y]"
            blocks[(lx, crown_floor_y - 2, lz)] = mat.lantern_hanging

    leaf_palette = (
        "minecraft:oak_leaves[persistent=true]",
        "minecraft:oak_leaves[persistent=true]",
        "minecraft:azalea_leaves[persistent=true]",
        "minecraft:flowering_azalea_leaves[persistent=true]",
    )
    build_leaf_canopy(
        blocks,
        center_x=center_x,
        center_z=center_z,
        base_y=layout.roof_base_y,
        radius=7,
        wood_block=mat.wood_block,
        leaf_palette=leaf_palette,
        hanging_lantern_block=mat.lantern_hanging if warm_lights else None,
        drape_skirt=True,
    )
    # Drape organic leaf clusters down onto the upper crown rim
    for x, z in crown_perim:
        if (x + z) % 2 == 0 and (x, z) not in crown_anchors:
            blocks[(x, crown_floor_y + 3, z)] = pick_textured_block(x, crown_floor_y + 3, z, leaf_palette)

    return blocks


def build_hanging_patio_treehouse(
    spec: CabinSpec, layout: CabinLayout, mat: CabinMaterials
) -> BlockGrid:
    """Build an elevated wooden room with attached hanging patio, stilts, and overhanging canopy."""
    blocks: BlockGrid = {}
    deck_y = layout.deck_y
    center_x = (layout.x_start + layout.x_end) // 2
    center_z = (layout.z_start + layout.z_end) // 2
    warm_lights = spec.lighting == "warm" or spec.has_lanterns

    # 1. Grounded flared-root trunk with recessed ground entrance & cobble path
    build_tree_trunk(
        blocks,
        center_x=center_x,
        center_z=center_z,
        deck_y=deck_y,
        log_y=mat.log_y,
        wood_block=mat.wood_block,
        branch_x=mat.beam_x,
        branch_z=mat.beam_z,
        branch_reach=3,
        add_trunk_ladder=False,
    )
    # Hollow trunk front entrance & ladder shaft rising into the elevated room
    entry_z = center_z - 2
    blocks[(center_x, 0, entry_z - 1)] = "minecraft:cobblestone"
    blocks[(center_x, 0, entry_z - 2)] = "minecraft:mossy_cobblestone"
    blocks[(center_x, 0, entry_z - 3)] = "minecraft:cobblestone"
    blocks[(center_x, 1, entry_z)] = mat.door_lower
    blocks[(center_x, 2, entry_z)] = mat.door_upper
    blocks[(center_x, 1, entry_z - 1)] = AIR
    blocks[(center_x, 2, entry_z - 1)] = AIR
    for y in range(1, deck_y + 1):
        blocks[(center_x, y, center_z - 1)] = "minecraft:ladder[facing=north]"
    if spec.has_greenery:
        for fx in (center_x - 2, center_x + 2):
            blocks[(fx, 1, entry_z)] = "minecraft:poppy"
            blocks[(fx, 1, entry_z - 1)] = "minecraft:fern"

    # 2. Elevated main wooden room (x_start..x_end, z_start..z_end, y=deck_y..deck_y+wall_height)
    wall_top_y = deck_y + spec.wall_height
    build_platform(
        blocks,
        layout.x_start,
        layout.x_end,
        layout.z_start,
        layout.z_end,
        deck_y,
        mat.planks,
        edge_block=mat.roof_planks,
        corner_block=mat.beam_y,
    )
    blocks[(center_x, deck_y, center_z - 1)] = AIR  # ladder hatch

    build_corner_pillars(
        blocks,
        layout.x_start,
        layout.x_end,
        layout.z_start,
        layout.z_end,
        deck_y + 1,
        wall_top_y,
        mat.beam_y,
    )
    build_beam_frame(
        blocks,
        layout.x_start,
        layout.x_end,
        layout.z_start,
        layout.z_end,
        wall_top_y,
        beam_x=mat.beam_x,
        beam_z=mat.beam_z,
        corner_block=mat.beam_y,
    )

    use_panes = spec.window_style in ("framed_panes", "simple_panes")
    win_y = deck_y + 2
    for y in range(deck_y + 1, wall_top_y):
        for x in range(layout.x_start, layout.x_end + 1):
            for z in range(layout.z_start, layout.z_end + 1):
                is_corner = x in (layout.x_start, layout.x_end) and z in (
                    layout.z_start,
                    layout.z_end,
                )
                if is_corner or not (
                    x in (layout.x_start, layout.x_end)
                    or z in (layout.z_start, layout.z_end)
                ):
                    continue
                if x == layout.x_start and z in (center_z - 1, center_z) and y in (deck_y + 1, deck_y + 2):
                    # Open double archway onto the west hanging patio
                    blocks[(x, y, z)] = AIR
                elif z in (layout.z_start, layout.z_end) and abs(x - center_x) <= 1 and y == win_y:
                    blocks[(x, y, z)] = mat.glass_pane_ew if use_panes else AIR
                elif x == layout.x_end and abs(z - center_z) <= 1 and y == win_y:
                    blocks[(x, y, z)] = mat.glass_pane_ns if use_panes else AIR
                else:
                    blocks[(x, y, z)] = mat.planks

    # East-side corner stilt posts + cute hanging front swing/seat detail
    for sx, sz in ((layout.x_end, layout.z_start), (layout.x_end, layout.z_end)):
        for y in range(0, deck_y):
            blocks[(sx, y, sz)] = mat.fence
    blocks[(center_x, deck_y - 1, layout.z_start)] = "minecraft:chain[axis=y]"
    blocks[(center_x, deck_y - 2, layout.z_start)] = mat.slab_top

    # 3. Attached overhanging / hanging patio deck on the west (-X) side (5x9 expanded)
    px0, px1 = layout.x_start - 5, layout.x_start - 1
    pz0, pz1 = layout.z_start, layout.z_end
    build_platform(
        blocks,
        px0,
        px1,
        pz0,
        pz1,
        deck_y,
        mat.planks,
        edge_block=mat.roof_planks,
        corner_block=mat.beam_y,
    )
    # Corbel brace supports under the inner patio edge + 3-sided trapdoor rim fascia
    for z in range(pz0 + 1, pz1):
        blocks[(px1, deck_y - 1, z)] = mat.trim_stair_west_top
        blocks[(px0 - 1, deck_y, z)] = mat.trapdoor("west", open_vertical=True)
    for x in range(px0, px1 + 1):
        blocks[(x, deck_y, pz0 - 1)] = mat.trapdoor("north", open_vertical=True)
        blocks[(x, deck_y, pz1 + 1)] = mat.trapdoor("south", open_vertical=True)
    blocks[(px0 - 1, deck_y, pz0)] = mat.trapdoor("west", open_vertical=True)
    blocks[(px0 - 1, deck_y, pz1)] = mat.trapdoor("west", open_vertical=True)

    # Tall slender fence stilts dropping from outer patio corners & mid-posts down to ground
    for sx in (px0, px0 + 2):
        for sz in (pz0, pz1):
            for y in range(0, deck_y):
                blocks[(sx, y, sz)] = mat.fence

    # Expanded wrap-around patio fence railings + vertical shade canopy posts
    build_railing_ring(
        blocks, px0, px1, pz0, pz1, deck_y + 1, mat.fence, skip_sides=("east",)
    )
    for sz in (pz0, center_z, pz1):
        for y in range(deck_y + 2, wall_top_y + 1):
            blocks[(px0, y, sz)] = mat.fence

    # Extended sloped patio shade canopy with overhanging front/west eaves
    for z in range(pz0 - 1, pz1 + 2):
        blocks[(px1, wall_top_y + 1, z)] = mat.roof_slab_bottom
        blocks[(px1 - 1, wall_top_y + 1, z)] = mat.roof_slab_bottom
        blocks[(px0 + 2, wall_top_y + 1, z)] = mat.roof_slab_bottom
        blocks[(px0 + 1, wall_top_y, z)] = mat.roof_slab_top
        blocks[(px0, wall_top_y, z)] = mat.roof_slab_top
        blocks[(px0 - 1, wall_top_y, z)] = mat.roof_slab_bottom
    if warm_lights:
        blocks[(px0, deck_y + 2, pz0)] = mat.lantern_standing
        blocks[(px0, deck_y + 2, pz1)] = mat.lantern_standing
        blocks[(px0 - 1, wall_top_y - 1, center_z)] = mat.lantern_hanging
    if spec.has_greenery:
        blocks[(px0 + 1, deck_y + 1, pz1 - 1)] = POTTED_FLOWERS[0]
        blocks[(px0 + 1, deck_y + 1, pz0 + 1)] = POTTED_FLOWERS[2]

    # 4. Pitched roof over the main room + thick upper trunk + overhanging leaf canopy
    ridge_cap = "minecraft:snow[layers=4]" if spec.snow_roof else mat.roof_slab_bottom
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
        overhang=1,
        closed_gables=True,
    )

    # 2x2 upper tree trunk rising through the rear-center roof into the crown
    for tx in (center_x - 1, center_x):
        for tz in (center_z + 1, center_z + 2):
            for y in range(wall_top_y + 1, layout.roof_peak_y + 3):
                blocks[(tx, y, tz)] = mat.wood_block

    leaf_palette = (
        "minecraft:oak_leaves[persistent=true]",
        "minecraft:oak_leaves[persistent=true]",
        "minecraft:azalea_leaves[persistent=true]",
        "minecraft:flowering_azalea_leaves[persistent=true]",
    )
    canopy_r = min((layout.x_end - layout.x_start) // 2 + 3, 7)
    build_leaf_canopy(
        blocks,
        center_x=center_x,
        center_z=center_z,
        base_y=layout.roof_peak_y,
        radius=canopy_r,
        wood_block=mat.wood_block,
        leaf_palette=leaf_palette,
        hanging_lantern_block=mat.lantern_hanging if warm_lights else None,
    )
    # Fuller lower canopy skirt & 2-block-long drooping leaf vines around the perimeter
    for x in range(center_x - canopy_r, center_x + canopy_r + 1):
        for z in range(center_z - canopy_r, center_z + canopy_r + 1):
            dist = max(abs(x - center_x), abs(z - center_z))
            if dist >= canopy_r - 1 and blocks.get((x, layout.roof_peak_y, z), AIR) != AIR:
                if blocks.get((x, layout.roof_peak_y - 1, z), AIR) == AIR and (x + z) % 2 == 0:
                    blocks[(x, layout.roof_peak_y - 1, z)] = leaf_palette[2]
                    if (x * 3 + z) % 4 == 0 and blocks.get((x, layout.roof_peak_y - 2, z), AIR) == AIR:
                        blocks[(x, layout.roof_peak_y - 2, z)] = leaf_palette[3]

    # 5. Furnish the elevated main room while keeping ladder hatch and patio doorway clear
    if spec.furnishing_style != "none":
        interior = {
            (x, z)
            for x in range(layout.x_start + 1, layout.x_end)
            for z in range(layout.z_start + 1, layout.z_end)
        }
        blocked = {
            (center_x, center_z - 1),
            (center_x, center_z - 2),
            (layout.x_start + 1, center_z - 1),
            (layout.x_start + 1, center_z),
        }
        furnish_room_layer(
            blocks,
            interior,
            blocked,
            deck_y,
            style=spec.furnishing_style,
            accent_color=spec.accent_color,
            center_x=center_x,
            center_z=center_z,
            is_upper_floor=False,
        )
    if warm_lights:
        blocks[(center_x, layout.roof_peak_y - 2, center_z)] = mat.lantern_hanging

    return blocks


def build_treehouse(
    spec: CabinSpec, layout: CabinLayout, mat: CabinMaterials
) -> BlockGrid:
    """Build an elevated treehouse with flared trunk, branches, deck, cabin, and canopy."""
    blocks: BlockGrid = {}
    deck_y = layout.deck_y
    center_x = (layout.x_start + layout.x_end) // 2
    center_z = (layout.z_start + layout.z_end) // 2
    half_span = min(layout.x_end - layout.x_start, layout.z_end - layout.z_start) // 2

    # 1. Grounded flared-root trunk + diagonal support branches underneath the deck
    build_tree_trunk(
        blocks,
        center_x=center_x,
        center_z=center_z,
        deck_y=deck_y,
        log_y=mat.log_y,
        wood_block=mat.wood_block,
        branch_x=mat.beam_x,
        branch_z=mat.beam_z,
        branch_reach=max(3, half_span - 1),
        ladder_facing="north",
    )

    # Front access ladder column rising from the ground to the open front deck edge
    front_edge_z = layout.z_start
    blocks[(center_x, 0, front_edge_z - 1)] = "minecraft:mossy_cobblestone"
    blocks[(center_x, 0, front_edge_z - 2)] = "minecraft:cobblestone"
    for y in range(0, deck_y + 1):
        blocks[(center_x, y, front_edge_z)] = mat.log_y
    for y in range(1, deck_y + 1):
        blocks[(center_x, y, front_edge_z - 1)] = "minecraft:ladder[facing=north]"

    # 2. Elevated circular wooden platform with wrap-around fence railing
    deck_mask = footprint_mask(
        layout.x_start, layout.x_end, layout.z_start, layout.z_end, "circle"
    )
    deck_perim = mask_perimeter(deck_mask)
    deck_anchors = select_radial_anchors(
        layout.x_start, layout.x_end, layout.z_start, layout.z_end, deck_perim
    )
    build_masked_platform(
        blocks,
        deck_mask,
        deck_perim,
        deck_y,
        fill_block=mat.planks,
        edge_palette=(mat.roof_planks,),
        anchor_points=deck_anchors,
        anchor_block=mat.beam_y,
    )

    warm_lights = spec.lighting == "warm" or spec.has_lanterns
    for x, z in deck_perim:
        if x == center_x and z == front_edge_z:
            continue
        blocks[(x, deck_y + 1, z)] = mat.fence
        if (x, z) in deck_anchors and warm_lights:
            blocks[(x, deck_y + 2, z)] = mat.fence
            blocks[(x, deck_y + 3, z)] = mat.lantern_standing

    # Keep the front ladder landing & railing entry unobstructed
    blocks[(center_x, deck_y + 1, front_edge_z)] = AIR
    blocks[(center_x, deck_y, front_edge_z)] = mat.planks

    # 3. Elevated cabin nestled inside the deck (leaving a wrap-around walkway)
    cabin_half = max(3, half_span - 2)
    cx0, cx1 = center_x - cabin_half, center_x + cabin_half
    cz0, cz1 = center_z - cabin_half, center_z + cabin_half
    wall_top_y = deck_y + spec.wall_height

    build_corner_pillars(blocks, cx0, cx1, cz0, cz1, deck_y + 1, wall_top_y, mat.beam_y)
    build_beam_frame(
        blocks,
        cx0,
        cx1,
        cz0,
        cz1,
        wall_top_y,
        beam_x=mat.beam_x,
        beam_z=mat.beam_z,
        corner_block=mat.beam_y,
    )

    use_panes = spec.window_style in ("framed_panes", "simple_panes")
    win_y = deck_y + 2
    front_wins = (center_x - 2, center_x + 2) if cabin_half >= 4 else ()
    back_wins = (center_x - 1, center_x + 1) if cabin_half >= 4 else (center_x,)
    side_wins = (center_z - 1, center_z, center_z + 1) if cabin_half >= 4 else (center_z,)

    for y in range(deck_y + 1, wall_top_y):
        for x in range(cx0, cx1 + 1):
            for z in range(cz0, cz1 + 1):
                is_corner = x in (cx0, cx1) and z in (cz0, cz1)
                if is_corner or not (x in (cx0, cx1) or z in (cz0, cz1)):
                    continue
                if z == cz0 and x == center_x and y == deck_y + 1:
                    blocks[(x, y, z)] = mat.door_lower
                elif z == cz0 and x == center_x and y == deck_y + 2:
                    blocks[(x, y, z)] = mat.door_upper
                elif z == cz0 and x in front_wins and y == win_y:
                    blocks[(x, y, z)] = mat.glass_pane_ew if use_panes else AIR
                elif z == cz1 and x in back_wins and y == win_y:
                    blocks[(x, y, z)] = mat.glass_pane_ew if use_panes else AIR
                elif x in (cx0, cx1) and z in side_wins and y == win_y:
                    blocks[(x, y, z)] = mat.glass_pane_ns if use_panes else AIR
                else:
                    blocks[(x, y, z)] = mat.planks

    # Rear spine trunk rising behind the cabin up into the leafy crown
    for y in range(deck_y + 1, layout.roof_base_y + 3):
        blocks[(center_x, y, cz1)] = mat.wood_block
        if (center_x, cz1 + 1) in deck_mask:
            blocks[(center_x, y, cz1 + 1)] = mat.wood_block

    # 4. Cabin pitched roof + multi-layered leafy tree canopy above
    ridge_cap = "minecraft:snow[layers=4]" if spec.snow_roof else mat.roof_slab_bottom
    build_pitched_roof(
        blocks,
        cx0,
        cx1,
        cz0,
        cz1,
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
        overhang=1,
        closed_gables=True,
    )

    leaf_palette = (
        "minecraft:oak_leaves[persistent=true]",
        "minecraft:oak_leaves[persistent=true]",
        "minecraft:azalea_leaves[persistent=true]",
        "minecraft:flowering_azalea_leaves[persistent=true]",
    )
    build_leaf_canopy(
        blocks,
        center_x=center_x,
        center_z=center_z,
        base_y=layout.roof_base_y,
        radius=half_span + 1,
        wood_block=mat.wood_block,
        leaf_palette=leaf_palette,
        hanging_lantern_block=mat.lantern_hanging if warm_lights else None,
    )

    # 5. Furnish the elevated cabin room and decorate the wrap-around deck
    if spec.furnishing_style != "none":
        interior = {
            (x, z)
            for x in range(cx0 + 1, cx1)
            for z in range(cz0 + 1, cz1)
        }
        blocked = {(center_x, z) for z in range(cz0 + 1, center_z + 1)}
        furnish_room_layer(
            blocks,
            interior,
            blocked,
            deck_y,
            style=spec.furnishing_style,
            accent_color=spec.accent_color,
            center_x=center_x,
            center_z=center_z,
            is_upper_floor=False,
        )

    if warm_lights:
        blocks[(center_x, layout.roof_peak_y - 2, center_z)] = mat.lantern_hanging
        # Under-branch hanging lanterns illuminating the trunk base
        for bx in (center_x - 3, center_x + 3):
            if blocks.get((bx, deck_y - 1, center_z), AIR) != AIR:
                blocks[(bx, deck_y - 2, center_z)] = mat.lantern_hanging

    # Barrels and flower pots on the open wrap-around deck
    for bx in (cx0 - 1, cx1 + 1):
        if (bx, center_z + 1) in deck_mask - deck_perim:
            place_barrel(blocks, bx, deck_y + 1, center_z + 1)
            if spec.has_greenery:
                blocks[(bx, deck_y + 2, center_z + 1)] = POTTED_FLOWERS[0]
        if spec.has_greenery and (bx, cz0) in deck_mask - deck_perim:
            blocks[(bx, deck_y + 1, cz0)] = POTTED_FLOWERS[2]

    return blocks


def build_chicken_base(
    spec: CabinSpec, layout: CabinLayout, mat: CabinMaterials
) -> BlockGrid:
    """Build a giant Minecraft chicken-shaped base with furnished interior and lighting."""
    blocks: BlockGrid = {}
    center_x = layout.total_width // 2
    base_z = max(0, (layout.total_length - 17) // 2)
    warm_lights = spec.lighting == "warm" or spec.has_lanterns

    body_interior, (ladder_x, ladder_z) = build_voxel_chicken(
        blocks,
        center_x=center_x,
        base_z=base_z,
        floor_block=mat.planks,
        pillar_block=mat.beam_y,
    )

    if spec.furnishing_style != "none":
        blocked = {
            (ladder_x, ladder_z),
            (ladder_x, ladder_z - 1),
            (ladder_x, ladder_z + 1),
        }
        furnish_room_layer(
            blocks,
            body_interior,
            blocked,
            4,
            style=spec.furnishing_style,
            accent_color=spec.accent_color,
            center_x=center_x,
            center_z=base_z + 10,
            is_upper_floor=False,
        )

    if warm_lights:
        # Warm interior ceiling lanterns & subtle shroomlight floor accents
        blocks[(center_x - 2, 9, base_z + 8)] = mat.lantern_hanging
        blocks[(center_x + 2, 9, base_z + 12)] = mat.lantern_hanging
        blocks[(center_x, 4, base_z + 8)] = "minecraft:shroomlight"
        # Entryway lanterns beside the ground path
        blocks[(center_x - 2, 1, base_z + 4)] = mat.lantern_standing
        blocks[(center_x + 2, 1, base_z + 4)] = mat.lantern_standing

    if spec.has_greenery:
        for fx, fz, plant in (
            (center_x - 3, base_z + 3, "minecraft:dandelion"),
            (center_x + 3, base_z + 3, "minecraft:oxeye_daisy"),
            (center_x - 4, base_z + 5, "minecraft:fern"),
            (center_x + 4, base_z + 5, "minecraft:cornflower"),
        ):
            if blocks.get((fx, 1, fz), AIR) == AIR:
                blocks[(fx, 1, fz)] = plant

    return blocks


def build_cabin_from_spec(spec: CabinSpec) -> tuple[BlockGrid, CabinLayout]:
    """Assemble a complete building block grid and layout from a validated CabinSpec."""
    layout = CabinLayout(spec=spec)
    materials = CabinMaterials.from_spec(spec)
    if spec.building_style == "chicken_base":
        return build_chicken_base(spec, layout, materials), layout
    if spec.building_style == "tree_base":
        return build_tree_base(spec, layout, materials), layout
    if spec.building_style == "treehouse":
        if spec.has_hanging_patio:
            return build_hanging_patio_treehouse(spec, layout, materials), layout
        return build_treehouse(spec, layout, materials), layout
    if spec.shape in ("circle", "ring"):
        return build_shaped_structure(spec, layout, materials), layout

    blocks: BlockGrid = {}

    add_floor(blocks, layout, materials)
    if spec.has_ground_pad:
        add_ground_pad(blocks, layout, materials)

    if spec.building_style == "shop_stall":
        add_shop_stall_walls(blocks, layout, materials)
    else:
        add_walls(blocks, layout, materials)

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

    if spec.building_style != "shop_stall":
        add_exterior_details(blocks, layout, materials)

    if layout.has_east_wing:
        add_side_wing(blocks, layout, materials)

    if spec.wing_style == "tower_crown":
        add_stacked_crown(blocks, layout, materials)

    if spec.has_forge:
        add_forge(blocks, layout, materials)

    if spec.has_chimney or spec.has_forge:
        add_chimney(blocks, layout, materials)

    if spec.building_style != "shop_stall":
        add_interior_furnishings(blocks, layout)

    if spec.has_props:
        add_props(blocks, layout, materials)

    if spec.has_greenery:
        add_greenery(blocks, layout)

    if spec.has_lanterns:
        add_lanterns(blocks, layout, materials)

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
