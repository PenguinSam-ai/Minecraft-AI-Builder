"""Prompt-to-JSON module with live OpenAI LLM support and offline fallback."""

import argparse
import json
import os
from pathlib import Path
import re
import sys
from typing import Any
import urllib.error
import urllib.request

try:
    from build_spec import (
        CABIN_JSON_SCHEMA,
        MAX_LENGTH,
        MAX_ELEVATION,
        MAX_RADIUS,
        MAX_STORIES,
        MAX_WALL_HEIGHT,
        MAX_WIDTH,
        MIN_ELEVATION,
        MIN_RADIUS,
        MIN_SIZE,
        MIN_STORIES,
        MIN_WALL_HEIGHT,
        CabinSpec,
        VALID_ACCENT_COLORS,
        VALID_AWNING_COLORS,
        VALID_BUILDING_STYLES,
        VALID_FOUNDATIONS,
        VALID_FRAME_STYLES,
        VALID_FURNISHING_STYLES,
        VALID_LIGHTING,
        VALID_ROOF_STYLES,
        VALID_SHAPES,
        VALID_WALL_MATERIALS,
        VALID_WALL_MODES,
        VALID_WINDOW_STYLES,
        VALID_WING_STYLES,
        VALID_WOODS,
        contrasting_roof_wood,
    )
    from compositional import (
        COMPOSITIONAL_SYSTEM_PROMPT,
        build_from_compositional_plan,
        format_compositional_build_plan,
        plan_compositional_offline,
    )
    from v1_cabin import CabinLayout, generate_schematic_from_spec, save_schematic
except ImportError:
    from src.build_spec import (
        CABIN_JSON_SCHEMA,
        MAX_LENGTH,
        MAX_ELEVATION,
        MAX_RADIUS,
        MAX_STORIES,
        MAX_WALL_HEIGHT,
        MAX_WIDTH,
        MIN_ELEVATION,
        MIN_RADIUS,
        MIN_SIZE,
        MIN_STORIES,
        MIN_WALL_HEIGHT,
        CabinSpec,
        VALID_ACCENT_COLORS,
        VALID_AWNING_COLORS,
        VALID_BUILDING_STYLES,
        VALID_FOUNDATIONS,
        VALID_FRAME_STYLES,
        VALID_FURNISHING_STYLES,
        VALID_LIGHTING,
        VALID_ROOF_STYLES,
        VALID_SHAPES,
        VALID_WALL_MATERIALS,
        VALID_WALL_MODES,
        VALID_WINDOW_STYLES,
        VALID_WING_STYLES,
        VALID_WOODS,
        contrasting_roof_wood,
    )
    from src.compositional import (
        COMPOSITIONAL_SYSTEM_PROMPT,
        build_from_compositional_plan,
        format_compositional_build_plan,
        plan_compositional_offline,
    )
    from src.v1_cabin import CabinLayout, generate_schematic_from_spec, save_schematic
DEFAULT_LLM_MODEL = "gpt-4o-mini"
DEFAULT_LLM_BASE_URL = "https://api.openai.com/v1"

SYSTEM_PROMPT = f"""You convert plain-English Minecraft building descriptions into a single JSON object.

Rules:
1. Reply with ONLY valid JSON (no markdown code fences, no extra text or explanations).
2. Use only the allowed keys and valid options listed below.
3. Honor every explicit detail in the user's prompt (materials, shape, wings/tiers, porch/balcony/chimney, lighting, interior style, colors). When details are left open or the prompt is broad/atmospheric (e.g. "cozy woodland sanctuary"), make cohesive, authentic aesthetic choices rather than returning an unadorned 9x9 box.
4. Keep "width" as an odd integer between {MIN_SIZE} and {MAX_WIDTH}, "length" as an odd integer between {MIN_SIZE} and {MAX_LENGTH}, "stories" as 1 or 2, "radius" as 0 (for rect) or {MIN_RADIUS}-{MAX_RADIUS} (for circle/ring), and "wall_height" between {MIN_WALL_HEIGHT} and {MAX_WALL_HEIGHT}.
5. For circular, round, dome, lighthouse, or ring bases, set "shape": "circle" or "ring", set "radius" (e.g. 5 for 11x11), choose "frame_style" ("ribs" for glass/domed bases, "stacked" for lighthouses/tiered towers, "post_beam" otherwise), and use "roof_style": "dome" (or "flat_roof" if requested).
6. For glass structures (greenhouses, observatories, glass bases), set "wall_material": "glass" and pair with a contrasting wood frame ("trim_wood" and "roof_material"). Set "lighting": "warm" when warm lighting, lanterns, or glowing accents are mentioned.
7. For watchtowers or towers, use a compact footprint (e.g. 7x7), taller "wall_height" (10-14), "wall_material": "stone" when stone/cobblestone is requested, and "has_balcony": true when a balcony or lookout ledge is mentioned.
8. Use "wall_mode": "pillars" for open-air pavilions/gazebos, "open_front" for 3-walled open-front builds, and "has_porch": true when a front porch or veranda is mentioned.
9. For two-story houses/farmhouses/manors/villas, set "stories": 2, "wall_height": 8, and scale footprint (e.g. 13x11 to 15x13). For barns/storage halls, use longer footprints (e.g. 13x17). For blacksmiths/workshops/forges, set "has_forge": true and "has_chimney": true.
10. Set "wing_style" to compose attached wings or stepped upper tiers: "greenhouse" for an attached glass conservatory wing, "side_room" for an attached study/bedroom/annex wing, "workshop" for an attached craft/forge annex, "tower_crown" for a stepped upper cupola/turret tier, or "none" otherwise.
11. Set "furnishing_style" ("cozy", "bedroom", "library", "workshop", "farmhouse", or "none" for open-air pillars/unfurnished builds) and "accent_color" ("red", "brown", "green", "blue", "orange", "white") to match the room's theme.
12. For treehouses or treetop/canopy houses, set "building_style": "treehouse", "elevation": 6-10 (default 7, or 9 for tall/large), larger scale ("width": 13-15, "length": 13-15, "wall_height": 4), "has_greenery": true, and "has_lanterns": true. Set "has_hanging_patio": true if a hanging/overhanging side patio is requested.
13. For bases inside or shaped like a tree trunk ("tree_base"), ALWAYS set "building_style": "tree_base", "wing_style": "none", "width": 9, "length": 9, "wall_height": 12, "has_chimney": true, "has_greenery": true, "has_lanterns": true, and "has_props": true.
14. For chicken-shaped bases ("chicken_base", e.g. "base shaped like a chicken"), ALWAYS set "building_style": "chicken_base", "wing_style": "none", "lighting": "warm", "has_lanterns": true, and "has_greenery": true.

Allowed values:
- building_style: {", ".join(VALID_BUILDING_STYLES)}
- shape: {", ".join(VALID_SHAPES)}
- frame_style: {", ".join(VALID_FRAME_STYLES)}
- roof_style: {", ".join(VALID_ROOF_STYLES)}
- awning_colors: {", ".join(VALID_AWNING_COLORS)}
- primary_wood: {", ".join(VALID_WOODS)}
- trim_wood: {", ".join(VALID_WOODS)}
- roof_material: {", ".join(VALID_WOODS)}
- foundation_block: {", ".join(VALID_FOUNDATIONS)}
- wall_material: {", ".join(VALID_WALL_MATERIALS)}
- wall_mode: {", ".join(VALID_WALL_MODES)}
- window_style: {", ".join(VALID_WINDOW_STYLES)}
- lighting: {", ".join(VALID_LIGHTING)}
- furnishing_style: {", ".join(VALID_FURNISHING_STYLES)}
- accent_color: {", ".join(VALID_ACCENT_COLORS)}
- wing_style: {", ".join(VALID_WING_STYLES)}

JSON Schema:
{json.dumps(CABIN_JSON_SCHEMA, indent=2)}
"""


