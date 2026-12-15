import json
from pathlib import Path

from atelier.server import app


def schema():
    return json.dumps(app.openapi(), sort_keys=True, ensure_ascii=False, indent=2) + "\n"


if __name__ == "__main__":
    Path("openapi.json").write_text(schema())
