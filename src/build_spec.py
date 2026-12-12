"""Schema, safe defaults, and validation for JSON building specs."""

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any

VALID_BUILDING_STYLES = (
    "cabin",
    "cottage",
    "shop_stall",
    "treehouse",
    "tree_base",
    "chicken_base",
)
VALID_WOODS = ("spruce", "oak", "dark_oak", "birch")
VALID_SHAPES = ("rect", "circle", "ring")
VALID_FRAME_STYLES = ("post_beam", "ribs", "stacked")
VALID_WALL_MATERIALS = ("wood", "stone", "glass")
VALID_WALL_MODES = ("enclosed", "open_front", "pillars")
VALID_FOUNDATIONS = (
    "cobblestone",
    "stone_bricks",
    "mossy_cobblestone",
    "deepslate_bricks",
)
VALID_ROOF_STYLES = ("pitched_gable", "flat_roof", "dome")
VALID_AWNING_COLORS = (
    "none",
    "red_white",
    "pink_white",
    "blue_white",
    "yellow_white",
    "green_white",
)
VALID_WINDOW_STYLES = ("framed_panes", "simple_panes", "open")
VALID_LIGHTING = ("standard", "warm")
VALID_FURNISHING_STYLES = (
    "none",
    "cozy",
    "bedroom",
    "library",
    "workshop",
    "farmhouse",
)
VALID_ACCENT_COLORS = ("red", "brown", "green", "blue", "orange", "white")
VALID_WING_STYLES = ("none", "side_room", "greenhouse", "workshop", "tower_crown")

MIN_SIZE = 7
MAX_WIDTH = 17
MAX_LENGTH = 21
MAX_SIZE = MAX_LENGTH
MIN_WALL_HEIGHT = 3
MAX_WALL_HEIGHT = 20
MIN_STORIES = 1
MAX_STORIES = 2
MIN_RADIUS = 3
MAX_RADIUS = 8
MIN_ELEVATION = 0
MAX_ELEVATION = 12

CONTRAST_ROOF_WOODS: dict[str, str] = {
    "birch": "spruce",
    "oak": "dark_oak",
    "spruce": "dark_oak",
    "dark_oak": "spruce",
}


def contrasting_roof_wood(primary_wood: str) -> str:
    """Pick a contrasting roof wood (darker roofs for light walls/trim)."""
    return CONTRAST_ROOF_WOODS.get(primary_wood, "dark_oak")