def _sanitize_int_range(value: Any, default: int, minimum: int, maximum: int) -> int:
    """Return an integer clamped to [minimum, maximum], or default on invalid type."""
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return max(minimum, min(maximum, value))


def _sanitize_odd_int(value: Any, default: int, minimum: int, maximum: int) -> int:
    """Return an odd integer in [minimum, maximum], or default on invalid type."""
    number = _sanitize_int_range(value, default, minimum, maximum)
    if number % 2 == 0:
        return number - 1 if number > minimum else minimum
    return number


def _sanitize_choice(value: Any, default: str, choices: tuple[str, ...]) -> str:
    """Normalize string choices and fall back to default if unrecognized."""
    if not isinstance(value, str):
        return default
    normalized = value.strip().lower().replace(" ", "_").replace("-", "_")
    return normalized if normalized in choices else default


def _sanitize_bool(value: Any, default: bool) -> bool:
    """Return a boolean value or fall back to default."""
    return value if isinstance(value, bool) else default


def sanitize_spec_dict(raw_data: Any) -> dict[str, Any]:
    """Coerce an untrusted LLM dictionary into safe values matching CabinSpec."""
    defaults = CabinSpec().to_dict()
    if not isinstance(raw_data, dict):
        return defaults

    shape = _sanitize_choice(
        raw_data.get("shape", defaults["shape"]),
        defaults["shape"],
        VALID_SHAPES,
    )
    raw_radius = _sanitize_int_range(
        raw_data.get("radius", defaults["radius"]),
        defaults["radius"],
        0,
        MAX_RADIUS,
    )
    frame_style = _sanitize_choice(
        raw_data.get("frame_style", defaults["frame_style"]),
        defaults["frame_style"],
        VALID_FRAME_STYLES,
    )
    width = _sanitize_odd_int(
        raw_data.get("width", defaults["width"]),
        defaults["width"],
        MIN_SIZE,
        MAX_WIDTH,
    )
    length = _sanitize_odd_int(
        raw_data.get("length", defaults["length"]),
        defaults["length"],
        MIN_SIZE,
        MAX_LENGTH,
    )
    if shape in ("circle", "ring"):
        if raw_radius > 0:
            radius = max(MIN_RADIUS, raw_radius)
            if "width" not in raw_data:
                width = (2 * radius) + 1
            if "length" not in raw_data:
                length = (2 * radius) + 1
        else:
            radius = (min(width, length) - 1) // 2
    else:
        radius = 0

    primary_wood = _sanitize_choice(
        raw_data.get("primary_wood", defaults["primary_wood"]),
        defaults["primary_wood"],
        VALID_WOODS,
    )
    default_roof = contrasting_roof_wood(primary_wood)
    stories = _sanitize_int_range(
        raw_data.get("stories", defaults["stories"]),
        defaults["stories"],
        MIN_STORIES,
        MAX_STORIES,
    )
    default_wall_height = 8 if stories == 2 else defaults["wall_height"]
    raw_wall_height = raw_data.get("wall_height", raw_data.get("height", default_wall_height))
    wall_height = _sanitize_int_range(
        raw_wall_height,
        default_wall_height,
        MIN_WALL_HEIGHT,
        MAX_WALL_HEIGHT,
    )
    if stories == 2 and wall_height < 7:
        wall_height = 8
    default_roof_style = "dome" if shape in ("circle", "ring") else defaults["roof_style"]

    building_style = _sanitize_choice(
        raw_data.get("building_style", defaults["building_style"]),
        defaults["building_style"],
        VALID_BUILDING_STYLES,
    )
    default_elevation = 7 if building_style == "treehouse" else defaults["elevation"]
    elevation = _sanitize_int_range(
        raw_data.get("elevation", default_elevation),
        default_elevation,
        MIN_ELEVATION,
        MAX_ELEVATION,
    )

    return {
        "building_style": building_style,
        "width": width,
        "length": length,
        "shape": shape,
        "radius": radius,
        "frame_style": frame_style,
        "stories": stories,
        "wall_height": wall_height,
        "elevation": elevation,
        "roof_style": _sanitize_choice(
            raw_data.get("roof_style", default_roof_style),
            default_roof_style,
            VALID_ROOF_STYLES,
        ),
        "awning_colors": _sanitize_choice(
            raw_data.get("awning_colors", defaults["awning_colors"]),
            defaults["awning_colors"],
            VALID_AWNING_COLORS,
        ),
        "primary_wood": primary_wood,
        "trim_wood": _sanitize_choice(
            raw_data.get("trim_wood", defaults["trim_wood"]),
            defaults["trim_wood"],
            VALID_WOODS,
        ),
        "roof_material": _sanitize_choice(
            raw_data.get("roof_material", default_roof),
            default_roof,
            VALID_WOODS,
        ),
        "foundation_block": _sanitize_choice(
            raw_data.get("foundation_block", defaults["foundation_block"]),
            defaults["foundation_block"],
            VALID_FOUNDATIONS,
        ),
        "wall_material": _sanitize_choice(
            raw_data.get("wall_material", defaults["wall_material"]),
            defaults["wall_material"],
            VALID_WALL_MATERIALS,
        ),
        "wall_mode": _sanitize_choice(
            raw_data.get("wall_mode", defaults["wall_mode"]),
            defaults["wall_mode"],
            VALID_WALL_MODES,
        ),
        "window_style": _sanitize_choice(
            raw_data.get("window_style", defaults["window_style"]),
            defaults["window_style"],
            VALID_WINDOW_STYLES,
        ),
        "lighting": _sanitize_choice(
            raw_data.get("lighting", defaults["lighting"]),
            defaults["lighting"],
            VALID_LIGHTING,
        ),
        "furnishing_style": _sanitize_choice(
            raw_data.get("furnishing_style", defaults["furnishing_style"]),
            defaults["furnishing_style"],
            VALID_FURNISHING_STYLES,
        ),
        "accent_color": _sanitize_choice(
            raw_data.get("accent_color", defaults["accent_color"]),
            defaults["accent_color"],
            VALID_ACCENT_COLORS,
        ),
        "stripped_logs": _sanitize_bool(
            raw_data.get("stripped_logs", defaults["stripped_logs"]),
            defaults["stripped_logs"],
        ),
        "has_chimney": _sanitize_bool(
            raw_data.get("has_chimney", defaults["has_chimney"]),
            defaults["has_chimney"],
        ),
        "has_forge": _sanitize_bool(
            raw_data.get("has_forge", defaults["has_forge"]),
            defaults["has_forge"],
        ),
        "snow_roof": _sanitize_bool(
            raw_data.get("snow_roof", defaults["snow_roof"]),
            defaults["snow_roof"],
        ),
        "has_balcony": _sanitize_bool(
            raw_data.get("has_balcony", defaults["has_balcony"]),
            defaults["has_balcony"],
        ),
        "has_porch": _sanitize_bool(
            raw_data.get("has_porch", defaults["has_porch"]),
            defaults["has_porch"],
        ),
        "wing_style": _sanitize_choice(
            raw_data.get("wing_style", defaults["wing_style"]),
            defaults["wing_style"],
            VALID_WING_STYLES,
        ),
        "has_lanterns": _sanitize_bool(
            raw_data.get("has_lanterns", defaults["has_lanterns"]),
            defaults["has_lanterns"],
        ),
        "has_props": _sanitize_bool(
            raw_data.get("has_props", defaults["has_props"]),
            defaults["has_props"],
        ),
        "has_greenery": _sanitize_bool(
            raw_data.get("has_greenery", defaults["has_greenery"]),
            defaults["has_greenery"],
        ),
        "has_ground_pad": _sanitize_bool(
            raw_data.get("has_ground_pad", defaults["has_ground_pad"]),
            defaults["has_ground_pad"],
        ),
        "has_hanging_patio": _sanitize_bool(
            raw_data.get("has_hanging_patio", defaults["has_hanging_patio"]),
            defaults["has_hanging_patio"],
        ),
    }


