"""Copy the installed Mold product release to Wall without rebuilding its frontend."""

import json
import os
import re
import tempfile


MOLD_CONFIG_PATH = "/usr/share/cloudstack-management/webapp/config.json"
WALL_RELEASE_PATH = "/usr/share/ablestack/ablestack-wall/grafana/public/ablestack-release.json"
# Keep this contract aligned with Wall Footer/wallRelease.ts.
VERSION_PATTERN = re.compile(r"(?:[vV]\d+\.\d+\.\d+(?:-[A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)*)?|[vV]\d+\.\d+-\d+\.\d+\.\d+)", re.ASCII)


def write_wall_release(source_path=MOLD_CONFIG_PATH, target_path=WALL_RELEASE_PATH):
    """Validate before writing; atomic replacement leaves the existing file intact on failure."""
    with open(source_path, encoding="utf-8") as source:
        config = json.load(source)
    version = config.get("buildVersion") if isinstance(config, dict) else None
    if not isinstance(version, str) or not VERSION_PATTERN.fullmatch(version):
        raise ValueError("Mold config.json buildVersion is missing or invalid")

    temporary_path = None
    try:
        # Same-directory temporary file keeps replacement atomic on the installed filesystem.
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=os.path.dirname(target_path),
            prefix=".ablestack-release-", suffix=".tmp", delete=False
        ) as target:
            temporary_path = target.name
            json.dump({"version": version}, target, ensure_ascii=True, indent=2)
            target.write("\n")
            target.flush()
            os.fchmod(target.fileno(), 0o644)
            os.fsync(target.fileno())
        os.replace(temporary_path, target_path)
        temporary_path = None
    finally:
        if temporary_path is not None:
            os.unlink(temporary_path)
    return version
