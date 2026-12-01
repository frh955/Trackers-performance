"""Contrôles de qualité et alignement temporel."""
import pandas as pd


def clean_trackers(df: pd.DataFrame) -> pd.DataFrame:
    """Retire uniquement les doublons identiques et refuse les conflits."""
    required = {"tracker_id", "timestamp", "angle_theorique", "angle_mesure",
                "puissance_kw", "puissance_nominale_kw", "mode"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Colonnes manquantes : {sorted(missing)}")
    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    if df[["tracker_id", "timestamp"]].isna().any().any():
        raise ValueError("Clé tracker_id/timestamp manquante")
    df = df.drop_duplicates()
    if df.duplicated(["tracker_id", "timestamp"]).any():
        raise ValueError("Mesures contradictoires pour un même tracker et timestamp")
    return df.sort_values(["tracker_id", "timestamp"]).reset_index(drop=True)


def detect_gaps(df: pd.DataFrame) -> pd.DataFrame:
    """Signale les intervalles dépassant la fréquence attendue de 15 minutes."""
    df = df.sort_values(["tracker_id", "timestamp"]).copy()
    df["intervalle"] = df.groupby("tracker_id")["timestamp"].diff()
    df["interruption"] = df["intervalle"] > pd.Timedelta("15min")
    return df


def complete_grid(df: pd.DataFrame, start: str, end: str) -> pd.DataFrame:
    """Représente aussi les créneaux absents sur la période de suivi [start, end)."""
    timestamps = pd.date_range(start, end, freq="15min", inclusive="left", tz="UTC")
    grid = pd.MultiIndex.from_product(
        [df["tracker_id"].unique(), timestamps], names=["tracker_id", "timestamp"]
    ).to_frame(index=False)
    if not df["timestamp"].isin(timestamps).all():
        raise ValueError("Mesures hors grille ou hors période")
    return grid.merge(df, on=["tracker_id", "timestamp"], how="left",
                      validate="one_to_one", indicator=True).assign(
        donnee_recue=lambda x: x["_merge"].eq("both")
    ).drop(columns="_merge")


def align_weather(df: pd.DataFrame, weather: pd.DataFrame) -> pd.DataFrame:
    """Associe la dernière mesure météo connue, à 3 minutes au maximum."""
    weather = weather.copy()
    weather["timestamp"] = pd.to_datetime(weather["timestamp"], utc=True)
    if weather["timestamp"].isna().any() or weather["timestamp"].duplicated().any():
        raise ValueError("Timestamps météo invalides ou dupliqués")
    return pd.merge_asof(
        df.sort_values("timestamp"), weather.sort_values("timestamp"),
        on="timestamp", direction="backward", tolerance=pd.Timedelta("3min")
    ).sort_values(["tracker_id", "timestamp"]).reset_index(drop=True)
