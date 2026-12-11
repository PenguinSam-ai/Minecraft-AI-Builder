"""Reusable 3D block-placement primitives for modular Minecraft builds."""

from typing import Callable, Iterable

AIR = "minecraft:air"
BlockGrid = dict[tuple[int, int, int], str]

STONE_TEXTURES: dict[str, tuple[str, ...]] = {
    "cobblestone": (
        "minecraft:cobblestone",
        "minecraft:cobblestone",
        "minecraft:stone_bricks",
        "minecraft:mossy_cobblestone",
        "minecraft:andesite",
    ),
    "stone_bricks": (
        "minecraft:stone_bricks",
        "minecraft:stone_bricks",
        "minecraft:cracked_stone_bricks",
        "minecraft:cobblestone",
        "minecraft:mossy_stone_bricks",
    ),
    "mossy_cobblestone": (
        "minecraft:mossy_cobblestone",
        "minecraft:mossy_cobblestone",
        "minecraft:cobblestone",
        "minecraft:mossy_stone_bricks",
        "minecraft:andesite",
    ),
    "deepslate_bricks": (
        "minecraft:deepslate_bricks",
        "minecraft:deepslate_bricks",
        "minecraft:cracked_deepslate_bricks",
        "minecraft:cobbled_deepslate",
        "minecraft:polished_deepslate",
    ),
}


def pick_textured_block(x: int, y: int, z: int, palette: tuple[str, ...]) -> str:
    """Pick a deterministic block from a texture palette for organic stone variation."""
    if len(palette) == 1:
        return palette[0]
    hashed = abs(x * 73856093 ^ y * 19349663 ^ z * 83492791)
    return palette[hashed % len(palette)]


