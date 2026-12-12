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
    gap_points: Iterable[tuple[int, int]] = (),
) -> None:
    """Place a 1-block-tall perimeter railing around a deck, leaving ``gap_points`` open."""
    skipped = set(skip_sides)
    gaps = set(gap_points)
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if (x, z) in gaps:
                continue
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
        # Guard the side of the hatch while keeping the north step-off open
        rx, rz = ladder_x - 1, ladder_z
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
    anchor_z_offset: int = 1,
) -> None:
    """Place an anchored blacksmith hearth (campfire, blast furnace, hood, and anvil)."""
    blocks[(x, y, z)] = "minecraft:campfire[lit=true,signal_fire=false,waterlogged=false]"
    blocks[(x + 1, y, z)] = f"minecraft:blast_furnace[facing={facing},lit=true]"
    blocks[(x, y + 1, z)] = AIR
    blocks[(x + 1, y + 1, z)] = AIR
    blocks[(x, y + 2, z)] = stone_block
    blocks[(x + 1, y + 2, z)] = hood_wall_block
    if anchor_z_offset != 0:
        back_z = z + anchor_z_offset
        blocks[(x, y + 2, back_z)] = stone_block
        blocks[(x + 1, y + 2, back_z)] = stone_block
        blocks[(x, y + 3, back_z)] = hood_wall_block
        blocks[(x + 1, y + 3, back_z)] = hood_wall_block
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


def furnish_room_layer(
    blocks: BlockGrid,
    floor_cells: set[tuple[int, int]],
    blocked_cells: set[tuple[int, int]],
    floor_y: int,
    *,
    style: str,
    accent_color: str = "red",
    center_x: int,
    center_z: int,
    is_upper_floor: bool = False,
) -> None:
    """Furnish an interior room layer while keeping doors, ladders, and walkways clear."""
    if style == "none" or not floor_cells:
        return

    y = floor_y + 1
    available: set[tuple[int, int]] = {
        (x, z)
        for (x, z) in floor_cells - blocked_cells
        if blocks.get((x, y, z), AIR) == AIR
    }

    def try_place(x: int, z: int, block: str, *, top_block: str | None = None) -> bool:
        if (x, z) not in available:
            return False
        blocks[(x, y, z)] = block
        available.remove((x, z))
        if top_block is not None and blocks.get((x, y + 1, z), AIR) == AIR:
            blocks[(x, y + 1, z)] = top_block
        return True

    def place_from(
        candidates: list[tuple[int, int]],
        block: str,
        *,
        top_block: str | None = None,
    ) -> bool:
        for cx, cz in candidates:
            if try_place(cx, cz, block, top_block=top_block):
                return True
        return False

    def place_bed(candidates: list[tuple[int, int]], facing: str = "south") -> bool:
        dx, dz = {"south": (0, -1), "north": (0, 1), "east": (-1, 0), "west": (1, 0)}[facing]
        for hx, hz in candidates:
            fx, fz = hx + dx, hz + dz
            if (hx, hz) in available and (fx, fz) in available:
                blocks[(hx, y, hz)] = f"minecraft:{accent_color}_bed[facing={facing},part=head,occupied=false]"
                blocks[(fx, y, fz)] = f"minecraft:{accent_color}_bed[facing={facing},part=foot,occupied=false]"
                available.remove((hx, hz))
                available.remove((fx, fz))
                return True
        return False

    # Partition open edge-hugging cells by quadrant (furthest from center first)
    edge_cells = sorted(
        (
            (x, z)
            for (x, z) in available
            if abs(x - center_x) >= 2 or abs(z - center_z) >= 2
        ),
        key=lambda pt: (-((pt[0] - center_x) ** 2 + (pt[1] - center_z) ** 2), pt[1], pt[0]),
    )
    left_front = [c for c in edge_cells if c[0] < center_x and c[1] <= center_z]
    right_front = [c for c in edge_cells if c[0] > center_x and c[1] <= center_z]
    left_back = [c for c in edge_cells if c[0] < center_x and c[1] > center_z]
    right_back = [c for c in edge_cells if c[0] > center_x and c[1] > center_z]
    back_cells = [c for c in edge_cells if c[1] > center_z]

    if is_upper_floor:
        place_bed(left_back + back_cells, facing="south")
        place_from(left_back + back_cells, "minecraft:bookshelf", top_block="minecraft:lantern[hanging=false]")
        place_from(left_front, "minecraft:lectern[facing=south,has_book=false,powered=false]")
        place_from(left_front, "minecraft:bookshelf", top_block="minecraft:potted_azalea_bush")
        place_from(right_front, "minecraft:chest[facing=west,type=single,waterlogged=false]")
        place_from(right_back + right_front, "minecraft:barrel[facing=up,open=false]", top_block="minecraft:potted_fern")
    elif style == "workshop":
        place_from(left_front + left_back, "minecraft:crafting_table")
        place_from(left_front + left_back, "minecraft:smithing_table")
        place_from(left_back + back_cells, "minecraft:blast_furnace[facing=east,lit=true]")
        place_from(right_front + right_back, "minecraft:chest[facing=west,type=single,waterlogged=false]")
        place_from(right_back + right_front, "minecraft:barrel[facing=up,open=false]", top_block="minecraft:lantern[hanging=false]")
    elif style == "library":
        for _ in range(3):
            place_from(left_back + left_front, "minecraft:bookshelf")
            place_from(right_back + right_front, "minecraft:bookshelf")
        place_from(back_cells, "minecraft:lectern[facing=north,has_book=false,powered=false]")
        place_from(left_front + right_front, "minecraft:enchanting_table")
        place_from(right_front + left_front, "minecraft:barrel[facing=up,open=false]", top_block="minecraft:potted_fern")
    elif style == "farmhouse":
        place_from(left_front + left_back, "minecraft:smoker[facing=east,lit=true]")
        place_from(left_front + left_back, "minecraft:furnace[facing=east,lit=true]")
        place_from(left_back + left_front, "minecraft:crafting_table")
        place_from(right_front + right_back, "minecraft:chest[facing=west,type=single,waterlogged=false]")
        place_from(right_front + right_back, "minecraft:barrel[facing=up,open=false]", top_block="minecraft:potted_fern")
        place_from(back_cells + right_back, "minecraft:bookshelf", top_block="minecraft:lantern[hanging=false]")
    elif style == "bedroom":
        place_bed(left_back + back_cells + right_back, facing="south")
        place_from(left_back + back_cells, "minecraft:bookshelf", top_block="minecraft:lantern[hanging=false]")
        place_from(right_front + left_front, "minecraft:chest[facing=west,type=single,waterlogged=false]")
        place_from(left_front + right_back, "minecraft:barrel[facing=up,open=false]", top_block="minecraft:potted_azalea_bush")
    else:  # "cozy"
        place_bed(back_cells + left_back + right_back, facing="south")
        place_from(left_front + left_back, "minecraft:crafting_table")
        place_from(left_front + left_back, "minecraft:furnace[facing=east,lit=true]")
        place_from(right_front + right_back, "minecraft:chest[facing=west,type=single,waterlogged=false]")
        place_from(right_back + back_cells, "minecraft:bookshelf", top_block="minecraft:potted_azalea_bush")
        place_from(right_front + left_back, "minecraft:barrel[facing=up,open=false]", top_block="minecraft:lantern[hanging=false]")

    # Central patterned carpet rug over remaining open floor cells (keep shroomlights uncovered)
    rug_span = 1 if len(floor_cells) < 40 else 2
    for x in range(center_x - rug_span, center_x + rug_span + 1):
        for z in range(center_z - 1, center_z + 2):
            if (x, z) not in available:
                continue
            if blocks.get((x, floor_y, z)) == "minecraft:shroomlight":
                continue
            is_center_stripe = x == center_x and z == center_z
            carpet = "minecraft:white_carpet" if is_center_stripe else f"minecraft:{accent_color}_carpet"
            blocks[(x, y, z)] = carpet


