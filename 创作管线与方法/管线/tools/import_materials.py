"""把指定的 UTF-8 Markdown 归档为原件及可读副本，对已有归档核对版本。"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"(?P<head>!?\[[^\]\n]*\]\()(?P<target><[^>\n]+>|[^)\n]+)(?P<tail>\))")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_new(path: Path, data: bytes) -> None:
    if path.exists():
        if path.read_bytes() != data:
            raise FileExistsError(f"Refusing to overwrite different content: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(data)


def relocate_links(text: str, source_file: Path, mapping: dict[Path, Path] | None = None) -> str:
    """Resolve inline file links against their original document; leave URLs/anchors alone."""
    mapping = mapping or {}

    def replace(match: re.Match[str]) -> str:
        target = match["target"].strip().removeprefix("<").removesuffix(">")
        if target.startswith("#") or re.match(r"^[A-Za-z][A-Za-z0-9+.-]*://", target):
            return match.group(0)
        # The imported documents use plain inline destinations, with no optional titles.
        path_part, sep, fragment = target.partition("#")
        path = Path(path_part)
        absolute = path.resolve() if path.is_absolute() else (source_file.parent / path).resolve()
        if absolute not in mapping:
            return match.group(0)
        resolved = mapping[absolute].name
        return match["head"] + "<" + resolved + (sep + fragment if sep else "") + ">" + match["tail"]

    return LINK.sub(replace, text)


def archive(source: Path, destination: Path, names: list[str]) -> dict:
    raw = destination / "raw"
    readable = destination / "readable"
    source = source.resolve()
    if any(Path(name).name != name or Path(name).suffix.lower() != ".md" for name in names):
        raise ValueError("只接受来源目录中的 Markdown 文件名。")
    if not names or len(names) != len(set(names)):
        raise ValueError("文件清单必须非空且不重复。")
    files = [source / name for name in names]
    # Read all sources before making changes, so a missing input cannot yield a partial inventory.
    payloads = {path: path.read_bytes() for path in files}
    manifest_path = destination / "manifest.json"
    old = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else None
    if old:
        expected = {item["name"]: item["source_sha256"] for item in old["files"]}
        for path, data in payloads.items():
            if expected.get(path.name) != digest(data):
                raise ValueError("Source has changed; create a new dated import instead of replacing history: " + str(path))
    mapping = {path.resolve(): readable / path.name for path in files}
    entries = []
    for path, data in payloads.items():
        snapshot = raw / path.name
        copy = readable / path.name
        transformed = ("<!-- 历史阅读副本：只重定位链接；不作为现行调度或模板。原字节见 ../raw/，哈希见 ../manifest.json。 -->\n\n" + relocate_links(data.decode("utf-8-sig"), path, mapping)).encode("utf-8")
        write_new(snapshot, data)
        write_new(copy, transformed)
        entries.append({"name": path.name, "source": path.name, "bytes": len(data), "source_sha256": digest(data), "raw": str(snapshot.relative_to(destination)), "raw_sha256": digest(snapshot.read_bytes()), "readable": str(copy.relative_to(destination)), "readable_sha256": digest(copy.read_bytes())})
    manifest = old or {"schema_version": 1, "imported_at": datetime.now(timezone(timedelta(hours=8))).isoformat(), "purpose": "历史原字节归档与链接重定位；不表示输入已冻结或剧本已生成", "files": entries}
    if old and old["files"] != entries:
        raise ValueError("Archive manifest or readable copy differs from original import")
    write_new(manifest_path, (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    if any(path.read_bytes() != payloads[path] for path in files):
        raise RuntimeError("Source changed during import; inspect before using snapshot")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("names", nargs="+", help="本次有权归档的 Markdown 文件名")
    args = parser.parse_args()
    result = archive(args.source, args.destination, args.names)
    print(json.dumps({"files": len(result["files"]), "raw_hashes_match": all(x["source_sha256"] == x["raw_sha256"] for x in result["files"])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
