"""Compositional part-based schematic planner, builder, and structural validator.

Assembles non-cabin and novel structures from reusable spatial primitives,
role-aware Minecraft block palettes, openings, and interior room zones.
"""

from collections import deque
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

try:
    from build_spec import MaterialPalette, VALID_PALETTE_THEMES, resolve_material_palette
    from primitives import (
        AIR,
        BlockGrid,
        build_angled_sail_vanes,
        build_arch_span,
        build_corbeled_parapet,
        build_corner_pillars,
        build_diagonal_strut,
        build_domed_roof,
        build_flat_roof_deck,
        build_pitched_roof,
        build_platform,
        build_railing_ring,
        build_wall_shell,
        build_water_fountain,
        fill_box,
        footprint_mask,
        furnish_room_layer,
        mask_perimeter,
        pick_textured_block,
        place_barrel,
    )
    from v1_cabin import save_schematic
except ImportError:
    from src.build_spec import MaterialPalette, VALID_PALETTE_THEMES, resolve_material_palette
    from src.primitives import (
        AIR,
        BlockGrid,
        build_angled_sail_vanes,
        build_arch_span,
        build_corbeled_parapet,
        build_corner_pillars,
        build_diagonal_strut,
        build_domed_roof,
        build_flat_roof_deck,
        build_pitched_roof,
        build_platform,
        build_railing_ring,
        build_wall_shell,
        build_water_fountain,
        fill_box,
        footprint_mask,
        furnish_room_layer,
        mask_perimeter,
        pick_textured_block,
        place_barrel,
    )
    from src.v1_cabin import save_schematic

VALID_PART_KINDS = (
    "box",
    "box_room",
    "tapered_cylinder",
    "dome_or_cone",
    "ellipsoid",
    "cantilever_deck",
    "cross_vanes",
    "angled_sail_vanes",
    "bridge_arch",
    "corbeled_parapet",
    "water_fountain",
    "cliff_mass",
    "ruined_courtyard_walls",
    "colonnade",
    "turtle_shell_body",
    "diagonal_strut",
)

COMPOSITIONAL_SYSTEM_PROMPT = f"""You convert non-cabin Minecraft building prompts into a compositional JSON build plan.

Reply with ONLY valid JSON (no markdown code fences or prose) with keys:
- "title": short string title
- "theme": one of {", ".join(VALID_PALETTE_THEMES)}
- "ground_pad": optional {{"palette": [block_ids], "margin": 1-2}}
- "parts": list of 3D primitives from {", ".join(VALID_PART_KINDS)}
- "openings": list of {{"kind": "door"|"archway"|"window"|"ladder", ...}}
- "rooms": list of {{"part_id": "...", "floor_y": int, "style": "cozy"|"workshop"|"library"|"bedroom"|"farmhouse", "accent_color": str}}
- "accents": list of {{"kind": "lantern_hanging"|"lantern_standing"|"barrel"|"foliage"|"finial", "pos": [x,y,z]}}
"""


def _norm_block(name: str) -> str:
    return name if name.startswith("minecraft:") else f"minecraft:{name}"


@dataclass(frozen=True)
class ValidationReport:
    """Results from the structural and interior validation pass."""

    total_blocks: int
    grounded_blocks: int
    floating_blocks: tuple[tuple[int, int, int, str], ...]
    support_warnings: tuple[str, ...]
    clearance_warnings: tuple[str, ...]
    palette_count: int = 0

    @property
    def ok(self) -> bool:
        return (
            not self.floating_blocks
            and not self.support_warnings
            and not self.clearance_warnings
        )


def _place_tapered_cylinder(
    blocks: BlockGrid,
    part: dict[str, Any],
    room_floors: dict[tuple[str, int], set[tuple[int, int]]],
) -> None:
    cx, y0, cz = (int(v) for v in part["center"])
    r_bot = int(part["bottom_radius"])
    r_top = int(part["top_radius"])
    height = int(part["height"])
    hollow = bool(part.get("hollow", True))
    palette = tuple(_norm_block(b) for b in part.get("wall_palette", ["stone_bricks"]))
    belt_block = _norm_block(part["belt_block"]) if part.get("belt_block") else None
    belt_ys = {int(by) for by in part.get("belt_ys", [])}
    floor_block = _norm_block(part.get("floor_block", "spruce_planks"))
    floor_ys = {int(fy) for fy in part.get("floor_ys", [y0])}
    part_id = str(part.get("id", "cylinder"))

    for dy in range(height):
        y = y0 + dy
        t = dy / max(1, height - 1)
        r = round(r_bot + (r_top - r_bot) * t)
        mask = footprint_mask(cx - r, cx + r, cz - r, cz + r, "circle")
        perim = mask_perimeter(mask)
        interior = mask - perim

        if y in floor_ys:
            for x, z in mask:
                blocks[(x, y, z)] = (
                    pick_textured_block(x, y, z, palette)
                    if (x, z) in perim
                    else floor_block
                )
            room_floors[(part_id, y)] = set(interior)
            continue

        cells = perim if hollow else mask
        for x, z in cells:
            if belt_block is not None and y in belt_ys:
                blocks[(x, y, z)] = belt_block
            else:
                blocks[(x, y, z)] = pick_textured_block(x, y, z, palette)


def _place_box_room(
    blocks: BlockGrid,
    part: dict[str, Any],
    room_floors: dict[tuple[str, int], set[tuple[int, int]]],
) -> None:
    x0, y0, z0, x1, y1, z1 = (int(v) for v in part["bounds"])
    wall_palette = tuple(
        _norm_block(b)
        for b in part.get("wall_palette", [part.get("wall_material", "stone_bricks")])
    )
    pillar_mat = _norm_block(part.get("pillar_material", "polished_andesite"))
    floor_palette = tuple(
        _norm_block(b)
        for b in part.get("floor_palette", [part.get("floor_material", "smooth_stone")])
    )
    part_id = str(part.get("id", "room"))

    build_platform(blocks, x0, x1, z0, z1, y0, floor_palette[0], edge_palette=floor_palette)
    for x in range(x0 + 1, x1):
        for z in range(z0 + 1, z1):
            blocks[(x, y0, z)] = pick_textured_block(x, y0, z, floor_palette)
    build_corner_pillars(blocks, x0, x1, z0, z1, y0 + 1, y1, pillar_mat)
    build_wall_shell(
        blocks,
        x0,
        x1,
        z0,
        z1,
        y0 + 1,
        y1,
        lambda x, y, z: pick_textured_block(x, y, z, wall_palette),
        corner_block=pillar_mat,
    )

    interior = {(x, z) for x in range(x0 + 1, x1) for z in range(z0 + 1, z1)}
    room_floors[(part_id, y0)] = interior

    roof = part.get("roof")
    if isinstance(roof, dict):
        kind = roof.get("kind", "flat_roof")
        wood = roof.get("wood", "dark_oak")
        if kind == "pitched_gable":
            build_pitched_roof(
                blocks,
                x0,
                x1,
                z0,
                z1,
                y1 + 1,
                stair_east=f"minecraft:{wood}_stairs[facing=east,half=bottom,shape=straight]",
                stair_west=f"minecraft:{wood}_stairs[facing=west,half=bottom,shape=straight]",
                trim_stair_east_top=f"minecraft:{wood}_stairs[facing=east,half=top,shape=straight]",
                trim_stair_west_top=f"minecraft:{wood}_stairs[facing=west,half=top,shape=straight]",
                trim_slab_top=f"minecraft:{wood}_slab[type=top]",
                gable_wall_block=pick_textured_block(x0, y1 + 1, z0, wall_palette),
                gable_tie_beam_block=pillar_mat,
                ridge_beam_block=pillar_mat,
                ridge_cap_block=_norm_block(
                    roof.get("ridge_slab", f"{wood}_slab[type=bottom]")
                ),
                overhang=1,
                closed_gables=True,
            )
        else:
            deck_blk = _norm_block(roof.get("deck_block", f"{wood}_planks"))
            rim_blk = _norm_block(roof.get("rim_block", f"{wood}_slab[type=bottom]"))
            build_flat_roof_deck(
                blocks,
                x0,
                x1,
                z0,
                z1,
                y1 + 1,
                deck_block=deck_blk,
                rim_block=rim_blk,
                overhang=1,
            )


