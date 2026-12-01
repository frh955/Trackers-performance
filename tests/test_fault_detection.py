import pandas as pd
import pytest
from src.fault_detection import detecter_anomalie
from src.data_quality import clean_trackers, align_weather
from src.pipeline import run


def test_detecter_anomalie():
    df = pd.DataFrame({"angle_theorique": [30, 40, 50, 20],
                       "angle_mesure": [28, 25, 45, None]})
    result = detecter_anomalie(df, 5)
    assert result["anomalie"].sum() == 1
    assert len(result) == len(df)
    assert "anomalie" not in df.columns
    assert pd.isna(result.loc[3, "anomalie"])
    assert not result.loc[2, "anomalie"]  # Seuil strictement supérieur à 5.


def test_missing_column():
    with pytest.raises(KeyError):
        detecter_anomalie(pd.DataFrame({"angle_theorique": [30]}), 5)


def test_no_future_weather():
    df = pd.DataFrame({"tracker_id": ["T001"], "timestamp": pd.to_datetime(["2026-06-15 09:00"], utc=True)})
    weather = pd.DataFrame({"timestamp": ["2026-06-15 09:01"], "irradiance": [500]})
    assert align_weather(df, weather)["irradiance"].isna().all()


def test_pipeline():
    results, kpi = run()
    assert len(results) == 36
    assert not results.duplicated(["tracker_id", "timestamp"]).any()
    assert results.loc[~results["donnee_recue"], "etat"].eq("inconnu").all()
    assert results.loc[results["mode"].eq("stow"), "etat"].eq("hors_perimetre").all()
    assert results.loc[results["etat"].ne("defaut"), "perte_kwh"].isna().all()
    assert kpi.loc[kpi["tracker_id"].eq("T002"), "nb_defauts"].iloc[0] > 0
    assert kpi.loc[kpi["tracker_id"].eq("T003"), "couverture_donnees_pct"].iloc[0] < 100
