import csv

from mlops.data_validation import clean_dataset, dataset_fingerprint, load_raw_dataset, validate


def test_valid_dataset_passes(tmp_params):
    report = validate(tmp_params)
    assert report["passed"] is True
    assert report["rows_clean"] == 60
    assert len(report["data_version_hash"]) == 64


def test_unknown_label_fails(tmp_params, tmp_path):
    bad = tmp_path / "bad.csv"
    with open(bad, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["text", "emotion"])
        w.writerow(["some text", "Confused"])
    tmp_params["data"]["paths"].append(str(bad))
    report = validate(tmp_params)
    assert report["passed"] is False
    failed = {c["check"] for c in report["checks"] if not c["passed"]}
    assert "valid_labels" in failed


def test_conflicting_labels_detected(tmp_params, tmp_path):
    extra = tmp_path / "conflict.csv"
    with open(extra, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["text", "emotion"])
        w.writerow(["I am so happy today", "Sad"])      # contradicts an existing Happy row
    tmp_params["data"]["paths"].append(str(extra))
    report = validate(tmp_params)
    failed = {c["check"] for c in report["checks"] if not c["passed"]}
    assert "no_conflicting_labels" in failed


def test_too_few_rows_fails(tmp_params):
    tmp_params["data"]["min_rows"] = 1000
    assert validate(tmp_params)["passed"] is False


def test_fingerprint_changes_with_data(tmp_params, tmp_path):
    raw, _ = load_raw_dataset(tmp_params)
    h1 = dataset_fingerprint(clean_dataset(raw, tmp_params))
    h1_again = dataset_fingerprint(clean_dataset(raw, tmp_params))
    assert h1 == h1_again                                   # deterministic
    extra = raw.copy()
    extra.loc[len(extra)] = ["a brand new sentence", "Happy", "x"]
    assert dataset_fingerprint(clean_dataset(extra, tmp_params)) != h1


def test_feedback_rows_are_merged(tmp_params):
    with open(tmp_params["data"]["feedback_path"], "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["text", "emotion", "predicted", "model_version", "timestamp"])
        w.writerow(["a corrected example sentence", "Sad", "Happy", "1", "now"])
    with_fb, _ = load_raw_dataset(tmp_params, include_feedback=True)
    without_fb, _ = load_raw_dataset(tmp_params, include_feedback=False)
    assert len(with_fb) == len(without_fb) + 1