def _place_dome_or_cone(blocks: BlockGrid, part: dict[str, Any]) -> None:
    cx, y0, cz = (int(v) for v in part["center"])
    radius = int(part["radius"])
    palette = tuple(
        _norm_block(b) for b in part.get("palette", [part.get("material", "oxidized_copper")])
    )
    trim = _norm_block(part.get("trim_material", "oxidized_cut_copper_slab[type=bottom]"))
    finial = _norm_block(part["finial"]) if part.get("finial") else None

    build_domed_roof(
        blocks,
        cx - radius,
        cx + radius,
        cz - radius,
        cz + radius,
        y0,
        dome_block=palette[0],
        rib_block=palette[-1],
        eave_slab_block=trim,
        apex_cap_block=trim,
        overhang=1,
        use_ribs=(len(palette) > 1),
    )
    # Apply subtle palette texture across dome blocks
    for step in range(radius):
        y = y0 + step
        for x in range(cx - radius, cx + radius + 1):
            for z in range(cz - radius, cz + radius + 1):
                if blocks.get((x, y, z)) == palette[0]:
                    blocks[(x, y, z)] = pick_textured_block(x, y, z, palette)
    if finial is not None:
        blocks[(cx, y0 + radius + 1, cz)] = finial


def _place_ellipsoid(blocks: BlockGrid, part: dict[str, Any]) -> None:
    cx, cy, cz = (int(v) for v in part["center"])
    rx, ry, rz = int(part["rx"]), int(part["ry"]), int(part["rz"])
    hollow = bool(part.get("hollow", False))
    palette = tuple(_norm_block(b) for b in part.get("palette", ["oak_leaves[persistent=true]"]))
    for x in range(cx - rx, cx + rx + 1):
        for y in range(cy - ry, cy + ry + 1):
            for z in range(cz - rz, cz + rz + 1):
                norm = (
                    ((x - cx) / max(1, rx)) ** 2
                    + ((y - cy) / max(1, ry)) ** 2
                    + ((z - cz) / max(1, rz)) ** 2
                )
                if norm <= 1.0:
                    if hollow and (
                        ((x - cx) / max(1, rx - 1)) ** 2
                        + ((y - cy) / max(1, ry - 1)) ** 2
                        + ((z - cz) / max(1, rz - 1)) ** 2
                    ) < 1.0:
                        continue
                    blocks[(x, y, z)] = pick_textured_block(x, y, z, palette)


def _place_cantilever_deck(
    blocks: BlockGrid,
    part: dict[str, Any],
    room_floors: dict[tuple[str, int], set[tuple[int, int]]],
) -> None:
    x0, y0, z0, x1, _, z1 = (int(v) for v in part["bounds"])
    deck_palette = tuple(
        _norm_block(b) for b in part.get("deck_palette", [part.get("deck_block", "polished_deepslate")])
    )
    rail_block = _norm_block(part.get("railing_block", "deepslate_brick_wall"))
    support_kind = part.get("support_kind", "stilts")
    support_block = _norm_block(part.get("support_block", "deepslate_brick_wall"))
    skip_sides = tuple(part.get("skip_sides", ()))
    part_id = str(part.get("id", "deck"))

    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            blocks[(x, y0, z)] = pick_textured_block(x, y0, z, deck_palette)
    build_railing_ring(blocks, x0, x1, z0, z1, y0 + 1, rail_block, skip_sides=skip_sides)
    room_floors[(part_id, y0)] = {(x, z) for x in range(x0 + 1, x1) for z in range(z0 + 1, z1)}

    if support_kind in ("stilts", "stilts_and_struts"):
        for sx in (x0, x1):
            for sz in (z0, z1):
                if (sx == x0 and "west" in skip_sides) or (sx == x1 and "east" in skip_sides):
                    continue
                if (sz == z0 and "north" in skip_sides) or (sz == z1 and "south" in skip_sides):
                    continue
                for sy in range(0, y0):
                    if blocks.get((sx, sy, sz), AIR) == AIR:
                        blocks[(sx, sy, sz)] = support_block

    for strut in part.get("struts", []):
        build_diagonal_strut(
            blocks,
            tuple(int(v) for v in strut["start"]),
            tuple(int(v) for v in strut["end"]),
            _norm_block(strut.get("block", support_block)),
        )


def _place_cliff_mass(blocks: BlockGrid, part: dict[str, Any]) -> None:
    x0, x1 = int(part["x0"]), int(part["x1"])
    z0, z1 = int(part["z0"]), int(part["z1"])
    max_h = int(part["height"])
    stone_palette = tuple(
        _norm_block(b)
        for b in part.get("stone_palette", ["deepslate_bricks", "cobbled_deepslate", "andesite"])
    )
    cap_palette = tuple(
        _norm_block(b) for b in part.get("cap_palette", ["moss_block", "grass_block"])
    )
    east_slope = bool(part.get("east_slope", True))

    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            # Step cliff face down organically toward the east overlook and outer edges
            edge_drop = 0
            if east_slope and x > x1 - 3:
                edge_drop += (x - (x1 - 3)) * 2
            if z in (z0, z1):
                edge_drop += 2
            elif z in (z0 + 1, z1 - 1):
                edge_drop += 1
            col_h = max(3, max_h - edge_drop - ((x * 3 + z) % 2))
            for y in range(0, col_h):
                blocks[(x, y, z)] = pick_textured_block(x, y, z, stone_palette)
            blocks[(x, col_h, z)] = pick_textured_block(x, col_h, z, cap_palette)