# JSON Schema summary useful both for documentation and LLM system prompts.
CABIN_JSON_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "building_style": {
            "type": "string",
            "enum": list(VALID_BUILDING_STYLES),
            "description": "Overall architectural style: cabin, cottage, shop_stall, treehouse, tree_base, or chicken_base.",
            "default": "cabin",
        },
        "width": {
            "type": "integer",
            "minimum": MIN_SIZE,
            "maximum": MAX_WIDTH,
            "description": "Odd cabin footprint width in blocks (X axis, up to 17).",
            "default": 9,
        },
        "length": {
            "type": "integer",
            "minimum": MIN_SIZE,
            "maximum": MAX_LENGTH,
            "description": "Odd cabin footprint length in blocks (Z axis, up to 21).",
            "default": 9,
        },
        "shape": {
            "type": "string",
            "enum": list(VALID_SHAPES),
            "description": "Footprint geometry: 'rect', 'circle', or 'ring' (hollow circular atrium).",
            "default": "rect",
        },
        "radius": {
            "type": "integer",
            "minimum": 0,
            "maximum": MAX_RADIUS,
            "description": "Radius in blocks for circle/ring shapes (3-8, or 0 to derive from width/length).",
            "default": 0,
        },
        "frame_style": {
            "type": "string",
            "enum": list(VALID_FRAME_STYLES),
            "description": "Structural framing: 'post_beam', 'ribs' (arched roof ribs), or 'stacked' (tiered rings).",
            "default": "post_beam",
        },
        "stories": {
            "type": "integer",
            "minimum": MIN_STORIES,
            "maximum": MAX_STORIES,
            "description": "Number of interior stories (1 or 2, with second-floor deck and ladder).",
            "default": 1,
        },
        "wall_height": {
            "type": "integer",
            "minimum": MIN_WALL_HEIGHT,
            "maximum": MAX_WALL_HEIGHT,
            "description": "Interior wall height in blocks above the floor.",
            "default": 3,
        },
        "elevation": {
            "type": "integer",
            "minimum": MIN_ELEVATION,
            "maximum": MAX_ELEVATION,
            "description": "Ground-to-deck elevation in blocks (0 for grounded builds, 6-10 for treehouses).",
            "default": 0,
        },
        "roof_style": {
            "type": "string",
            "enum": list(VALID_ROOF_STYLES),
            "default": "pitched_gable",
        },
        "awning_colors": {
            "type": "string",
            "enum": list(VALID_AWNING_COLORS),
            "description": "Two-tone striped wool awning accent (best for shop_stall).",
            "default": "none",
        },
        "primary_wood": {
            "type": "string",
            "enum": list(VALID_WOODS),
            "default": "spruce",
        },
        "trim_wood": {
            "type": "string",
            "enum": list(VALID_WOODS),
            "default": "spruce",
        },
        "roof_material": {
            "type": "string",
            "enum": list(VALID_WOODS),
            "description": "Wood for roof stairs/slabs/gables; defaults to a darker contrasting wood for light walls.",
            "default": "dark_oak",
        },
        "foundation_block": {
            "type": "string",
            "enum": list(VALID_FOUNDATIONS),
            "default": "cobblestone",
        },
        "wall_material": {
            "type": "string",
            "enum": list(VALID_WALL_MATERIALS),
            "description": "Use 'wood' planks, 'stone' (matching foundation_block), or 'glass' shell.",
            "default": "wood",
        },
        "lighting": {
            "type": "string",
            "enum": list(VALID_LIGHTING),
            "description": "Use 'standard' or 'warm' (extra lanterns and shroomlight floor/ceiling accents).",
            "default": "standard",
        },
        "furnishing_style": {
            "type": "string",
            "enum": list(VALID_FURNISHING_STYLES),
            "description": "Interior room setup: 'cozy', 'bedroom', 'library', 'workshop', 'farmhouse', or 'none'.",
            "default": "cozy",
        },
        "accent_color": {
            "type": "string",
            "enum": list(VALID_ACCENT_COLORS),
            "description": "Color for interior carpets, beds, and decor accents.",
            "default": "red",
        },
        "wall_mode": {
            "type": "string",
            "enum": list(VALID_WALL_MODES),
            "description": "Use 'enclosed' for 4 walls, 'open_front' for 3 walls, or 'pillars' for open-air pavilions/gazebos.",
            "default": "enclosed",
        },
        "window_style": {
            "type": "string",
            "enum": list(VALID_WINDOW_STYLES),
            "default": "framed_panes",
        },
        "stripped_logs": {
            "type": "boolean",
            "description": "Use stripped_*_log blocks for cleaner structural beams and corner posts.",
            "default": True,
        },
        "has_chimney": {"type": "boolean", "default": False},
        "has_forge": {
            "type": "boolean",
            "description": "Add a blacksmith forge station (blast furnace, anvil, cauldron, campfire) and tall chimney stack.",
            "default": False,
        },
        "snow_roof": {"type": "boolean", "default": False},
        "has_balcony": {
            "type": "boolean",
            "description": "Add an upper wrap-around wooden balcony/ledge with fence railing.",
            "default": False,
        },
        "has_porch": {
            "type": "boolean",
            "description": "Add a ground-level front wooden porch deck with railings and lantern posts.",
            "default": False,
        },
        "wing_style": {
            "type": "string",
            "enum": list(VALID_WING_STYLES),
            "description": (
                "Optional attached wing or stepped crown tier: 'none', 'side_room' (attached study/room wing), "
                "'greenhouse' (attached glass conservatory wing), 'workshop' (covered side craft/forge annex), "
                "or 'tower_crown' (stepped upper lantern cupola tier)."
            ),
            "default": "none",
        },
        "has_lanterns": {
            "type": "boolean",
            "description": "Add warm hanging and/or counter lantern lighting.",
            "default": False,
        },
        "has_props": {
            "type": "boolean",
            "description": "Add barrels, chests, and market/cabin props.",
            "default": False,
        },
        "has_greenery": {
            "type": "boolean",
            "description": "Add potted flowers, flower boxes, and leaf accents.",
            "default": False,
        },
        "has_ground_pad": {
            "type": "boolean",
            "description": "Add a stone/path ground border around the base.",
            "default": False,
        },
        "has_hanging_patio": {
            "type": "boolean",
            "description": "Attach an overhanging patio deck with railings and stilt supports (for treehouse builds).",
            "default": False,
        },
    },
}


