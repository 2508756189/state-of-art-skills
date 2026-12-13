#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "1.3"
REPO_URL = "https://github.com/2508756189/state-of-art-skills"
GROK_PLUGIN_VERSION = "0.3.0"
# SPDX ids this marketplace will actually publish. Anything else stays in the
# file registry (market/index.json) and is left out of .grok-plugin/.
PUBLISHABLE_LICENSES = {
    "0BSD",
    "Apache-2.0",
    "BSD-2-Clause",
    "BSD-3-Clause",
    "CC-BY-4.0",
    "CC-BY-SA-4.0",
    "CC0-1.0",
    "ISC",
    "MIT",
    "Unlicense",
}
# English copy for generated plugin manifests. Category ids still come from
# market/categories.json; unknown ids fall back to that file's own text.
GROK_CATEGORY_COPY = {
    "engineering": {
        "title": "Engineering",
        "description": "Code development, review, testing, and engineering workflow skills.",
        "marketplaceCategory": "development",
    },
    "product": {
        "title": "Product",
        "description": "PRDs, acceptance criteria, research, and product discovery skills.",
        "marketplaceCategory": "productivity",
    },
    "design": {
        "title": "Design",
        "description": "Interface design, diagrams, and frontend taste skills.",
        "marketplaceCategory": "design",
    },
    "knowledge": {
        "title": "Knowledge",
        "description": "Documentation, presentation, and knowledge-capture skills.",
        "marketplaceCategory": "knowledge",
    },
    "workflow": {
        "title": "Workflow",
        "description": "Cross-agent workflow and collaboration skills.",
        "marketplaceCategory": "workflow",
    },
    "grok": {
        "title": "Grok",
        "description": "Original skills for the xAI Grok API and for authoring Grok Build skills.",
        "marketplaceCategory": "development",
    },
}
EXCLUSION_NOTES = {
    "anbeime-agent-team": "No LICENSE file and no SPDX license in frontmatter. Upstream is not identified.",
    "anbeime-content-research-writer": "No LICENSE file and no SPDX license in frontmatter. Upstream is not identified.",
    "anbeime-frontend-design": "Frontmatter says the terms are in LICENSE.txt, but that file is not in the skill directory.",
    "anbeime-multi-agent-meeting": "No LICENSE file and no SPDX license in frontmatter. Upstream is not identified.",
    "anbeime-pptx-generator": "No LICENSE file and no SPDX license in frontmatter. Upstream is not identified.",
    "anbeime-product-manager-toolkit": "No LICENSE file and no SPDX license in frontmatter. Upstream is not identified.",
    "anbeime-web-design-analyzer": "No LICENSE file and no SPDX license in frontmatter. Upstream is not identified.",
    "compound": "The skill says it is inspired by everyinc/compound-engineering-plugin and is not a vendored copy, but the file itself grants no license.",
    "ecc": "The skill says it is inspired by affaan-m/ecc and is not a vendored copy, but the file itself grants no license.",
    "headroom": "The skill says it is inspired by chopratejas/headroom and is not a vendored copy, but the file itself grants no license.",
    "markitdown": "The skill says it is inspired by microsoft/markitdown and does not vendor that project, but the file itself grants no license.",
}
CATALOG_MAX_STRING = 120
CATALOG_MAX_SKILLS = 50
SECRET_PATTERNS = [
    re.compile(r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_.-]{10,}"),
    re.compile(r"ctp_[A-Za-z0-9_.-]{10,}"),
    re.compile(r"(?i)(api[_-]?key|token|cookie|secret)\s*[:=]\s*[A-Za-z0-9_.-]{12,}"),
]
BINARY_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".zip"}
EXCLUDED_DIRECTORY_NAMES = {
    ".git",
    ".in_use",
    ".venv",
    "__pycache__",
    "backups",
    "node_modules",
    "venv",
}
EXCLUDED_FILE_NAMES = {".DS_Store", "Thumbs.db"}
EXCLUDED_FILE_SUFFIXES = {".7z", ".bak", ".log", ".pyc", ".pyo", ".tmp", ".zip"}
ALLOWED_FRONTMATTER_KEYS = {"name", "description", "license", "allowed-tools", "metadata"}