def _place_ruined_courtyard_walls(blocks: BlockGrid, part: dict[str, Any]) -> None:
    x0, y0, z0, x1, max_y, z1 = (int(v) for v in part["bounds"])
    wall_palette = tuple(
        _norm_block(b)
        for b in part.get("wall_palette", ["stone_bricks", "mossy_stone_bricks", "cracked_stone_bricks"])
    )
    cap_wall = _norm_block(part.get("cap_wall", "mossy_stone_brick_wall"))
    leaf_block = _norm_block(part.get("leaf_block", "azalea_leaves[persistent=true]"))
    cx = (x0 + x1) // 2
    cz = (z0 + z1) // 2

    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            is_edge = x in (x0, x1) or z in (z0, z1)
            if not is_edge:
                continue
            # Leave centered south & north archways open
            if z in (z0, z1) and abs(x - cx) <= 1:
                continue
            if x in (x0, x1) and abs(z - cz) <= 1:
                continue
            is_corner = x in (x0, x1) and z in (z0, z1)
            # Staggered organic ruin heights: tall corners, broken mid-sections
            h = max_y if is_corner else max(2, max_y - 1 - ((x * 5 + z * 3) % 3))
            for y in range(y0 + 1, h + 1):
                blocks[(x, y, z)] = pick_textured_block(x, y, z, wall_palette)
            if not is_corner and (x + z) % 2 == 0:
                blocks[(x, h + 1, z)] = cap_wall
            elif (x + z) % 3 == 0:
                blocks[(x, h + 1, z)] = leaf_block


def _place_colonnade(blocks: BlockGrid, part: dict[str, Any]) -> None:
    positions = part["positions"]
    y0, y1 = int(part["y0"]), int(part["y1"])
    col_block = _norm_block(part.get("column_block", "quartz_pillar"))
    cap_block = _norm_block(part.get("cap_block", "chiseled_stone_bricks"))
    beam_block = _norm_block(part.get("beam_block", "smooth_stone"))
    lintel_axis = part.get("lintel_axis", "z")

    pts = [(int(p[0]), int(p[1])) for p in positions]
    for x, z in pts:
        for y in range(y0, y1):
            blocks[(x, y, z)] = col_block
        blocks[(x, y1, z)] = cap_block

    if len(pts) >= 2:
        if lintel_axis == "z":
            xs = sorted({p[0] for p in pts})
            z_min, z_max = min(p[1] for p in pts), max(p[1] for p in pts)
            for x in xs:
                for z in range(z_min, z_max + 1):
                    blocks[(x, y1 + 1, z)] = beam_block
        else:
            zs = sorted({p[1] for p in pts})
            x_min, x_max = min(p[0] for p in pts), max(p[0] for p in pts)
            for z in zs:
                for x in range(x_min, x_max + 1):
                    blocks[(x, y1 + 1, z)] = beam_block


def _place_turtle_shell_body(
    blocks: BlockGrid,
    part: dict[str, Any],
    room_floors: dict[tuple[str, int], set[tuple[int, int]]],
) -> None:
    """Build a domed giant turtle base with scute shell, flippers, head, tail, and interior."""
    cx, cz = int(part["center"][0]), int(part["center"][1])
    rx, rz = int(part.get("rx", 6)), int(part.get("rz", 7))
    shell_h = int(part.get("shell_height", 6))
    shell_palette = tuple(
        _norm_block(b)
        for b in part.get(
            "shell_palette",
            ["green_terracotta", "green_terracotta", "dark_prismarine", "lime_terracotta"],
        )
    )
    rim_block = _norm_block(part.get("rim_block", "smooth_sandstone"))
    skin_main = _norm_block(part.get("skin_main", "lime_concrete"))
    skin_accent = _norm_block(part.get("skin_accent", "green_concrete"))
    floor_block = _norm_block(part.get("floor_block", "bamboo_planks"))
    glass_ew = _norm_block(part.get("glass_ew", "lime_stained_glass_pane[east=true,west=true]"))
    glass_ns = _norm_block(part.get("glass_ns", "lime_stained_glass_pane[north=true,south=true]"))
    door_block = _norm_block(part.get("door_block", "bamboo_door"))
    part_id = str(part.get("id", "turtle"))

    floor_y = 2
    shell_mask = footprint_mask(cx - rx, cx + rx, cz - rz, cz + rz, "circle")
    shell_perim = mask_perimeter(shell_mask)
    interior = shell_mask - shell_perim

    # 1. Underbelly sandstone rim & walkable interior floor (y = 2)
    for x, z in shell_mask:
        if (x, z) in shell_perim:
            blocks[(x, floor_y, z)] = rim_block
            blocks[(x, floor_y - 1, z)] = rim_block
        else:
            blocks[(x, floor_y, z)] = floor_block
            blocks[(x, floor_y - 1, z)] = rim_block
    room_floors[(part_id, floor_y)] = set(interior)

    # 2. Hollow domed turtle shell (y = 3..2+shell_h) with patterned scutes
    for dy in range(1, shell_h + 1):
        y = floor_y + dy
        shrink = max(0, (dy - 1))
        cur_rx = max(2, rx - shrink)
        cur_rz = max(2, rz - shrink)
        layer = footprint_mask(cx - cur_rx, cx + cur_rx, cz - cur_rz, cz + cur_rz, "circle")
        next_layer = (
            footprint_mask(
                cx - max(1, cur_rx - 1),
                cx + max(1, cur_rx - 1),
                cz - max(1, cur_rz - 1),
                cz + max(1, cur_rz - 1),
                "circle",
            )
            if dy < shell_h
            else set()
        )
        shell_ring = layer - next_layer
        for x, z in shell_ring:
            is_ridge = (abs(x - cx) == abs(z - cz)) or x == cx
            if dy == 1 and (x, z) in shell_perim:
                blocks[(x, y, z)] = rim_block
            elif is_ridge:
                blocks[(x, y, z)] = shell_palette[-1]
            else:
                blocks[(x, y, z)] = pick_textured_block(x, y, z, shell_palette)

    # Side & front shell viewport windows (y=4)
    for z in (cz - 1, cz, cz + 1):
        blocks[(cx - rx + 1, floor_y + 2, z)] = glass_ns
        blocks[(cx + rx - 1, floor_y + 2, z)] = glass_ns

    # 3. Sculpted neck & head extending north (-Z) from the front shell rim
    head_z1 = cz - rz
    head_z0 = head_z1 - 4
    for x in range(cx - 2, cx + 3):
        for z in range(head_z0, head_z1 + 2):
            for y in range(floor_y, floor_y + 4):
                is_edge_bevel = (x in (cx - 2, cx + 2) and y == floor_y + 3 and z == head_z0)
                if not is_edge_bevel:
                    blocks[(x, y, z)] = skin_main if (x + y + z) % 4 != 0 else skin_accent
    # Eyes & nostrils on the turtle head
    blocks[(cx - 2, floor_y + 2, head_z0 + 1)] = "minecraft:black_concrete"
    blocks[(cx + 2, floor_y + 2, head_z0 + 1)] = "minecraft:black_concrete"
    blocks[(cx - 1, floor_y + 2, head_z0)] = skin_accent
    blocks[(cx + 1, floor_y + 2, head_z0)] = skin_accent

    # 4. Four wide paddle flippers resting cleanly on the ground (y = 0..1)
    flippers = (
        (cx - rx - 3, cx - rx + 1, cz - 4, cz - 1),  # front-left
        (cx + rx - 1, cx + rx + 3, cz - 4, cz - 1),  # front-right
        (cx - rx - 2, cx - rx + 1, cz + 3, cz + 6),  # rear-left
        (cx + rx - 1, cx + rx + 2, cz + 3, cz + 6),  # rear-right
    )
    for fx0, fx1, fz0, fz1 in flippers:
        for x in range(fx0, fx1 + 1):
            for z in range(fz0, fz1 + 1):
                blocks[(x, 0, z)] = skin_accent if (x + z) % 3 == 0 else skin_main
                if (x + z) % 2 == 0:
                    blocks[(x, 1, z)] = skin_main

    # 5. Short tapered tail + rear stepped entrance ramp into the shell (z = cz + rz)
    tail_z = cz + rz
    blocks[(cx, floor_y, tail_z + 1)] = skin_accent
    blocks[(cx, floor_y, tail_z + 2)] = skin_main
    # Rear access ramp & doorway slightly offset beside tail (x = cx - 2)
    entry_x = cx - 2
    blocks[(entry_x, 0, tail_z + 2)] = "minecraft:sandstone_stairs[facing=north,half=bottom,shape=straight]"
    blocks[(entry_x, 1, tail_z + 1)] = "minecraft:sandstone_stairs[facing=north,half=bottom,shape=straight]"
    blocks[(entry_x, floor_y, tail_z)] = rim_block
    blocks[(entry_x, floor_y + 1, tail_z)] = f"{door_block}[facing=north,half=lower,hinge=left,open=false]"
    blocks[(entry_x, floor_y + 2, tail_z)] = f"{door_block}[facing=north,half=upper,hinge=left,open=false]"
    blocks[(entry_x, floor_y + 1, tail_z - 1)] = AIR
    blocks[(entry_x, floor_y + 2, tail_z - 1)] = AIR
    blocks[(entry_x, floor_y + 1, tail_z + 1)] = AIR
    blocks[(entry_x, floor_y + 2, tail_z + 1)] = AIR