@dataclass(frozen=True)
class CabinSpec:
    """Validated settings for generating a building schematic from JSON."""

    building_style: str = "cabin"
    width: int = 9
    length: int = 9
    shape: str = "rect"
    radius: int = 0
    frame_style: str = "post_beam"
    stories: int = 1
    wall_height: int = 3
    elevation: int = 0
    roof_style: str = "pitched_gable"
    awning_colors: str = "none"
    primary_wood: str = "spruce"
    trim_wood: str = "spruce"
    roof_material: str = "dark_oak"
    foundation_block: str = "cobblestone"
    wall_material: str = "wood"
    wall_mode: str = "enclosed"
    window_style: str = "framed_panes"
    lighting: str = "standard"
    furnishing_style: str = "cozy"
    accent_color: str = "red"
    stripped_logs: bool = True
    has_chimney: bool = False
    has_forge: bool = False
    snow_roof: bool = False
    has_balcony: bool = False
    has_porch: bool = False
    wing_style: str = "none"
    has_lanterns: bool = False
    has_props: bool = False
    has_greenery: bool = False
    has_ground_pad: bool = False
    has_hanging_patio: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Return a plain dictionary matching the JSON schema."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CabinSpec":
        """Validate a raw dictionary (with safe defaults for omitted fields)."""
        if not isinstance(data, dict):
            raise ValueError("Build spec must be a JSON object.")

        allowed_keys = set(CABIN_JSON_SCHEMA["properties"].keys())
        unknown_keys = sorted(set(data.keys()) - allowed_keys)
        if unknown_keys:
            raise ValueError(f"Unknown spec field(s): {', '.join(unknown_keys)}")

        defaults = cls()

        building_style = _validate_choice(
            data.get("building_style", defaults.building_style),
            "building_style",
            VALID_BUILDING_STYLES,
        )
        shape = _validate_choice(
            data.get("shape", defaults.shape), "shape", VALID_SHAPES
        )
        raw_radius = _validate_int_range(
            data.get("radius", defaults.radius), "radius", 0, MAX_RADIUS
        )
        frame_style = _validate_choice(
            data.get("frame_style", defaults.frame_style),
            "frame_style",
            VALID_FRAME_STYLES,
        )
        width = _validate_odd_int(
            data.get("width", defaults.width), "width", MIN_SIZE, MAX_WIDTH
        )
        length = _validate_odd_int(
            data.get("length", defaults.length), "length", MIN_SIZE, MAX_LENGTH
        )
        if shape in ("circle", "ring"):
            if raw_radius > 0:
                radius = max(MIN_RADIUS, raw_radius)
                if "width" not in data:
                    width = (2 * radius) + 1
                if "length" not in data:
                    length = (2 * radius) + 1
            else:
                radius = (min(width, length) - 1) // 2
        else:
            radius = 0

        stories = _validate_int_range(
            data.get("stories", defaults.stories),
            "stories",
            MIN_STORIES,
            MAX_STORIES,
        )
        default_wall_height = 8 if stories == 2 else defaults.wall_height
        wall_height = _validate_int_range(
            data.get("wall_height", default_wall_height),
            "wall_height",
            MIN_WALL_HEIGHT,
            MAX_WALL_HEIGHT,
        )
        if stories == 2 and wall_height < 7:
            wall_height = 8
        default_elevation = 7 if building_style == "treehouse" else defaults.elevation
        elevation = _validate_int_range(
            data.get("elevation", default_elevation),
            "elevation",
            MIN_ELEVATION,
            MAX_ELEVATION,
        )
        default_roof_style = "dome" if shape in ("circle", "ring") else defaults.roof_style
        roof_style = _validate_choice(
            data.get("roof_style", default_roof_style),
            "roof_style",
            VALID_ROOF_STYLES,
        )
        awning_colors = _validate_choice(
            data.get("awning_colors", defaults.awning_colors),
            "awning_colors",
            VALID_AWNING_COLORS,
        )
        primary_wood = _validate_choice(
            data.get("primary_wood", defaults.primary_wood),
            "primary_wood",
            VALID_WOODS,
        )
        trim_wood = _validate_choice(
            data.get("trim_wood", defaults.trim_wood),
            "trim_wood",
            VALID_WOODS,
        )
        default_roof = contrasting_roof_wood(primary_wood)
        roof_material = _validate_choice(
            data.get("roof_material", default_roof),
            "roof_material",
            VALID_WOODS,
        )
        foundation_block = _validate_choice(
            data.get("foundation_block", defaults.foundation_block),
            "foundation_block",
            VALID_FOUNDATIONS,
        )
        wall_material = _validate_choice(
            data.get("wall_material", defaults.wall_material),
            "wall_material",
            VALID_WALL_MATERIALS,
        )
        wall_mode = _validate_choice(
            data.get("wall_mode", defaults.wall_mode),
            "wall_mode",
            VALID_WALL_MODES,
        )
        window_style = _validate_choice(
            data.get("window_style", defaults.window_style),
            "window_style",
            VALID_WINDOW_STYLES,
        )
        lighting = _validate_choice(
            data.get("lighting", defaults.lighting),
            "lighting",
            VALID_LIGHTING,
        )
        furnishing_style = _validate_choice(
            data.get("furnishing_style", defaults.furnishing_style),
            "furnishing_style",
            VALID_FURNISHING_STYLES,
        )
        accent_color = _validate_choice(
            data.get("accent_color", defaults.accent_color),
            "accent_color",
            VALID_ACCENT_COLORS,
        )
        stripped_logs = _validate_bool(
            data.get("stripped_logs", defaults.stripped_logs), "stripped_logs"
        )
        has_chimney = _validate_bool(
            data.get("has_chimney", defaults.has_chimney), "has_chimney"
        )
        has_forge = _validate_bool(
            data.get("has_forge", defaults.has_forge), "has_forge"
        )
        snow_roof = _validate_bool(
            data.get("snow_roof", defaults.snow_roof), "snow_roof"
        )
        has_balcony = _validate_bool(
            data.get("has_balcony", defaults.has_balcony), "has_balcony"
        )
        has_porch = _validate_bool(
            data.get("has_porch", defaults.has_porch), "has_porch"
        )
        wing_style = _validate_choice(
            data.get("wing_style", defaults.wing_style),
            "wing_style",
            VALID_WING_STYLES,
        )
        has_lanterns = _validate_bool(
            data.get("has_lanterns", defaults.has_lanterns), "has_lanterns"
        )
        has_props = _validate_bool(
            data.get("has_props", defaults.has_props), "has_props"
        )
        has_greenery = _validate_bool(
            data.get("has_greenery", defaults.has_greenery), "has_greenery"
        )
        has_ground_pad = _validate_bool(
            data.get("has_ground_pad", defaults.has_ground_pad), "has_ground_pad"
        )
        has_hanging_patio = _validate_bool(
            data.get("has_hanging_patio", defaults.has_hanging_patio),
            "has_hanging_patio",
        )

        return cls(
            building_style=building_style,
            width=width,
            length=length,
            shape=shape,
            radius=radius,
            frame_style=frame_style,
            stories=stories,
            wall_height=wall_height,
            elevation=elevation,
            roof_style=roof_style,
            awning_colors=awning_colors,
            primary_wood=primary_wood,
            trim_wood=trim_wood,
            roof_material=roof_material,
            foundation_block=foundation_block,
            wall_material=wall_material,
            wall_mode=wall_mode,
            window_style=window_style,
            lighting=lighting,
            furnishing_style=furnishing_style,
            accent_color=accent_color,
            stripped_logs=stripped_logs,
            has_chimney=has_chimney,
            has_forge=has_forge,
            snow_roof=snow_roof,
            has_balcony=has_balcony,
            has_porch=has_porch,
            wing_style=wing_style,
            has_lanterns=has_lanterns,
            has_props=has_props,
            has_greenery=has_greenery,
            has_ground_pad=has_ground_pad,
            has_hanging_patio=has_hanging_patio,
        )


