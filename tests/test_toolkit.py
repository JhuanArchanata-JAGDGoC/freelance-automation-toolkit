import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLEAN_CSV = ROOT / "src" / "clean_csv.py"
CLEAN_LOG = ROOT / "src" / "clean_log.py"


class ToolkitTests(unittest.TestCase):
    def test_clean_csv_removes_duplicates_and_whitespace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            inp = tmp_path / "dirty.csv"
            out = tmp_path / "clean.csv"
            inp.write_text(
                "name,role\n"
                "  Budi ,  Dev \n"
                "Budi,Dev\n"
                "   ,   \n"
                "Sari,QA\n",
                encoding="utf-8",
            )

            proc = subprocess.run(
                [sys.executable, str(CLEAN_CSV), str(inp), str(out)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with out.open("r", encoding="utf-8", newline="") as f:
                rows = list(csv.reader(f))
            self.assertEqual(rows, [["name", "role"], ["Budi", "Dev"], ["Sari", "QA"]])

    def test_clean_log_deduplicates_and_extracts_ips(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            inp = tmp_path / "dirty.log"
            out = tmp_path / "clean.log"
            inp.write_text(
                "  2026-12-26 [INFO] src=192.168.1.10\n"
                "\n"
                "2026-12-26 [INFO] src=192.168.1.10\n"
                "2026-12-26 [ALERT] src=10.0.0.99 dst=999.999.999.999\n",
                encoding="utf-8",
            )

            proc = subprocess.run(
                [sys.executable, str(CLEAN_LOG), str(inp), str(out), "--ips"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(
                out.read_text(encoding="utf-8").splitlines(),
                [
                    "2026-12-26 [INFO] src=192.168.1.10",
                    "2026-12-26 [ALERT] src=10.0.0.99 dst=999.999.999.999",
                ],
            )
            ip_file = tmp_path / "clean_ips.txt"
            self.assertEqual(
                ip_file.read_text(encoding="utf-8").splitlines(),
                ["192.168.1.10", "10.0.0.99"],
            )



    def test_bundle_report_creates_manifest_and_sha256(self) -> None:
        import json
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sample = tmp_path / "events.log"
            sample.write_text("2026-12-26 src=10.0.0.5\n", encoding="utf-8")
            out_dir = tmp_path / "out"

            proc = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "src" / "bundle_report.py"),
                    "--label",
                    "ci-check",
                    "--out-dir",
                    str(out_dir),
                    str(sample),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["artifact_count"], 1)
            self.assertEqual(len(manifest["artifacts"][0]["sha256"]), 64)
            self.assertTrue((out_dir / "HANDOVER.md").exists())


if __name__ == "__main__":
    unittest.main()