def _apply_opening(blocks: BlockGrid, opening: dict[str, Any]) -> list[tuple[int, int, int]]:
    """Carve an opening and return coordinates that must remain unobstructed AIR."""
    kind = opening["kind"]
    clear_cells: list[tuple[int, int, int]] = []
    if kind == "archway":
        x0, y0, z0, x1, y1, z1 = (int(v) for v in opening["bounds"])
        fill_box(blocks, x0, x1, y0, y1, z0, z1, AIR)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                for z in range(z0, z1 + 1):
                    clear_cells.append((x, y, z))
    elif kind == "door":
        x, y, z = (int(v) for v in opening["pos"])
        facing = opening.get("facing", "south")
        door = _norm_block(opening.get("material", "spruce_door"))
        blocks[(x, y, z)] = f"{door}[facing={facing},half=lower,hinge=left,open=false]"
        blocks[(x, y + 1, z)] = f"{door}[facing={facing},half=upper,hinge=left,open=false]"
        dz = -1 if facing == "south" else 1
        for check_z in (z + dz, z - dz):
            blocks[(x, y, check_z)] = AIR
            blocks[(x, y + 1, check_z)] = AIR
            clear_cells.extend([(x, y, check_z), (x, y + 1, check_z)])
    elif kind == "window":
        x, y, z = (int(v) for v in opening["pos"])
        blocks[(x, y, z)] = _norm_block(opening.get("material", "glass_pane[east=true,west=true]"))
    elif kind == "ladder":
        x, z = int(opening["x"]), int(opening["z"])
        y0, y1 = int(opening["y0"]), int(opening["y1"])
        facing = opening.get("facing", "north")
        for y in range(y0, y1 + 1):
            blocks[(x, y, z)] = f"minecraft:ladder[facing={facing}]"
        blocks[(x, y1 + 1, z)] = AIR
        clear_cells.append((x, y1 + 1, z))
    return clear_cells


def validate_built_structure(
    blocks: BlockGrid, clear_cells: list[tuple[int, int, int]]
) -> ValidationReport:
    """Check grounding connectivity (26-neighbor flood fill from y=0), supports, and clearances."""
    non_air = {pos for pos, blk in blocks.items() if blk != AIR}
    roots = {pos for pos in non_air if pos[1] == 0}
    visited: set[tuple[int, int, int]] = set(roots)
    queue: deque[tuple[int, int, int]] = deque(roots)

    while queue:
        x, y, z = queue.popleft()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    if dx == 0 and dy == 0 and dz == 0:
                        continue
                    nxt = (x + dx, y + dy, z + dz)
                    if nxt in non_air and nxt not in visited:
                        visited.add(nxt)
                        queue.append(nxt)

    floating = tuple(
        (x, y, z, blocks[(x, y, z)]) for (x, y, z) in sorted(non_air - visited)
    )

    support_warnings: list[str] = []
    for (x, y, z) in sorted(non_air):
        blk = blocks[(x, y, z)]
        if blk in ("minecraft:lantern[hanging=true]", "minecraft:soul_lantern[hanging=true]"):
            if blocks.get((x, y + 1, z), AIR) == AIR:
                support_warnings.append(f"Hanging lantern at {(x, y, z)} has air above.")
        elif blk in ("minecraft:lantern[hanging=false]", "minecraft:soul_lantern[hanging=false]") or "_carpet" in blk:
            if blocks.get((x, y - 1, z), AIR) == AIR:
                support_warnings.append(f"{blk} at {(x, y, z)} has air below.")

    clearance_warnings: list[str] = []
    for pos in clear_cells:
        if blocks.get(pos, AIR) != AIR:
            clearance_warnings.append(f"Expected clear path at {pos}, found {blocks[pos]}.")

    palette_names = {blk for blk in blocks.values() if blk != AIR} | {AIR}
    return ValidationReport(
        total_blocks=len(non_air),
        grounded_blocks=len(visited),
        floating_blocks=floating,
        support_warnings=tuple(support_warnings),
        clearance_warnings=tuple(clearance_warnings),
        palette_count=len(palette_names),
    )