def _validate_int_range(value: Any, name: str, minimum: int, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"'{name}' must be an integer.")
    if not (minimum <= value <= maximum):
        raise ValueError(f"'{name}' must be between {minimum} and {maximum}.")
    return value


def _validate_odd_int(value: Any, name: str, minimum: int, maximum: int) -> int:
    number = _validate_int_range(value, name, minimum, maximum)
    if number % 2 == 0:
        raise ValueError(
            f"'{name}' must be an odd integer so doors and roofs stay centered."
        )
    return number


def _validate_choice(value: Any, name: str, choices: tuple[str, ...]) -> str:
    if not isinstance(value, str) or value not in choices:
        raise ValueError(f"'{name}' must be one of: {', '.join(choices)}.")
    return value


def _validate_bool(value: Any, name: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"'{name}' must be true or false.")
    return value


def load_spec_file(path: Path) -> CabinSpec:
    """Load and validate a CabinSpec from a JSON file."""
    raw_text = path.read_text(encoding="utf-8")
    data = json.loads(raw_text)
    return CabinSpec.from_dict(data)


BuildSpec = CabinSpec


@dataclass(frozen=True)
class MaterialPalette:
    """Role-aware Minecraft block palette for compositional multi-part builds."""

    theme: str
    foundation: tuple[str, ...]
    wall_primary: tuple[str, ...]
    wall_accent: tuple[str, ...]
    trim_and_framing: str
    wall_post: str
    roof_or_shell: tuple[str, ...]
    roof_slab: str
    roof_stair_wood: str
    floor_or_deck: tuple[str, ...]
    openings_and_glass: str
    glass_pane_ew: str
    glass_pane_ns: str
    door_block: str
    lighting_primary: str
    lighting_hanging: str
    accent_rod_or_finial: str
    organic_or_ground: tuple[str, ...]
    accent_color: str = "blue"


