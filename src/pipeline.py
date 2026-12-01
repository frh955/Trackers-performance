"""Exécution locale reproductible du pipeline de démonstration."""
import logging
from pathlib import Path
import pandas as pd
from src.data_quality import clean_trackers, detect_gaps, complete_grid, align_weather
from src.fault_detection import classify_trackers
from src.performance import estimate_losses, summarize

ROOT = Path(__file__).resolve().parents[1]


def run(start="2026-06-15 09:00", end="2026-06-15 12:00", seuil=5):
    logging.info("Lecture des données simulées")
    trackers = pd.read_csv(ROOT / "data/trackers.csv")
    weather = pd.read_csv(ROOT / "data/weather.csv")
    clean = clean_trackers(trackers)
    gaps = detect_gaps(clean)
    logging.info("Doublons identiques retirés : %s ; interruptions : %s",
                 len(trackers) - len(clean), gaps["interruption"].sum())
    grid = complete_grid(gaps, start, end)
    aligned = align_weather(grid, weather)
    classified = classify_trackers(aligned, seuil)
    results = estimate_losses(classified)
    return results, summarize(results)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        results, kpi = run()
        output = ROOT / "outputs"
        output.mkdir(exist_ok=True)
        results.to_csv(output / "measurements.csv", index=False)
        kpi.to_csv(output / "kpi.csv", index=False)
        print(kpi.round(2).to_string(index=False))
    except (ValueError, KeyError, OSError) as exc:
        logging.exception("Échec du pipeline : %s", exc)
        raise  # Ne pas masquer l'échec à l'orchestrateur.