def build_from_compositional_plan(
    plan: dict[str, Any],
) -> tuple[BlockGrid, tuple[int, int, int], ValidationReport]:
    """Build a schematic grid from a compositional JSON plan and run structural validation."""
    blocks: BlockGrid = {}
    room_floors: dict[tuple[str, int], set[tuple[int, int]]] = {}
    clear_cells: list[tuple[int, int, int]] = []

    for part in plan.get("parts", []):
        kind = part.get("kind")
        if kind not in VALID_PART_KINDS:
            raise ValueError(f"Unsupported compositional part kind: {kind!r}")
        if kind == "box":
            x0, y0, z0, x1, y1, z1 = (int(v) for v in part["bounds"])
            if part.get("palette"):
                pal = tuple(_norm_block(b) for b in part["palette"])
                for y in range(y0, y1 + 1):
                    for x in range(x0, x1 + 1):
                        for z in range(z0, z1 + 1):
                            blocks[(x, y, z)] = pick_textured_block(x, y, z, pal)
            else:
                fill_box(blocks, x0, x1, y0, y1, z0, z1, _norm_block(part["material"]))
        elif kind == "box_room":
            _place_box_room(blocks, part, room_floors)
        elif kind == "tapered_cylinder":
            _place_tapered_cylinder(blocks, part, room_floors)
        elif kind == "dome_or_cone":
            _place_dome_or_cone(blocks, part)
        elif kind == "ellipsoid":
            _place_ellipsoid(blocks, part)
        elif kind == "cantilever_deck":
            _place_cantilever_deck(blocks, part, room_floors)
        elif kind == "diagonal_strut":
            build_diagonal_strut(
                blocks,
                tuple(int(v) for v in part["start"]),
                tuple(int(v) for v in part["end"]),
                _norm_block(part["material"]),
            )
        elif kind in ("cross_vanes", "angled_sail_vanes"):
            build_angled_sail_vanes(
                blocks,
                center=tuple(int(v) for v in part["center"]),
                arm_length=int(part.get("arm_length", 6)),
                arm_block=_norm_block(part.get("arm_block", "dark_oak_fence")),
                sail_block=_norm_block(part.get("sail_block", "white_wool")),
                lattice_block=_norm_block(
                    part.get("lattice_block", "birch_trapdoor[facing=north,half=bottom,open=true]")
                ),
                hub_block=_norm_block(part.get("hub_block", "chiseled_stone_bricks")),
            )
        elif kind == "bridge_arch":
            x0, x1 = int(part["x0"]), int(part["x1"])
            z0, z1 = int(part["z0"]), int(part["z1"])
            build_arch_span(
                blocks,
                x0=x0,
                x1=x1,
                z0=z0,
                z1=z1,
                crown_y=int(part.get("crown_y", 5)),
                arch_palette=tuple(_norm_block(b) for b in part["arch_palette"]),
                deck_palette=tuple(_norm_block(b) for b in part["deck_palette"]),
                trim_block=_norm_block(part["trim_block"]),
                parapet_wall=_norm_block(part["parapet_wall"]),
                lantern_hanging=_norm_block(part.get("lantern_hanging", "lantern[hanging=true]")),
                lantern_standing=_norm_block(part.get("lantern_standing", "lantern[hanging=false]")),
                ground_palette=tuple(_norm_block(b) for b in part["ground_palette"]),
            )
        elif kind == "corbeled_parapet":
            cx, cz = int(part["center"][0]), int(part["center"][1])
            deck_mask = build_corbeled_parapet(
                blocks,
                center_x=cx,
                center_z=cz,
                base_y=int(part["base_y"]),
                radius=int(part["radius"]),
                deck_palette=tuple(_norm_block(b) for b in part["deck_palette"]),
                wall_palette=tuple(_norm_block(b) for b in part["wall_palette"]),
                corbel_block=_norm_block(part["corbel_block"]),
                merlon_wall=_norm_block(part["merlon_wall"]),
                lantern_block=_norm_block(part.get("lantern_block", "lantern[hanging=false]")),
            )
            room_floors[(str(part.get("id", "parapet")), int(part["base_y"]))] = deck_mask
        elif kind == "water_fountain":
            build_water_fountain(
                blocks,
                center_x=int(part["center"][0]),
                center_z=int(part["center"][1]),
                base_y=int(part.get("base_y", 0)),
                basin_radius=int(part.get("basin_radius", 2)),
                stone_palette=tuple(_norm_block(b) for b in part["stone_palette"]),
                accent_block=_norm_block(part["accent_block"]),
            )
        elif kind == "cliff_mass":
            _place_cliff_mass(blocks, part)
        elif kind == "ruined_courtyard_walls":
            _place_ruined_courtyard_walls(blocks, part)
        elif kind == "colonnade":
            _place_colonnade(blocks, part)
        elif kind == "turtle_shell_body":
            _place_turtle_shell_body(blocks, part, room_floors)

    for opening in plan.get("openings", []):
        clear_cells.extend(_apply_opening(blocks, opening))

    pad = plan.get("ground_pad")
    if isinstance(pad, dict) and blocks:
        margin = int(pad.get("margin", 1))
        palette = tuple(_norm_block(b) for b in pad.get("palette", ["grass_block", "moss_block"]))
        xs = [pos[0] for pos in blocks]
        zs = [pos[2] for pos in blocks]
        for x in range(min(xs) - margin, max(xs) + margin + 1):
            for z in range(min(zs) - margin, max(zs) + margin + 1):
                if blocks.get((x, 0, z), AIR) == AIR:
                    blocks[(x, 0, z)] = pick_textured_block(x, 0, z, palette)

    clear_xz_by_y: dict[int, set[tuple[int, int]]] = {}
    for cx, cy, cz in clear_cells:
        clear_xz_by_y.setdefault(cy, set()).add((cx, cz))
    for room in plan.get("rooms", []):
        key = (str(room["part_id"]), int(room["floor_y"]))
        cells = room_floors.get(key, set())
        if not cells:
            continue
        floor_y = int(room["floor_y"])
        blocked = set(clear_xz_by_y.get(floor_y + 1, set()))
        for opening in plan.get("openings", []):
            if opening["kind"] == "ladder":
                blocked.add((int(opening["x"]), int(opening["z"])))
        cx = sum(p[0] for p in cells) // len(cells)
        cz = sum(p[1] for p in cells) // len(cells)
        furnish_room_layer(
            blocks,
            cells,
            blocked,
            floor_y,
            style=room.get("style", "cozy"),
            accent_color=room.get("accent_color", "blue"),
            center_x=cx,
            center_z=cz,
            is_upper_floor=(floor_y > 0),
        )

    for accent in plan.get("accents", []):
        x, y, z = (int(v) for v in accent["pos"])
        kind = accent["kind"]
        if kind == "lantern_hanging":
            # Snap hanging lantern up under the nearest solid ceiling block if needed
            target_y = y
            if blocks.get((x, target_y + 1, z), AIR) == AIR:
                for probe_y in range(target_y + 1, target_y + 7):
                    if blocks.get((x, probe_y, z), AIR) != AIR:
                        target_y = probe_y - 1
                        break
            if blocks.get((x, target_y + 1, z), AIR) != AIR and blocks.get((x, target_y, z), AIR) == AIR:
                blocks[(x, target_y, z)] = _norm_block(accent.get("block", "lantern[hanging=true]"))
        elif kind == "lantern_standing":
            if blocks.get((x, y - 1, z), AIR) != AIR:
                blocks[(x, y, z)] = _norm_block(accent.get("block", "lantern[hanging=false]"))
        elif kind == "barrel":
            place_barrel(blocks, x, y, z)
        elif kind == "foliage":
            blocks[(x, y, z)] = _norm_block(accent.get("block", "azalea_leaves[persistent=true]"))
        elif kind == "finial":
            blocks[(x, y, z)] = _norm_block(accent.get("block", "lightning_rod"))

    non_air = {pos: blk for pos, blk in blocks.items() if blk != AIR}
    min_x = min(p[0] for p in non_air)
    min_y = min(p[1] for p in non_air)
    min_z = min(p[2] for p in non_air)
    normalized: BlockGrid = {
        (x - min_x, y - min_y, z - min_z): blk for (x, y, z), blk in non_air.items()
    }
    norm_clear = [(x - min_x, y - min_y, z - min_z) for (x, y, z) in clear_cells]

    width = max(p[0] for p in normalized) + 1
    height = max(p[1] for p in normalized) + 1
    length = max(p[2] for p in normalized) + 1
    report = validate_built_structure(normalized, norm_clear)
    return normalized, (width, height, length), report