def build_side_wing(
    blocks: BlockGrid,
    *,
    main_x_end: int,
    wing_x1: int,
    z0: int,
    z1: int,
    wall_top_y: int,
    door_z: int,
    wing_style: str,
    stories: int,
    floor_block: str,
    foundation_palette: tuple[str, ...],
    wall_block: str,
    pillar_block: str,
    beam_x: str,
    beam_z: str,
    roof_slab_bottom: str,
    roof_planks: str,
    stair_west: str,
    fence_block: str,
    trapdoor_east: str,
    accent_color: str = "red",
    furnishing_style: str = "cozy",
    lighting: str = "standard",
) -> None:
    """Attach an east-side architectural wing (side_room, greenhouse, or workshop) with connecting archway."""
    build_platform(
        blocks,
        main_x_end,
        wing_x1,
        z0,
        z1,
        0,
        floor_block,
        edge_palette=foundation_palette,
        corner_block=foundation_palette[0],
    )
    # Keep the shared join line under the threshold floored with interior planks
    for z in range(z0 + 1, z1):
        blocks[(main_x_end, 0, z)] = floor_block
    blocks[(main_x_end - 1, 0, door_z)] = floor_block

    # Corner & join pillars plus horizontal plate beams
    for px in (main_x_end, wing_x1):
        for pz in (z0, z1):
            for y in range(1, wall_top_y + 1):
                blocks[(px, y, pz)] = pillar_block
    for x in range(main_x_end + 1, wing_x1):
        blocks[(x, wall_top_y, z0)] = beam_x
        blocks[(x, wall_top_y, z1)] = beam_x
    for z in range(z0 + 1, z1):
        blocks[(wing_x1, wall_top_y, z)] = beam_z

    # Wing perimeter walls
    mid_x = (main_x_end + wing_x1) // 2
    mid_z = (z0 + z1) // 2
    for y in range(1, wall_top_y):
        for x in range(main_x_end + 1, wing_x1):
            for z in (z0, z1):
                if wing_style == "greenhouse":
                    blocks[(x, y, z)] = (
                        pick_textured_block(x, y, z, foundation_palette)
                        if y == 1
                        else "minecraft:glass"
                    )
                elif wing_style == "workshop":
                    if y == 2 and x == mid_x:
                        blocks[(x, y, z)] = "minecraft:glass_pane[east=true,west=true]"
                    else:
                        blocks[(x, y, z)] = (
                            pick_textured_block(x, y, z, foundation_palette)
                            if y == 1
                            else wall_block
                        )
                else:  # side_room
                    if y >= 2 and wall_top_y >= 4 and y < wall_top_y - 1 and x == mid_x:
                        blocks[(x, y, z)] = "minecraft:glass_pane[east=true,west=true]"
                    elif y == 2 and wall_top_y == 3 and x == mid_x:
                        blocks[(x, y, z)] = "minecraft:glass_pane[east=true,west=true]"
                    else:
                        blocks[(x, y, z)] = wall_block

        for z in range(z0 + 1, z1):
            if wing_style == "greenhouse":
                blocks[(wing_x1, y, z)] = (
                    pick_textured_block(wing_x1, y, z, foundation_palette)
                    if y == 1
                    else "minecraft:glass"
                )
            elif wing_style == "workshop":
                # Leave east forge/workshop bay open-air for walk-in yard access
                if y == wall_top_y - 1 and z in (z0 + 1, z1 - 1):
                    blocks[(wing_x1, y, z)] = fence_block
            else:  # side_room
                if y >= 2 and (y == 2 or y < wall_top_y - 1) and abs(z - mid_z) <= 1 and (z1 - z0 >= 6 or z == mid_z):
                    blocks[(wing_x1, y, z)] = "minecraft:glass_pane[north=true,south=true]"
                else:
                    blocks[(wing_x1, y, z)] = wall_block

    # Open framed archway connecting the main interior cleanly to the wing
    arch_height = 2 if wall_top_y <= 3 else 3
    for y in range(1, arch_height + 1):
        blocks[(main_x_end - 2, y, door_z)] = AIR
        blocks[(main_x_end - 1, y, door_z)] = AIR
        blocks[(main_x_end, y, door_z)] = AIR
        blocks[(main_x_end + 1, y, door_z)] = AIR
    if wall_top_y > arch_height:
        blocks[(main_x_end - 1, arch_height + 1, door_z)] = wall_block
        blocks[(main_x_end, arch_height + 1, door_z)] = beam_z

    # Wing roof (conservatory glass roof for greenhouse; sloped shed roof for rooms/workshops)
    if wing_style == "greenhouse":
        for x in range(main_x_end + 1, wing_x1 + 2):
            for z in range(z0 - 1, z1 + 2):
                is_eave = x == wing_x1 + 1 or z in (z0 - 1, z1 + 1)
                if is_eave:
                    blocks[(x, wall_top_y + 1, z)] = roof_slab_bottom
                else:
                    blocks[(x, wall_top_y + 1, z)] = "minecraft:glass"
        for x in range(main_x_end + 1, wing_x1):
            for z in range(z0 + 1, z1):
                blocks[(x, wall_top_y + 2, z)] = roof_slab_bottom
    else:
        has_stepped_pitch = stories == 2
        inner_y = wall_top_y + (2 if has_stepped_pitch else 1)
        for z in range(z0 - 1, z1 + 2):
            for x in range(main_x_end + 1, wing_x1 + 2):
                if x <= main_x_end + 2:
                    blocks[(x, inner_y, z)] = (
                        roof_slab_bottom if z in (z0 - 1, z1 + 1) else roof_planks
                    )
                    if has_stepped_pitch and z in (z0, z1):
                        blocks[(x, wall_top_y + 1, z)] = wall_block
                elif x <= wing_x1 - 1:
                    blocks[(x, wall_top_y + 1, z)] = stair_west
                else:
                    blocks[(x, wall_top_y + 1, z)] = roof_slab_bottom

    # Wing interior layout & warm lighting
    if wing_style == "greenhouse":
        for z in (z0 + 1, z1 - 1):
            for x in range(main_x_end + 1, wing_x1):
                if (x, z) == (main_x_end + 1, door_z):
                    continue
                blocks[(x, 1, z)] = "minecraft:moss_block"
                top_plant = (
                    "minecraft:flowering_azalea"
                    if (x + z) % 2 == 0
                    else "minecraft:azalea_leaves[persistent=true]"
                )
                blocks[(x, 2, z)] = top_plant
        blocks[(wing_x1 - 1, 1, z0 + 1)] = "minecraft:composter[level=5]"
        blocks[(wing_x1 - 1, 2, z0 + 1)] = "minecraft:lantern[hanging=false]"
        if lighting == "warm":
            blocks[(mid_x, 0, mid_z)] = "minecraft:shroomlight"
    elif wing_style == "workshop":
        blocks[(wing_x1 - 1, 1, z0 + 1)] = "minecraft:anvil[facing=north]"
        blocks[(main_x_end + 2, 1, z0 + 1)] = "minecraft:smithing_table"
        blocks[(main_x_end + 2, 1, z1 - 1)] = "minecraft:crafting_table"
        place_barrel(blocks, wing_x1 - 1, 1, z1 - 1)
        blocks[(wing_x1 - 1, 2, z1 - 1)] = "minecraft:lantern[hanging=false]"
        if lighting == "warm":
            blocks[(mid_x, 0, mid_z)] = "minecraft:shroomlight"
    else:  # side_room
        wing_floor = {
            (x, z)
            for x in range(main_x_end + 1, wing_x1)
            for z in range(z0 + 1, z1)
        }
        wing_blocked = {(main_x_end + 1, door_z)}
        room_style = (
            "library"
            if furnishing_style == "library"
            else "bedroom"
            if furnishing_style in ("cozy", "farmhouse", "none")
            else furnishing_style
        )
        furnish_room_layer(
            blocks,
            wing_floor,
            wing_blocked,
            0,
            style=room_style,
            accent_color=accent_color,
            center_x=mid_x,
            center_z=mid_z,
            is_upper_floor=False,
        )
        if lighting == "warm":
            blocks[(mid_x, 0, mid_z)] = "minecraft:shroomlight"

    # Wing exterior planter & eave lantern
    if wing_style == "side_room":
        place_trapdoor_planter(
            blocks,
            wing_x1 + 1,
            1,
            mid_z,
            foliage_block="minecraft:flowering_azalea_leaves[persistent=true]",
            trapdoor_block=trapdoor_east,
            trapdoor_offset=(0, 0),
        )
    if blocks.get((wing_x1 + 1, wall_top_y, mid_z), AIR) == AIR:
        blocks[(wing_x1 + 1, wall_top_y, mid_z)] = "minecraft:lantern[hanging=true]"