def fill_box(
    blocks: BlockGrid,
    x0: int,
    x1: int,
    y0: int,
    y1: int,
    z0: int,
    z1: int,
    block: str,
) -> None:
    """Fill an axis-aligned 3D box (inclusive bounds) with a single block state."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                blocks[(x, y, z)] = block


def build_platform(
    blocks: BlockGrid,
    x0: int,
    x1: int,
    z0: int,
    z1: int,
    y: int,
    fill_block: str,
    *,
    edge_block: str | None = None,
    edge_palette: tuple[str, ...] | None = None,
    corner_block: str | None = None,
) -> None:
    """Build a 1-block-tall rectangular floor/deck with optional textured border and corners."""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            is_corner = x in (x0, x1) and z in (z0, z1)
            is_edge = x in (x0, x1) or z in (z0, z1)
            if is_corner and corner_block is not None:
                blocks[(x, y, z)] = corner_block
            elif is_edge and edge_palette is not None:
                blocks[(x, y, z)] = pick_textured_block(x, y, z, edge_palette)
            elif is_edge and edge_block is not None:
                blocks[(x, y, z)] = edge_block
            else:
                blocks[(x, y, z)] = fill_block


def build_corner_pillars(
    blocks: BlockGrid,
    x0: int,
    x1: int,
    z0: int,
    z1: int,
    y0: int,
    y1: int,
    pillar_block: str,
) -> None:
    """Place vertical pillars at the four corners of a rectangular footprint."""
    for x in (x0, x1):
        for z in (z0, z1):
            for y in range(y0, y1 + 1):
                blocks[(x, y, z)] = pillar_block


def build_beam_frame(
    blocks: BlockGrid,
    x0: int,
    x1: int,
    z0: int,
    z1: int,
    y: int,
    *,
    beam_x: str,
    beam_z: str,
    corner_block: str | None = None,
) -> None:
    """Connect the four corners at height ``y`` with horizontal X/Z perimeter beams."""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            is_corner = x in (x0, x1) and z in (z0, z1)
            if is_corner:
                if corner_block is not None:
                    blocks[(x, y, z)] = corner_block
                continue
            if z in (z0, z1):
                blocks[(x, y, z)] = beam_x
            elif x in (x0, x1):
                blocks[(x, y, z)] = beam_z


def build_wall_shell(
    blocks: BlockGrid,
    x0: int,
    x1: int,
    z0: int,
    z1: int,
    y0: int,
    y1: int,
    wall_block: str | Callable[[int, int, int], str],
    *,
    corner_block: str | None = None,
    open_sides: Iterable[str] = (),
) -> None:
    """Build perimeter walls around a rectangle, leaving any named sides open."""
    open_set = set(open_sides)
    resolve = wall_block if callable(wall_block) else (lambda _x, _y, _z: wall_block)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                is_corner = x in (x0, x1) and z in (z0, z1)
                if is_corner:
                    if corner_block is not None:
                        blocks[(x, y, z)] = corner_block
                    elif not (
                        (z == z0 and "north" in open_set)
                        or (z == z1 and "south" in open_set)
                        or (x == x0 and "west" in open_set)
                        or (x == x1 and "east" in open_set)
                    ):
                        blocks[(x, y, z)] = resolve(x, y, z)
                    continue

                on_north = z == z0 and "north" not in open_set
                on_south = z == z1 and "south" not in open_set
                on_west = x == x0 and "west" not in open_set
                on_east = x == x1 and "east" not in open_set
                if on_north or on_south or on_west or on_east:
                    blocks[(x, y, z)] = resolve(x, y, z)


def build_railing_ring(
    blocks: BlockGrid,
    x0: int,
    x1: int,
    z0: int,
    z1: int,
    y: int,
    rail_block: str,
    *,
    skip_sides: Iterable[str] = (),
) -> None:
    """Place a 1-block-tall perimeter railing around a deck or parapet."""
    skipped = set(skip_sides)
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            on_north = z == z0 and "north" not in skipped
            on_south = z == z1 and "south" not in skipped
            on_west = x == x0 and "west" not in skipped
            on_east = x == x1 and "east" not in skipped
            if on_north or on_south or on_west or on_east:
                blocks[(x, y, z)] = rail_block


def build_pitched_roof(
    blocks: BlockGrid,
    x0: int,
    x1: int,
    z0: int,
    z1: int,
    base_y: int,
    *,
    stair_east: str,
    stair_west: str,
    trim_stair_east_top: str,
    trim_stair_west_top: str,
    trim_slab_top: str,
    gable_wall_block: str,
    gable_tie_beam_block: str,
    ridge_beam_block: str,
    ridge_cap_block: str,
    overhang: int = 1,
    closed_gables: bool = True,
) -> None:
    """Build a pitched gable roof with 4-sided overhang, upside-down trim, and solid gables."""
    half_span = (x1 - x0) // 2
    center_x = x0 + half_span
    roof_z_start = z0 - overhang
    roof_z_end = z1 + overhang

    # Start 1 block outside x0/x1 at base_y - overhang for a true eave overhang on all sides
    total_steps = half_span + overhang
    for step in range(total_steps):
        y = (base_y - overhang) + step
        left_x = (x0 - overhang) + step
        right_x = (x1 + overhang) - step

        for z in range(roof_z_start, roof_z_end + 1):
            blocks[(left_x, y, z)] = stair_east
            blocks[(right_x, y, z)] = stair_west

        # Upside-down trim stairs tucked under the front and back gable overhangs
        if step >= overhang:
            for gable_edge_z in (roof_z_start, roof_z_end):
                blocks[(left_x, y - 1, gable_edge_z)] = trim_stair_west_top
                blocks[(right_x, y - 1, gable_edge_z)] = trim_stair_east_top

        # Solid gable triangle infill at z0 and z1 (no hollow gaps under the slope)
        if closed_gables and step >= overhang:
            infill_block = gable_tie_beam_block if step == overhang else gable_wall_block
            for gable_z in (z0, z1):
                for x in range(left_x + 1, right_x):
                    blocks[(x, y, gable_z)] = infill_block

    ridge_beam_y = base_y + half_span - 1
    ridge_cap_y = base_y + half_span
    for z in range(roof_z_start, roof_z_end + 1):
        blocks[(center_x, ridge_beam_y, z)] = ridge_beam_block
        blocks[(center_x, ridge_cap_y, z)] = ridge_cap_block

    # Center keystone slab under the overhanging ridge beam
    for gable_edge_z in (roof_z_start, roof_z_end):
        blocks[(center_x, ridge_beam_y - 1, gable_edge_z)] = trim_slab_top


def build_flat_roof_deck(
    blocks: BlockGrid,
    x0: int,
    x1: int,
    z0: int,
    z1: int,
    deck_y: int,
    *,
    deck_block: str,
    rim_block: str,
    overhang: int = 1,
    snow_layer_block: str | None = None,
) -> None:
    """Build a flat roof deck with a raised rim and optional snow top layer."""
    roof_x_start = x0 - overhang
    roof_x_end = x1 + overhang
    roof_z_start = z0 - overhang
    roof_z_end = z1 + overhang
    rim_y = deck_y + 1

    for x in range(roof_x_start, roof_x_end + 1):
        for z in range(roof_z_start, roof_z_end + 1):
            blocks[(x, deck_y, z)] = deck_block
            is_rim = x in (roof_x_start, roof_x_end) or z in (
                roof_z_start,
                roof_z_end,
            )
            if is_rim:
                blocks[(x, rim_y, z)] = rim_block
            elif snow_layer_block is not None:
                blocks[(x, rim_y, z)] = snow_layer_block


def place_trapdoor_planter(
    blocks: BlockGrid,
    x: int,
    y: int,
    z: int,
    *,
    soil_block: str = "minecraft:moss_block",
    foliage_block: str = "minecraft:azalea_leaves[persistent=true]",
    trapdoor_block: str,
    trapdoor_offset: tuple[int, int] = (0, 0),
) -> None:
    """Place a planter box with foliage and an optional front-facing open trapdoor."""
    blocks[(x, y, z)] = soil_block
    blocks[(x, y + 1, z)] = foliage_block
    dx, dz = trapdoor_offset
    if dx != 0 or dz != 0:
        blocks[(x + dx, y, z + dz)] = trapdoor_block


def place_barrel(blocks: BlockGrid, x: int, y: int, z: int, facing: str = "up") -> None:
    """Place a decorative storage barrel."""
    blocks[(x, y, z)] = f"minecraft:barrel[facing={facing},open=false]"


def compute_bay_dividers(start: int, end: int) -> tuple[int, ...]:
    """Return symmetric intermediate timber-pillar positions for walls 11+ blocks long."""
    span = end - start + 1
    if span < 11:
        return ()
    if span == 11:
        return (start + 3, end - 3)
    if span <= 15:
        return (start + 4, end - 4)
    if span == 17:
        return (start + 3, start + 6, end - 6, end - 3)
    if span == 19:
        return (start + 4, start + 7, end - 7, end - 4)
    return (start + 4, start + 8, end - 8, end - 4)


def compute_bay_centers(
    start: int, end: int, dividers: tuple[int, ...]
) -> tuple[int, ...]:
    """Return the center coordinate of each wall bay defined by ``dividers``."""
    posts = (start, *dividers, end)
    return tuple((posts[i] + posts[i + 1]) // 2 for i in range(len(posts) - 1))


def build_interior_floor_with_ladder(
    blocks: BlockGrid,
    rx0: int,
    rx1: int,
    rz0: int,
    rz1: int,
    floor_y: int,
    *,
    deck_block: str,
    beam_block: str,
    ladder_x: int,
    ladder_z: int,
    ladder_facing: str = "west",
    rail_block: str | None = None,
) -> None:
    """Build a wooden upper-story deck with exposed beam joists and a ladder shaft."""
    ix0, ix1 = rx0 + 1, rx1 - 1
    iz0, iz1 = rz0 + 1, rz1 - 1
    if ix1 < ix0 or iz1 < iz0:
        return

    center_z = (rz0 + rz1) // 2
    for x in range(ix0, ix1 + 1):
        for z in range(iz0, iz1 + 1):
            blocks[(x, floor_y, z)] = beam_block if z == center_z else deck_block

    # Clear the ladder opening and place a continuous climbable ladder from y=1..floor_y
    blocks[(ladder_x, floor_y, ladder_z)] = AIR
    for y in range(1, floor_y + 1):
        blocks[(ladder_x, y, ladder_z)] = f"minecraft:ladder[facing={ladder_facing}]"

    if rail_block is not None:
        for rx, rz in ((ladder_x - 1, ladder_z), (ladder_x, ladder_z - 1)):
            if ix0 <= rx <= ix1 and iz0 <= rz <= iz1:
                blocks[(rx, floor_y + 1, rz)] = rail_block


def build_forge_station(
    blocks: BlockGrid,
    x: int,
    y: int,
    z: int,
    *,
    stone_block: str,
    hood_wall_block: str,
    facing: str = "north",
) -> None:
    """Place a compact blacksmith hearth (campfire, blast furnace, hood, and anvil)."""
    blocks[(x, y, z)] = "minecraft:campfire[lit=true,signal_fire=false,waterlogged=false]"
    blocks[(x + 1, y, z)] = f"minecraft:blast_furnace[facing={facing},lit=true]"
    blocks[(x, y + 1, z)] = AIR
    blocks[(x + 1, y + 1, z)] = AIR
    blocks[(x, y + 2, z)] = stone_block
    blocks[(x + 1, y + 2, z)] = hood_wall_block
    blocks[(x + 2, y, z)] = "minecraft:anvil[facing=east]"


def footprint_mask(
    x0: int,
    x1: int,
    z0: int,
    z1: int,
    shape: str = "rect",
) -> set[tuple[int, int]]:
    """Return the set of (x, z) cells belonging to a rect, circle, or ring footprint."""
    if shape == "rect":
        return {(x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)}

    cx = (x0 + x1) / 2.0
    cz = (z0 + z1) / 2.0
    rx = max(1.0, (x1 - x0) / 2.0)
    rz = max(1.0, (z1 - z0) / 2.0)
    outer_rx = rx + 0.35
    outer_rz = rz + 0.35
    inner_rx = max(1.0, rx * 0.45)
    inner_rz = max(1.0, rz * 0.45)

    cells: set[tuple[int, int]] = set()
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            dx = x - cx
            dz = z - cz
            if (dx / outer_rx) ** 2 + (dz / outer_rz) ** 2 <= 1.0:
                if shape == "ring" and (dx / inner_rx) ** 2 + (dz / inner_rz) ** 2 < 1.0:
                    continue
                cells.add((x, z))
    return cells


def mask_perimeter(mask: set[tuple[int, int]]) -> set[tuple[int, int]]:
    """Return all cells in ``mask`` that have at least one 4-neighbor outside ``mask``."""
    return {
        (x, z)
        for (x, z) in mask
        if any((x + dx, z + dz) not in mask for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    }


def select_radial_anchors(
    x0: int,
    x1: int,
    z0: int,
    z1: int,
    perimeter: set[tuple[int, int]],
) -> set[tuple[int, int]]:
    """Pick deterministic, 4-way symmetric pillar anchors on a circular/ring perimeter."""
    cx = (x0 + x1) // 2
    cz = (z0 + z1) // 2
    rx = max(1, (x1 - x0) // 2)
    rz = max(1, (z1 - z0) // 2)

    anchors: set[tuple[int, int]] = set()
    # Cardinal anchors: frame front entrance (cx +/- 1, z0) + back/side axis ribs
    for tx, tz in ((cx - 1, z0), (cx + 1, z0), (cx, z1), (x0, cz), (x1, cz)):
        nearest = min(
            sorted(perimeter),
            key=lambda pt: (pt[0] - tx) ** 2 + (pt[1] - tz) ** 2,
        )
        anchors.add(nearest)

    # Pick one first-quadrant diagonal anchor and mirror across all 4 quadrants
    quadrant = [
        (x - cx, z - cz)
        for (x, z) in sorted(perimeter)
        if x > cx and z > cz
    ]
    if quadrant:
        dx, dz = min(
            quadrant,
            key=lambda d: (abs((d[0] / rx) - (d[1] / rz)), abs(d[0] - d[1]), d[0], d[1]),
        )
        for sx in (-1, 1):
            for sz in (-1, 1):
                candidate = (cx + sx * dx, cz + sz * dz)
                if candidate in perimeter:
                    anchors.add(candidate)

    return anchors


def resolve_curved_glass(
    x: int,
    z: int,
    perimeter: set[tuple[int, int]],
    *,
    pane_ew: str = "minecraft:glass_pane[east=true,west=true]",
    pane_ns: str = "minecraft:glass_pane[north=true,south=true]",
    full_glass: str = "minecraft:glass",
) -> str:
    """Use full glass on curved/corner cells and glass panes only on straight runs."""
    straight_ew = (x - 1, z) in perimeter and (x + 1, z) in perimeter
    straight_ns = (x, z - 1) in perimeter and (x, z + 1) in perimeter
    if straight_ew and not straight_ns:
        return pane_ew
    if straight_ns and not straight_ew:
        return pane_ns
    return full_glass


def build_masked_platform(
    blocks: BlockGrid,
    mask: set[tuple[int, int]],
    perimeter: set[tuple[int, int]],
    y: int,
    *,
    fill_block: str,
    edge_palette: tuple[str, ...] | None = None,
    anchor_points: set[tuple[int, int]] = frozenset(),
    anchor_block: str | None = None,
) -> None:
    """Build a shaped floor at ``y`` with textured perimeter and anchor bases."""
    for x, z in mask:
        if (x, z) in anchor_points and anchor_block is not None:
            blocks[(x, y, z)] = anchor_block
        elif (x, z) in perimeter and edge_palette is not None:
            blocks[(x, y, z)] = pick_textured_block(x, y, z, edge_palette)
        else:
            blocks[(x, y, z)] = fill_block


def build_masked_shell(
    blocks: BlockGrid,
    perimeter: set[tuple[int, int]],
    y0: int,
    y1: int,
    *,
    wall_block: str | Callable[[int, int, int], str],
    anchor_points: set[tuple[int, int]] = frozenset(),
    pillar_block: str | None = None,
    top_ring_block: str | None = None,
    mid_ring_y: int | None = None,
    mid_ring_block: str | None = None,
    pillars_only: bool = False,
) -> None:
    """Build a shaped perimeter wall/glass shell with structural pillars and beam rings."""
    resolve = wall_block if callable(wall_block) else (lambda _x, _y, _z: wall_block)
    for y in range(y0, y1 + 1):
        for x, z in perimeter:
            if (x, z) in anchor_points and pillar_block is not None:
                blocks[(x, y, z)] = pillar_block
            elif y == y1 and top_ring_block is not None:
                blocks[(x, y, z)] = top_ring_block
            elif mid_ring_y is not None and y == mid_ring_y and mid_ring_block is not None:
                blocks[(x, y, z)] = mid_ring_block
            elif not pillars_only:
                blocks[(x, y, z)] = resolve(x, y, z)


def build_domed_roof(
    blocks: BlockGrid,
    x0: int,
    x1: int,
    z0: int,
    z1: int,
    base_y: int,
    *,
    dome_block: str,
    rib_block: str,
    eave_slab_block: str,
    apex_cap_block: str | None = None,
    overhang: int = 1,
    use_ribs: bool = True,
    oculus_light_block: str | None = None,
    hanging_lantern_block: str | None = None,
) -> None:
    """Build a hollow stepped circular/elliptical dome with anchored eaves and finial."""
    cx = (x0 + x1) // 2
    cz = (z0 + z1) // 2
    half_span = min(x1 - x0, z1 - z0) // 2

    if overhang > 0:
        outer = footprint_mask(
            x0 - overhang, x1 + overhang, z0 - overhang, z1 + overhang, "circle"
        )
        inner = footprint_mask(x0, x1, z0, z1, "circle")
        cardinals = ((1, 0), (-1, 0), (0, 1), (0, -1))
        for x, z in outer - inner:
            if any((x + dx, z + dz) in inner for dx, dz in cardinals):
                blocks[(x, base_y - 1, z)] = eave_slab_block

    for step in range(half_span):
        y = base_y + step
        lx0, lx1 = x0 + step, x1 - step
        lz0, lz1 = z0 + step, z1 - step
        layer = footprint_mask(lx0, lx1, lz0, lz1, "circle")
        next_layer = (
            footprint_mask(lx0 + 1, lx1 - 1, lz0 + 1, lz1 - 1, "circle")
            if step + 1 < half_span
            else set()
        )
        for x, z in layer - next_layer:
            is_rib = use_ribs and (
                x == cx or z == cz or abs(x - cx) == abs(z - cz)
            )
            blocks[(x, y, z)] = rib_block if is_rib else dome_block

    peak_y = base_y + half_span
    blocks[(cx, peak_y, cz)] = apex_cap_block or eave_slab_block
    if oculus_light_block is not None and half_span >= 2:
        blocks[(cx, peak_y - 1, cz)] = oculus_light_block
    if hanging_lantern_block is not None and half_span >= 3:
        blocks[(cx, peak_y - 2, cz)] = hanging_lantern_block