def _plan_bridge(prompt: str, pal: MaterialPalette) -> dict[str, Any]:
    return {
        "title": "Arched Masonry Bridge over Water Channel",
        "theme": pal.theme,
        "parts": [
            {
                "id": "bridge",
                "kind": "bridge_arch",
                "x0": 0,
                "x1": 20,
                "z0": 0,
                "z1": 8,
                "crown_y": 5,
                "arch_palette": list(pal.wall_primary + pal.foundation),
                "deck_palette": list(pal.floor_or_deck),
                "trim_block": pal.wall_accent[0],
                "parapet_wall": pal.wall_post,
                "lantern_hanging": pal.lighting_hanging,
                "lantern_standing": pal.lighting_primary,
                "ground_palette": list(pal.organic_or_ground),
            },
        ],
        "accents": [
            {"kind": "foliage", "pos": [1, 1, 0], "block": "azalea_leaves[persistent=true]"},
            {"kind": "foliage", "pos": [1, 1, 8], "block": "flowering_azalea_leaves[persistent=true]"},
            {"kind": "foliage", "pos": [19, 1, 0], "block": "flowering_azalea_leaves[persistent=true]"},
            {"kind": "foliage", "pos": [19, 1, 8], "block": "azalea_leaves[persistent=true]"},
        ],
    }


def _plan_windmill(prompt: str, pal: MaterialPalette) -> dict[str, Any]:
    return {
        "title": "Tapered Windmill with Sail Blades and Annex Shed",
        "theme": pal.theme,
        "ground_pad": {"palette": list(pal.organic_or_ground), "margin": 1},
        "parts": [
            {
                "id": "mill_tower",
                "kind": "tapered_cylinder",
                "center": [10, 0, 10],
                "bottom_radius": 5,
                "top_radius": 3,
                "height": 14,
                "wall_palette": list(pal.wall_primary),
                "belt_ys": [1, 7],
                "belt_block": pal.wall_accent[0],
                "floor_ys": [0, 6],
                "floor_block": pal.floor_or_deck[0],
                "hollow": True,
            },
            {
                "id": "mill_cap",
                "kind": "dome_or_cone",
                "center": [10, 13, 10],
                "radius": 4,
                "palette": list(pal.roof_or_shell),
                "trim_material": pal.roof_slab,
                "finial": pal.accent_rod_or_finial,
            },
            {
                "id": "sail_axle",
                "kind": "box",
                "bounds": [10, 11, 5, 10, 11, 7],
                "material": pal.trim_and_framing,
            },
            {
                "id": "sail_vanes",
                "kind": "angled_sail_vanes",
                "center": [10, 11, 4],
                "arm_length": 7,
                "arm_block": "dark_oak_fence",
                "sail_block": "white_wool",
                "lattice_block": "birch_trapdoor[facing=north,half=bottom,open=true]",
                "hub_block": pal.wall_accent[0],
            },
            {
                "id": "miller_annex",
                "kind": "box_room",
                "bounds": [2, 0, 8, 6, 4, 12],
                "wall_palette": list(pal.foundation),
                "pillar_material": pal.trim_and_framing,
                "floor_palette": list(pal.floor_or_deck),
                "roof": {
                    "kind": "pitched_gable",
                    "wood": pal.roof_stair_wood,
                    "ridge_slab": pal.roof_slab,
                },
            },
        ],
        "openings": [
            {"kind": "door", "pos": [10, 1, 5], "facing": "south", "material": pal.door_block},
            {"kind": "archway", "bounds": [6, 1, 9, 7, 2, 11]},
            {"kind": "window", "pos": [10, 8, 6], "material": pal.glass_pane_ew},
            {"kind": "window", "pos": [6, 8, 10], "material": pal.glass_pane_ns},
            {"kind": "window", "pos": [14, 8, 10], "material": pal.glass_pane_ns},
            {"kind": "ladder", "x": 10, "z": 12, "y0": 1, "y1": 5, "facing": "north"},
        ],
        "rooms": [
            {"part_id": "mill_tower", "floor_y": 0, "style": "workshop", "accent_color": pal.accent_color},
            {"part_id": "mill_tower", "floor_y": 6, "style": "bedroom", "accent_color": pal.accent_color},
            {"part_id": "miller_annex", "floor_y": 0, "style": "farmhouse", "accent_color": pal.accent_color},
        ],
        "accents": [
            {"kind": "lantern_hanging", "pos": [10, 5, 10], "block": pal.lighting_hanging},
            {"kind": "lantern_standing", "pos": [9, 1, 4], "block": pal.lighting_primary},
            {"kind": "lantern_standing", "pos": [11, 1, 4], "block": pal.lighting_primary},
            {"kind": "barrel", "pos": [15, 1, 8]},
            {"kind": "barrel", "pos": [15, 1, 9]},
        ],
    }


def _plan_watchtower(prompt: str, pal: MaterialPalette) -> dict[str, Any]:
    return {
        "title": "Corbeled Stone Watchtower with Machicolated Parapet",
        "theme": pal.theme,
        "ground_pad": {"palette": list(pal.organic_or_ground), "margin": 1},
        "parts": [
            {
                "id": "tower_plinth",
                "kind": "tapered_cylinder",
                "center": [7, 0, 7],
                "bottom_radius": 5,
                "top_radius": 4,
                "height": 5,
                "wall_palette": list(pal.foundation),
                "floor_ys": [0],
                "floor_block": pal.floor_or_deck[0],
                "hollow": True,
            },
            {
                "id": "tower_shaft",
                "kind": "tapered_cylinder",
                "center": [7, 5, 7],
                "bottom_radius": 4,
                "top_radius": 3,
                "height": 10,
                "wall_palette": list(pal.wall_primary),
                "belt_ys": [9],
                "belt_block": pal.wall_accent[0],
                "floor_ys": [5, 10],
                "floor_block": pal.floor_or_deck[0],
                "hollow": True,
            },
            {
                "id": "parapet",
                "kind": "corbeled_parapet",
                "center": [7, 7],
                "base_y": 15,
                "radius": 4,
                "deck_palette": list(pal.floor_or_deck),
                "wall_palette": list(pal.wall_primary),
                "corbel_block": pal.trim_and_framing,
                "merlon_wall": pal.wall_post,
                "lantern_block": pal.lighting_primary,
            },
            {
                "id": "turret",
                "kind": "tapered_cylinder",
                "center": [7, 16, 7],
                "bottom_radius": 2,
                "top_radius": 2,
                "height": 3,
                "wall_palette": list(pal.wall_accent),
                "floor_ys": [],
                "hollow": True,
            },
            {
                "id": "spire",
                "kind": "dome_or_cone",
                "center": [7, 19, 7],
                "radius": 3,
                "palette": list(pal.roof_or_shell),
                "trim_material": pal.roof_slab,
                "finial": pal.accent_rod_or_finial,
            },
        ],
        "openings": [
            {"kind": "door", "pos": [7, 1, 2], "facing": "south", "material": pal.door_block},
            {"kind": "window", "pos": [7, 7, 3], "material": pal.openings_and_glass},
            {"kind": "window", "pos": [7, 12, 3], "material": pal.openings_and_glass},
            {"kind": "window", "pos": [3, 12, 7], "material": pal.openings_and_glass},
            {"kind": "window", "pos": [11, 12, 7], "material": pal.openings_and_glass},
            {"kind": "ladder", "x": 7, "z": 9, "y0": 1, "y1": 15, "facing": "north"},
        ],
        "rooms": [
            {"part_id": "tower_plinth", "floor_y": 0, "style": "workshop", "accent_color": pal.accent_color},
            {"part_id": "tower_shaft", "floor_y": 5, "style": "bedroom", "accent_color": pal.accent_color},
            {"part_id": "tower_shaft", "floor_y": 10, "style": "library", "accent_color": pal.accent_color},
        ],
        "accents": [
            {"kind": "lantern_standing", "pos": [6, 1, 1], "block": pal.lighting_primary},
            {"kind": "lantern_standing", "pos": [8, 1, 1], "block": pal.lighting_primary},
            {"kind": "lantern_hanging", "pos": [7, 4, 7], "block": pal.lighting_hanging},
        ],
    }