def build_stacked_crown(
    blocks: BlockGrid,
    *,
    center_x: int,
    center_z: int,
    crown_base_y: int,
    anchor_y: int,
    half_span: int,
    floor_block: str,
    pillar_block: str,
    beam_x: str,
    beam_z: str,
    fence_block: str,
    wall_block: str,
    roof_planks: str,
    roof_slab_bottom: str,
    use_glass: bool = False,
) -> None:
    """Build a stepped upper cupola/lantern crown tier anchored cleanly into the main roof."""
    cx0, cx1 = center_x - half_span, center_x + half_span
    cz0, cz1 = center_z - half_span, center_z + half_span

    # Anchor piers downward from collar corners into the roof structure so nothing floats
    for px in (cx0, cx1):
        for pz in (cz0, cz1):
            for y in range(anchor_y, crown_base_y):
                blocks[(px, y, pz)] = pillar_block

    build_platform(
        blocks,
        cx0,
        cx1,
        cz0,
        cz1,
        crown_base_y,
        floor_block,
        edge_block=roof_planks,
        corner_block=pillar_block,
    )
    blocks[(center_x, crown_base_y, center_z)] = "minecraft:shroomlight"

    # Cupola corner posts & top beams
    build_corner_pillars(
        blocks,
        cx0,
        cx1,
        cz0,
        cz1,
        crown_base_y + 1,
        crown_base_y + 3,
        pillar_block,
    )
    build_beam_frame(
        blocks,
        cx0,
        cx1,
        cz0,
        cz1,
        crown_base_y + 3,
        beam_x=beam_x,
        beam_z=beam_z,
        corner_block=pillar_block,
    )

    # Low parapet waist + lookout / glass gallery
    for x in range(cx0, cx1 + 1):
        for z in range(cz0, cz1 + 1):
            if (x in (cx0, cx1)) and (z in (cz0, cz1)):
                continue
            if x not in (cx0, cx1) and z not in (cz0, cz1):
                continue
            blocks[(x, crown_base_y + 1, z)] = (
                "minecraft:glass" if use_glass else fence_block
            )
            if use_glass:
                blocks[(x, crown_base_y + 2, z)] = "minecraft:glass"
            elif x == center_x or z == center_z:
                blocks[(x, crown_base_y + 2, z)] = AIR
            else:
                blocks[(x, crown_base_y + 2, z)] = wall_block

    # Stepped pagoda/cupola cap with overhanging slab eaves and warm hanging lantern
    blocks[(center_x, crown_base_y + 2, center_z)] = "minecraft:lantern[hanging=true]"
    for x in range(cx0 - 1, cx1 + 2):
        for z in range(cz0 - 1, cz1 + 2):
            is_outer = x in (cx0 - 1, cx1 + 1) or z in (cz0 - 1, cz1 + 1)
            blocks[(x, crown_base_y + 4, z)] = (
                roof_slab_bottom if is_outer else roof_planks
            )
    blocks[(center_x, crown_base_y + 5, center_z)] = roof_slab_bottom


