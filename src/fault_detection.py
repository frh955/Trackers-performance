"""Règles de détection pédagogiques, non validées sur une centrale réelle."""
import pandas as pd


def detecter_anomalie(df: pd.DataFrame, seuil: float = 5) -> pd.DataFrame:
    """Calcule l'écart de consigne et le dépassement du seuil sans modifier df."""
    df_calcul = df.copy()
    df_calcul["ecart_angle"] = (
        df_calcul["angle_theorique"] - df_calcul["angle_mesure"]
    ).abs()
    # Une valeur inconnue ne doit pas être interprétée comme False.
    df_calcul["anomalie"] = (df_calcul["ecart_angle"] > seuil).astype("boolean")
    df_calcul.loc[df_calcul["ecart_angle"].isna(), "anomalie"] = pd.NA
    return df_calcul


def classify_trackers(df: pd.DataFrame, seuil: float = 5,
                      irradiance_min: float = 200) -> pd.DataFrame:
    """Détecte un blocage persistant et distingue défaut, inconnu et exclusion."""
    df = detecter_anomalie(df, seuil).sort_values(["tracker_id", "timestamp"])
    group = df.groupby("tracker_id")
    df["variation_mesuree"] = group["angle_mesure"].diff().abs()
    df["variation_theorique"] = group["angle_theorique"].diff().abs()
    dt = group["timestamp"].diff()
    eligible = df["mode"].eq("tracking") & df["irradiance"].ge(irradiance_min)
    valid = eligible & df["angle_mesure"].notna() & df["angle_theorique"].notna()
    previous_valid = valid.groupby(df["tracker_id"]).shift(1, fill_value=False)
    df["tracker_bloque"] = (
        valid & previous_valid & dt.eq(pd.Timedelta("15min"))
        & df["variation_mesuree"].le(0.1) & df["variation_theorique"].gt(1)
    )
    df["nb_blocages"] = df.groupby("tracker_id")["tracker_bloque"].transform(
        lambda x: x.rolling(2).sum()
    )
    df["blocage_persistant"] = df["nb_blocages"].eq(2)
    # Règle de démonstration : écart instantané OU blocage confirmé.
    df["etat"] = "inconnu"
    excluded = df["mode"].isin(["stow", "maintenance"]) | df["irradiance"].lt(irradiance_min)
    df.loc[excluded, "etat"] = "hors_perimetre"
    df.loc[valid, "etat"] = "operationnel"
    df.loc[valid & (df["anomalie"].fillna(False) | df["blocage_persistant"]), "etat"] = "defaut"
    return df