def _plan_cliff_lookout(prompt: str, pal: MaterialPalette) -> dict[str, Any]:
    return {
        "title": "Cliffside Cantilevered Observatory Lookout",
        "theme": pal.theme,
        "parts": [
            {
                "id": "cliff_face",
                "kind": "cliff_mass",
                "x0": 0,
                "x1": 7,
                "z0": 0,
                "z1": 14,
                "height": 14,
                "stone_palette": list(pal.foundation),
                "cap_palette": list(pal.organic_or_ground),
                "east_slope": True,
            },
            {
                "id": "cantilever_terrace",
                "kind": "cantilever_deck",
                "bounds": [8, 9, 3, 17, 9, 11],
                "deck_palette": list(pal.floor_or_deck),
                "railing_block": pal.wall_post,
                "skip_sides": ["west"],
                "support_kind": "none",
                "support_block": pal.trim_and_framing,
                "struts": [
                    {"start": [6, 3, 4], "end": [15, 8, 4], "block": pal.trim_and_framing},
                    {"start": [6, 3, 10], "end": [15, 8, 10], "block": pal.trim_and_framing},
                    {"start": [6, 5, 7], "end": [16, 8, 7], "block": pal.trim_and_framing},
                ],
            },
            {
                "id": "lookout_pavilion",
                "kind": "box_room",
                "bounds": [8, 9, 4, 14, 13, 10],
                "wall_palette": list(pal.wall_primary),
                "pillar_material": pal.trim_and_framing,
                "floor_palette": list(pal.floor_or_deck),
                "roof": {
                    "kind": "flat_roof",
                    "deck_block": pal.roof_or_shell[0],
                    "rim_block": pal.roof_slab,
                },
            },
            {
                "id": "cliff_stair_path",
                "kind": "box",
                "bounds": [6, 0, 6, 8, 9, 8],
                "palette": list(pal.foundation),
            },
        ],
        "openings": [
            {"kind": "door", "pos": [14, 10, 7], "facing": "west", "material": pal.door_block},
            {"kind": "window", "pos": [11, 11, 4], "material": pal.glass_pane_ew},
            {"kind": "window", "pos": [12, 11, 4], "material": pal.glass_pane_ew},
            {"kind": "window", "pos": [11, 11, 10], "material": pal.glass_pane_ew},
            {"kind": "window", "pos": [12, 11, 10], "material": pal.glass_pane_ew},
            {"kind": "ladder", "x": 8, "z": 7, "y0": 1, "y1": 9, "facing": "east"},
        ],
        "rooms": [
            {"part_id": "lookout_pavilion", "floor_y": 9, "style": "library", "accent_color": pal.accent_color},
        ],
        "accents": [
            {"kind": "lantern_standing", "pos": [17, 11, 3], "block": pal.lighting_primary},
            {"kind": "lantern_standing", "pos": [17, 11, 11], "block": pal.lighting_primary},
            {"kind": "lantern_hanging", "pos": [16, 8, 7], "block": pal.lighting_hanging},
            {"kind": "finial", "pos": [11, 15, 7], "block": pal.accent_rod_or_finial},
        ],
    }


def _plan_courtyard(prompt: str, pal: MaterialPalette) -> dict[str, Any]:
    return {
        "title": "Ruined Courtyard Sanctuary with Colonnades and Fountain",
        "theme": pal.theme,
        "ground_pad": {"palette": list(pal.organic_or_ground), "margin": 1},
        "parts": [
            {
                "id": "courtyard_floor",
                "kind": "box",
                "bounds": [1, 0, 1, 17, 0, 17],
                "palette": list(pal.organic_or_ground + pal.floor_or_deck),
            },
            {
                "id": "ruin_walls",
                "kind": "ruined_courtyard_walls",
                "bounds": [1, 0, 1, 17, 5, 17],
                "wall_palette": list(pal.wall_primary),
                "cap_wall": pal.wall_post,
                "leaf_block": "azalea_leaves[persistent=true]",
            },
            {
                "id": "colonnade_sides",
                "kind": "colonnade",
                "positions": [
                    [3, 7], [3, 10], [3, 13], [3, 15],
                    [15, 7], [15, 10], [15, 13], [15, 15],
                ],
                "y0": 1,
                "y1": 4,
                "column_block": pal.trim_and_framing,
                "cap_block": pal.wall_accent[0],
                "beam_block": pal.floor_or_deck[0],
                "lintel_axis": "z",
            },
            {
                "id": "central_fountain",
                "kind": "water_fountain",
                "center": [9, 11],
                "base_y": 0,
                "basin_radius": 2,
                "stone_palette": list(pal.foundation),
                "accent_block": pal.wall_accent[0],
            },
            {
                "id": "sanctuary_hall",
                "kind": "box_room",
                "bounds": [5, 0, 2, 13, 4, 6],
                "wall_palette": list(pal.wall_primary),
                "pillar_material": pal.trim_and_framing,
                "floor_palette": list(pal.floor_or_deck),
                "roof": {
                    "kind": "flat_roof",
                    "deck_block": pal.roof_or_shell[0],
                    "rim_block": pal.roof_slab,
                },
            },
        ],
        "openings": [
            {"kind": "archway", "bounds": [8, 1, 6, 10, 3, 6]},
            {"kind": "window", "pos": [6, 2, 6], "material": pal.glass_pane_ew},
            {"kind": "window", "pos": [12, 2, 6], "material": pal.glass_pane_ew},
            {"kind": "window", "pos": [5, 2, 4], "material": pal.glass_pane_ns},
            {"kind": "window", "pos": [13, 2, 4], "material": pal.glass_pane_ns},
        ],
        "rooms": [
            {"part_id": "sanctuary_hall", "floor_y": 0, "style": "library", "accent_color": pal.accent_color},
        ],
        "accents": [
            {"kind": "lantern_hanging", "pos": [9, 4, 4], "block": pal.lighting_hanging},
            {"kind": "lantern_standing", "pos": [7, 1, 8], "block": pal.lighting_primary},
            {"kind": "lantern_standing", "pos": [11, 1, 8], "block": pal.lighting_primary},
            {"kind": "lantern_standing", "pos": [7, 1, 16], "block": pal.lighting_primary},
            {"kind": "lantern_standing", "pos": [11, 1, 16], "block": pal.lighting_primary},
            {"kind": "foliage", "pos": [2, 1, 15], "block": "flowering_azalea_leaves[persistent=true]"},
            {"kind": "foliage", "pos": [16, 1, 15], "block": "flowering_azalea_leaves[persistent=true]"},
        ],
    }


