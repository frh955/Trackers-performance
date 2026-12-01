"""Indicateurs de couverture, disponibilité et pertes estimées."""
import pandas as pd


def estimate_losses(df: pd.DataFrame) -> pd.DataFrame:
    """Compare les équipements supposés comparables, au même instant."""
    df = df.copy()
    df["puissance_normalisee"] = df["puissance_kw"].div(
        df["puissance_nominale_kw"].where(df["puissance_nominale_kw"] > 0)
    )
    peers = df.loc[df["etat"].eq("operationnel") & df["puissance_kw"].ge(0)]
    reference = peers.groupby("timestamp")["puissance_normalisee"].agg(
        reference_normalisee="median", nb_references="count"
    ).reset_index()
    df = df.merge(reference, on="timestamp", how="left", validate="many_to_one")
    df["puissance_attendue_kw"] = df["reference_normalisee"] * df["puissance_nominale_kw"]
    # Estimation uniquement pendant les défauts et avec au moins une référence.
    df["perte_kw"] = (df["puissance_attendue_kw"] - df["puissance_kw"]).clip(lower=0).where(
        df["etat"].eq("defaut") & df["puissance_kw"].ge(0) & df["nb_references"].ge(1)
    )
    df["perte_kwh"] = df["perte_kw"] * 0.25
    df["energie_kwh"] = df["puissance_kw"].where(df["puissance_kw"].ge(0)) * 0.25
    return df


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    """Disponibilité sur les créneaux évaluables, couverture affichée séparément."""
    df = df.copy()
    df["evaluable"] = df["etat"].isin(["operationnel", "defaut"])
    df["operationnel"] = df["etat"].eq("operationnel")
    df["inconnu"] = df["etat"].eq("inconnu")
    df["hors_perimetre"] = df["etat"].eq("hors_perimetre")
    df["defaut"] = df["etat"].eq("defaut")
    result = df.groupby("tracker_id").agg(
        nb_creneaux=("timestamp", "size"),
        nb_recus=("donnee_recue", "sum"),
        nb_evaluables=("evaluable", "sum"),
        nb_operationnels=("operationnel", "sum"),
        nb_defauts=("defaut", "sum"),
        nb_inconnus=("inconnu", "sum"),
        nb_hors_perimetre=("hors_perimetre", "sum"),
        nb_pertes_estimees=("perte_kwh", "count"),
        pertes_estimees_kwh=("perte_kwh", lambda x: x.sum(min_count=1)),
        energie_observee_kwh=("energie_kwh", lambda x: x.sum(min_count=1))
    ).reset_index()
    result["couverture_donnees_pct"] = 100 * result["nb_recus"] / result["nb_creneaux"]
    result["disponibilite_observee_pct"] = 100 * result["nb_operationnels"] / result["nb_evaluables"].where(result["nb_evaluables"] > 0)
    return result