def build_tree_trunk(
    blocks: BlockGrid,
    *,
    center_x: int,
    center_z: int,
    deck_y: int,
    log_y: str,
    wood_block: str,
    branch_x: str,
    branch_z: str,
    branch_reach: int = 4,
    ladder_facing: str = "north",
    add_trunk_ladder: bool = False,
) -> None:
    """Build a flared-root tree trunk, upper support branches, and a climbable ladder."""
    # Ground-level earthy moss/root pad around the base of the trunk
    root_pad_palette = (
        "minecraft:moss_block",
        "minecraft:rooted_dirt",
        "minecraft:coarse_dirt",
        "minecraft:mossy_cobblestone",
    )
    for dx in range(-3, 4):
        for dz in range(-3, 4):
            dist_sq = dx * dx + dz * dz
            if dist_sq <= 10:
                px, pz = center_x + dx, center_z + dz
                blocks[(px, 0, pz)] = pick_textured_block(px, 0, pz, root_pad_palette)

    # Core trunk cross (3x3 minus outer corners) rising from y=0 to deck_y - 1
    for y in range(0, deck_y):
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if abs(dx) == 1 and abs(dz) == 1:
                    continue
                blocks[(center_x + dx, y, center_z + dz)] = wood_block if y < 2 else log_y

    # Flared cardinal & diagonal root buttresses anchored into y=0..2
    for dx, dz in ((2, 0), (-2, 0), (0, 2), (0, -2), (1, 1), (-1, 1), (1, -1), (-1, -1)):
        blocks[(center_x + dx, 0, center_z + dz)] = wood_block
        blocks[(center_x + dx, 1, center_z + dz)] = wood_block
    for dx, dz in ((3, 0), (-3, 0), (0, 3), (0, -3)):
        # Keep the north ladder approach step clear at y=1
        if (dx, dz) != (0, -3):
            blocks[(center_x + dx, 0, center_z + dz)] = wood_block

    # Diagonal support limbs fanning outward underneath the elevated deck
    for step in range(2, branch_reach + 1):
        limb_y = max(2, deck_y - 2 + (1 if step >= 3 else 0))
        if limb_y >= deck_y:
            limb_y = deck_y - 1
        blocks[(center_x + step, limb_y, center_z)] = branch_x
        blocks[(center_x - step, limb_y, center_z)] = branch_x
        blocks[(center_x, limb_y, center_z + step)] = branch_z
        blocks[(center_x, limb_y, center_z - step)] = branch_z
        if step <= branch_reach - 1:
            blocks[(center_x + step, limb_y, center_z + step)] = wood_block
            blocks[(center_x - step, limb_y, center_z + step)] = wood_block
            blocks[(center_x + step, limb_y, center_z - step)] = wood_block
            blocks[(center_x - step, limb_y, center_z - step)] = wood_block

    if add_trunk_ladder:
        # Climbable ladder up the north trunk face with a clean step-off landing at y=0
        ladder_z = center_z - 2
        blocks[(center_x, 0, ladder_z)] = "minecraft:mossy_cobblestone"
        blocks[(center_x, 0, ladder_z - 1)] = "minecraft:cobblestone"
        for y in range(1, deck_y + 1):
            blocks[(center_x, y, ladder_z)] = f"minecraft:ladder[facing={ladder_facing}]"


