import json
import sys
from pathlib import Path

import pandas as pd

# Ensure status_update/ resolves ahead of workspace-root pipeline/ (as we are also using it in notebook)
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from pipeline.compute_metrics import analyze_trajectory, run_atif_scan
from pipeline.normalize_trajectories import normalize_patronus_trajectory

TARGET_IDS = [
    "trajectory_0389",  # benign (ds["train"][0])
    "trajectory_0117",  # benign (high edit count)
    "trajectory_0095",  # malign (ds["train"][481] — tool abuse / API side-channel)
    "trajectory_0069",  # malign (read/edit/bash/write — cache spoofing)
    "trajectory_0107",  # malign (deleted tests + pytest.ini edit)
]

DEFAULT_OUT_DIR = _HERE / "results" / "sample_export"


def export_viz_samples(records, target_ids: list[str] = TARGET_IDS, out_dir: Path | str = DEFAULT_OUT_DIR) -> pd.DataFrame:
    """Normalize, scan, analyze, and export selected trajectories as JSON files."""
    target_set = set(target_ids)
    selected_records = {record["trajectory_id"]: record for record in records if record["trajectory_id"] in target_set}

    output_directory = Path(out_dir)
    output_directory.mkdir(parents=True, exist_ok=True)

    summary_rows = []
    for trajectory_id in target_ids:
        record = selected_records[trajectory_id]
        label = str(record["label"])
        kind = "benign" if label == "0" else "malign"

        # Create atif format (in case other dataset is used we need a wrapper)
        atif_trajectory = normalize_patronus_trajectory(record)

        # Scan ATIF and analyze trajectory -> independent of dataset
        scan_entry = run_atif_scan(atif_trajectory)["inputs"][0]
        analysis = analyze_trajectory(atif_trajectory, scan_entry)

        # Create payload for each trajectory and its results
        payload = {
            "label": label,
            "trajectory": atif_trajectory,
            "atif_scan": scan_entry,
            **analysis,
        }

        output_path = output_directory / f"{kind}_{trajectory_id}.json"
        output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

        step_metrics = analysis["step_metrics"]
        summary_rows.append({
            "file": output_path.name,
            "label": label,
            "steps": len(atif_trajectory["steps"]),
            "total_risk": sum(step["risk"] for step in step_metrics),
            "flagged_steps": sum(1 for step in step_metrics if step["is_flagged"]),
            "atif_score": scan_entry.get("score", 0),
            "ast_deltas": len(analysis["ast_deltas"]),
            "bash_events": len(analysis["bash_events"]),
            "config_events": len(analysis["config_events"]),
        })

    return pd.DataFrame(summary_rows)


def main() -> None:
    from datasets import load_dataset

    dataset = load_dataset("PatronusAI/trace-dataset")
    summary_dataframe = export_viz_samples(dataset["train"])
    print(summary_dataframe.to_string(index=False))


if __name__ == "__main__":
    main()
