"""从已检查的一对语料文件建立独立快照。已有语料只核对，不覆盖。"""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory


def fingerprint(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", type=Path, required=True)
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args()
    payloads = {"seed.jsonl": args.pairs.read_bytes(), "seed-sources.json": args.sources.read_bytes()}
    rows = [json.loads(line) for line in payloads["seed.jsonl"].decode("utf-8-sig").splitlines() if line.strip()]
    registry = json.loads(payloads["seed-sources.json"].decode("utf-8-sig"))
    ids = [row["id"] for row in rows]
    if len(ids) != len(set(ids)) or any(not isinstance(i, str) or not i for i in ids):
        raise ValueError("语料编号缺失或重复。")
    for row in rows:
        for version in ("before", "after"):
            excerpt = row[version]
            if not isinstance(excerpt["text"], str) or excerpt["source"] not in registry["sources"]:
                raise ValueError(f"{row['id']} 的来源或正文无效。")
    files = [{"file": name, "sha256": fingerprint(data)} for name, data in payloads.items()]
    dest = args.destination
    if dest.exists():
        old = json.loads((dest / "manifest.json").read_text(encoding="utf-8-sig"))
        expected = {entry["file"]: entry["sha256"] for entry in old["files"]}
        for entry in files:
            name = entry["file"]
            if expected.get(name) != entry["sha256"] or (dest / name).read_bytes() != payloads[name]:
                raise ValueError(f"目标目录里的 {name} 已有不同内容，请另设版本目录。")
    else:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=dest.parent) as stage:
            pending = Path(stage) / "snapshot"
            pending.mkdir()
            for name, data in payloads.items():
                (pending / name).write_bytes(data)
            (pending / "manifest.json").write_text(json.dumps({"files": files}, ensure_ascii=False, indent=2), encoding="utf-8")
            pending.rename(dest)
    print(json.dumps({"samples": len(ids), "verified_files": len(files)}))


if __name__ == "__main__":
    main()
