import argparse
import hashlib
import json
from pathlib import Path
from datetime import datetime

WATCH_FOLDER = Path("watch_folder")
BASELINE_FILE = Path("baseline.json")
REPORTS_FOLDER = Path("reports")
REPORT_FILE = REPORTS_FOLDER / "integrity_report.txt"


def calculate_sha256(file_path):
    sha256_hash = hashlib.sha256()

    with open(file_path, "rb") as file:
        for block in iter(lambda: file.read(4096), b""):
            sha256_hash.update(block)

    return sha256_hash.hexdigest()


def get_file_hashes():
    file_hashes = {}

    if not WATCH_FOLDER.exists():
        WATCH_FOLDER.mkdir()

    for file_path in WATCH_FOLDER.rglob("*"):
        if file_path.is_file():
            file_hashes[str(file_path)] = calculate_sha256(file_path)

    return file_hashes


def create_baseline():
    file_hashes = get_file_hashes()

    with open(BASELINE_FILE, "w", encoding="utf-8") as baseline:
        json.dump(file_hashes, baseline, indent=4)

    print(f"Baseline created successfully: {BASELINE_FILE}")
    print(f"Files monitored: {len(file_hashes)}")


def load_baseline():
    if not BASELINE_FILE.exists():
        print("Error: baseline.json not found.")
        print("Run this first: python file_integrity_monitor.py --baseline")
        return None

    with open(BASELINE_FILE, "r", encoding="utf-8") as baseline:
        return json.load(baseline)


def scan_for_changes():
    baseline_hashes = load_baseline()

    if baseline_hashes is None:
        return

    current_hashes = get_file_hashes()
    alerts = []

    for file_path, old_hash in baseline_hashes.items():
        if file_path not in current_hashes:
            alerts.append(f"ALERT: File deleted: {file_path}")
        elif current_hashes[file_path] != old_hash:
            alerts.append(f"ALERT: File modified: {file_path}")

    for file_path in current_hashes:
        if file_path not in baseline_hashes:
            alerts.append(f"ALERT: New file detected: {file_path}")

    create_report(alerts, len(current_hashes))

    if alerts:
        print("File integrity alerts found:")
        for alert in alerts:
            print(alert)
    else:
        print("No file integrity changes detected.")


def create_report(alerts, total_files):
    REPORTS_FOLDER.mkdir(exist_ok=True)

    report_lines = []
    report_lines.append("FILE INTEGRITY MONITOR REPORT")
    report_lines.append("=" * 35)
    report_lines.append(f"Report created: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report_lines.append(f"Total files scanned: {total_files}")
    report_lines.append("")
    report_lines.append("ALERTS")
    report_lines.append("-" * 35)

    if alerts:
        report_lines.extend(alerts)
    else:
        report_lines.append("No changes detected.")

    REPORT_FILE.write_text("\n".join(report_lines), encoding="utf-8")
    print(f"Report saved to: {REPORT_FILE}")


def main():
    parser = argparse.ArgumentParser(description="File Integrity Monitor Python")
    parser.add_argument("--baseline", action="store_true", help="Create a baseline of file hashes")
    parser.add_argument("--scan", action="store_true", help="Scan files and compare against baseline")

    args = parser.parse_args()

    if args.baseline:
        create_baseline()
    elif args.scan:
        scan_for_changes()
    else:
        print("Usage:")
        print("  python file_integrity_monitor.py --baseline")
        print("  python file_integrity_monitor.py --scan")


if __name__ == "__main__":
    main()