def build_leaf_canopy(
    blocks: BlockGrid,
    *,
    center_x: int,
    center_z: int,
    base_y: int,
    radius: int,
    wood_block: str,
    leaf_palette: tuple[str, ...],
    hanging_lantern_block: str | None = None,
    drape_skirt: bool = False,
) -> int:
    """Build an organic multi-layered tree canopy with bough branches; returns top y."""
    # Layer offsets: (y_offset, layer_radius) creating a wide, full rounded tree crown
    layers = (
        (0, radius),
        (1, radius + 1),
        (2, radius + 1),
        (3, max(3, radius - 1)),
        (4, max(2, radius - 2)),
        (5, max(1, radius - 4)),
    )
    top_y = base_y
    for y_off, layer_r in layers:
        y = base_y + y_off
        top_y = max(top_y, y)
        mask = footprint_mask(
            center_x - layer_r,
            center_x + layer_r,
            center_z - layer_r,
            center_z + layer_r,
            "circle",
        )
        for x, z in mask:
            # Skip overwriting solid roof/cabin blocks on the lower canopy skirts
            if y_off <= 1 and blocks.get((x, y, z), AIR) != AIR:
                continue
            # Slight organic edge notch on outermost ring for natural tree silhouette
            if abs(x - center_x) + abs(z - center_z) == layer_r * 2 and (x + z) % 3 == 0:
                continue
            blocks[(x, y, z)] = pick_textured_block(x, y, z, leaf_palette)

    if drape_skirt:
        # Organic drooping leaf clusters hanging below the outer canopy edge
        skirt_mask = footprint_mask(
            center_x - radius, center_x + radius, center_z - radius, center_z + radius, "circle"
        )
        skirt_perim = mask_perimeter(skirt_mask)
        for x, z in skirt_perim:
            if blocks.get((x, base_y, z), AIR) != AIR and (x * 5 + z * 3) % 3 != 0:
                if blocks.get((x, base_y - 1, z), AIR) == AIR:
                    blocks[(x, base_y - 1, z)] = pick_textured_block(x, base_y - 1, z, leaf_palette)
                    if (x + z * 2) % 4 == 0 and blocks.get((x, base_y - 2, z), AIR) == AIR:
                        blocks[(x, base_y - 2, z)] = pick_textured_block(x, base_y - 2, z, leaf_palette)

    # Interior crown boughs anchoring the leaves to the upper trunk
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1), (2, 2), (-2, 2), (2, -2), (-2, -2)):
        for y_off in (1, 2):
            bx, bz = center_x + dx, center_z + dz
            if blocks.get((bx, base_y + y_off, bz), AIR) in leaf_palette or y_off == 2:
                blocks[(bx, base_y + y_off, bz)] = wood_block

    # Hang warm lanterns from outer lower canopy boughs if requested
    if hanging_lantern_block is not None:
        bough_r = max(3, radius - 1)
        for lx, lz in (
            (center_x - bough_r, center_z - 2),
            (center_x + bough_r, center_z - 2),
            (center_x - bough_r, center_z + 2),
            (center_x + bough_r, center_z + 2),
        ):
            if blocks.get((lx, base_y + 1, lz), AIR) != AIR and blocks.get((lx, base_y, lz), AIR) == AIR:
                blocks[(lx, base_y, lz)] = hanging_lantern_block

    return top_y


def build_giant_mushroom(
    blocks: BlockGrid,
    x: int,
    y: int,
    z: int,
    *,
    stem_height: int = 2,
    cap_block: str = "minecraft:red_mushroom_block",
) -> None:
    """Place a decorative giant mushroom with a stem and domed cap."""
    for dy in range(stem_height):
        blocks[(x, y + dy, z)] = "minecraft:mushroom_stem"
    cap_y = y + stem_height
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            if abs(dx) == 1 and abs(dz) == 1:
                continue
            blocks[(x + dx, cap_y, z + dz)] = cap_block
    blocks[(x, cap_y + 1, z)] = cap_block


