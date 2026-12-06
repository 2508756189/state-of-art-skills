#!/usr/bin/env python3
"""Review skill packages with the xAI Responses API.

Reads XAI_API_KEY from the environment. Never writes a report unless the API
returns structured JSON. market/grok-review/EXAMPLE.json is a hand-written
shape example and is not a model result.

The HTTP call is POST https://api.x.ai/v1/responses with model grok-4.7 and
text.format json_schema, which is the Responses API structured-output shape
documented at https://docs.x.ai/developers/model-capabilities/text/structured-outputs.
store is false so the skill text is not kept for later retrieval.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable


API_URL = "https://api.x.ai/v1/responses"
DEFAULT_MODEL = "grok-4.7"
MAX_SKILL_CHARS = 24000
EXAMPLE_NAME = "EXAMPLE.json"

REVIEW_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "riskLevel": {"type": "string", "enum": ["low", "medium", "high"]},
        "riskReasons": {"type": "array", "items": {"type": "string"}},
        "externalNetwork": {"type": "boolean"},
        "commandExecution": {"type": "boolean"},
        "fileWrite": {"type": "boolean"},
        "licenseIssues": {"type": "array", "items": {"type": "string"}},
        "attributionMissing": {"type": "boolean"},
        "summaryEn": {"type": "string"},
        "summaryZh": {"type": "string"},
        "useCases": {"type": "array", "items": {"type": "string"}},
        "capabilities": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "riskLevel",
        "riskReasons",
        "externalNetwork",
        "commandExecution",
        "fileWrite",
        "licenseIssues",
        "attributionMissing",
        "summaryEn",
        "summaryZh",
        "useCases",
        "capabilities",
    ],
}


class ReviewError(RuntimeError):
    pass


def post_responses(api_key: str, payload: dict[str, Any], timeout: float = 120) -> dict[str, Any]:
    request = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise ReviewError(f"xAI API HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise ReviewError(f"xAI API request failed: {exc.reason}") from exc
    try:
        body = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ReviewError("xAI API returned non-JSON") from exc
    if not isinstance(body, dict):
        raise ReviewError("xAI API returned a non-object JSON body")
    return body


def extract_output_text(body: dict[str, Any]) -> str:
    status = body.get("status")
    if status not in {None, "completed"}:
        raise ReviewError(f"response status is {status!r}, not completed")
    chunks: list[str] = []
    for item in body.get("output") or []:
        if not isinstance(item, dict) or item.get("type") != "message":
            continue
        for part in item.get("content") or []:
            if isinstance(part, dict) and part.get("type") == "output_text" and isinstance(part.get("text"), str):
                chunks.append(part["text"])
    if chunks:
        return "".join(chunks)
    fallback = body.get("output_text")
    if isinstance(fallback, str) and fallback.strip():
        return fallback
    raise ReviewError("response did not include output text")


def _is_string_list(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def parse_review(text: str) -> dict[str, Any]:
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ReviewError("model output was not JSON") from exc
    if not isinstance(payload, dict):
        raise ReviewError("model output was not a JSON object")
    extra = set(payload) - set(REVIEW_SCHEMA["required"])
    missing = [key for key in REVIEW_SCHEMA["required"] if key not in payload]
    if missing or extra:
        raise ReviewError(f"model output fields mismatch; missing={missing} extra={sorted(extra)}")
    if payload["riskLevel"] not in {"low", "medium", "high"}:
        raise ReviewError("riskLevel is not low, medium, or high")
    bool_fields = ("externalNetwork", "commandExecution", "fileWrite", "attributionMissing")
    for key in bool_fields:
        if not isinstance(payload[key], bool):
            raise ReviewError(f"{key} is not a boolean")
    for key in ("riskReasons", "licenseIssues", "useCases", "capabilities"):
        if not _is_string_list(payload[key]):
            raise ReviewError(f"{key} is not a list of strings")
    for key in ("summaryEn", "summaryZh"):
        if not isinstance(payload[key], str) or not payload[key].strip():
            raise ReviewError(f"{key} is empty")
    return payload


def build_request(model: str, skill_id: str, prompt: str) -> dict[str, Any]:
    return {
        "model": model,
        "store": False,
        "instructions": (
            "You review agent-skill packages for a public marketplace. "
            "Judge risk, missing license or attribution, and write a short bilingual summary. "
            "Use only the skill text you are given. Do not invent an upstream license. "
            "Return JSON matching the schema and nothing else."
        ),
        "input": prompt,
        "text": {
            "format": {
                "type": "json_schema",
                "name": "skill_review",
                "strict": True,
                "schema": REVIEW_SCHEMA,
            }
        },
    }


def skill_prompt(skill_id: str, stated_license: str, source: str, license_files: list[str], file_names: list[str], skill_text: str) -> str:
    clipped = skill_text
    note = ""
    if len(clipped) > MAX_SKILL_CHARS:
        clipped = clipped[:MAX_SKILL_CHARS]
        note = f"\nSKILL.md was truncated to {MAX_SKILL_CHARS} characters.\n"
    files = "\n".join(f"- {name}" for name in file_names[:200])
    licenses = ", ".join(license_files) if license_files else "(none)"
    return (
        f"Skill id: {skill_id}\n"
        f"Registry license: {stated_license or '(unset)'}\n"
        f"Registry source: {source or '(unset)'}\n"
        f"LICENSE files in the skill directory: {licenses}\n"
        f"Files:\n{files}\n"
        f"{note}\n"
        "Review the SKILL.md body. Flag external network calls, shell or code execution, and file writes. "
        "Flag a missing license when the registry license is review-required, empty, or points at a LICENSE file that is not listed. "
        "For CC-BY-SA, attributionMissing is true when the text does not name the upstream author or source. "
        "summaryEn and summaryZh must describe the same skill, one in English and one in Chinese.\n\n"
        "SKILL.md:\n"
        f"{clipped}\n"
    )


def load_registry(root: Path) -> dict[str, dict[str, Any]]:
    path = root / "market" / "index.json"
    if not path.exists():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    skills = payload.get("skills") if isinstance(payload, dict) else None
    if not isinstance(skills, list):
        return {}
    return {str(item.get("id")): item for item in skills if isinstance(item, dict) and item.get("id")}


def review_skill(
    skill_dir: Path,
    registry_item: dict[str, Any],
    *,
    api_key: str,
    model: str,
    post: Callable[[str, dict[str, Any]], dict[str, Any]],
) -> dict[str, Any]:
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        raise ReviewError(f"{skill_dir} has no SKILL.md")
    text = skill_md.read_text(encoding="utf-8")
    license_files = sorted(path.name for path in skill_dir.glob("LICENSE*"))
    file_names = sorted(
        path.relative_to(skill_dir).as_posix()
        for path in skill_dir.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    )
    stated = str(registry_item.get("license") or "")
    source = str(registry_item.get("source") or "")
    prompt = skill_prompt(skill_dir.name, stated, source, license_files, file_names, text)
    body = post(api_key, build_request(model, skill_dir.name, prompt))
    review = parse_review(extract_output_text(body))
    response_id = body.get("id") if isinstance(body.get("id"), str) else ""
    return {
        "example": False,
        "source": "xai-responses-api",
        "notice": "Generated by scripts/grok_review.py from an xAI Responses API call. Not the hand-written EXAMPLE.json.",
        "api": API_URL,
        "model": model,
        "responseId": response_id,
        "skillId": skill_dir.name,
        "statedLicense": stated,
        "upstream": source,
        "review": review,
    }


def write_summary(output_dir: Path, reports: list[dict[str, Any]], model: str) -> None:
    rows = []
    for report in reports:
        review = report["review"]
        summary = review["summaryEn"].replace("|", "\\|").replace("\n", " ")
        rows.append(f"| `{report['skillId']}` | {review['riskLevel']} | {summary} |")
    table = "\n".join(rows)
    text = (
        "# Grok skill review\n\n"
        "Generated by `scripts/grok_review.py` from the xAI Responses API. "
        "This file is not `EXAMPLE.json`, which is a hand-written shape sample.\n\n"
        f"- API: `{API_URL}`\n"
        f"- Model: `{model}`\n"
        "- `store` was false on each request.\n\n"
        "| Skill | Risk | Summary (en) |\n"
        "| --- | --- | --- |\n"
        f"{table}\n"
    )
    (output_dir / "SUMMARY.md").write_text(text, encoding="utf-8")


def iter_skill_dirs(root: Path, only: list[str] | None) -> list[Path]:
    skills_root = root / "skills"
    if not skills_root.is_dir():
        raise ReviewError(f"skills directory not found: {skills_root}")
    if only:
        dirs = []
        for skill_id in only:
            path = skills_root / skill_id
            if not path.is_dir():
                raise ReviewError(f"unknown skill: {skill_id}")
            dirs.append(path)
        return dirs
    return sorted(path for path in skills_root.iterdir() if path.is_dir() and (path / "SKILL.md").is_file())


def run_reviews(
    root: Path,
    output_dir: Path,
    skill_ids: list[str] | None,
    *,
    api_key: str,
    model: str,
    post: Callable[[str, dict[str, Any]], dict[str, Any]],
) -> list[dict[str, Any]]:
    registry = load_registry(root)
    output_dir.mkdir(parents=True, exist_ok=True)
    reports: list[dict[str, Any]] = []
    for skill_dir in iter_skill_dirs(root, skill_ids):
        report = review_skill(
            skill_dir,
            registry.get(skill_dir.name, {}),
            api_key=api_key,
            model=model,
            post=post,
        )
        destination = output_dir / f"{skill_dir.name}.json"
        if destination.name == EXAMPLE_NAME:
            raise ReviewError("refusing to overwrite EXAMPLE.json")
        destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        reports.append(report)
    write_summary(output_dir, reports, model)
    return reports


def main(argv: list[str] | None = None, post: Callable[[str, dict[str, Any]], dict[str, Any]] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Review skills with the xAI Responses API. Requires XAI_API_KEY.")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, default=None, help="Report directory. Default: <root>/market/grok-review")
    parser.add_argument("--skill", action="append", dest="skills", help="Review one skill id. Repeatable. Default: every skills/*/SKILL.md")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    args = parser.parse_args(argv)
    api_key = os.environ.get("XAI_API_KEY", "").strip()
    if not api_key:
        print(
            "XAI_API_KEY is not set. No review was requested and no report was written. "
            "market/grok-review/EXAMPLE.json is a hand-written example of the JSON shape, not a model result. "
            "Export XAI_API_KEY and rerun scripts/grok_review.py to generate the real report.",
            file=sys.stderr,
        )
        return 2
    root = args.root.resolve()
    output_dir = args.output.resolve() if args.output else root / "market" / "grok-review"
    transport = post or post_responses
    try:
        reports = run_reviews(root, output_dir, args.skills, api_key=api_key, model=args.model, post=transport)
    except ReviewError as exc:
        print(f"grok review failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"reviewed": len(reports), "output": str(output_dir)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
