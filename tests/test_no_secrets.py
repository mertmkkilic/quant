"""Koruma testi: git'e giren dosyalarda gizli anahtar ya da .env olmamalı.

Bu test kırmızıya düşerse commit/push YAPMA; önce ilgili dosyayı repodan çıkar.
"""

import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

# Desenler parçalanarak yazıldı ki bu dosya kendi kendini yakalamasın.
PATTERNS = [
    re.compile("sk-" + "ant-[A-Za-z0-9_-]{10,}"),  # Anthropic
    re.compile("gh" + "[pousr]_[A-Za-z0-9]{20,}"),  # GitHub token
    re.compile("github" + "_pat_[A-Za-z0-9_]{20,}"),  # GitHub ince yetkili token
    re.compile("AK" + "IA[0-9A-Z]{16}"),  # AWS
    re.compile(r"(?i)(api[_-]?key|secret|password)\s*=\s*['\"]?[A-Za-z0-9_\-]{16,}"),
]


def _tracked_files() -> list[Path]:
    try:
        out = subprocess.run(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
            cwd=ROOT, capture_output=True, text=True, check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("git deposu değil")
    return [ROOT / line for line in out.splitlines() if line]


def test_env_file_is_not_tracked():
    names = {p.name for p in _tracked_files()}
    assert ".env" not in names, ".env dosyası git'e eklenmiş! `git rm --cached .env` çalıştır."


def test_no_secret_patterns_in_tracked_files():
    leaks = []
    for path in _tracked_files():
        if path.suffix in {".png", ".jpg", ".pdf", ".lock"} or not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pattern in PATTERNS:
            if pattern.search(text):
                leaks.append(f"{path.relative_to(ROOT)} → {pattern.pattern[:20]}…")
    assert not leaks, "Olası gizli anahtar bulundu:\n" + "\n".join(leaks)


def test_masked_never_reveals_key():
    from quant.keys import masked

    key = "sk-" + "ant-api03-" + "x" * 40 + "AB"
    shown = masked(key)
    assert shown.startswith("sk-ant-") and shown.endswith("AB") and "x" * 5 not in shown
