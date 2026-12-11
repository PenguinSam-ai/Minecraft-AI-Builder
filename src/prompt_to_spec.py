"""Starter prompt-to-JSON module with an LLM system prompt and offline test mode."""

import argparse
import json
from pathlib import Path
import re
from typing import Any

try:
    from build_spec import (
        CABIN_JSON_SCHEMA,
        CabinSpec,
        VALID_FOUNDATIONS,
        VALID_ROOF_STYLES,
        VALID_WINDOW_STYLES,
        VALID_WOODS,
    )
    from v1_cabin import generate_schematic_from_spec
except ImportError:
    from src.build_spec import (
        CABIN_JSON_SCHEMA,
        CabinSpec,
        VALID_FOUNDATIONS,
        VALID_ROOF_STYLES,
        VALID_WINDOW_STYLES,
        VALID_WOODS,
    )
    from src.v1_cabin import generate_schematic_from_spec

SYSTEM_PROMPT = f"""You convert plain-English Minecraft building descriptions into a single JSON object.

Rules:
1. Reply with ONLY valid JSON (no markdown code fences, no extra text or explanations).
2. Use only the allowed keys and valid options listed below.
3. For any detail the user does not specify, use the default value.
4. Keep "width" and "length" as odd integers between 7 and 21.

Allowed values:
- roof_style: {", ".join(VALID_ROOF_STYLES)}
- primary_wood: {", ".join(VALID_WOODS)}
- trim_wood: {", ".join(VALID_WOODS)}
- foundation_block: {", ".join(VALID_FOUNDATIONS)}
- window_style: {", ".join(VALID_WINDOW_STYLES)}

JSON Schema:
{json.dumps(CABIN_JSON_SCHEMA, indent=2)}
"""


def parse_llm_json(raw_text: str) -> CabinSpec:
    """Parse raw LLM text into a validated CabinSpec (strips accidental fences)."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    data = json.loads(cleaned)
    return CabinSpec.from_dict(data)


def offline_prompt_to_dict(prompt: str) -> dict[str, Any]:
    """Simple keyword-based translator so you can test prompts offline without an API key."""
    text = prompt.lower()
    spec_data = CabinSpec().to_dict()

    # Footprint size keywords
    if "small" in text or "7x7" in text:
        spec_data["width"] = 7
        spec_data["length"] = 7
    elif "large" in text or "big" in text or "11x11" in text:
        spec_data["width"] = 11
        spec_data["length"] = 11

    if "tall" in text or "high ceiling" in text:
        spec_data["wall_height"] = 4

    # Check explicit "<wood> trim" first, then strip it so it doesn't override primary_wood
    trim_wood: str | None = None
    text_for_primary = text
    for label, wood_id in (
        ("dark oak", "dark_oak"),
        ("spruce", "spruce"),
        ("birch", "birch"),
        ("oak", "oak"),
    ):
        trim_phrase = f"{label} trim"
        if trim_phrase in text:
            trim_wood = wood_id
            text_for_primary = text_for_primary.replace(trim_phrase, "")
            break

    # Primary wood choice (check "dark oak" before "oak")
    for label, wood_id in (
        ("dark oak", "dark_oak"),
        ("spruce", "spruce"),
        ("birch", "birch"),
        ("oak", "oak"),
    ):
        if label in text_for_primary:
            spec_data["primary_wood"] = wood_id
            break

    spec_data["trim_wood"] = trim_wood or spec_data["primary_wood"]

    # Foundation materials
    if "deepslate" in text:
        spec_data["foundation_block"] = "deepslate_bricks"
    elif "mossy" in text:
        spec_data["foundation_block"] = "mossy_cobblestone"
    elif "stone brick" in text:
        spec_data["foundation_block"] = "stone_bricks"

    # Roof, windows, chimney, and snow
    if "flat roof" in text or "flat-roof" in text:
        spec_data["roof_style"] = "flat_roof"

    if "open window" in text or "no glass" in text:
        spec_data["window_style"] = "open"
    elif "simple window" in text or "no shutter" in text:
        spec_data["window_style"] = "simple_panes"

    if "chimney" in text or "fireplace" in text:
        spec_data["has_chimney"] = True

    if "snow" in text or "snowy" in text or "winter" in text:
        spec_data["snow_roof"] = True

    return spec_data


def prompt_to_spec(prompt: str, api_key: str | None = None) -> CabinSpec:
    """Convert a plain-English prompt to a validated CabinSpec.

    Currently runs in offline keyword mode when no api_key is provided.
    Later, an LLM call using SYSTEM_PROMPT + parse_llm_json() will plug in here.
    """
    if api_key:
        raise NotImplementedError(
            "Live LLM API calls are not wired up yet. Omit --api-key to use offline mode."
        )
    raw_dict = offline_prompt_to_dict(prompt)
    return CabinSpec.from_dict(raw_dict)


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    default_out = repo_root / "schematics" / "prompt_cabin.schem"

    parser = argparse.ArgumentParser(
        description="Convert a plain-English cabin prompt into JSON and a .schem file."
    )
    parser.add_argument(
        "--prompt",
        type=str,
        default="Cozy oak cabin with dark oak trim, stone brick foundation, a chimney, and snow on the roof",
        help="Plain-English description of the cabin to build.",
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
        help="Only print the generated JSON spec without writing a .schem file.",
    )
    args = parser.parse_args()

    spec = prompt_to_spec(args.prompt)
    print("Generated CabinSpec JSON:")
    print(json.dumps(spec.to_dict(), indent=2))

    if not args.json_only:
        layout = generate_schematic_from_spec(spec, args.out)
        print(
            f"\nCreated schematic: {args.out} "
            f"({layout.total_width}x{layout.total_height}x{layout.total_length})"
        )


if __name__ == "__main__":
    main()
