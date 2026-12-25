"""Build the manual installation archive from the integration directory."""

import json
import os
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parents[1]
component = root / "custom_components" / "safe_switches"
version = json.loads((component / "manifest.json").read_text())["version"]
tag = os.environ.get("GITHUB_REF", "")
if tag.startswith("refs/tags/") and tag != f"refs/tags/v{version}":
    raise SystemExit("Tag and manifest disagree")
archive = root / f"safe-switches-{version}.zip"
with ZipFile(archive, "w", ZIP_DEFLATED) as output:
    for path in sorted(component.rglob("*")):
        if path.suffix in {".js", ".json", ".png", ".py", ".yaml"} and path.is_file():
            output.write(path, path.relative_to(root))
    output.write(root / "LICENSE", "LICENSE")
print(archive)
