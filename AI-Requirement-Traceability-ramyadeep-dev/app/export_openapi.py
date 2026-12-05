"""Export a reproducible OpenAPI JSON snapshot without connecting to PostgreSQL."""

import json
import argparse
from pathlib import Path

from .main import app


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="Replace the generated OpenAPI snapshot.")
    args = parser.parse_args()
    output = Path(__file__).resolve().parents[1] / "openapi.json"
    if output.exists() and not args.force:
        raise FileExistsError(f"Refusing to overwrite existing OpenAPI document: {output}")
    document = app.openapi()
    document["servers"] = [{"url": "http://127.0.0.1:8001", "description": "Local development"}]
    output.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