MATERIAL_THEMES: dict[str, MaterialPalette] = {
    "medieval_stone": MaterialPalette(
        theme="medieval_stone",
        foundation=("minecraft:stone_bricks", "minecraft:cracked_stone_bricks", "minecraft:cobblestone"),
        wall_primary=("minecraft:stone_bricks", "minecraft:stone_bricks", "minecraft:smooth_stone", "minecraft:cracked_stone_bricks"),
        wall_accent=("minecraft:chiseled_stone_bricks", "minecraft:polished_andesite"),
        trim_and_framing="minecraft:polished_andesite",
        wall_post="minecraft:stone_brick_wall",
        roof_or_shell=("minecraft:deepslate_tiles", "minecraft:deepslate_bricks"),
        roof_slab="minecraft:deepslate_tile_slab[type=bottom]",
        roof_stair_wood="dark_oak",
        floor_or_deck=("minecraft:smooth_stone", "minecraft:polished_andesite", "minecraft:stone_bricks"),
        openings_and_glass="minecraft:iron_bars",
        glass_pane_ew="minecraft:glass_pane[east=true,west=true]",
        glass_pane_ns="minecraft:glass_pane[north=true,south=true]",
        door_block="minecraft:dark_oak_door",
        lighting_primary="minecraft:lantern[hanging=false]",
        lighting_hanging="minecraft:lantern[hanging=true]",
        accent_rod_or_finial="minecraft:lightning_rod",
        organic_or_ground=("minecraft:grass_block", "minecraft:moss_block", "minecraft:gravel", "minecraft:cobblestone"),
        accent_color="blue",
    ),
    "deepslate_slate": MaterialPalette(
        theme="deepslate_slate",
        foundation=("minecraft:deepslate_bricks", "minecraft:cobbled_deepslate", "minecraft:polished_deepslate"),
        wall_primary=("minecraft:deepslate_bricks", "minecraft:deepslate_bricks", "minecraft:cracked_deepslate_bricks", "minecraft:polished_deepslate"),
        wall_accent=("minecraft:chiseled_deepslate", "minecraft:oxidized_copper"),
        trim_and_framing="minecraft:polished_deepslate",
        wall_post="minecraft:deepslate_brick_wall",
        roof_or_shell=("minecraft:oxidized_copper", "minecraft:weathered_copper", "minecraft:dark_prismarine"),
        roof_slab="minecraft:oxidized_cut_copper_slab[type=bottom]",
        roof_stair_wood="dark_oak",
        floor_or_deck=("minecraft:polished_deepslate", "minecraft:deepslate_tiles", "minecraft:dark_oak_planks"),
        openings_and_glass="minecraft:tinted_glass",
        glass_pane_ew="minecraft:gray_stained_glass_pane[east=true,west=true]",
        glass_pane_ns="minecraft:gray_stained_glass_pane[north=true,south=true]",
        door_block="minecraft:dark_oak_door",
        lighting_primary="minecraft:soul_lantern[hanging=false]",
        lighting_hanging="minecraft:soul_lantern[hanging=true]",
        accent_rod_or_finial="minecraft:lightning_rod",
        organic_or_ground=("minecraft:cobbled_deepslate", "minecraft:moss_block", "minecraft:andesite", "minecraft:gravel"),
        accent_color="blue",
    ),
    "copper_atelier": MaterialPalette(
        theme="copper_atelier",
        foundation=("minecraft:stone_bricks", "minecraft:mud_bricks", "minecraft:cracked_stone_bricks"),
        wall_primary=("minecraft:white_terracotta", "minecraft:white_terracotta", "minecraft:smooth_sandstone", "minecraft:bricks"),
        wall_accent=("minecraft:bricks", "minecraft:terracotta", "minecraft:chiseled_stone_bricks"),
        trim_and_framing="minecraft:stripped_dark_oak_log[axis=y]",
        wall_post="minecraft:brick_wall",
        roof_or_shell=("minecraft:copper_block", "minecraft:exposed_copper", "minecraft:weathered_copper"),
        roof_slab="minecraft:cut_copper_slab[type=bottom]",
        roof_stair_wood="dark_oak",
        floor_or_deck=("minecraft:spruce_planks", "minecraft:mud_bricks", "minecraft:packed_mud"),
        openings_and_glass="minecraft:orange_stained_glass",
        glass_pane_ew="minecraft:glass_pane[east=true,west=true]",
        glass_pane_ns="minecraft:glass_pane[north=true,south=true]",
        door_block="minecraft:spruce_door",
        lighting_primary="minecraft:lantern[hanging=false]",
        lighting_hanging="minecraft:lantern[hanging=true]",
        accent_rod_or_finial="minecraft:lightning_rod",
        organic_or_ground=("minecraft:grass_block", "minecraft:moss_block", "minecraft:coarse_dirt", "minecraft:gravel"),
        accent_color="orange",
    ),
    "sandstone_terracotta": MaterialPalette(
        theme="sandstone_terracotta",
        foundation=("minecraft:sandstone", "minecraft:cut_sandstone", "minecraft:terracotta"),
        wall_primary=("minecraft:smooth_sandstone", "minecraft:smooth_sandstone", "minecraft:sandstone", "minecraft:terracotta"),
        wall_accent=("minecraft:orange_terracotta", "minecraft:red_terracotta", "minecraft:chiseled_sandstone"),
        trim_and_framing="minecraft:cut_sandstone",
        wall_post="minecraft:sandstone_wall",
        roof_or_shell=("minecraft:terracotta", "minecraft:red_terracotta", "minecraft:orange_terracotta"),
        roof_slab="minecraft:cut_sandstone_slab[type=bottom]",
        roof_stair_wood="acacia",
        floor_or_deck=("minecraft:smooth_sandstone", "minecraft:mud_bricks", "minecraft:terracotta"),
        openings_and_glass="minecraft:yellow_stained_glass",
        glass_pane_ew="minecraft:orange_stained_glass_pane[east=true,west=true]",
        glass_pane_ns="minecraft:orange_stained_glass_pane[north=true,south=true]",
        door_block="minecraft:acacia_door",
        lighting_primary="minecraft:lantern[hanging=false]",
        lighting_hanging="minecraft:lantern[hanging=true]",
        accent_rod_or_finial="minecraft:lightning_rod",
        organic_or_ground=("minecraft:sand", "minecraft:smooth_sandstone", "minecraft:terracotta", "minecraft:moss_block"),
        accent_color="orange",
    ),
    "overgrown_ruin": MaterialPalette(
        theme="overgrown_ruin",
        foundation=("minecraft:stone_bricks", "minecraft:mossy_stone_bricks", "minecraft:cracked_stone_bricks"),
        wall_primary=("minecraft:stone_bricks", "minecraft:mossy_stone_bricks", "minecraft:cracked_stone_bricks", "minecraft:smooth_stone"),
        wall_accent=("minecraft:chiseled_stone_bricks", "minecraft:quartz_pillar"),
        trim_and_framing="minecraft:quartz_pillar",
        wall_post="minecraft:mossy_stone_brick_wall",
        roof_or_shell=("minecraft:oxidized_copper", "minecraft:dark_prismarine", "minecraft:mossy_stone_bricks"),
        roof_slab="minecraft:oxidized_cut_copper_slab[type=bottom]",
        roof_stair_wood="birch",
        floor_or_deck=("minecraft:smooth_stone", "minecraft:mossy_stone_bricks", "minecraft:cracked_stone_bricks"),
        openings_and_glass="minecraft:light_blue_stained_glass",
        glass_pane_ew="minecraft:light_blue_stained_glass_pane[east=true,west=true]",
        glass_pane_ns="minecraft:light_blue_stained_glass_pane[north=true,south=true]",
        door_block="minecraft:birch_door",
        lighting_primary="minecraft:lantern[hanging=false]",
        lighting_hanging="minecraft:lantern[hanging=true]",
        accent_rod_or_finial="minecraft:lightning_rod",
        organic_or_ground=("minecraft:grass_block", "minecraft:moss_block", "minecraft:mossy_stone_bricks", "minecraft:gravel"),
        accent_color="green",
    ),
    "prismarine_sea": MaterialPalette(
        theme="prismarine_sea",
        foundation=("minecraft:prismarine_bricks", "minecraft:dark_prismarine", "minecraft:prismarine"),
        wall_primary=("minecraft:prismarine", "minecraft:prismarine_bricks", "minecraft:smooth_quartz"),
        wall_accent=("minecraft:dark_prismarine", "minecraft:sea_lantern"),
        trim_and_framing="minecraft:dark_prismarine",
        wall_post="minecraft:prismarine_wall",
        roof_or_shell=("minecraft:dark_prismarine", "minecraft:oxidized_copper", "minecraft:prismarine_bricks"),
        roof_slab="minecraft:dark_prismarine_slab[type=bottom]",
        roof_stair_wood="warped",
        floor_or_deck=("minecraft:smooth_quartz", "minecraft:prismarine_bricks"),
        openings_and_glass="minecraft:light_blue_stained_glass",
        glass_pane_ew="minecraft:light_blue_stained_glass_pane[east=true,west=true]",
        glass_pane_ns="minecraft:light_blue_stained_glass_pane[north=true,south=true]",
        door_block="minecraft:warped_door",
        lighting_primary="minecraft:sea_lantern",
        lighting_hanging="minecraft:soul_lantern[hanging=true]",
        accent_rod_or_finial="minecraft:end_rod",
        organic_or_ground=("minecraft:sand", "minecraft:prismarine", "minecraft:moss_block"),
        accent_color="blue",
    ),
    "turtle_shell": MaterialPalette(
        theme="turtle_shell",
        foundation=("minecraft:smooth_sandstone", "minecraft:sandstone"),
        wall_primary=("minecraft:green_terracotta", "minecraft:green_terracotta", "minecraft:lime_terracotta", "minecraft:dark_prismarine"),
        wall_accent=("minecraft:moss_block", "minecraft:lime_concrete"),
        trim_and_framing="minecraft:smooth_sandstone",
        wall_post="minecraft:sandstone_wall",
        roof_or_shell=("minecraft:green_terracotta", "minecraft:dark_prismarine", "minecraft:lime_terracotta", "minecraft:moss_block"),
        roof_slab="minecraft:smooth_sandstone_slab[type=bottom]",
        roof_stair_wood="bamboo",
        floor_or_deck=("minecraft:bamboo_planks", "minecraft:oak_planks"),
        openings_and_glass="minecraft:lime_stained_glass",
        glass_pane_ew="minecraft:lime_stained_glass_pane[east=true,west=true]",
        glass_pane_ns="minecraft:lime_stained_glass_pane[north=true,south=true]",
        door_block="minecraft:bamboo_door",
        lighting_primary="minecraft:sea_lantern",
        lighting_hanging="minecraft:lantern[hanging=true]",
        accent_rod_or_finial="minecraft:sea_lantern",
        organic_or_ground=("minecraft:sand", "minecraft:moss_block", "minecraft:grass_block"),
        accent_color="green",
    ),
    "cherry_quartz": MaterialPalette(
        theme="cherry_quartz",
        foundation=("minecraft:quartz_block", "minecraft:smooth_quartz", "minecraft:polished_andesite"),
        wall_primary=("minecraft:smooth_quartz", "minecraft:quartz_block", "minecraft:cherry_planks"),
        wall_accent=("minecraft:quartz_pillar", "minecraft:cherry_log[axis=y]", "minecraft:pink_terracotta"),
        trim_and_framing="minecraft:cherry_log[axis=y]",
        wall_post="minecraft:cherry_fence",
        roof_or_shell=("minecraft:cherry_planks", "minecraft:crimson_planks", "minecraft:pink_terracotta"),
        roof_slab="minecraft:cherry_slab[type=bottom]",
        roof_stair_wood="cherry",
        floor_or_deck=("minecraft:smooth_quartz", "minecraft:cherry_planks"),
        openings_and_glass="minecraft:pink_stained_glass",
        glass_pane_ew="minecraft:pink_stained_glass_pane[east=true,west=true]",
        glass_pane_ns="minecraft:pink_stained_glass_pane[north=true,south=true]",
        door_block="minecraft:cherry_door",
        lighting_primary="minecraft:lantern[hanging=false]",
        lighting_hanging="minecraft:lantern[hanging=true]",
        accent_rod_or_finial="minecraft:end_rod",
        organic_or_ground=("minecraft:grass_block", "minecraft:moss_block", "minecraft:pink_petals"),
        accent_color="red",
    ),
    "nether_warped": MaterialPalette(
        theme="nether_warped",
        foundation=("minecraft:polished_blackstone_bricks", "minecraft:cracked_polished_blackstone_bricks", "minecraft:deepslate_bricks"),
        wall_primary=("minecraft:polished_blackstone_bricks", "minecraft:deepslate_bricks", "minecraft:warped_planks"),
        wall_accent=("minecraft:chiseled_polished_blackstone", "minecraft:crimson_planks"),
        trim_and_framing="minecraft:warped_stem[axis=y]",
        wall_post="minecraft:polished_blackstone_brick_wall",
        roof_or_shell=("minecraft:warped_planks", "minecraft:dark_prismarine", "minecraft:crimson_planks"),
        roof_slab="minecraft:warped_slab[type=bottom]",
        roof_stair_wood="warped",
        floor_or_deck=("minecraft:polished_blackstone_bricks", "minecraft:warped_planks"),
        openings_and_glass="minecraft:purple_stained_glass",
        glass_pane_ew="minecraft:purple_stained_glass_pane[east=true,west=true]",
        glass_pane_ns="minecraft:purple_stained_glass_pane[north=true,south=true]",
        door_block="minecraft:warped_door",
        lighting_primary="minecraft:shroomlight",
        lighting_hanging="minecraft:soul_lantern[hanging=true]",
        accent_rod_or_finial="minecraft:lightning_rod",
        organic_or_ground=("minecraft:cobbled_deepslate", "minecraft:basalt", "minecraft:moss_block"),
        accent_color="blue",
    ),
}

