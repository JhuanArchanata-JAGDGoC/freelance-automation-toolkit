import csv
import sys
from pathlib import Path


def clean_csv(input_path: str, output_path: str) -> None:
    inp = Path(input_path)
    out = Path(output_path)
    if not inp.exists():
        print(f"Error: file '{inp}' tidak ditemukan.")
        sys.exit(1)

    with inp.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))

    if not rows:
        print("File CSV kosong.")
        return

    seen = set()
    cleaned = []
    for i, row in enumerate(rows):
        trimmed = [cell.strip() for cell in row]
        if not any(trimmed):
            continue
        key = tuple(trimmed)
        if i == 0 or key not in seen:
            seen.add(key)
            cleaned.append(trimmed)

    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerows(cleaned)

    print(f"Selesai! {len(rows)} baris -> {len(cleaned)} baris bersih di '{out}'.")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Penggunaan: python src/clean_csv.py <input.csv> <output.csv>")
        sys.exit(1)
    clean_csv(sys.argv[1], sys.argv[2])
