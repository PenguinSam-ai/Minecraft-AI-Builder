"""Schema, safe defaults, and validation for JSON cabin build specs."""

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any

VALID_WOODS = ("spruce", "oak", "dark_oak", "birch")
VALID_WALL_MATERIALS = ("wood", "stone")
VALID_WALL_MODES = ("enclosed", "open_front", "pillars")
VALID_FOUNDATIONS = (
    "cobblestone",
    "stone_bricks",
    "mossy_cobblestone",
    "deepslate_bricks",
)
VALID_ROOF_STYLES = ("pitched_gable", "flat_roof")
VALID_WINDOW_STYLES = ("framed_panes", "simple_panes", "open")

MIN_SIZE = 7
MAX_WIDTH = 17
MAX_LENGTH = 21
MAX_SIZE = MAX_LENGTH
MIN_WALL_HEIGHT = 3
MAX_WALL_HEIGHT = 20
MIN_STORIES = 1
MAX_STORIES = 2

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
        "roof_style": {
            "type": "string",
            "enum": list(VALID_ROOF_STYLES),
            "default": "pitched_gable",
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
            "description": "Use 'wood' planks for cabins/lodges/stalls or 'stone' (matching foundation_block) for stone towers.",
            "default": "wood",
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
    },
}


@dataclass(frozen=True)
class CabinSpec:
    """Validated settings for generating a cabin schematic from JSON."""

    width: int = 9
    length: int = 9
    stories: int = 1
    wall_height: int = 3
    roof_style: str = "pitched_gable"
    primary_wood: str = "spruce"
    trim_wood: str = "spruce"
    roof_material: str = "dark_oak"
    foundation_block: str = "cobblestone"
    wall_material: str = "wood"
    wall_mode: str = "enclosed"
    window_style: str = "framed_panes"
    stripped_logs: bool = True
    has_chimney: bool = False
    has_forge: bool = False
    snow_roof: bool = False
    has_balcony: bool = False
    has_porch: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Return a plain dictionary matching the JSON schema."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CabinSpec":
        """Validate a raw dictionary (with safe defaults for omitted fields)."""
        if not isinstance(data, dict):
            raise ValueError("Cabin spec must be a JSON object.")

        allowed_keys = set(CABIN_JSON_SCHEMA["properties"].keys())
        unknown_keys = sorted(set(data.keys()) - allowed_keys)
        if unknown_keys:
            raise ValueError(f"Unknown spec field(s): {', '.join(unknown_keys)}")

        defaults = cls()

        width = _validate_odd_int(
            data.get("width", defaults.width), "width", MIN_SIZE, MAX_WIDTH
        )
        length = _validate_odd_int(
            data.get("length", defaults.length), "length", MIN_SIZE, MAX_LENGTH
        )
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
        roof_style = _validate_choice(
            data.get("roof_style", defaults.roof_style),
            "roof_style",
            VALID_ROOF_STYLES,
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

        return cls(
            width=width,
            length=length,
            stories=stories,
            wall_height=wall_height,
            roof_style=roof_style,
            primary_wood=primary_wood,
            trim_wood=trim_wood,
            roof_material=roof_material,
            foundation_block=foundation_block,
            wall_material=wall_material,
            wall_mode=wall_mode,
            window_style=window_style,
            stripped_logs=stripped_logs,
            has_chimney=has_chimney,
            has_forge=has_forge,
            snow_roof=snow_roof,
            has_balcony=has_balcony,
            has_porch=has_porch,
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