VALID_PALETTE_THEMES = tuple(MATERIAL_THEMES.keys())


def resolve_material_palette(
    prompt: str, *, default_theme: str = "medieval_stone"
) -> MaterialPalette:
    """Select a role-aware MaterialPalette from prompt material/aesthetic cues."""
    text = prompt.lower()

    if any(kw in text for kw in ("turtle", "tortoise")):
        theme = "turtle_shell"
    elif any(kw in text for kw in ("prismarine", "ocean", "atlantis", "sea", "aquatic", "coral")):
        theme = "prismarine_sea"
    elif any(kw in text for kw in ("cherry", "sakura", "japanese", "zen", "torii", "quartz", "marble")):
        theme = "cherry_quartz"
    elif any(kw in text for kw in ("nether", "warped", "crimson", "blackstone", "obsidian", "dark fantasy")):
        theme = "nether_warped"
    elif any(kw in text for kw in ("sandstone", "desert", "adobe", "terracotta", "mediterranean", "mesa")):
        theme = "sandstone_terracotta"
    elif any(kw in text for kw in ("deepslate", "slate", "gothic", "obsidian", "cliff", "watchtower", "observatory")):
        theme = "deepslate_slate"
    elif any(kw in text for kw in ("ruin", "ruined", "courtyard", "overgrown", "ancient", "sanctuary", "fountain", "temple")):
        theme = "overgrown_ruin"
    elif any(kw in text for kw in ("copper", "windmill", "atelier", "steampunk", "clock", "red brick")):
        theme = "copper_atelier"
    else:
        theme = default_theme

    palette = MATERIAL_THEMES[theme]

    # Respect explicit material keywords if the user asked for a specific accent
    if "oxidized" in text or "copper" in text:
        palette = MaterialPalette(
            **{
                **palette.__dict__,
                "roof_or_shell": ("minecraft:oxidized_copper", "minecraft:weathered_copper", "minecraft:copper_block"),
                "roof_slab": "minecraft:oxidized_cut_copper_slab[type=bottom]",
            }
        )
    elif "terracotta" in text and theme not in ("sandstone_terracotta", "turtle_shell"):
        palette = MaterialPalette(
            **{
                **palette.__dict__,
                "wall_accent": ("minecraft:terracotta", "minecraft:orange_terracotta"),
                "roof_or_shell": ("minecraft:red_terracotta", "minecraft:terracotta"),
            }
        )
    elif "deepslate" in text and theme != "deepslate_slate":
        palette = MaterialPalette(
            **{
                **palette.__dict__,
                "foundation": ("minecraft:deepslate_bricks", "minecraft:cobbled_deepslate", "minecraft:polished_deepslate"),
                "wall_post": "minecraft:deepslate_brick_wall",
            }
        )

    return palette