def _strip_code_fences(raw_text: str) -> str:
    """Remove accidental markdown code fences around JSON output."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def parse_llm_json(raw_text: str) -> CabinSpec:
    """Parse raw LLM text into a validated CabinSpec using safe defaults."""
    cleaned = _strip_code_fences(raw_text)
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start == -1 or end <= start:
            raise
        data = json.loads(cleaned[start : end + 1])

    safe_data = sanitize_spec_dict(data)
    return CabinSpec.from_dict(safe_data)


def call_llm(
    prompt: str,
    api_key: str,
    model: str | None = None,
    base_url: str | None = None,
    system_prompt: str = SYSTEM_PROMPT,
) -> str:
    """Send prompt + system_prompt to an OpenAI-compatible chat completions API."""
    resolved_model = (model or os.getenv("OPENAI_MODEL") or DEFAULT_LLM_MODEL).strip()
    resolved_base = (base_url or os.getenv("OPENAI_BASE_URL") or DEFAULT_LLM_BASE_URL).rstrip("/")
    endpoint = (
        resolved_base
        if resolved_base.endswith("/chat/completions")
        else f"{resolved_base}/chat/completions"
    )

    payload = {
        "model": resolved_model,
        "temperature": 0,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
    }
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.loads(response.read().decode("utf-8"))

    content = body["choices"][0]["message"]["content"]
    if not isinstance(content, str):
        raise ValueError("LLM response content was not a string.")
    return content


def _snap_odd(value: int, minimum: int, maximum: int) -> int:
    clamped = max(minimum, min(maximum, value))
    return clamped if clamped % 2 == 1 else (clamped - 1 if clamped > minimum else minimum)


def offline_prompt_to_dict(prompt: str) -> dict[str, Any]:
    """Translate a prompt into a cohesive build spec offline (broad mood or detailed specs)."""
    text = prompt.lower()
    spec_data = CabinSpec().to_dict()
    is_tower = any(kw in text for kw in ("watchtower", "tower"))
    is_chicken_base = any(kw in text for kw in ("chicken", "rooster", "hen house", "henhouse"))
    is_tree_base = (not is_chicken_base) and (
        any(
            kw in text
            for kw in (
                "shaped like a tree",
                "shape of a tree",
                "tree-shaped",
                "tree shaped",
                "tree base",
                "tree-base",
                "tree trunk",
                "hollow tree",
                "inside a tree",
                "inside the tree",
                "in a tree",
                "into a tree",
            )
        )
        or (
            re.search(r"\btree\b", text) is not None
            and any(
                kw in text
                for kw in ("base", "trunk", "hollow", "roots", "mushrooms", "inside")
            )
            and not any(
                kw in text
                for kw in ("treehouse", "tree house", "tree-house", "patio")
            )
        )
    )
    is_treehouse = (not is_chicken_base) and (not is_tree_base) and any(
        kw in text for kw in ("treehouse", "tree house", "tree-house", "canopy house", "treetop")
    )
    has_hanging_patio = is_treehouse and any(
        kw in text for kw in ("hanging patio", "patio", "overhanging deck", "side patio")
    )
    is_lighthouse = "lighthouse" in text
    is_ring = any(kw in text for kw in ("ring", "donut", "doughnut", "courtyard", "atrium"))
    is_circle = (
        is_lighthouse
        or any(kw in text for kw in ("circular", "circle", "round", "rotunda", "dome", "observatory"))
    )
    is_manor = any(kw in text for kw in ("manor", "mansion", "estate", "villa"))
    is_farmhouse = "farmhouse" in text
    is_barn = any(kw in text for kw in ("barn", "storage hall", "warehouse", "longhouse"))
    is_blacksmith = any(kw in text for kw in ("blacksmith", "smithy", "forge"))
    is_two_story = is_manor or any(
        kw in text
        for kw in (
            "two-story",
            "two story",
            "2-story",
            "2 story",
            "two stories",
            "2 stories",
            "second floor",
            "upper floor",
            "double story",
            "loft",
        )
    )
    is_large = "large" in text or "big" in text
    is_soulful_broad = any(
        kw in text
        for kw in (
            "sanctuary",
            "retreat",
            "hideaway",
            "haven",
            "hermitage",
            "lodge",
            "inn",
            "tavern",
            "shrine",
            "pagoda",
            "keep",
        )
    )

    if is_chicken_base:
        spec_data["building_style"] = "chicken_base"
    elif is_tree_base:
        spec_data["building_style"] = "tree_base"
    elif is_treehouse:
        spec_data["building_style"] = "treehouse"
        spec_data["has_hanging_patio"] = has_hanging_patio
    elif is_ring:
        spec_data["shape"] = "ring"
    elif is_circle:
        spec_data["shape"] = "circle"

    # Building style keywords (for rectangular cabin/cottage/shop_stall builds)
    if (
        not is_chicken_base
        and not is_tree_base
        and not is_treehouse
        and spec_data["shape"] == "rect"
        and not (is_tower or is_manor or is_farmhouse or is_barn or is_blacksmith)
    ):
        if any(
            word in text
            for word in (
                "shop stall",
                "market stall",
                "flower stall",
                "garden stall",
                "stall",
                "shop",
                "market",
            )
        ):
            spec_data["building_style"] = "shop_stall"
        elif "cottage" in text:
            spec_data["building_style"] = "cottage"

    # Footprint size keywords (explicit radius / NxM > treehouse / shape / preset > default)
    radius_match = re.search(r"\bradius\s*(?:of\s*)?(\d+)\b", text)
    dim_match = re.search(r"\b(\d+)\s*x\s*(\d+)\b", text)
    if dim_match:
        spec_data["width"] = _snap_odd(int(dim_match.group(1)), MIN_SIZE, MAX_WIDTH)
        spec_data["length"] = _snap_odd(int(dim_match.group(2)), MIN_SIZE, MAX_LENGTH)
        if spec_data["shape"] in ("circle", "ring"):
            spec_data["radius"] = (min(spec_data["width"], spec_data["length"]) - 1) // 2
    elif is_chicken_base:
        spec_data["width"] = 9
        spec_data["length"] = 9
    elif is_tree_base:
        spec_data["width"] = 11 if is_large else 9
        spec_data["length"] = 11 if is_large else 9
    elif is_treehouse:
        if has_hanging_patio:
            tree_size = 11 if is_large else 9
        else:
            tree_size = 15 if is_large else (11 if "small" in text else 13)
        spec_data["width"] = tree_size
        spec_data["length"] = tree_size
    elif radius_match and spec_data["shape"] in ("circle", "ring"):
        radius = max(MIN_RADIUS, min(MAX_RADIUS, int(radius_match.group(1))))
        spec_data["radius"] = radius
        spec_data["width"] = (2 * radius) + 1
        spec_data["length"] = (2 * radius) + 1
    elif spec_data["shape"] in ("circle", "ring"):
        radius = 3 if "small" in text else (6 if is_large else (4 if is_lighthouse else 5))
        spec_data["radius"] = radius
        spec_data["width"] = (2 * radius) + 1
        spec_data["length"] = (2 * radius) + 1
    elif "small" in text or "7x7" in text:
        spec_data["width"] = 7
        spec_data["length"] = 7
    elif is_barn:
        spec_data["width"] = 15 if is_large else 13
        spec_data["length"] = 19 if is_large else 17
    elif is_manor:
        spec_data["width"] = 17 if is_large else 15
        spec_data["length"] = 15 if is_large else 13
    elif is_farmhouse:
        spec_data["width"] = 15 if is_large else 13
        spec_data["length"] = 13 if is_large else 11
    elif is_blacksmith:
        spec_data["width"] = 13 if is_large else 11
        spec_data["length"] = 11
    elif is_large:
        spec_data["width"] = 11
        spec_data["length"] = 11
    elif is_tower:
        spec_data["width"] = 7
        spec_data["length"] = 7
    elif is_soulful_broad:
        spec_data["width"] = 11
        spec_data["length"] = 9

    # Vertical height, elevation, and story count
    elev_match = re.search(
        r"\b(?:elevated|elevation|off the ground|above ground)\s*(?:by|of)?\s*(\d+)\b",
        text,
    )
    if is_treehouse:
        if elev_match:
            spec_data["elevation"] = max(5, min(MAX_ELEVATION, int(elev_match.group(1))))
        elif re.search(r"\btall\b", text) or "high" in text or is_large:
            spec_data["elevation"] = 9
        else:
            spec_data["elevation"] = 7

    height_match = re.search(r"\b(\d+)\s*blocks?\s*tall\b|\bheight\s*(?:of\s*)?(\d+)\b", text)
    if height_match:
        raw_h = int(height_match.group(1) or height_match.group(2))
        spec_data["wall_height"] = max(MIN_WALL_HEIGHT, min(MAX_WALL_HEIGHT, raw_h))
    elif is_chicken_base:
        spec_data["wall_height"] = 6
    elif is_tree_base:
        spec_data["wall_height"] = 12
    elif is_treehouse:
        spec_data["wall_height"] = 4
    elif is_lighthouse or is_tower:
        spec_data["wall_height"] = 12 if (re.search(r"\btall\b", text) or "high" in text or is_lighthouse) else 10
    elif is_two_story:
        spec_data["stories"] = 2
        spec_data["wall_height"] = 8
    elif is_barn:
        spec_data["wall_height"] = 6
    elif is_blacksmith:
        spec_data["wall_height"] = 4
    elif spec_data["shape"] in ("circle", "ring"):
        spec_data["wall_height"] = 4
    elif re.search(r"\btall\b", text) or "high ceiling" in text or is_soulful_broad:
        spec_data["wall_height"] = 4

    # Check explicit "<wood> trim", "<wood> frame", and "<wood> roof" first, then strip them
    trim_wood: str | None = None
    roof_material: str | None = None
    text_for_primary = text
    for label, wood_id in (
        ("dark oak", "dark_oak"),
        ("spruce", "spruce"),
        ("birch", "birch"),
        ("oak", "oak"),
    ):
        for suffix in ("trim", "frame"):
            phrase = f"{label} {suffix}"
            if phrase in text_for_primary and trim_wood is None:
                trim_wood = wood_id
                text_for_primary = text_for_primary.replace(phrase, "")
        roof_phrase = f"{label} roof"
        if roof_phrase in text_for_primary and roof_material is None:
            roof_material = wood_id
            text_for_primary = text_for_primary.replace(roof_phrase, "")

    # Primary wood choice (check "dark oak" before "oak")
    has_explicit_wood = False
    for label, wood_id in (
        ("dark oak", "dark_oak"),
        ("spruce", "spruce"),
        ("birch", "birch"),
        ("oak", "oak"),
    ):
        if label in text_for_primary:
            spec_data["primary_wood"] = wood_id
            has_explicit_wood = True
            break

    # Cohesive biome/mood palette when user leaves wood/stone open
    is_woodland = any(
        kw in text
        for kw in ("woodland", "forest", "grove", "druid", "elven", "enchanted", "meadow", "botanical", "garden")
    )
    is_alpine = any(
        kw in text for kw in ("mountain", "cliff", "nordic", "alpine", "highland", "snow", "winter")
    )
    is_mystical = any(
        kw in text for kw in ("wizard", "mage", "alchemist", "arcane", "shrine", "temple", "observatory")
    )
    is_waterside = any(
        kw in text for kw in ("riverside", "lakeside", "creek", "coastal", "meadow", "countryside")
    )
    if not has_explicit_wood:
        if is_treehouse or is_tree_base:
            spec_data["primary_wood"] = "oak"
        elif is_mystical:
            spec_data["primary_wood"] = "dark_oak"
        elif is_woodland or is_alpine:
            spec_data["primary_wood"] = "spruce"
        elif is_waterside or spec_data["building_style"] in ("cottage", "shop_stall"):
            spec_data["primary_wood"] = "oak"

    if trim_wood is not None:
        spec_data["trim_wood"] = trim_wood
    elif (is_treehouse or is_tree_base) and not has_explicit_wood:
        spec_data["trim_wood"] = "oak"
    elif not has_explicit_wood and (is_woodland or is_alpine):
        spec_data["trim_wood"] = "dark_oak"
    elif not has_explicit_wood and (is_waterside or spec_data["building_style"] in ("cottage", "shop_stall")):
        spec_data["trim_wood"] = "spruce"
    else:
        spec_data["trim_wood"] = spec_data["primary_wood"]

    spec_data["roof_material"] = roof_material or (
        trim_wood
        if trim_wood and spec_data["shape"] in ("circle", "ring")
        else contrasting_roof_wood(spec_data["primary_wood"])
    )
    if is_tree_base or "bark log" in text or "unstripped" in text:
        spec_data["stripped_logs"] = False

    # Foundation materials (explicit first, then cohesive atmosphere defaults)
    if "deepslate" in text:
        spec_data["foundation_block"] = "deepslate_bricks"
    elif "mossy" in text:
        spec_data["foundation_block"] = "mossy_cobblestone"
    elif "stone brick" in text:
        spec_data["foundation_block"] = "stone_bricks"
    elif "cobblestone" in text:
        spec_data["foundation_block"] = "cobblestone"
    elif is_mystical:
        spec_data["foundation_block"] = "deepslate_bricks"
    elif is_woodland:
        spec_data["foundation_block"] = "mossy_cobblestone"
    elif is_alpine or is_manor:
        spec_data["foundation_block"] = "stone_bricks"

    # Switch walls to stone only when stone describes the structure/walls, not just the foundation
    text_without_foundation = re.sub(
        r"(?:deepslate|mossy cobblestone|stone brick|cobblestone|stone)\s+(?:foundation|base|chimney)",
        "",
        text,
    )
    text_without_glass_wing = re.sub(
        r"(?:glass\s+(?:greenhouse|conservatory|solarium|wing|annex)|(?:greenhouse|conservatory|solarium)\s+wing)",
        "",
        text,
    )
    if not (is_tree_base or is_chicken_base or is_treehouse):
        if any(
            kw in text_without_foundation
            for kw in (
                "stone wall",
                "cobblestone wall",
                "deepslate wall",
                "stone cabin",
                "cobblestone cabin",
                "stone manor",
                "stone brick manor",
                "stone brick house",
                "stone brick and ",
                "deepslate and ",
                "stone and ",
                "cobblestone and ",
            )
        ) or (
            (is_tower or is_blacksmith or is_lighthouse)
            and any(
                kw in text_without_foundation
                for kw in ("cobblestone", "stone", "deepslate", "mossy")
            )
        ):
            spec_data["wall_material"] = "stone"
        elif "glass" in text_without_glass_wing.replace("no glass", ""):
            spec_data["wall_material"] = "glass"

    # Frame style, roof, wall enclosure mode, windows, lighting, and features
    if is_lighthouse or any(kw in text for kw in ("stacked", "tiered", "pagoda")):
        spec_data["frame_style"] = "stacked"
    elif any(kw in text for kw in ("rib", "ribs", "ribbed", "geodesic", "conservatory")) or (
        spec_data["shape"] in ("circle", "ring") and spec_data["wall_material"] == "glass"
    ):
        spec_data["frame_style"] = "ribs"

    if any(
        kw in text
        for kw in (
            "gazebo",
            "pavilion",
            "open-air",
            "open air",
            "open-sided",
            "open sided",
            "pillars",
            "no walls",
        )
    ):
        spec_data["wall_mode"] = "pillars"
    elif "open-front" in text or "open front" in text:
        spec_data["wall_mode"] = "open_front"

    # Roof and striped awning options
    if "flat roof" in text or "flat-roof" in text:
        spec_data["roof_style"] = "flat_roof"
    elif spec_data["shape"] in ("circle", "ring") or "dome" in text:
        spec_data["roof_style"] = "dome"

    if any(
        kw in text
        for kw in (
            "warm light",
            "warm lighting",
            "glowing",
            "cozy light",
            "shroomlight",
            "lanterns",
            "sanctuary",
            "retreat",
            "hideaway",
            "enchanted",
            "wizard",
            "mage",
            "inn",
        )
    ):
        spec_data["lighting"] = "warm"

    is_flower_theme = any(
        word in text for word in ("flower", "garden", "plant", "azalea", "greenery", "leaf", "leaves")
    )
    for color_word, awning_id in (
        ("pink", "pink_white"),
        ("red", "red_white"),
        ("blue", "blue_white"),
        ("yellow", "yellow_white"),
        ("green", "green_white"),
    ):
        if re.search(rf"\b{color_word}\b", text):
            spec_data["awning_colors"] = awning_id
            break
    else:
        if any(word in text for word in ("striped", "stripe", "awning")) or spec_data["building_style"] == "shop_stall":
            spec_data["awning_colors"] = "pink_white" if is_flower_theme else "red_white"

    # Windows, chimney, snow, lighting, props, greenery, and ground pad
    if "open window" in text or "no glass" in text:
        spec_data["window_style"] = "open"
    elif "simple window" in text or "no shutter" in text:
        spec_data["window_style"] = "simple_panes"

    if not is_chicken_base and not is_treehouse and not is_tree_base and (
        is_farmhouse
        or is_manor
        or is_soulful_broad
        or any(kw in text for kw in ("porch", "veranda", "front deck"))
    ):
        if spec_data["shape"] == "rect" and spec_data["wall_mode"] != "pillars" and not is_tower:
            spec_data["has_porch"] = True

    if not is_chicken_base and not is_treehouse and not is_tree_base and any(
        kw in text for kw in ("balcony", "ledge", "lookout deck", "observation deck")
    ):
        spec_data["has_balcony"] = True

    if is_blacksmith:
        spec_data["has_forge"] = True
        spec_data["has_chimney"] = True

    if (
        "chimney" in text
        or "fireplace" in text
        or is_tree_base
        or (is_soulful_broad and spec_data["shape"] == "rect" and spec_data["wall_mode"] == "enclosed" and not is_tower)
    ):
        spec_data["has_chimney"] = True

    if "snow" in text or "snowy" in text or "winter" in text:
        spec_data["snow_roof"] = True

    # Attached architectural wings & stepped upper crowns
    has_greenhouse_wing = any(
        kw in text for kw in ("greenhouse wing", "glass wing", "conservatory wing", "solarium wing")
    ) or (
        any(kw in text for kw in ("greenhouse", "conservatory", "solarium"))
        and spec_data["wall_material"] != "glass"
    )
    is_enclosed_rect = (
        not is_chicken_base
        and not is_treehouse
        and not is_tree_base
        and spec_data["shape"] == "rect"
        and spec_data["wall_mode"] == "enclosed"
        and spec_data["building_style"] != "shop_stall"
    )
    if has_greenhouse_wing and is_enclosed_rect:
        spec_data["wing_style"] = "greenhouse"
    elif (
        any(kw in text for kw in ("workshop wing", "forge wing", "forge annex", "craft annex", "craft wing"))
        or ("workshop" in text and any(kw in text for kw in ("wing", "annex")) and not is_blacksmith)
    ) and is_enclosed_rect:
        spec_data["wing_style"] = "workshop"
    elif any(
        kw in text
        for kw in ("side room", "side wing", "study wing", "bedroom wing", "library wing", "wing", "annex")
    ) and is_enclosed_rect:
        spec_data["wing_style"] = "side_room"
    elif not is_chicken_base and not is_treehouse and not is_tree_base and any(
        kw in text for kw in ("cupola", "crown", "turret", "lantern tier", "pagoda", "shrine", "temple")
    ):
        spec_data["wing_style"] = "tower_crown"
    elif is_soulful_broad and is_enclosed_rect and not is_tower:
        if any(kw in text for kw in ("sanctuary", "haven", "hideaway", "botanical", "forest", "woodland")):
            spec_data["wing_style"] = "greenhouse"
        elif any(kw in text for kw in ("retreat", "inn", "lodge")):
            spec_data["wing_style"] = "side_room"

    if spec_data["building_style"] == "shop_stall" or any(
        kw in text for kw in ("unfurnished", "empty", "no furniture")
    ):
        spec_data["furnishing_style"] = "none"
    elif spec_data["wall_mode"] == "pillars" and "furnished" not in text:
        spec_data["furnishing_style"] = "none"
    elif any(kw in text for kw in ("library", "bookshelf", "bookshelves", "study", "wizard", "mage", "observatory")):
        spec_data["furnishing_style"] = "library"
    elif any(kw in text for kw in ("bedroom", "sleeping", "quarters", "inn")) or is_tower:
        spec_data["furnishing_style"] = "bedroom"
    elif is_blacksmith or (any(kw in text for kw in ("workshop", "storage")) and spec_data["wing_style"] != "workshop"):
        spec_data["furnishing_style"] = "workshop"
    elif is_farmhouse or is_manor or any(kw in text for kw in ("cottage", "kitchen")):
        spec_data["furnishing_style"] = "farmhouse"
    else:
        spec_data["furnishing_style"] = "cozy"

    explicit_color = next(
        (c for c in VALID_ACCENT_COLORS if re.search(rf"\b{c}\b", text)), None
    )
    if explicit_color:
        spec_data["accent_color"] = explicit_color
    elif spec_data["furnishing_style"] == "library":
        spec_data["accent_color"] = "blue"
    elif spec_data["furnishing_style"] == "workshop":
        spec_data["accent_color"] = "brown"
    elif (
        is_woodland
        or spec_data["wing_style"] == "greenhouse"
        or spec_data["wall_material"] == "glass"
        or spec_data["primary_wood"] == "birch"
    ):
        spec_data["accent_color"] = "green"
    else:
        spec_data["accent_color"] = "red"

    if any(word in text for word in ("lantern", "lighting", "warm", "porch light")) or is_treehouse or is_tree_base or is_chicken_base:
        spec_data["has_lanterns"] = True
        if is_treehouse or is_tree_base or is_chicken_base:
            spec_data["lighting"] = "warm"

    if any(word in text for word in ("barrel", "crate", "chest", "prop", "decorated", "details")) or spec_data["building_style"] in ("shop_stall", "tree_base"):
        spec_data["has_props"] = True

    if is_flower_theme or is_treehouse or is_tree_base or is_chicken_base:
        spec_data["has_greenery"] = True

    if any(word in text for word in ("ground pad", "stone pad", "path border", "ground border", "path", "blend")):
        spec_data["has_ground_pad"] = True

    return spec_data


def format_build_plan(
    spec: CabinSpec, layout: CabinLayout, output_path: Path | None = None
) -> str:
    """Return a concise plain-English Build Plan summary for a CabinSpec."""
    style_labels = {
        "cabin": "Timber Cabin",
        "cottage": "Countryside Cottage",
        "shop_stall": "Village Market / Flower Stall",
        "treehouse": "Elevated Treehouse",
        "tree_base": "Hollow Tree Trunk Base",
        "chicken_base": "Minecraft Chicken-Shaped Base",
    }
    awning_labels = {
        "red_white": "red & white wool",
        "pink_white": "pink & white wool",
        "blue_white": "light blue & white wool",
        "yellow_white": "yellow & white wool",
        "green_white": "green & white wool",
    }
    wall_desc = (
        "white concrete voxel chicken shell with wings, tail, red comb/wattle, yellow beak & legs"
        if spec.building_style == "chicken_base"
        else "open-front market counter with fence posts"
        if spec.building_style == "shop_stall"
        else "corner pillars only"
        if spec.wall_mode == "pillars"
        else f"{spec.foundation_block} walls"
        if spec.wall_material == "stone"
        else "glass shell"
        if spec.wall_material == "glass"
        else f"{spec.primary_wood}_planks walls"
    )
    if spec.wall_mode == "open_front" and spec.building_style not in ("shop_stall", "chicken_base"):
        wall_desc += " (open front)"
    beam_label = f"stripped_{spec.trim_wood}_log" if spec.stripped_logs else f"{spec.trim_wood}_log"
    shape_desc = (
        f"{spec.shape} (radius={spec.radius})" if spec.shape in ("circle", "ring") else spec.shape
    )
    roof_desc = (
        f"striped awning ({awning_labels[spec.awning_colors]})"
        if spec.building_style == "shop_stall" and spec.awning_colors != "none"
        else "treetop glass lookout & multi-tier leaf canopy"
        if spec.building_style == "tree_base"
        else "sculpted white chicken head, red comb, and back curve"
        if spec.building_style == "chicken_base"
        else f"{spec.roof_style} in {spec.roof_material}"
    )

    lines = [
        "Build Plan:",
        f"- Style & shape: {style_labels[spec.building_style]} ({shape_desc}), {spec.width}x{spec.length} footprint, stories={spec.stories}, wall_height={spec.wall_height}"
        + (f", elevation={layout.deck_y}" if spec.building_style == "treehouse" else ""),
        f"- Materials & frame: {wall_desc}, {spec.frame_style} frame ({beam_label}), {spec.foundation_block} textured stone",
        f"- Roof: {roof_desc} (y={layout.roof_base_y} to y={layout.roof_peak_y})",
    ]
    if spec.building_style == "chicken_base":
        lines.append(
            "- Chicken base structure: white concrete/wool body & wings, yellow legs/beak, red comb & wattle, under-belly ladder entrance, and furnished interior"
        )
    elif spec.building_style == "tree_base":
        lines.append(
            "- Tree base structure: flared roots tapering into habitable hollow trunk, recessed doorway with steps, side stone annex/brick chimney, branch lookout, giant mushrooms, and treetop glass crown + canopy"
        )
    elif spec.building_style == "treehouse":
        if spec.has_hanging_patio:
            lines.append(
                f"- Elevated structure: ground trunk entrance & ladder to y={layout.deck_y}, elevated furnished room, attached overhanging west patio with railings/stilts, and full leaf canopy"
            )
        else:
            lines.append(
                f"- Elevated structure: flared-root trunk & support branches to y={layout.deck_y}, front ladder access, wrap-around deck railing, and multi-tier leaf canopy"
            )
    if spec.furnishing_style != "none" and spec.wall_mode != "pillars" and spec.building_style != "shop_stall":
        zones = (
            "ground kitchen/living + upper bedroom/study loft"
            if spec.stories == 2
            else f"{spec.furnishing_style} interior"
        )
        lines.append(
            f"- Furnishing: {zones} ({spec.accent_color} bed/rug & potted greenery, doorways/ladders clear)"
        )
    if spec.lighting == "warm" or spec.has_lanterns:
        lines.append("- Lighting: warm lantern & shroomlight accents")
    if spec.stories == 2:
        lines.append(
            f"- Second floor: {spec.primary_wood} deck at y={layout.second_floor_y} with interior ladder access"
        )
    if spec.has_porch:
        lines.append(
            f"- Porch: 2-block front {spec.primary_wood} deck at y=0 with {spec.trim_wood} fence railing and lanterns"
        )
    if spec.wing_style != "none":
        wing_desc = (
            "stepped upper lantern cupola/crown tier"
            if spec.wing_style == "tower_crown"
            else f"attached east-side {spec.wing_style} wing with connecting archway"
        )
        lines.append(f"- Wing / Tier: {wing_desc}")
    if spec.has_balcony:
        lines.append(
            f"- Balcony: 2-block wrap-around {spec.primary_wood} deck at y={layout.balcony_y} "
            f"with {spec.trim_wood} fence railing and upper doorway"
        )
    if spec.has_forge:
        lines.append(
            f"- Forge: campfire hearth, blast furnace, anvil, cauldron, and tall chimney to y={layout.roof_peak_y + 2}"
        )
    elif spec.has_chimney and spec.building_style != "tree_base":
        lines.append(f"- Chimney: {spec.foundation_block} shaft to y={layout.roof_peak_y + 1}")
    if spec.has_props and spec.building_style != "tree_base":
        lines.append(
            "- Props: barrels, storage chest, crafting bench, and counter paneling"
            if spec.building_style == "shop_stall"
            else "- Props: interior/corner chest, barrels, and crafting bench"
        )
    if spec.has_greenery:
        lines.append(
            "- Greenery: potted counter flowers and climbing azalea/oak leaf corners"
            if spec.building_style == "shop_stall"
            else "- Greenery: multi-tier leaf canopy, giant mushrooms/flora, and potted accents"
            if spec.building_style in ("tree_base", "treehouse")
            else "- Greenery: potted window flower boxes and flowering leaf corner bushes"
        )
    if spec.has_ground_pad:
        lines.append("- Ground pad: 1-block blended stone & gravel border around base")
    if spec.snow_roof:
        lines.append("- Snow: snow layer on roof")
    lines.append(
        f"- Schematic bounds: {layout.total_width}x{layout.total_height}x{layout.total_length} (WxHxL)"
    )
    if output_path is not None:
        lines.append(f"- Schematic file: {output_path}")
    return "\n".join(lines)


_COMPOSITIONAL_PRIORITY_KEYWORDS = (
    "bridge",
    "viaduct",
    "aqueduct",
    "windmill",
    "turtle",
    "tortoise",
    "courtyard",
    "colonnade",
    "ruin",
    "ruined",
    "fountain",
    "temple",
    "shrine",
    "pavilion",
    "observatory",
    "pagoda",
    "gazebo",
    "greenhouse",
    "watchtower",
    "guard tower",
    "wizard tower",
    "bell tower",
    "clock tower",
    "cliff",
    "cantilever",
    "lookout",
    "fortress",
    "bastion",
    "citadel",
    "archway",
    "monument",
    "statue",
    "portal",
)

_LEGACY_ARCHETYPE_KEYWORDS = (
    "chicken",
    "treehouse",
    "tree house",
    "tree-house",
    "tree base",
    "tree_base",
    "tree-trunk",
    "tree trunk",
    "trunk of a tree",
    "inside a tree",
    "shaped like a tree",
    "cabin",
    "lodge",
    "cottage",
    "house",
    "hut",
    "shack",
    "chalet",
    "home",
    "bungalow",
    "tavern",
    "inn",
    "stall",
    "market",
    "kiosk",
    "booth",
    "florist",
    "bakery",
    "cafe",
    "manor",
    "mansion",
    "villa",
    "estate",
    "farmhouse",
    "barn",
    "stable",
    "blacksmith",
    "forge",
    "smithy",
    "lighthouse",
    "granary",
    "workshop",
)


def is_compositional_prompt(prompt: str) -> bool:
    """Return True when a prompt should route to the multi-part compositional builder."""
    lower = prompt.lower()

    # Keep explicit legacy archetypes on CabinSpec unless overridden by a strong compositional type
    has_legacy_cabin = any(word in lower for word in ("cabin", "lodge", "cottage", "treehouse", "tree house", "chicken", "lighthouse", "blacksmith"))
    if any(keyword in lower for keyword in _COMPOSITIONAL_PRIORITY_KEYWORDS):
        if not (has_legacy_cabin and any(w in lower for w in ("lighthouse", "treehouse", "chicken", "cabin", "lodge"))):
            return True

    if "sanctuary" in lower and not has_legacy_cabin:
        return True

    if any(keyword in lower for keyword in _LEGACY_ARCHETYPE_KEYWORDS):
        return False

    # Any unfamiliar non-house prompt uses compositional planning instead of cabin fallback
    return True


def _parse_json_object(raw_text: str) -> dict[str, Any]:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if len(lines) >= 3:
            cleaned = "\n".join(lines[1:-1]).strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start == -1 or end <= start:
            raise
        data = json.loads(cleaned[start : end + 1])
    if not isinstance(data, dict):
        raise ValueError("Expected JSON object.")
    return data


def prompt_to_compositional_plan(
    prompt: str,
    api_key: str | None = None,
    model: str | None = None,
    offline: bool = False,
) -> dict[str, Any]:
    """Convert a non-cabin or novel prompt into a compositional multi-part layout plan."""
    resolved_key = (
        ""
        if offline
        else (api_key if api_key is not None else os.getenv("OPENAI_API_KEY", "")).strip()
    )
    if resolved_key:
        try:
            raw_text = call_llm(
                prompt,
                api_key=resolved_key,
                model=model,
                system_prompt=COMPOSITIONAL_SYSTEM_PROMPT,
            )
            plan = _parse_json_object(raw_text)
            if isinstance(plan.get("parts"), list) and plan["parts"]:
                return plan
        except (
            urllib.error.URLError,
            TimeoutError,
            json.JSONDecodeError,
            KeyError,
            IndexError,
            TypeError,
            ValueError,
        ) as exc:
            print(
                f"Warning: Live LLM compositional request failed ({exc}); using offline planner.",
                file=sys.stderr,
            )

    return plan_compositional_offline(prompt)


def prompt_to_spec(
    prompt: str,
    api_key: str | None = None,
    model: str | None = None,
    offline: bool = False,
) -> CabinSpec:
    """Convert a plain-English prompt to a validated CabinSpec.

    Uses live LLM output when an API key is supplied via ``api_key`` or
    ``OPENAI_API_KEY`` (unless ``offline=True``), and falls back to offline
    keyword matching when no key is set or if the live call fails.
    """
    resolved_key = (
        ""
        if offline
        else (api_key if api_key is not None else os.getenv("OPENAI_API_KEY", "")).strip()
    )
    if resolved_key:
        try:
            raw_text = call_llm(prompt, api_key=resolved_key, model=model)
            return parse_llm_json(raw_text)
        except (
            urllib.error.URLError,
            TimeoutError,
            json.JSONDecodeError,
            KeyError,
            IndexError,
            TypeError,
            ValueError,
        ) as exc:
            print(
                f"Warning: Live LLM request failed ({exc}); using offline fallback.",
                file=sys.stderr,
            )

    raw_dict = offline_prompt_to_dict(prompt)
    return CabinSpec.from_dict(raw_dict)


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    default_out = repo_root / "schematics" / "prompt_cabin.schem"

    parser = argparse.ArgumentParser(
        description="Convert a plain-English building prompt into a Build Plan, JSON, and .schem."
    )
    parser.add_argument(
        "--prompt",
        type=str,
        default="Decorated market shop stall with red striped awning, barrels, lanterns, and stone path border",
        help="Plain-English description of the building to generate.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=default_out,
        help=f"Output .schem file path (default: {default_out}).",
    )
    parser.add_argument(
        "--json-only",
        action="store_true",
        help="Print the Build Plan and JSON spec without writing a .schem file.",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help=f"OpenAI model name (defaults to OPENAI_MODEL or {DEFAULT_LLM_MODEL}).",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Force offline keyword mode even if OPENAI_API_KEY is set.",
    )
    parser.add_argument(
        "--compositional",
        action="store_true",
        help="Force routing through the multi-part compositional planner.",
    )
    args = parser.parse_args()

    if args.compositional or is_compositional_prompt(args.prompt):
        plan = prompt_to_compositional_plan(
            args.prompt, model=args.model, offline=args.offline
        )
        blocks, dims, report = build_from_compositional_plan(plan)
        if args.json_only:
            print(format_compositional_build_plan(plan, dims, report))
        else:
            width, height, length = dims
            save_schematic(blocks, width, height, length, args.out)
            print(format_compositional_build_plan(plan, dims, report, output_path=args.out))

        print("\nGenerated Compositional Plan JSON:")
        print(json.dumps(plan, indent=2))
        return

    spec = prompt_to_spec(args.prompt, model=args.model, offline=args.offline)

    if args.json_only:
        layout = CabinLayout(spec=spec)
        print(format_build_plan(spec, layout))
    else:
        layout = generate_schematic_from_spec(spec, args.out)
        print(format_build_plan(spec, layout, output_path=args.out))

    print("\nGenerated CabinSpec JSON:")
    print(json.dumps(spec.to_dict(), indent=2))


if __name__ == "__main__":
    main()