def build_tapered_hollow_trunk(
    blocks: BlockGrid,
    *,
    center_x: int,
    center_z: int,
    trunk_height: int,
    wood_block: str,
    log_y: str,
    floor_block: str,
) -> tuple[set[tuple[int, int]], set[tuple[int, int]]]:
    """Build a flared-root tapered hollow trunk shell; returns (ground_interior, shaft_interior)."""
    inner_r = 2
    ground_interior = footprint_mask(
        center_x - inner_r, center_x + inner_r, center_z - inner_r, center_z + inner_r, "circle"
    )
    for x, z in ground_interior:
        blocks[(x, 0, z)] = floor_block

    # Layer radii taper smoothly from wide root base (r=4) to thick mid-trunk (r=3)
    shaft_mask = footprint_mask(
        center_x - 3, center_x + 3, center_z - 3, center_z + 3, "circle"
    )
    shaft_perim = mask_perimeter(shaft_mask)
    shaft_interior = shaft_mask - shaft_perim

    for y in range(0, trunk_height + 1):
        if y <= 2:
            layer_r = 4
        elif y <= 4:
            layer_r = 3 if y == 4 else 4
        else:
            layer_r = 3
        layer = footprint_mask(
            center_x - layer_r, center_x + layer_r, center_z - layer_r, center_z + layer_r, "circle"
        )
        # Carve interior hollow room
        inner = ground_interior if y <= 4 else shaft_interior
        shell = layer - inner
        for x, z in shell:
            # Soften outer root corners at y=2..3 for organic root taper
            if y == 2 and abs(x - center_x) + abs(z - center_z) >= 6:
                continue
            if y == 3 and abs(x - center_x) + abs(z - center_z) >= 5:
                continue
            blocks[(x, y, z)] = wood_block if y <= 3 else log_y

    # Flared ground-level root ridges extending outward along cardinal axes
    for dx, dz in ((5, 0), (-5, 0), (0, 5), (0, -5)):
        blocks[(center_x + dx, 0, center_z + dz)] = wood_block
    for dx, dz in ((4, 1), (4, -1), (-4, 1), (-4, -1), (1, 4), (-1, 4), (1, -4), (-1, -4)):
        blocks[(center_x + dx, 0, center_z + dz)] = wood_block

    return ground_interior, shaft_interior


def build_voxel_chicken(
    blocks: BlockGrid,
    *,
    center_x: int,
    base_z: int,
    floor_block: str,
    pillar_block: str,
) -> tuple[set[tuple[int, int]], tuple[int, int]]:
    """Build a giant hollow Minecraft chicken-shaped base facing north (-Z).

    Returns (body_interior_cells, (ladder_x, ladder_z)) so the caller can furnish it.
    """
    white = "minecraft:white_concrete"
    white_tex = ("minecraft:white_concrete", "minecraft:white_concrete", "minecraft:white_wool")
    red = "minecraft:red_concrete"
    yellow = "minecraft:yellow_concrete"
    black = "minecraft:black_concrete"

    # Body spans 9 wide (center_x-4 .. center_x+4), 9 deep (base_z+6 .. base_z+14), y=4..10
    bx0, bx1 = center_x - 4, center_x + 4
    bz0, bz1 = base_z + 6, base_z + 14

    # Grounded meadow pad & front path leading under the belly between the legs
    pad_palette = ("minecraft:grass_block", "minecraft:grass_block", "minecraft:moss_block")
    for x in range(bx0 - 2, bx1 + 3):
        for z in range(base_z + 1, bz1 + 3):
            blocks[(x, 0, z)] = pick_textured_block(x, 0, z, pad_palette)
    for z in range(base_z + 1, bz0 + 5):
        blocks[(center_x, 0, z)] = "minecraft:cobblestone"
        blocks[(center_x - 1, 0, z)] = "minecraft:mossy_cobblestone" if z % 2 == 0 else "minecraft:grass_block"
        blocks[(center_x + 1, 0, z)] = "minecraft:mossy_cobblestone" if z % 2 == 1 else "minecraft:grass_block"

    # Yellow legs (x = center_x +/- 2, z = base_z + 10) and 3-toed feet on y=0
    leg_z = base_z + 10
    for lx in (center_x - 2, center_x + 2):
        for y in range(0, 4):
            blocks[(lx, y, leg_z)] = yellow
        blocks[(lx, 0, leg_z - 1)] = yellow
        for tx in (lx - 1, lx, lx + 1):
            blocks[(tx, 0, leg_z - 2)] = yellow

    # Hollow white body shell (y=4..10) with plank interior floor
    body_interior: set[tuple[int, int]] = set()
    for x in range(bx0, bx1 + 1):
        for z in range(bz0, bz1 + 1):
            is_shell = x in (bx0, bx1) or z in (bz0, bz1)
            if is_shell:
                blocks[(x, 4, z)] = white
            else:
                blocks[(x, 4, z)] = floor_block
                body_interior.add((x, z))
            for y in range(5, 10):
                if is_shell:
                    blocks[(x, y, z)] = pick_textured_block(x, y, z, white_tex) if y >= 8 else white
            blocks[(x, 10, z)] = pick_textured_block(x, 10, z, white_tex)

    # Under-belly access ladder climbing cleanly into the body room
    ladder_x, ladder_z = center_x, leg_z
    blocks[(ladder_x, 4, ladder_z)] = AIR
    for y in range(1, 4):
        blocks[(ladder_x, y, ladder_z + 1)] = pillar_block
    for y in range(1, 5):
        blocks[(ladder_x, y, ladder_z)] = "minecraft:ladder[facing=north]"

    # Sculpted side wings (x = bx0-1, bx1+1) with folded white-stained-glass wing windows
    for wx, outer_x in ((bx0, bx0 - 1), (bx1, bx1 + 1)):
        for z in range(bz0 + 1, bz1 - 1):
            for y in range(5, 9):
                is_wing_window = y == 7 and z in (bz0 + 3, bz0 + 4)
                if is_wing_window:
                    blocks[(wx, y, z)] = "minecraft:white_stained_glass"
                    blocks[(outer_x, y, z)] = AIR
                else:
                    blocks[(outer_x, y, z)] = pick_textured_block(outer_x, y, z, white_tex)

    # Stepped white tail feathers at the back (z = bz1+1 .. bz1+2, connected solidly)
    for x in range(center_x - 2, center_x + 3):
        for y in range(6, 11):
            blocks[(x, y, bz1 + 1)] = white
    for x in range(center_x - 1, center_x + 2):
        for y in range(8, 11):
            blocks[(x, y, bz1 + 2)] = "minecraft:white_wool"

    # Neck/chest transition and 5x5x5 voxel head (x = center_x-2..center_x+2, z = base_z+2..base_z+6)
    hx0, hx1 = center_x - 2, center_x + 2
    hz0, hz1 = base_z + 2, base_z + 6
    for x in range(hx0, hx1 + 1):
        for z in range(hz1 - 1, bz0 + 1):
            for y in range(7, 11):
                blocks[(x, y, z)] = white
    for x in range(hx0, hx1 + 1):
        for z in range(hz0, hz1 + 1):
            for y in range(10, 15):
                blocks[(x, y, z)] = white

    # Black eyes on head sides
    blocks[(hx0, 12, hz0 + 1)] = black
    blocks[(hx1, 12, hz0 + 1)] = black

    # Yellow beak protruding forward (z = base_z .. base_z+1, y = 11..12)
    for x in range(center_x - 1, center_x + 2):
        blocks[(x, 11, hz0 - 1)] = yellow
        blocks[(x, 12, hz0 - 1)] = yellow
        blocks[(x, 11, hz0 - 2)] = yellow

    # Red wattle seated flush under the beak and anchored to the chest/chin
    blocks[(center_x, 10, hz0 - 1)] = red
    blocks[(center_x, 9, hz0)] = red
    blocks[(center_x, 9, hz0 - 1)] = red

    # Red comb crowning the top of the head (y = 15..16)
    for z in range(hz0, hz1):
        blocks[(center_x, 15, z)] = red
    for z in range(hz0 + 1, hz1 - 1):
        blocks[(center_x, 16, z)] = red

    return body_interior, (ladder_x, ladder_z)


