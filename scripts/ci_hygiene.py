#!/usr/bin/env python3
"""Repository hygiene checks for AetherChat.

Runs with the Python standard library only. It verifies that:
  * required top-level files exist and no nested Git repositories remain;
  * no secrets, local environment files or build artefacts are present;
  * every text file is UTF-8 (no BOM) with LF line endings;
  * no credential-shaped values are present in repository content.

Exit code is 0 when everything passes, 1 otherwise.
"""

from __future__ import annotations

import base64
import binascii
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {
    ".git",
    "node_modules",
    ".next",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    "dist",
    "build",
    "coverage",
    ".turbo",
    ".vercel",
}

REQUIRED_PATHS = [
    "README.md",
    "LICENSE",
    ".gitignore",
    ".gitattributes",
    "scripts/ci_hygiene.py",
    ".github/workflows/ci.yml",
    "backend/app/main.py",
    "backend/app/routes/chat.py",
    "backend/app/services/gemini.py",
    "backend/app/schemas/chat.py",
    "backend/requirements.txt",
    "backend/requirements-dev.txt",
    "backend/.env.example",
    "backend/pytest.ini",
    "backend/vercel.json",
    "frontend/package.json",
    "frontend/package-lock.json",
    "frontend/app/page.tsx",
    "frontend/components/ChatBox.tsx",
]

FORBIDDEN_NAMES = {
    ".env",
    ".env.local",
    ".env.development",
    ".env.development.local",
    ".env.production",
    ".env.production.local",
    ".env.test",
    ".env.test.local",
    ".dev.vars",
    ".DS_Store",
    "Thumbs.db",
}
FORBIDDEN_SUFFIXES = (".pyc", ".pyo", ".log", ".tsbuildinfo")
FORBIDDEN_DIR_NAMES = {
    "node_modules",
    ".next",
    "__pycache__",
    ".venv",
    "venv",
    ".pytest_cache",
    ".ruff_cache",
    "coverage",
    ".turbo",
    ".vercel",
}

# Credential shapes. Placeholder-looking matches are ignored.
SECRET_PATTERNS = [
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b")),
    ("Groq API key", re.compile(r"\bgsk_[A-Za-z0-9]{20,}\b")),
    ("OpenAI-style API key", re.compile(r"\bsk-[A-Za-z0-9_-]{24,}\b")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Private key block", re.compile(r"BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY")),
    (
        "Postgres URL with password",
        re.compile(r"\bpostgres(?:ql)?://[^\s\"'<>]+:[^\s\"'<>@]+@[^\s\"'<>]+"),
    ),
]
PLACEHOLDER_RE = re.compile(
    r"(?i)replace|placeholder|change[_-]?me|your[_-]|example|dummy|sample|todo|localhost|127\.0\.0\.1|user:pass|some-long-random|gsk_your|real_secret|not-real|notreal|fake|redacted|test:test|test-key"
)

# Assignment-shaped secrets: key = long opaque value (not placeholders).
ASSIGNMENT_RE = re.compile(
    r"""(?ix)
    ^\s*(?:export\s+)?(?P<key>[A-Za-z0-9_.-]*(?:secret|password|passwd|api[_-]?key|access[_-]?token|auth[_-]?token)[A-Za-z0-9_.-]*)
    \s*[:=]\s*
    ["']?(?P<value>[A-Za-z0-9+/=_.:@-]{28,})["']?\s*$
    """
)


def is_binary(data: bytes) -> bool:
    return b"\x00" in data[:8192]


def is_placeholder_base64(value: str) -> bool:
    """Return True when a base64 value decodes to an obvious placeholder."""
    try:
        padded = value + "=" * (-len(value) % 4)
        decoded = base64.b64decode(padded, validate=True).decode("utf-8", errors="strict")
    except (binascii.Error, ValueError, UnicodeDecodeError):
        return False
    return bool(PLACEHOLDER_RE.search(decoded))


def iter_files() -> list[Path]:
    files: list[Path] = []
    for path in ROOT.rglob("*"):
        rel_parts = path.relative_to(ROOT).parts
        if any(part in SKIP_DIRS for part in rel_parts):
            continue
        if path.is_file() or path.is_symlink():
            files.append(path)
    return sorted(files)


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []

    # 1. Required paths.
    for rel in REQUIRED_PATHS:
        if not (ROOT / rel).is_file():
            errors.append(f"missing required file: {rel}")

    # 2. Nested Git repositories and forbidden artefacts.
    for path in ROOT.rglob("*"):
        rel_parts = path.relative_to(ROOT).parts
        if rel_parts and rel_parts[0] == ".git":
            continue
        if ".git" in rel_parts:
            errors.append(f"nested Git repository: {'/'.join(rel_parts)}")
            continue
        if any(part in FORBIDDEN_DIR_NAMES for part in rel_parts[:-1]):
            errors.append(f"build/dependency directory present: {'/'.join(rel_parts)}")
            continue
        if path.is_dir():
            continue
        name = path.name
        rel = "/".join(rel_parts)
        if name in FORBIDDEN_NAMES:
            errors.append(f"forbidden local file: {rel}")
        if name.endswith(FORBIDDEN_SUFFIXES):
            errors.append(f"forbidden build artefact: {rel}")

    # 3. Text encoding, line endings and credential shapes.
    text_files = 0
    for path in iter_files():
        rel_parts = path.relative_to(ROOT).parts
        if any(part in FORBIDDEN_DIR_NAMES for part in rel_parts[:-1]):
            continue
        rel = "/".join(rel_parts)
        try:
            data = path.read_bytes()
        except OSError as exc:
            errors.append(f"cannot read {rel}: {exc}")
            continue
        if not data or is_binary(data):
            continue
        text_files += 1

        if data.startswith(b"\xef\xbb\xbf"):
            errors.append(f"UTF-8 BOM found: {rel}")
        if data.startswith((b"\xff\xfe", b"\xfe\xff")):
            errors.append(f"UTF-16 BOM found: {rel}")
            continue
        if b"\r" in data:
            errors.append(f"CR/CRLF line ending found: {rel}")
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            errors.append(f"file is not valid UTF-8: {rel}")
            continue

        if rel.startswith("scripts/ci_hygiene.py"):
            continue  # this file contains the patterns themselves
        for lineno, line in enumerate(text.splitlines(), start=1):
            stripped = line.strip()
            if not stripped or PLACEHOLDER_RE.search(line):
                continue
            for label, pattern in SECRET_PATTERNS:
                if pattern.search(line):
                    errors.append(f"possible {label} in {rel}:{lineno}")
            match = ASSIGNMENT_RE.match(line)
            if match and match.group("value"):
                key = match.group("key")
                value = match.group("value")
                if (
                    not PLACEHOLDER_RE.search(value)
                    and not is_placeholder_base64(value)
                    and "{{" not in value
                    and not value.startswith("http")
                ):
                    errors.append(f"credential-shaped value assigned to '{key}' in {rel}:{lineno}")

    # 4. Summary.
    for warning in warnings:
        print(f"WARN: {warning}")
    for error in errors:
        print(f"ERROR: {error}")
    print(
        f"Checked {text_files} text files: "
        f"{len(errors)} error(s), {len(warnings)} warning(s)."
    )
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
