"""
Delete weather stations which never received non-model observations

A station is deleted when its file was added to the repository at least
MIN_AGE_DAYS ago and the Meteostat inventory lists no provider of
observation or record grade for it. Model data (forecasts like DWD MOSMIX
or reanalysis like ERA5) does not count, and neither do the merged
providers (hourly, daily, monthly), which may consist of model data only.

Writes a Markdown summary of deleted stations to the path given as the
first argument.
"""

import json
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import meteostat as ms
from meteostat.core.providers import provider_service
from meteostat.enumerations import Grade

STATIONS_DIR = Path("stations")
MIN_AGE_DAYS = 365
# Abort if more than this share of all stations would be deleted, which
# hints at a broken or incomplete inventory
MAX_DELETE_SHARE = 0.05
# Providers which merge data of other providers, including model data
MERGED_PROVIDERS = {"hourly", "daily", "monthly", "daily_derived", "monthly_derived"}
MODEL_GRADES = {Grade.FORECAST, Grade.ANALYSIS}


def is_model_provider(provider_id: str) -> bool:
    """
    Check if a provider does not deliver observations

    Unknown providers are treated as observation providers, so stations
    are only deleted if all of their providers are known model sources.
    """
    if provider_id in MERGED_PROVIDERS:
        return True
    spec = provider_service.get_provider(provider_id)
    return spec is not None and spec.grade in MODEL_GRADES


def get_added_dates() -> dict[str, date]:
    """
    Get the date each station file was last added to the current branch

    Only first-parent commits are considered, and their committer date is
    used: for a merged pull request that is the date of the merge commit
    (or of the squashed/rebased commit), not when the change was authored.

    Requires the full Git history (no shallow clone).
    """
    log = subprocess.run(
        [
            "git",
            "log",
            "--first-parent",
            "--diff-merges=first-parent",
            "--diff-filter=A",
            "--no-renames",
            "--format=@%cs",
            "--name-only",
            "--",
            str(STATIONS_DIR),
        ],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    added: dict[str, date] = {}
    current: date | None = None
    for line in log.splitlines():
        if line.startswith("@"):
            current = date.fromisoformat(line[1:])
        elif line.strip() and current is not None:
            # The log is newest first: keep the most recent addition
            added.setdefault(Path(line).stem, current)
    return added


def get_observed_stations() -> set:
    """
    Get all stations with at least one non-model provider in the inventory
    """
    df = ms.inventory().df
    if df is None or df.empty:
        raise RuntimeError("Inventory is empty")
    providers = df.index.get_level_values("provider").unique()
    observation_providers = [p for p in providers if not is_model_provider(p)]
    observed = df[df.index.get_level_values("provider").isin(observation_providers)]
    return set(observed.index.get_level_values("station").unique())


def get_name(path: Path) -> str:
    """
    Get the English name of a station
    """
    with open(path, encoding="utf-8") as file:
        return json.load(file).get("name", {}).get("en", "")


def main(summary_path: str) -> None:
    """
    Delete stale stations and write a summary
    """
    if (
        subprocess.run(
            ["git", "rev-parse", "--is-shallow-repository"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        == "true"
    ):
        raise RuntimeError("Full Git history required (use fetch-depth: 0)")

    cutoff = date.today() - timedelta(days=MIN_AGE_DAYS)
    added = get_added_dates()
    observed = get_observed_stations()
    files = sorted(STATIONS_DIR.glob("*.json"))

    stale = [
        path
        for path in files
        if path.stem not in observed
        and path.stem in added
        and added[path.stem] <= cutoff
    ]

    print(f"{len(files)} stations, {len(observed)} with observations")
    print(f"{len(stale)} stations older than {cutoff} without observations")

    if len(stale) > len(files) * MAX_DELETE_SHARE:
        raise RuntimeError(
            f"Refusing to delete {len(stale)} of {len(files)} stations "
            f"(limit: {MAX_DELETE_SHARE:.0%}). Please check the inventory."
        )

    lines = [
        "Weekly garbage collection of weather stations which were added "
        f"before {cutoff} and never received non-model observations "
        "according to the [inventory](https://data.meteostat.net/inventory.parquet).",
        "",
        f"Deletes {len(stale)} station(s):",
        "",
        "| ID | Name | Added |",
        "| --- | --- | --- |",
    ]
    for path in stale:
        name = get_name(path).replace("|", "\\|")
        lines.append(f"| `{path.stem}` | {name} | {added[path.stem]} |")
        path.unlink()

    Path(summary_path).write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
