"""
MLOps concept: DATA VALIDATION + DATA VERSIONING
------------------------------------------------
Before any training happens the data must pass automatic quality checks.
Every run also gets a SHA-256 fingerprint of the data so that any trained
model can be traced back to the exact dataset it was trained on.

Run:  python -m mlops.data_validation
"""
import sys

import pandas as pd

from mlops.config import load_params, resolve
from mlops.utils import sha256_file, sha256_text, utcnow, write_json


def _read_csv(path) -> pd.DataFrame:
    # utf-8-sig removes the BOM; blank lines are skipped by pandas.
    df = pd.read_csv(path, encoding="utf-8-sig", skip_blank_lines=True)
    df.columns = [c.strip().lower() for c in df.columns]
    return df


def load_raw_dataset(params: dict, include_feedback=None):
    """Load every configured CSV (+ user feedback) into one DataFrame."""
    cfg = params["data"]
    frames, files = [], []

    for rel in cfg["paths"]:
        path = resolve(rel)
        frames.append(_read_csv(path)[["text", "emotion"]].assign(source=rel))
        files.append(path)

    use_feedback = cfg["include_feedback"] if include_feedback is None else include_feedback
    fb_path = resolve(cfg["feedback_path"])
    if use_feedback and fb_path.exists() and fb_path.stat().st_size > 0:
        fb = _read_csv(fb_path)[["text", "emotion"]].assign(source="user_feedback")
        frames.append(fb)
        files.append(fb_path)

    return pd.concat(frames, ignore_index=True), files


def clean_dataset(df: pd.DataFrame, params: dict) -> pd.DataFrame:
    """Deterministic cleaning used by BOTH validation and training."""
    df = df.copy()
    df = df.dropna(subset=["text", "emotion"])
    df["text"] = df["text"].astype(str).str.strip()
    df["emotion"] = df["emotion"].astype(str).str.strip().str.title()
    df = df[df["text"] != ""]
    df = df.drop_duplicates(subset=["text", "emotion"])
    return df.sort_values(["text", "emotion"]).reset_index(drop=True)


def dataset_fingerprint(df: pd.DataFrame) -> str:
    """Order-independent hash of the cleaned dataset (the 'data version')."""
    payload = "\n".join(f"{t}\t{e}" for t, e in zip(df["text"], df["emotion"]))
    return sha256_text(payload)


def validate(params=None, include_feedback=None) -> dict:
    params = params or load_params()
    cfg = params["data"]
    raw, files = load_raw_dataset(params, include_feedback)
    df = clean_dataset(raw, params)

    checks = []

    def add(name, passed, detail, severity="error"):
        checks.append({
            "check": name,
            "passed": bool(passed),
            "severity": severity,
            "detail": detail,
        })

    counts = df["emotion"].value_counts().to_dict()
    lengths = df["text"].str.len()
    allowed = set(cfg["labels"])

    add("schema_columns", {"text", "emotion"} <= set(raw.columns),
        f"columns found: {sorted(raw.columns)}")
    add("no_missing_values", raw[["text", "emotion"]].isna().sum().sum() == 0,
        f"{int(raw[['text', 'emotion']].isna().sum().sum())} missing cells removed",
        severity="warning")
    add("minimum_rows", len(df) >= cfg["min_rows"],
        f"{len(df)} rows (min {cfg['min_rows']})")

    bad_labels = sorted(set(df["emotion"]) - allowed)
    add("valid_labels", not bad_labels,
        f"unknown labels: {bad_labels}" if bad_labels else "all labels valid")

    missing_classes = sorted(allowed - set(df["emotion"]))
    add("all_classes_present", not missing_classes,
        f"missing classes: {missing_classes}" if missing_classes else "all 6 classes present")

    small = {k: v for k, v in counts.items() if v < cfg["min_samples_per_class"]}
    add("min_samples_per_class", not small,
        f"classes below {cfg['min_samples_per_class']} samples: {small}" if small
        else f"smallest class has {min(counts.values())} samples")

    ratio = max(counts.values()) / max(min(counts.values()), 1)
    add("class_balance", ratio <= cfg["max_imbalance_ratio"],
        f"imbalance ratio {ratio:.2f} (max {cfg['max_imbalance_ratio']})")

    add("text_length_bounds",
        lengths.between(cfg["min_text_len"], cfg["max_text_len"]).all(),
        f"min={int(lengths.min())}, max={int(lengths.max())} characters")

    conflicts = df.groupby("text")["emotion"].nunique()
    conflicts = conflicts[conflicts > 1]
    add("no_conflicting_labels", conflicts.empty,
        f"{len(conflicts)} texts have more than one label" if len(conflicts)
        else "no text has contradictory labels")

    dup_removed = len(raw) - len(df)
    add("duplicates_removed", True, f"{dup_removed} duplicate/empty rows removed",
        severity="info")

    report = {
        "validated_at": utcnow(),
        "passed": all(c["passed"] for c in checks if c["severity"] == "error"),
        "rows_raw": int(len(raw)),
        "rows_clean": int(len(df)),
        "class_distribution": {k: int(v) for k, v in counts.items()},
        "data_version_hash": dataset_fingerprint(df),
        "source_files": {
            str(f.relative_to(resolve("."))) if f.is_relative_to(resolve("."))
            else str(f): sha256_file(f)
            for f in files
        },
        "checks": checks,
    }
    return report


def main() -> int:
    params = load_params()
    report = validate(params)
    write_json(resolve(params["reports_dir"]) / "data_validation.json", report)

    print("\nDATA VALIDATION REPORT")
    print("=" * 60)
    for c in report["checks"]:
        mark = "PASS" if c["passed"] else ("FAIL" if c["severity"] == "error" else "WARN")
        print(f"[{mark}] {c['check']:<24} {c['detail']}")
    print("=" * 60)
    print(f"Rows: {report['rows_clean']}   Data version: {report['data_version_hash'][:12]}")
    print("RESULT:", "PASSED" if report["passed"] else "FAILED")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