def _plan_turtle_base(prompt: str, pal: MaterialPalette) -> dict[str, Any]:
    return {
        "title": "Giant Domed Turtle Shell Base",
        "theme": pal.theme,
        "ground_pad": {"palette": list(pal.organic_or_ground), "margin": 1},
        "parts": [
            {
                "id": "turtle",
                "kind": "turtle_shell_body",
                "center": [9, 10],
                "rx": 6,
                "rz": 7,
                "shell_height": 6,
                "shell_palette": list(pal.roof_or_shell),
                "rim_block": pal.trim_and_framing,
                "skin_main": "lime_concrete",
                "skin_accent": "green_concrete",
                "floor_block": pal.floor_or_deck[0],
                "glass_ew": pal.glass_pane_ew,
                "glass_ns": pal.glass_pane_ns,
                "door_block": pal.door_block,
            },
        ],
        "rooms": [
            {"part_id": "turtle", "floor_y": 2, "style": "cozy", "accent_color": pal.accent_color},
        ],
        "accents": [
            {"kind": "lantern_hanging", "pos": [9, 6, 10], "block": pal.lighting_hanging},
            {"kind": "lantern_standing", "pos": [6, 1, 18], "block": pal.lighting_primary},
            {"kind": "lantern_standing", "pos": [8, 1, 18], "block": pal.lighting_primary},
        ],
    }


def _plan_general_novel(prompt: str, pal: MaterialPalette) -> dict[str, Any]:
    """Compose a multi-zone architectural build for any unseen non-cabin prompt."""
    return {
        "title": f"Multi-Part {pal.theme.replace('_', ' ').title()} Sanctuary",
        "theme": pal.theme,
        "ground_pad": {"palette": list(pal.organic_or_ground), "margin": 1},
        "parts": [
            {
                "id": "central_rotunda",
                "kind": "tapered_cylinder",
                "center": [8, 0, 8],
                "bottom_radius": 5,
                "top_radius": 4,
                "height": 6,
                "wall_palette": list(pal.wall_primary),
                "belt_ys": [1, 5],
                "belt_block": pal.wall_accent[0],
                "floor_ys": [0],
                "floor_block": pal.floor_or_deck[0],
                "hollow": True,
            },
            {
                "id": "rotunda_dome",
                "kind": "dome_or_cone",
                "center": [8, 6, 8],
                "radius": 4,
                "palette": list(pal.roof_or_shell),
                "trim_material": pal.roof_slab,
                "finial": pal.accent_rod_or_finial,
            },
            {
                "id": "east_terrace",
                "kind": "cantilever_deck",
                "bounds": [12, 1, 5, 16, 1, 11],
                "deck_palette": list(pal.floor_or_deck),
                "railing_block": pal.wall_post,
                "skip_sides": ["west"],
                "support_kind": "stilts",
                "support_block": pal.trim_and_framing,
            },
        ],
        "openings": [
            {"kind": "door", "pos": [8, 1, 3], "facing": "south", "material": pal.door_block},
            {"kind": "archway", "bounds": [12, 2, 7, 13, 3, 9]},
            {"kind": "window", "pos": [3, 3, 8], "material": pal.openings_and_glass},
            {"kind": "window", "pos": [8, 3, 13], "material": pal.openings_and_glass},
        ],
        "rooms": [
            {"part_id": "central_rotunda", "floor_y": 0, "style": "library", "accent_color": pal.accent_color},
        ],
        "accents": [
            {"kind": "lantern_hanging", "pos": [8, 5, 8], "block": pal.lighting_hanging},
            {"kind": "lantern_standing", "pos": [16, 3, 5], "block": pal.lighting_primary},
            {"kind": "lantern_standing", "pos": [16, 3, 11], "block": pal.lighting_primary},
        ],
    }


def plan_compositional_offline(prompt: str) -> dict[str, Any]:
    """Route a non-cabin prompt to a dedicated multi-part compositional plan."""
    text = prompt.lower()
    if any(kw in text for kw in ("windmill", "wind mill")):
        pal = resolve_material_palette(prompt, default_theme="copper_atelier")
        return _plan_windmill(prompt, pal)
    if any(kw in text for kw in ("turtle", "tortoise", "shell base")):
        pal = resolve_material_palette(prompt, default_theme="turtle_shell")
        return _plan_turtle_base(prompt, pal)
    if any(kw in text for kw in ("cliff", "cantilever", "cliffside", "overhang")):
        pal = resolve_material_palette(prompt, default_theme="deepslate_slate")
        return _plan_cliff_lookout(prompt, pal)
    if any(kw in text for kw in ("watchtower", "guard tower", "bell tower", "clock tower", "wizard tower", "mage tower", "spire")):
        pal = resolve_material_palette(prompt, default_theme="deepslate_slate")
        return _plan_watchtower(prompt, pal)
    if any(kw in text for kw in ("courtyard", "ruin", "ruins", "colonnade", "cloister", "fountain", "sanctuary", "temple", "shrine", "pavilion")):
        pal = resolve_material_palette(prompt, default_theme="overgrown_ruin")
        return _plan_courtyard(prompt, pal)
    if any(kw in text for kw in ("bridge", "viaduct", "aqueduct", "crossing", "arch span", "stone arch", "arched")):
        pal = resolve_material_palette(prompt, default_theme="medieval_stone")
        return _plan_bridge(prompt, pal)

    pal = resolve_material_palette(prompt, default_theme="copper_atelier")
    return _plan_general_novel(prompt, pal)


def format_compositional_build_plan(
    plan: dict[str, Any],
    dims: tuple[int, int, int],
    report: ValidationReport,
    output_path: Path | None = None,
) -> str:
    """Format a readable Build Plan summary for a compositional build."""
    w, h, l = dims
    part_summary = ", ".join(
        f"{p.get('id', p['kind'])} ({p['kind']})" for p in plan.get("parts", [])
    )
    lines = [
        "Build Plan (Compositional):",
        f"- Title & theme: {plan.get('title', 'Custom Compositional Build')} [theme={plan.get('theme', 'custom')}]",
        f"- Parts ({len(plan.get('parts', []))}): {part_summary}",
        f"- Openings ({len(plan.get('openings', []))}) & furnished zones ({len(plan.get('rooms', []))})",
        f"- Validation: ok={report.ok}, blocks={report.total_blocks}, floating={len(report.floating_blocks)}, palette={report.palette_count}",
        f"- Schematic bounds: {w}x{h}x{l} (WxHxL)",
    ]
    if output_path is not None:
        lines.append(f"- Schematic file: {output_path}")
    return "\n".join(lines)


def example_windmill_plan() -> dict[str, Any]:
    """Sample compositional plan for a medieval stone & copper windmill."""
    return plan_compositional_offline("Stone and copper windmill with sails and annex")


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    out_path = repo_root / "schematics" / "test_compositional_windmill.schem"

    plan = example_windmill_plan()
    blocks, dims, report = build_from_compositional_plan(plan)
    save_schematic(blocks, *dims, out_path)
    print(format_compositional_build_plan(plan, dims, report, output_path=out_path))


if __name__ == "__main__":
    main()
