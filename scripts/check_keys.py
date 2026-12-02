"""API anahtarlarının çalıştığını doğrular. Anahtarları ekrana yazmaz; ücretli bir model çağrısı yapmaz.

Kullanım:
    uv run python scripts/check_keys.py
"""

from __future__ import annotations

import json
import sys
import urllib.parse
import urllib.request

import os

from quant.keys import get_secret, masked


def check_anthropic() -> bool:
    try:
        import anthropic

        key = get_secret("ANTHROPIC_API_KEY")
        client = anthropic.Anthropic(api_key=key)
        models = [m.id for m in client.models.list(limit=20)]  # model listesi ücretsizdir
        print(f"✓ Anthropic ({masked(key)}): bağlantı tamam, erişilebilen model sayısı {len(models)}")
        return True
    except Exception as exc:  # anahtar hatalı, bakiye yok, ağ sorunu...
        print(f"✗ Anthropic: {type(exc).__name__}: {exc}")
        return False


def check_fred() -> bool:
    try:
        key = get_secret("FRED_API_KEY")
        query = urllib.parse.urlencode({
            "series_id": "DGS10", "api_key": key, "file_type": "json", "sort_order": "desc", "limit": 1,
        })
        with urllib.request.urlopen(f"https://api.stlouisfed.org/fred/series/observations?{query}", timeout=20) as r:
            obs = json.load(r)["observations"][0]
        print(f"✓ FRED ({masked(key)}): bağlantı tamam, ABD 10 yıllık tahvil faizi {obs['date']}: %{obs['value']}")
        return True
    except Exception as exc:
        message = str(exc)
        key = os.environ.get("FRED_API_KEY")
        if key:
            message = message.replace(key, "***")  # hata mesajındaki URL anahtarı içerebilir
        print(f"✗ FRED: {type(exc).__name__}: {message}")
        return False


def main() -> int:
    ok = [check_anthropic(), check_fred()]
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(main())