class MarketError(RuntimeError):
    pass


def is_placeholder_secret(value: str) -> bool:
    lowered = value.lower()
    return (
        "process.env." in value
        or "os.environ" in value
        or "your_" in lowered
        or "example" in lowered
        or "placeholder" in lowered
        or value.startswith("<")
    )


def parse_frontmatter(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---", text, re.S)
    if not match:
        raise MarketError(f"{path} missing YAML frontmatter")
    data: dict[str, Any] = {}
    current_key: str | None = None
    block_styles: dict[str, str] = {}
    for raw_line in match.group(1).splitlines():
        if current_key in block_styles and (not raw_line.strip() or raw_line.startswith("  ")):
            data[current_key].append(raw_line[2:] if raw_line.startswith("  ") else "")
            continue
        if not raw_line.strip():
            continue
        if raw_line.startswith("  ") and current_key:
            data.setdefault(current_key, [])
            if isinstance(data[current_key], list):
                data[current_key].append(raw_line.strip().lstrip("- "))
            continue
        if ":" not in raw_line:
            continue
        key, value = raw_line.split(":", 1)
        current_key = key.strip()
        value = value.strip()
        if value in {"|", "|-", "|+", ">", ">-", ">+"}:
            block_styles[current_key] = value
            data[current_key] = []
        elif value == "[]":
            data[current_key] = []
        elif value:
            data[current_key] = value.strip('"').strip("'")
        else:
            data[current_key] = []
    for key, style in block_styles.items():
        lines = data[key]
        if style[0] == ">":
            folded = ""
            for index, line in enumerate(lines):
                folded += line
                if index < len(lines) - 1:
                    following = lines[index + 1]
                    if line and following and not line.startswith(" ") and not following.startswith(" "):
                        folded += " "
                    elif line or not following:
                        folded += "\n"
            value = folded
        else:
            value = "\n".join(lines)
        if style.endswith("+"):
            data[key] = value + ("\n" if lines else "")
        elif style.endswith("-"):
            data[key] = value.rstrip("\n")
        else:
            data[key] = value.rstrip("\n") + ("\n" if value.strip("\n") else "")
    if not data.get("name") or not data.get("description"):
        raise MarketError(f"{path} frontmatter must include name and description")
    unexpected = sorted(set(data) - ALLOWED_FRONTMATTER_KEYS)
    if unexpected:
        raise MarketError(f"{path} frontmatter has unsupported keys: {', '.join(unexpected)}")
    return data


def skill_markdown_body(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\n.*?\n---\n?", text, re.S)
    body = text[match.end():] if match else text
    return body.replace("\r\n", "\n").replace("\r", "\n").lstrip()


def load_categories(root: Path) -> dict[str, Any]:
    path = root / "market" / "categories.json"
    if not path.exists():
        return {"categories": [], "skills": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def should_package_path(path: Path, skill_dir: Path) -> bool:
    relative = path.relative_to(skill_dir)
    if any(part in EXCLUDED_DIRECTORY_NAMES for part in relative.parts[:-1]):
        return False
    if path.name in EXCLUDED_FILE_NAMES or path.suffix.lower() in EXCLUDED_FILE_SUFFIXES:
        return False
    if path.name == ".env" or (path.name.startswith(".env.") and path.name != ".env.example"):
        return False
    if path.name.endswith(".local.md"):
        return False
    return True


def skill_runtime_files(skill_dir: Path) -> list[Path]:
    return [
        path
        for path in sorted(skill_dir.rglob("*"))
        if path.is_file() and should_package_path(path, skill_dir)
    ]


def scan_for_secrets(skill_dir: Path) -> None:
    for path in skill_runtime_files(skill_dir):
        if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".webp"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for line in text.splitlines():
            for pattern in SECRET_PATTERNS:
                match = pattern.search(line)
                if match and not is_placeholder_secret(line[match.start() :].strip()):
                    raise MarketError(f"{path} contains secret-like content")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def archive_file_bytes(path: Path) -> bytes:
    data = path.read_bytes()
    if path.suffix.lower() in BINARY_SUFFIXES or b"\0" in data:
        return data
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return data
    return text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")


def zip_matches(archive: Path, expected: dict[str, bytes]) -> bool:
    if not archive.is_file():
        return False
    try:
        with zipfile.ZipFile(archive) as zf:
            names = [info.filename for info in zf.infolist() if not info.is_dir()]
            if sorted(names) != sorted(expected):
                return False
            return all(zf.read(name) == expected[name] for name in expected)
    except zipfile.BadZipFile:
        return False


def zip_skill(base_dir: Path, skill_dir: Path, dist_dir: Path) -> tuple[Path, str, int]:
    # Entry names are relative to base_dir. Standard archives use the skills/
    # parent (entries: <id>/...) so install scripts extracting into the parent
    # of ~/.../skills/<id> land correctly; TeleAgent archives use the skill
    # directory itself (entries: SKILL.md at the archive root).
    archive = dist_dir / f"{skill_dir.name}.zip"
    expected = expected_zip_contents(base_dir, skill_dir)
    # Keep a bit-identical archive when its files already match. Deflate output
    # is not stable across Python builds, and rewriting would churn checksums.
    if zip_matches(archive, expected):
        return archive, sha256_file(archive), archive.stat().st_size
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in skill_runtime_files(skill_dir):
            info = zipfile.ZipInfo(str(path.relative_to(base_dir)).replace("\\", "/"))
            info.date_time = (2026, 1, 1, 0, 0, 0)
            info.create_system = 0
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, archive_file_bytes(path))
    return archive, sha256_file(archive), archive.stat().st_size


def expected_zip_contents(base_dir: Path, skill_dir: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(base_dir)).replace("\\", "/"): archive_file_bytes(path)
        for path in skill_runtime_files(skill_dir)
    }


def validate_archive_entry(
    root: Path,
    skill_id: str,
    entry: Any,
    base_dir: Path,
    skill_dir: Path,
    label: str,
) -> None:
    archive = entry if isinstance(entry, dict) else {}
    archive_path = root / str(archive.get("path") or "")
    if not archive_path.exists():
        raise MarketError(f"{skill_id} {label} not found: {archive_path}")
    checksum = str(archive.get("sha256") or "")
    size = int(archive.get("size") or 0)
    if checksum != sha256_file(archive_path):
        raise MarketError(f"{skill_id} {label} checksum is stale")
    if size != archive_path.stat().st_size:
        raise MarketError(f"{skill_id} {label} size is stale")

    expected = expected_zip_contents(base_dir, skill_dir)
    with zipfile.ZipFile(archive_path) as zf:
        actual_names = sorted(info.filename for info in zf.infolist() if not info.is_dir())
        if actual_names != sorted(expected):
            raise MarketError(f"{skill_id} {label} contents are stale")
        for name, expected_bytes in expected.items():
            if zf.read(name) != expected_bytes:
                raise MarketError(f"{skill_id} {label} file is stale: {name}")


def validate_existing_artifacts(root: Path) -> None:
    registry_path = root / "market" / "index.json"
    if not registry_path.exists():
        raise MarketError(f"registry not found: {registry_path}")
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    for item in registry.get("skills", []):
        if not isinstance(item, dict):
            raise MarketError("registry contains a non-object skill item")
        skill_id = str(item.get("id") or "")
        skill_dir = root / "skills" / skill_id
        if not skill_dir.exists():
            raise MarketError(f"registry skill {skill_id!r} has no source directory")
        validate_archive_entry(
            root,
            skill_id,
            item.get("archive"),
            base_dir=skill_dir.parent,
            skill_dir=skill_dir,
            label="archive",
        )
        validate_archive_entry(
            root,
            skill_id,
            item.get("teleagentArchive"),
            base_dir=skill_dir,
            skill_dir=skill_dir,
            label="teleagent archive",
        )

        detail = item.get("detail") if isinstance(item.get("detail"), dict) else {}
        markdown_path = str(detail.get("markdownPath") or "")
        if markdown_path:
            detail_path = root / "market" / markdown_path
            if not detail_path.exists():
                raise MarketError(f"{skill_id} detail markdown not found: {detail_path}")
            expected_detail = skill_markdown_body(skill_dir / "SKILL.md")
            if detail_path.read_text(encoding="utf-8") != expected_detail:
                raise MarketError(f"{skill_id} detail markdown is stale")


def default_install_targets(skill_id: str, runtime: list[str], license_value: str) -> dict[str, str]:
    targets: dict[str, str] = {}
    if "codex" in runtime or "portable" in runtime:
        targets["codex"] = f"~/.codex/skills/{skill_id}"
    if "claude" in runtime or "portable" in runtime:
        targets["claude"] = f"~/.claude/skills/{skill_id}"
    if "portable" in runtime:
        targets["portable"] = f"~/.agents/skills/{skill_id}"
    # Grok Build reads ~/.grok/skills. Only skills with an explicit SPDX license
    # get that path; the others stay out of the Grok install surface.
    if license_is_publishable(license_value) and ("grok" in runtime or "portable" in runtime):
        targets["grok"] = f"~/.grok/skills/{skill_id}"
    return targets


def normalize_list(value: Any, fallback: list[str]) -> list[str]:
    if isinstance(value, list):
        return [str(item) for item in value]
    if isinstance(value, str):
        return [part.strip() for part in value.split(",") if part.strip()]
    return fallback


def build_detail(skill_id: str, meta: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    detail = override.get("detail") if isinstance(override.get("detail"), dict) else {}
    return {
        "displayName": str(detail.get("displayName") or meta.get("name") or skill_id),
        "summary": str(detail.get("summary") or meta.get("description") or ""),
        "useCases": normalize_list(detail.get("useCases"), []),
        "capabilities": normalize_list(detail.get("capabilities"), []),
        "requirements": normalize_list(detail.get("requirements"), []),
        "permissions": normalize_list(detail.get("permissions"), []),
        "markdownPath": f"details/{skill_id}.md",
    }


def build_market(root: Path, write: bool) -> dict[str, Any]:
    skills_root = root / "skills"
    if not skills_root.exists():
        raise MarketError(f"skills directory not found: {skills_root}")

    config = load_categories(root)
    overrides = config.get("skills", {}) if isinstance(config.get("skills"), dict) else {}
    categories = config.get("categories", []) if isinstance(config.get("categories"), list) else []
    category_ids = {str(item.get("id")) for item in categories if isinstance(item, dict)}

    dist_dir = root / "dist" / "skills"
    teleagent_dist_dir = root / "dist" / "teleagent"
    detail_dir = root / "market" / "details"
    if write:
        dist_dir.mkdir(parents=True, exist_ok=True)
        teleagent_dist_dir.mkdir(parents=True, exist_ok=True)
        detail_dir.mkdir(parents=True, exist_ok=True)

    seen_names: dict[str, Path] = {}
    items: list[dict[str, Any]] = []
    for skill_dir in sorted(path for path in skills_root.iterdir() if path.is_dir()):
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.exists():
            raise MarketError(f"{skill_dir} missing SKILL.md")
        meta = parse_frontmatter(skill_md)
        name = str(meta["name"])
        if name in seen_names:
            raise MarketError(f"Duplicate skill name: {name} in {skill_md} and {seen_names[name]}")
        seen_names[name] = skill_md
        scan_for_secrets(skill_dir)

        override = overrides.get(skill_dir.name, {})
        if not isinstance(override, dict):
            override = {}
        runtime = normalize_list(override.get("runtime"), ["portable"])
        category = str(override.get("category") or "workflow")
        if category_ids and category not in category_ids:
            raise MarketError(f"{skill_dir.name} category {category!r} not declared in categories.json")
        tags = normalize_list(override.get("tags"), [])
        risk_level = str(override.get("riskLevel") or "low")
        source = str(override.get("source") or meta.get("source") or REPO_URL)
        version = str(override.get("version") or meta.get("version") or "0.1.0")
        license_value = str(override.get("license") or meta.get("license") or "review-required")
        detail = build_detail(skill_dir.name, meta, override)

        archive_path: Path | None = None
        checksum = ""
        size = 0
        teleagent_archive_path: Path | None = None
        teleagent_checksum = ""
        teleagent_size = 0
        if write:
            archive_path, checksum, size = zip_skill(skills_root, skill_dir, dist_dir)
            teleagent_archive_path, teleagent_checksum, teleagent_size = zip_skill(
                skill_dir, skill_dir, teleagent_dist_dir
            )
            (detail_dir / f"{skill_dir.name}.md").write_text(
                skill_markdown_body(skill_md),
                encoding="utf-8",
            )

        item = {
            "id": skill_dir.name,
            "name": name,
            "description": str(meta["description"]),
            "category": category,
            "tags": tags,
            "runtime": runtime,
            "installTargets": default_install_targets(skill_dir.name, runtime, license_value),
            "version": version,
            "license": license_value,
            "source": source,
            "riskLevel": risk_level,
            "path": f"skills/{skill_dir.name}",
            "detail": detail,
            "archive": {
                "path": str(archive_path.relative_to(root)).replace("\\", "/") if archive_path else f"dist/skills/{skill_dir.name}.zip",
                "sha256": checksum,
                "size": size,
            },
            "teleagentArchive": {
                "path": str(teleagent_archive_path.relative_to(root)).replace("\\", "/") if teleagent_archive_path else f"dist/teleagent/{skill_dir.name}.zip",
                "sha256": teleagent_checksum,
                "size": teleagent_size,
            },
        }
        items.append(item)

    registry = {
        "schemaVersion": SCHEMA_VERSION,
        "generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "repository": REPO_URL,
        "categories": categories,
        "skills": items,
    }
    if write:
        market_dir = root / "market"
        market_dir.mkdir(parents=True, exist_ok=True)
        (market_dir / "index.json").write_text(
            json.dumps(registry, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        sync_generated_files(root, grok_marketplace_files(root, registry))
    return registry


def plugin_name_for_category(category_id: str) -> str:
    return f"state-of-art-{category_id}"


def license_is_publishable(license_value: str) -> bool:
    return license_value in PUBLISHABLE_LICENSES


def exclusion_reason(skill_id: str, license_value: str) -> str:
    note = EXCLUSION_NOTES.get(skill_id)
    if note:
        return note
    accepted = ", ".join(sorted(PUBLISHABLE_LICENSES))
    return (
        f"Registry license {license_value!r} is not an explicit redistributable "
        f"SPDX id accepted for the Grok marketplace ({accepted})."
    )


def catalog_clean(text: str) -> str:
    # Same truncation as xai-org/plugin-marketplace scripts/plugin_catalog.py,
    # so plugin-index.json matches what their generator would record for skills.
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if len(cleaned) > CATALOG_MAX_STRING:
        cleaned = cleaned[: CATALOG_MAX_STRING - 1].rstrip() + "\u2026"
    return cleaned


def catalog_frontmatter(path: Path) -> dict[str, str]:
    """Frontmatter reader aligned with plugin_catalog.parse_frontmatter."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")[: 64 * 1024]
    except OSError:
        return {}
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    fields: dict[str, str] = {}
    index = 1
    while index < len(lines):
        line = lines[index]
        if line.strip() in {"---", "..."}:
            break
        match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not match:
            index += 1
            continue
        key, value = match.group(1), match.group(2).strip()
        if re.match(r"^[|>][+-]?$", value):
            block: list[str] = []
            index += 1
            while index < len(lines) and (lines[index].startswith((" ", "\t")) or not lines[index].strip()):
                if lines[index].strip():
                    block.append(lines[index].strip())
                index += 1
            value = " ".join(block)
        else:
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            index += 1
        fields[key] = value
    return fields


def catalog_skill_items(skill_dirs: list[Path]) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    for skill_dir in sorted(skill_dirs, key=lambda path: path.name):
        frontmatter = catalog_frontmatter(skill_dir / "SKILL.md")
        item = {"name": catalog_clean(frontmatter.get("name") or skill_dir.name)}
        description = catalog_clean(frontmatter.get("description", ""))
        if description:
            item["description"] = description
        items.append(item)
    items.sort(key=lambda item: item["name"])
    if len(items) > CATALOG_MAX_SKILLS:
        raise MarketError(
            f"plugin skill catalog would hide skills past {CATALOG_MAX_SKILLS}; split the category"
        )
    return items


def category_copy(category_id: str, categories: list[dict[str, Any]]) -> dict[str, str]:
    preset = GROK_CATEGORY_COPY.get(category_id)
    if preset:
        return preset
    declared = next((item for item in categories if item.get("id") == category_id), {})
    title = str(declared.get("name") or category_id)
    description = str(declared.get("description") or title)
    return {"title": title, "description": description, "marketplaceCategory": category_id}


def json_bytes(payload: Any) -> bytes:
    return (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def markdown_table(headers: list[str], rows: list[list[str]]) -> str:
    def cell(value: str) -> str:
        return value.replace("|", "\\|").replace("\n", " ")

    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(cell(value) for value in row) + " |")
    return "\n".join(lines)


def render_attributions(root: Path, registry: dict[str, Any], published: dict[str, list[dict[str, Any]]]) -> str:
    plugin_by_skill = {
        item["id"]: plugin_name for plugin_name, items in published.items() for item in items
    }
    published_rows: list[list[str]] = []
    held_rows: list[list[str]] = []
    for item in registry["skills"]:
        skill_id = str(item["id"])
        license_value = str(item.get("license") or "")
        source = str(item.get("source") or "")
        if skill_id in plugin_by_skill:
            published_rows.append([skill_id, license_value, source, plugin_by_skill[skill_id]])
        else:
            held_rows.append([skill_id, license_value, source, exclusion_reason(skill_id, license_value)])
    cc_by_sa = [
        item for item in registry["skills"] if item.get("license") == "CC-BY-SA-4.0" and item["id"] in plugin_by_skill
    ]
    attribution_blocks = []
    for item in cc_by_sa:
        attribution_blocks.append(
            "\n".join(
                [
                    f"### {item['id']}",
                    "",
                    f"- Skill: `{item['id']}`",
                    f"- License: {item['license']} (Attribution-ShareAlike). Adaptations of this skill stay under the same license.",
                    f"- Source: {item['source']}",
                    "- The MIT license on original files in this repository does not relicense this skill.",
                    "- Keep the skill's LICENSE file and SOURCE.md with any copy.",
                    "",
                ]
            )
        )
    share_alike = "\n".join(attribution_blocks) if attribution_blocks else "_None in the published set._\n"
    missing_license_file = []
    for items in published.values():
        for item in items:
            skill_dir = root / "skills" / str(item["id"])
            if not any(skill_dir.glob("LICENSE*")):
                missing_license_file.append(str(item["id"]))
    if missing_license_file:
        missing_note = (
            "These published skills declare a SPDX license in frontmatter or in `market/categories.json` "
            "but do not ship a separate LICENSE file in the skill directory: "
            + ", ".join(f"`{skill_id}`" for skill_id in sorted(missing_license_file))
            + ".\n"
        )
    else:
        missing_note = "Every published skill directory includes a LICENSE file.\n"
    body = f"""# Attributions

Generated by `scripts/build_market.py`. Do not edit by hand; run the build script and commit the result.

`LICENSE` is MIT and covers original work in this repository: the build scripts, the Grok review script, marketplace tooling, and skills written for this repo (see the Grok skills below). Every other skill keeps the license named here and in its own `LICENSE` file when one is present.

The Grok Build marketplace (`.grok-plugin/marketplace.json` and `plugins/`) publishes a skill only when its registry license is an explicit SPDX id this repository accepts for redistribution: {", ".join(sorted(PUBLISHABLE_LICENSES))}.

Skills that fail that test stay in `skills/` and `market/index.json` so existing registry installs keep working. They are not copied into `plugins/` and `grok plugin install` will not ship them.

## Published in the Grok marketplace

{markdown_table(["Skill", "License", "Source", "Plugin"], published_rows)}

## Held out of the Grok marketplace

{markdown_table(["Skill", "Registry license", "Source", "Why it is excluded"], held_rows)}

## Required attribution

{share_alike}
## License file gaps

{missing_note}
"""
    return body


def grok_marketplace_files(root: Path, registry: dict[str, Any]) -> dict[str, bytes]:
    categories = registry.get("categories") if isinstance(registry.get("categories"), list) else []
    grouped: dict[str, list[dict[str, Any]]] = {}
    for item in registry.get("skills", []):
        if not isinstance(item, dict):
            continue
        if not license_is_publishable(str(item.get("license") or "")):
            continue
        category_id = str(item.get("category") or "workflow")
        grouped.setdefault(category_id, []).append(item)

    files: dict[str, bytes] = {}
    plugins_index: list[dict[str, Any]] = []
    index_plugins: dict[str, dict[str, Any]] = {}
    published: dict[str, list[dict[str, Any]]] = {}

    for category_id in sorted(grouped):
        items = sorted(grouped[category_id], key=lambda item: str(item["id"]))
        plugin_name = plugin_name_for_category(category_id)
        published[plugin_name] = items
        copy = category_copy(category_id, categories)
        skill_dirs = [root / "skills" / str(item["id"]) for item in items]
        licenses = sorted({str(item.get("license") or "") for item in items})
        license_expression = " AND ".join(licenses)
        manifest = {
            "name": plugin_name,
            "version": GROK_PLUGIN_VERSION,
            "description": copy["description"],
            "author": {"name": "2508756189"},
            "homepage": REPO_URL,
            "repository": REPO_URL,
            "license": license_expression,
            "keywords": ["agent-skills", "grok-build", category_id],
        }
        manifest_bytes = json_bytes(manifest)
        plugin_root = f"plugins/{plugin_name}"
        files[f"{plugin_root}/plugin.json"] = manifest_bytes
        # Grok reads plugin.json at the plugin root. The official catalog
        # generator reads .grok-plugin/plugin.json, .cursor-plugin/plugin.json,
        # then .claude-plugin/plugin.json, and does not read the root file.
        files[f"{plugin_root}/.grok-plugin/plugin.json"] = manifest_bytes
        skill_lines = "\n".join(f"- `{item['id']}` ({item.get('license')})" for item in items)
        readme = (
            f"# {plugin_name}\n\n"
            f"{copy['description']}\n\n"
            "Generated by `scripts/build_market.py`. Skill files in `skills/` are copies of "
            "`../../skills/<id>` so Grok can load them without a path that escapes this plugin.\n\n"
            "Install:\n\n"
            "```bash\n"
            "grok plugin marketplace add 2508756189/state-of-art-skills\n"
            f"grok plugin install {plugin_name} --trust\n"
            "```\n\n"
            f"Combined SPDX expression: `{license_expression}`. Per-skill terms are in the marketplace `ATTRIBUTIONS.md`.\n\n"
            "Skills:\n\n"
            f"{skill_lines}\n"
        )
        files[f"{plugin_root}/README.md"] = readme.encode("utf-8")
        for item, skill_dir in zip(items, skill_dirs):
            for relative, data in (
                (path.relative_to(skill_dir).as_posix(), archive_file_bytes(path))
                for path in skill_runtime_files(skill_dir)
            ):
                files[f"{plugin_root}/skills/{item['id']}/{relative}"] = data
        plugins_index.append(
            {
                "name": plugin_name,
                "description": copy["description"],
                "category": copy["marketplaceCategory"],
                "version": GROK_PLUGIN_VERSION,
                "author": {"name": "2508756189"},
                "homepage": REPO_URL,
                "keywords": ["agent-skills", "grok-build", category_id],
                "source": {"type": "local", "path": f"./{plugin_root}"},
            }
        )
        index_plugins[plugin_name] = {
            "version": GROK_PLUGIN_VERSION,
            "components": {"skills": catalog_skill_items(skill_dirs)},
        }

    marketplace = {
        "name": "state-of-art-skills",
        "description": "Reviewed agent skills for Grok Build, grouped by category. Per-skill licenses are in ATTRIBUTIONS.md.",
        "owner": {"name": "2508756189"},
        "plugins": plugins_index,
    }
    plugin_index = {
        "version": 1,
        "plugins": {name: index_plugins[name] for name in sorted(index_plugins)},
    }
    files[".grok-plugin/marketplace.json"] = json_bytes(marketplace)
    files[".grok-plugin/plugin-index.json"] = json_bytes(plugin_index)
    files["ATTRIBUTIONS.md"] = render_attributions(root, registry, published).encode("utf-8")
    files["plugins/README.md"] = (
        "# Generated Grok Build plugins\n\n"
        "This directory is generated by `scripts/build_market.py` from `skills/`.\n"
        "Grok loads each plugin from its own `skills/<id>/` tree and rejects component paths that escape the plugin root, so these are file copies, not symlinks.\n"
        "Edit skills under `skills/`, then rerun the build script.\n"
        "Skills whose license is not an accepted SPDX id are omitted here; see `ATTRIBUTIONS.md`.\n"
    ).encode("utf-8")
    return files


def managed_generated_files(root: Path) -> set[str]:
    found: set[str] = set()
    for relative_root in (root / "plugins", root / ".grok-plugin"):
        if not relative_root.exists():
            continue
        for path in relative_root.rglob("*"):
            if path.is_file():
                found.add(path.relative_to(root).as_posix())
    attributions = root / "ATTRIBUTIONS.md"
    if attributions.is_file():
        found.add("ATTRIBUTIONS.md")
    return found


def sync_generated_files(root: Path, expected: dict[str, bytes]) -> None:
    for relative, data in sorted(expected.items()):
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.is_file() or path.read_bytes() != data:
            path.write_bytes(data)
    expected_names = set(expected)
    for relative in sorted(managed_generated_files(root) - expected_names):
        (root / relative).unlink()
    for relative_root in (root / "plugins", root / ".grok-plugin"):
        if not relative_root.exists():
            continue
        for path in sorted(relative_root.rglob("*"), reverse=True):
            if path.is_dir() and not any(path.iterdir()):
                path.rmdir()


def validate_grok_marketplace(root: Path, registry: dict[str, Any]) -> None:
    expected = grok_marketplace_files(root, registry)
    problems: list[str] = []
    for relative, data in sorted(expected.items()):
        path = root / relative
        if not path.is_file():
            problems.append(f"missing {relative}")
        elif path.read_bytes() != data:
            problems.append(f"stale {relative}")
    extras = sorted(managed_generated_files(root) - set(expected))
    problems.extend(f"unexpected {relative}" for relative in extras)
    if problems:
        preview = "; ".join(problems[:12])
        extra = f" (+{len(problems) - 12} more)" if len(problems) > 12 else ""
        raise MarketError(f"Grok marketplace output is stale: {preview}{extra}")


def validate_registry_metadata(root: Path, registry: dict[str, Any]) -> None:
    disk_path = root / "market" / "index.json"
    if not disk_path.exists():
        raise MarketError(f"registry not found: {disk_path}")
    disk = json.loads(disk_path.read_text(encoding="utf-8"))
    if disk.get("schemaVersion") != registry.get("schemaVersion"):
        raise MarketError("market/index.json schemaVersion is stale; run scripts/build_market.py")
    if disk.get("repository") != registry.get("repository"):
        raise MarketError("market/index.json repository is stale; run scripts/build_market.py")
    if disk.get("categories") != registry.get("categories"):
        raise MarketError("market/index.json categories are stale; run scripts/build_market.py")
    disk_skills = {str(item.get("id")): item for item in disk.get("skills", []) if isinstance(item, dict)}
    fresh_skills = {str(item.get("id")): item for item in registry.get("skills", []) if isinstance(item, dict)}
    if set(disk_skills) != set(fresh_skills):
        raise MarketError("market/index.json skill ids are stale; run scripts/build_market.py")
    comparable = (
        "name",
        "description",
        "category",
        "tags",
        "runtime",
        "installTargets",
        "version",
        "license",
        "source",
        "riskLevel",
        "path",
        "detail",
    )
    for skill_id, fresh in fresh_skills.items():
        current = disk_skills[skill_id]
        for key in comparable:
            if current.get(key) != fresh.get(key):
                raise MarketError(f"{skill_id} field {key} is stale; run scripts/build_market.py")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build and validate the skill market registry and Grok plugin marketplace.")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate only; do not write market/index.json, zip files, or Grok marketplace files.",
    )
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        registry = build_market(root, write=not args.check)
        if args.check:
            validate_existing_artifacts(root)
            validate_registry_metadata(root, registry)
            validate_grok_marketplace(root, registry)
    except MarketError as exc:
        print(f"market validation failed: {exc}", file=sys.stderr)
        return 1
    published = sum(1 for item in registry["skills"] if license_is_publishable(str(item.get("license") or "")))
    print(json.dumps({"skills": len(registry["skills"]), "grokPluginsSkills": published, "write": not args.check}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
