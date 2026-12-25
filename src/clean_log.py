import re
import sys
from pathlib import Path

IP_PATTERN = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")


def is_valid_ipv4(ip: str) -> bool:
    parts = ip.split(".")
    return len(parts) == 4 and all(0 <= int(p) <= 255 for p in parts)


def clean_log(input_path: str, output_path: str, extract_ips: bool = False) -> None:
    inp = Path(input_path)
    out = Path(output_path)
    if not inp.exists():
        print(f"Error: file '{inp}' tidak ditemukan.")
        sys.exit(1)

    lines = inp.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    if not lines:
        print("File log kosong.")
        return

    seen = set()
    cleaned_lines = []
    ips = []
    seen_ips = set()

    for line in lines:
        stripped = line.strip()
        if not stripped or stripped not in seen:
            if stripped:
                seen.add(stripped)
                cleaned_lines.append(stripped)

        for candidate in IP_PATTERN.findall(line):
            if is_valid_ipv4(candidate) and candidate not in seen_ips:
                seen_ips.add(candidate)
                ips.append(candidate)

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(cleaned_lines) + ("\n" if cleaned_lines else ""), encoding="utf-8")

    if extract_ips:
        ip_out = out.with_name(f"{out.stem}_ips.txt")
        ip_out.write_text("\n".join(ips) + ("\n" if ips else ""), encoding="utf-8")
        print(f"Selesai! {len(lines)} baris -> {len(cleaned_lines)} baris di '{out}', {len(ips)} IP unik di '{ip_out}'.")
    else:
        print(f"Selesai! {len(lines)} baris -> {len(cleaned_lines)} baris di '{out}'.")


if __name__ == "__main__":
    args = sys.argv[1:]
    extract = "--ips" in args
    pos = [a for a in args if a != "--ips"]
    if len(pos) != 2:
        print("Penggunaan: python src/clean_log.py <input.log> <output.log> [--ips]")
        sys.exit(1)
    clean_log(pos[0], pos[1], extract_ips=extract)