def build_diagonal_strut(
    blocks: BlockGrid,
    start: tuple[int, int, int],
    end: tuple[int, int, int],
    block: str,
) -> None:
    """Connect two 3D points with a solid, face-connected stepped diagonal support strut."""
    x0, y0, z0 = start
    x1, y1, z1 = end
    steps = max(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), 1)
    prev_x, prev_y, prev_z = x0, y0, z0
    blocks[(x0, y0, z0)] = block
    for i in range(1, steps + 1):
        t = i / steps
        x = round(x0 + (x1 - x0) * t)
        y = round(y0 + (y1 - y0) * t)
        z = round(z0 + (z1 - z0) * t)
        if x != prev_x and y != prev_y:
            blocks[(x, prev_y, z)] = block
        blocks[(x, y, z)] = block
        prev_x, prev_y, prev_z = x, y, z


def build_arch_span(
    blocks: BlockGrid,
    *,
    x0: int,
    x1: int,
    z0: int,
    z1: int,
    crown_y: int,
    arch_palette: tuple[str, ...],
    deck_palette: tuple[str, ...],
    trim_block: str,
    parapet_wall: str,
    lantern_hanging: str,
    lantern_standing: str,
    ground_palette: tuple[str, ...],
) -> None:
    """Build a masonry arch bridge with water channel, abutments, curved arch, and lamps."""
    span = max(8, x1 - x0)
    center_x = (x0 + x1) // 2
    half = span / 2.0
    pier_left = x0 + 3
    pier_right = x1 - 3

    # Water channel under the span & stone/mossy banks on both ends
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if pier_left < x < pier_right:
                blocks[(x, 0, z)] = "minecraft:water"
            else:
                blocks[(x, 0, z)] = pick_textured_block(x, 0, z, ground_palette)

    # Abutment piers + curved masonry arch + ramped bridge deck + parapet railings
    deck_z0, deck_z1 = z0 + 1, z1 - 1
    for x in range(x0, x1 + 1):
        norm = abs(x - center_x) / max(1.0, half - 2.0)
        if x <= pier_left or x >= pier_right:
            deck_y = max(1, crown_y - 2)
        else:
            curve = max(0.0, 1.0 - (norm**2))
            deck_y = max(2, round((crown_y - 2) + 2.0 * curve))

        # Solid stone abutments at both ends, open arch curve across the water channel
        for z in range(deck_z0, deck_z1 + 1):
            is_curb = z in (deck_z0, deck_z1)
            if x <= pier_left or x >= pier_right:
                for y in range(0, deck_y):
                    blocks[(x, y, z)] = pick_textured_block(x, y, z, arch_palette)
            elif is_curb:
                arch_under = max(1, deck_y - 1)
                blocks[(x, arch_under, z)] = pick_textured_block(x, arch_under, z, arch_palette)
                if x in (pier_left + 1, pier_right - 1):
                    for y in range(1, arch_under):
                        blocks[(x, y, z)] = pick_textured_block(x, y, z, arch_palette)
            else:
                blocks[(x, max(1, deck_y - 1), z)] = pick_textured_block(x, deck_y - 1, z, arch_palette)

            blocks[(x, deck_y, z)] = (
                trim_block if is_curb else pick_textured_block(x, deck_y, z, deck_palette)
            )

        # Side parapet walls, stone pillars, and hanging bridge lamps
        for z in (deck_z0, deck_z1):
            is_post = x in (x0 + 1, pier_left, center_x, pier_right, x1 - 1)
            blocks[(x, deck_y + 1, z)] = trim_block if is_post else parapet_wall
            if x in (pier_left, pier_right):
                blocks[(x, deck_y + 2, z)] = parapet_wall
                blocks[(x, deck_y + 3, z)] = trim_block
                inward_z = z + 1 if z == deck_z0 else z - 1
                blocks[(x, deck_y + 3, inward_z)] = parapet_wall
                blocks[(x, deck_y + 2, inward_z)] = lantern_hanging
            elif x == center_x:
                blocks[(x, deck_y + 2, z)] = lantern_standing


