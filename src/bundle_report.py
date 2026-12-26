import csv
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

IPV4_RE = re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\b")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def inspect_artifact(path: Path) -> dict:
    stat = path.stat()
    info = {
        "file": str(path).replace("\\", "/"),
        "bytes": stat.st_size,
        "sha256": sha256_file(path),
    }

    suffix = path.suffix.lower()
    if suffix == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
        non_empty = [r for r in rows if any(c.strip() for c in r)]
        unique_keys = {tuple(c.strip() for c in r) for r in non_empty[1:]} if len(non_empty) > 1 else set()
        info.update({
            "type": "csv",
            "rows_total": len(rows),
            "rows_non_empty": len(non_empty),
            "unique_data_rows": len(unique_keys),
        })
    elif suffix in {".log", ".txt"}:
        lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
        unique_lines = {ln.strip() for ln in lines if ln.strip()}
        ips = sorted({ip for ln in lines for ip in IPV4_RE.findall(ln)})
        info.update({
            "type": "log_or_text",
            "lines_total": len(lines),
            "unique_non_empty_lines": len(unique_lines),
            "unique_ipv4_count": len(ips),
            "sample_ipv4": ips[:10],
        })
    else:
        info["type"] = "binary_or_other"

    return info


def build_bundle(artifacts: list[Path], label: str = "ops-handover") -> dict:
    items = []
    for p in artifacts:
        if not p.exists():
            raise FileNotFoundError(f"Artifact tidak ditemukan: {p}")
        items.append(inspect_artifact(p))

    return {
        "bundle_label": label,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "artifact_count": len(items),
        "artifacts": items,
    }


def render_markdown(bundle: dict) -> str:
    lines = [
        f"# Engineering Handover Manifest — `{bundle['bundle_label']}`",
        "",
        f"- Generated (UTC): `{bundle['generated_at_utc']}`",
        f"- Artifacts: `{bundle['artifact_count']}`",
        "",
        "| File | Type | Size (B) | SHA-256 (prefix) | Summary |",
        "| --- | --- | ---: | --- | --- |",
    ]
    for item in bundle["artifacts"]:
        if item["type"] == "csv":
            summary = f"rows={item['rows_total']}, uniq_data={item['unique_data_rows']}"
        elif item["type"] == "log_or_text":
            summary = f"lines={item['lines_total']}, uniq_ip={item['unique_ipv4_count']}"
        else:
            summary = "-"
        lines.append(
            f"| `{item['file']}` | {item['type']} | {item['bytes']} | `{item['sha256'][:12]}` | {summary} |"
        )
    return "\n".join(lines) + "\n"


def main() -> None:
    args = sys.argv[1:]
    label = "ops-handover"
    out_dir = Path("examples/handover")
    files: list[str] = []

    i = 0
    while i < len(args):
        if args[i] == "--label" and i + 1 < len(args):
            label = args[i + 1]
            i += 2
        elif args[i] == "--out-dir" and i + 1 < len(args):
            out_dir = Path(args[i + 1])
            i += 2
        else:
            files.append(args[i])
            i += 1

    if not files:
        print("Penggunaan: python src/bundle_report.py [--label nama] [--out-dir folder] <file1> [file2 ...]")
        sys.exit(1)

    bundle = build_bundle([Path(f) for f in files], label=label)
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest_json = out_dir / "manifest.json"
    manifest_md = out_dir / "HANDOVER.md"
    manifest_json.write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")
    manifest_md.write_text(render_markdown(bundle), encoding="utf-8")
    print(f"Manifest dibuat di '{manifest_json}' dan '{manifest_md}'.")


if __name__ == "__main__":
    main()