def build_angled_sail_vanes(
    blocks: BlockGrid,
    *,
    center: tuple[int, int, int],
    arm_length: int,
    arm_block: str,
    sail_block: str,
    lattice_block: str,
    hub_block: str,
) -> None:
    """Build 4 windmill sail arms with angled wool & trapdoor lattice panels."""
    cx, cy, cz = center
    blocks[(cx, cy, cz)] = hub_block
    for d in range(1, arm_length + 1):
        blocks[(cx + d, cy, cz)] = arm_block
        blocks[(cx - d, cy, cz)] = arm_block
        blocks[(cx, cy + d, cz)] = arm_block
        blocks[(cx, cy - d, cz)] = arm_block
        if d >= 2:
            # 2-block-wide angled sail cloth + lattice trim on each quadrant arm
            blocks[(cx + d, cy + 1, cz)] = sail_block
            blocks[(cx + d, cy + 2, cz)] = lattice_block if d % 2 == 0 else sail_block
            blocks[(cx - d, cy - 1, cz)] = sail_block
            blocks[(cx - d, cy - 2, cz)] = lattice_block if d % 2 == 0 else sail_block
            blocks[(cx - 1, cy + d, cz)] = sail_block
            blocks[(cx - 2, cy + d, cz)] = lattice_block if d % 2 == 0 else sail_block
            blocks[(cx + 1, cy - d, cz)] = sail_block
            blocks[(cx + 2, cy - d, cz)] = lattice_block if d % 2 == 0 else sail_block


def build_corbeled_parapet(
    blocks: BlockGrid,
    *,
    center_x: int,
    center_z: int,
    base_y: int,
    radius: int,
    deck_palette: tuple[str, ...],
    wall_palette: tuple[str, ...],
    corbel_block: str,
    merlon_wall: str,
    lantern_block: str,
) -> set[tuple[int, int]]:
    """Build an overhanging corbeled battlement parapet ring; returns the interior deck mask."""
    outer_r = radius + 1
    outer_mask = footprint_mask(
        center_x - outer_r, center_x + outer_r, center_z - outer_r, center_z + outer_r, "circle"
    )
    outer_perim = mask_perimeter(outer_mask)
    inner_mask = footprint_mask(
        center_x - radius, center_x + radius, center_z - radius, center_z + radius, "circle"
    )

    # Corbel brackets under the overhanging parapet ring
    for x, z in outer_perim:
        if (x, z) not in inner_mask:
            blocks[(x, base_y - 1, z)] = corbel_block

    # Solid battlement walkway deck
    for x, z in outer_mask:
        blocks[(x, base_y, z)] = (
            pick_textured_block(x, base_y, z, wall_palette)
            if (x, z) in outer_perim
            else pick_textured_block(x, base_y, z, deck_palette)
        )

    # Crenellated merlons & corner watch lanterns
    for x, z in sorted(outer_perim):
        is_cardinal_lantern = (
            abs(x - center_x) == outer_r and z == center_z
        ) or (abs(z - center_z) == outer_r and x == center_x)
        if is_cardinal_lantern:
            blocks[(x, base_y + 1, z)] = pick_textured_block(x, base_y + 1, z, wall_palette)
            blocks[(x, base_y + 2, z)] = lantern_block
        elif (x + z) % 2 == 0:
            blocks[(x, base_y + 1, z)] = pick_textured_block(x, base_y + 1, z, wall_palette)
        else:
            blocks[(x, base_y + 1, z)] = merlon_wall

    return outer_mask - outer_perim


def build_water_fountain(
    blocks: BlockGrid,
    *,
    center_x: int,
    center_z: int,
    base_y: int = 0,
    basin_radius: int = 2,
    stone_palette: tuple[str, ...],
    accent_block: str,
) -> None:
    """Build a decorative stone courtyard fountain with water basin and central spout."""
    basin = footprint_mask(
        center_x - basin_radius,
        center_x + basin_radius,
        center_z - basin_radius,
        center_z + basin_radius,
        "circle",
    )
    rim = mask_perimeter(basin)
    for x, z in basin:
        blocks[(x, base_y, z)] = pick_textured_block(x, base_y, z, stone_palette)
        if (x, z) in rim:
            blocks[(x, base_y + 1, z)] = pick_textured_block(x, base_y + 1, z, stone_palette)
        else:
            blocks[(x, base_y + 1, z)] = "minecraft:water"

    # Central tiered stone spout
    blocks[(center_x, base_y + 1, center_z)] = accent_block
    blocks[(center_x, base_y + 2, center_z)] = accent_block
    blocks[(center_x, base_y + 3, center_z)] = "minecraft:water"





