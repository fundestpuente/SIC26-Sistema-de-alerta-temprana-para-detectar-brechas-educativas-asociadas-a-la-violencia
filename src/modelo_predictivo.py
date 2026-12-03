"""Modelo predictivo supervisado (t -> t+1) del Sistema de Alerta Temprana Cantonal.

Entrena y valida temporalmente (sin fuga de datos) un ensamble interpretable
(40% Regresión Logística L2 + 60% Random Forest) para estimar la probabilidad de que
un cantón se ubique en el cuartil superior de abandono escolar fiscal (Top 25%) en el
siguiente ciclo lectivo (t+1), integrando violencia letal, exposición adolescente,
contagio espacial de vecinos ('efecto globo'), rezago educativo, saturación docente y
ruralidad.

Validación estricta fuera de muestra:
  - Entrenamiento : ciclos objetivo 2016, 2017, 2018, 2019 y 2022 (excluyendo 2020-2021
                    por flexibilización de promoción durante la pandemia).
  - Evaluación    : ciclo objetivo 2023 (221 cantones completos).
  - Inferencia    : re-entrenado sobre toda la serie limpia (incluyendo 2023) y aplicado
                    al corte más reciente (violencia 2025-2026 + cierre educativo vigente)
                    para emitir la probabilidad de riesgo del siguiente ciclo lectivo.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from .alerta_temprana import (
    cargar_geojson_homologado,
    encontrar_raiz_proyecto,
    localizar_archivo,
)

FEATURES_ML: list[str] = [
    "log_tasa_hom",
    "log_tasa_adol",
    "log_tasa_vecinos",
    "tasa_abandono_fiscal_%",
    "tasa_no_prom_fiscal_%",
    "var_fiscal_clip",
    "ratio_fiscal",
    "pct_pob_rural",
    "log_pob",
    "es_costa",
]

FEATURES_SIN_VIOLENCIA: list[str] = [
    "tasa_abandono_fiscal_%",
    "tasa_no_prom_fiscal_%",
    "var_fiscal_clip",
    "ratio_fiscal",
    "pct_pob_rural",
    "log_pob",
    "es_costa",
]

ETIQUETAS_FEATURES: dict[str, str] = {
    "log_tasa_hom": "Violencia letal cantonal (log tasa/100k)",
    "log_tasa_adol": "Homicidios adolescentes 12–17 (log tasa/100k)",
    "log_tasa_vecinos": "Contagio espacial vecinos — Efecto Globo (log)",
    "tasa_abandono_fiscal_%": "Abandono fiscal previo (%)",
    "tasa_no_prom_fiscal_%": "No promoción fiscal previa (%)",
    "var_fiscal_clip": "Variación anual matrícula fiscal (%)",
    "ratio_fiscal": "Saturación docente fiscal (est/doc)",
    "pct_pob_rural": "Ruralidad cantonal (%)",
    "log_pob": "Tamaño poblacional (log habitantes)",
    "es_costa": "Régimen Costa-Galápagos (indicador)",
}


@dataclass
class ArtefactoModeloML:
    """Contenedor del modelo entrenado en vivo, métricas de validación y predicciones."""

    modelo_operativo: VotingClassifier
    modelo_lr: Pipeline
    modelo_rf: RandomForestClassifier
    metricas_validacion: pd.DataFrame
    importancias: pd.DataFrame
    predicciones_221: pd.DataFrame
    vecinos_map: dict[str, list[str]]
    medianas_imputacion: pd.Series


def _construir_vecinos(ranking_df: pd.DataFrame) -> dict[str, list[str]]:
    """Calcula la lista de cantones colindantes (contiguidad Queen) para los 221 cantones."""
    gdf = cargar_geojson_homologado(
        localizar_archivo("ecuador_cantones_adm2.geojson"), ranking_df
    )
    gdf_val = gdf[gdf["cod_canton"].notna()].drop_duplicates("cod_canton").reset_index(drop=True)
    vecinos: dict[str, list[str]] = {}
    for i, geom in enumerate(gdf_val.geometry):
        ci = gdf_val.loc[i, "cod_canton"]
        touches = gdf_val[gdf_val.geometry.touches(geom)]["cod_canton"].tolist()
        vecinos[ci] = [v for v in touches if v != ci]
    return vecinos


def _preparar_matriz_temporal(
    panel: pd.DataFrame, vecinos: dict[str, list[str]]
) -> pd.DataFrame:
    """Agrega derrame espacial de vecinos y construye las 10 features + objetivo t+1."""
    df_p = panel.replace([np.inf, -np.inf], np.nan).copy()
    piv_tasa = df_p.pivot(index="cod_canton", columns="anio", values="tasa_hom_cal_100k")

    vec_rows = []
    for ci, vs in vecinos.items():
        valid_v = [v for v in vs if v in piv_tasa.index]
        for anio in piv_tasa.columns:
            val = float(piv_tasa.loc[valid_v, anio].mean()) if valid_v else 0.0
            vec_rows.append({"cod_canton": ci, "anio": anio, "tasa_vecinos": val})
    df_vec = pd.DataFrame(vec_rows)

    df = (
        df_p.merge(df_vec, on=["cod_canton", "anio"], how="left")
        .sort_values(["cod_canton", "anio"])
        .copy()
    )
    df["tasa_vecinos"] = df["tasa_vecinos"].fillna(0.0)
    df["log_tasa_hom"] = np.log1p(df["tasa_hom_cal_100k"].clip(lower=0))
    df["log_tasa_adol"] = np.log1p(df["tasa_hom_adol_cal_100k"].fillna(0).clip(lower=0))
    df["log_tasa_vecinos"] = np.log1p(df["tasa_vecinos"].clip(lower=0))
    df["log_pob"] = np.log(df["poblacion_total"].clip(lower=1))
    df["es_costa"] = (df["regimen_predominante"] == "Costa").astype(float)
    df["var_fiscal_clip"] = df["var_fiscal_anual_%"].fillna(0.0).clip(-40.0, 40.0)

    df["aband_next"] = df.groupby("cod_canton")["tasa_abandono_fiscal_%"].shift(-1)
    df["anio_target"] = df["anio"] + 1
    q75 = df.groupby("anio_target")["aband_next"].transform(lambda s: s.quantile(0.75))
    df["y_alto_abandono"] = (df["aband_next"] >= q75).astype(float)
    df.loc[df["aband_next"].isna(), "y_alto_abandono"] = np.nan
    return df


def _crear_estimadores() -> tuple[Pipeline, RandomForestClassifier, VotingClassifier]:
    lr = Pipeline(
        [
            ("sc", StandardScaler()),
            ("m", LogisticRegression(C=0.5, class_weight="balanced", max_iter=1000, random_state=42)),
        ]
    )
    rf = RandomForestClassifier(
        n_estimators=400,
        max_depth=5,
        min_samples_leaf=8,
        class_weight="balanced",
        random_state=42,
    )
    ens = VotingClassifier(
        estimators=[
            (
                "lr",
                Pipeline(
                    [
                        ("sc", StandardScaler()),
                        (
                            "m",
                            LogisticRegression(
                                C=0.5, class_weight="balanced", max_iter=1000, random_state=42
                            ),
                        ),
                    ]
                ),
            ),
            (
                "rf",
                RandomForestClassifier(
                    n_estimators=400,
                    max_depth=5,
                    min_samples_leaf=8,
                    class_weight="balanced",
                    random_state=42,
                ),
            ),
        ],
        voting="soft",
        weights=[0.4, 0.6],
    )
    return lr, rf, ens


def entrenar_y_evaluar_modelo(
    panel: Optional[pd.DataFrame] = None,
    ranking_df: Optional[pd.DataFrame] = None,
    exportar: bool = False,
) -> ArtefactoModeloML:
    """Entrena, valida fuera de muestra (test=2023) y genera probabilidades para 2025-2026."""
    if panel is None:
        panel = pd.read_csv(
            localizar_archivo("panel_cantonal_violencia_educacion.csv"),
            dtype={"cod_canton": str, "cod_provincia": str},
        )
    if ranking_df is None:
        ranking_df = pd.read_csv(
            localizar_archivo("ranking_221_cantones_alerta_temprana.csv"),
            dtype={"cod_canton": str, "cod_provincia": str},
        )

    vecinos = _construir_vecinos(ranking_df)
    df = _preparar_matriz_temporal(panel, vecinos)

    # 1. Validación estrictamente temporal fuera de muestra (Test = ciclo 2023)
    train = df[df["anio_target"].isin([2016, 2017, 2018, 2019, 2022])].dropna(
        subset=FEATURES_ML + ["y_alto_abandono"]
    )
    test = df[df["anio_target"] == 2023].dropna(subset=FEATURES_ML + ["y_alto_abandono"])

    lr_v, rf_v, ens_v = _crear_estimadores()
    lr_nov = Pipeline(
        [
            ("sc", StandardScaler()),
            ("m", LogisticRegression(C=0.5, class_weight="balanced", max_iter=1000, random_state=42)),
        ]
    )
    rf_nov = RandomForestClassifier(
        n_estimators=400,
        max_depth=5,
        min_samples_leaf=8,
        class_weight="balanced",
        random_state=42,
    )

    modelos_eval = [
        ("Ensamble LR+RF (Completo, 10 vars)", ens_v, FEATURES_ML),
        ("Random Forest (Completo, 10 vars)", rf_v, FEATURES_ML),
        ("Regresión Logística (Completo, 10 vars)", lr_v, FEATURES_ML),
        ("Random Forest (Ablación sin violencia, 7 vars)", rf_nov, FEATURES_SIN_VIOLENCIA),
        ("Regresión Logística (Ablación sin violencia, 7 vars)", lr_nov, FEATURES_SIN_VIOLENCIA),
    ]

    filas_met = []
    mask_costa = test["es_costa"] == 1.0
    for nombre, clf, feats in modelos_eval:
        clf.fit(train[feats], train["y_alto_abandono"])
        prob = clf.predict_proba(test[feats])[:, 1]
        pred = (prob >= 0.50).astype(int)
        filas_met.append(
            {
                "Modelo": nombre,
                "ROC_AUC_Nacional": round(float(roc_auc_score(test["y_alto_abandono"], prob)), 3),
                "ROC_AUC_Costa": round(
                    float(roc_auc_score(test.loc[mask_costa, "y_alto_abandono"], prob[mask_costa])),
                    3,
                ),
                "Average_Precision": round(
                    float(average_precision_score(test["y_alto_abandono"], prob)), 3
                ),
                "Precision_50": round(float(precision_score(test["y_alto_abandono"], pred)), 3),
                "Recall_50": round(float(recall_score(test["y_alto_abandono"], pred)), 3),
                "Brier_Score": round(float(brier_score_loss(test["y_alto_abandono"], prob)), 3),
            }
        )
    df_metricas = pd.DataFrame(filas_met)

    # 2. Re-entrenamiento operativo con toda la serie limpia (incluyendo 2023)
    full_train = df[df["anio_target"].isin([2016, 2017, 2018, 2019, 2022, 2023])].dropna(
        subset=FEATURES_ML + ["y_alto_abandono"]
    )
    medianas = full_train[FEATURES_ML].median()

    lr_op, rf_op, ens_op = _crear_estimadores()
    lr_op.fit(full_train[FEATURES_ML], full_train["y_alto_abandono"])
    rf_op.fit(full_train[FEATURES_ML], full_train["y_alto_abandono"])
    ens_op.fit(full_train[FEATURES_ML], full_train["y_alto_abandono"])

    df_imp = (
        pd.DataFrame(
            {
                "feature": FEATURES_ML,
                "etiqueta": [ETIQUETAS_FEATURES[f] for f in FEATURES_ML],
                "coef_logreg_std": np.round(lr_op.named_steps["m"].coef_[0], 3),
                "importancia_rf": np.round(rf_op.feature_importances_, 3),
            }
        )
        .sort_values("importancia_rf", ascending=False)
        .reset_index(drop=True)
    )

    # 3. Inferencia operativa 2025-2026 -> próximo ciclo lectivo (221 cantones)
    tasa_vec_25_26 = (
        df[df["anio"].isin([2025, 2026])]
        .groupby("cod_canton")["tasa_vecinos"]
        .mean()
        .rename("tasa_vecinos_25_26")
    )
    var_2024 = (
        df[df["anio"] == 2024][["cod_canton", "var_fiscal_clip"]]
        .drop_duplicates("cod_canton")
        .set_index("cod_canton")["var_fiscal_clip"]
    )

    pred_df = ranking_df.copy()
    pred_df["tasa_vecinos_25_26"] = (
        pred_df["cod_canton"].map(tasa_vec_25_26).fillna(0.0).round(2)
    )
    pred_df["var_fiscal_clip"] = (
        pred_df["cod_canton"].map(var_2024).fillna(0.0).round(2)
    )
    pred_df["log_tasa_hom"] = np.log1p(pred_df["tasa_25_26_prom"].clip(lower=0))
    pred_df["log_tasa_adol"] = np.log1p(pred_df["tasa_adol_24_26"].fillna(0).clip(lower=0))
    pred_df["log_tasa_vecinos"] = np.log1p(pred_df["tasa_vecinos_25_26"].clip(lower=0))
    pred_df["tasa_abandono_fiscal_%"] = pred_df["aband_fisc_2023"]
    pred_df["tasa_no_prom_fiscal_%"] = pred_df["noprom_fisc_2023"]
    pred_df["log_pob"] = np.log(pred_df["pob_2024"].clip(lower=1))
    pred_df["es_costa"] = (pred_df["regimen_predominante"] == "Costa").astype(float)

    X_live = pred_df[FEATURES_ML].fillna(medianas)
    prob_ens = ens_op.predict_proba(X_live)[:, 1]
    prob_lr = lr_op.predict_proba(X_live)[:, 1]
    prob_rf = rf_op.predict_proba(X_live)[:, 1]

    pred_df["prob_riesgo_ml_%"] = np.round(prob_ens * 100, 1)
    pred_df["prob_logreg_%"] = np.round(prob_lr * 100, 1)
    pred_df["prob_rf_%"] = np.round(prob_rf * 100, 1)
    pred_df["nivel_riesgo_ml"] = pd.cut(
        pred_df["prob_riesgo_ml_%"],
        bins=[-0.1, 35.0, 60.0, 100.1],
        labels=["Bajo (<35%)", "Moderado (35–60%)", "Alto (>=60%)"],
    ).astype(str)

    if exportar:
        clean_dir = encontrar_raiz_proyecto() / "data" / "clean"
        clean_dir.mkdir(parents=True, exist_ok=True)
        cols_exp = [
            "cod_canton",
            "canton",
            "provincia",
            "regimen_predominante",
            "cuadrante",
            "cluster_nombre",
            "tasa_25_26_prom",
            "tasa_adol_24_26",
            "tasa_vecinos_25_26",
            "z_score_reciente",
            "aband_fisc_2023",
            "noprom_fisc_2023",
            "var_mat_fisc_19_24_%",
            "ratio_fiscal",
            "pct_pob_rural",
            "pob_2024",
            "est_fisc_2024",
            "indice_violencia",
            "indice_brecha_educ",
            "score_prioridad_critica",
            "prob_riesgo_ml_%",
            "prob_logreg_%",
            "prob_rf_%",
            "nivel_riesgo_ml",
        ]
        pred_df[cols_exp].to_csv(
            clean_dir / "predicciones_ml_221_cantones.csv", index=False, encoding="utf-8-sig"
        )
        df_metricas.to_csv(
            clean_dir / "metricas_modelo_ml.csv", index=False, encoding="utf-8-sig"
        )

    return ArtefactoModeloML(
        modelo_operativo=ens_op,
        modelo_lr=lr_op,
        modelo_rf=rf_op,
        metricas_validacion=df_metricas,
        importancias=df_imp,
        predicciones_221=pred_df,
        vecinos_map=vecinos,
        medianas_imputacion=medianas,
    )


def simular_escenario_canton(
    artefacto: ArtefactoModeloML,
    cod_canton: str,
    delta_hom_pct: float = 0.0,
    delta_adol_pct: float = 0.0,
    delta_vecinos_pct: float = 0.0,
    delta_ratio_doc: float = 0.0,
    delta_aband_pp: float = 0.0,
) -> dict[str, float]:
    """Recalcula en tiempo real la probabilidad de riesgo educativo bajo un escenario hipotético."""
    fila = artefacto.predicciones_221[
        artefacto.predicciones_221["cod_canton"] == cod_canton
    ].iloc[0]

    tasa_base = float(fila["tasa_25_26_prom"])
    adol_base = float(fila["tasa_adol_24_26"]) if pd.notna(fila["tasa_adol_24_26"]) else 0.0
    vec_base = float(fila["tasa_vecinos_25_26"])
    ratio_base = float(fila["ratio_fiscal"]) if pd.notna(fila["ratio_fiscal"]) else float(artefacto.medianas_imputacion["ratio_fiscal"])
    aband_base = float(fila["aband_fisc_2023"]) if pd.notna(fila["aband_fisc_2023"]) else float(artefacto.medianas_imputacion["tasa_abandono_fiscal_%"])

    tasa_sim = max(0.0, tasa_base * (1.0 + delta_hom_pct / 100.0))
    adol_sim = max(0.0, adol_base * (1.0 + delta_adol_pct / 100.0))
    vec_sim = max(0.0, vec_base * (1.0 + delta_vecinos_pct / 100.0))
    ratio_sim = max(5.0, ratio_base + delta_ratio_doc)
    aband_sim = max(0.0, aband_base + delta_aband_pp)

    X_base = pd.DataFrame([fila[FEATURES_ML]]).fillna(artefacto.medianas_imputacion)
    X_sim = X_base.copy()
    X_sim["log_tasa_hom"] = np.log1p(tasa_sim)
    X_sim["log_tasa_adol"] = np.log1p(adol_sim)
    X_sim["log_tasa_vecinos"] = np.log1p(vec_sim)
    X_sim["ratio_fiscal"] = ratio_sim
    X_sim["tasa_abandono_fiscal_%"] = aband_sim

    p_base = float(artefacto.modelo_operativo.predict_proba(X_base)[0, 1]) * 100.0
    p_sim = float(artefacto.modelo_operativo.predict_proba(X_sim)[0, 1]) * 100.0

    return {
        "prob_base_%": round(p_base, 1),
        "prob_sim_%": round(p_sim, 1),
        "delta_prob_pp": round(p_sim - p_base, 1),
        "tasa_hom_sim": round(tasa_sim, 1),
        "tasa_adol_sim": round(adol_sim, 1),
        "tasa_vecinos_sim": round(vec_sim, 1),
        "ratio_fiscal_sim": round(ratio_sim, 1),
        "aband_sim_%": round(aband_sim, 2),
    }


if __name__ == "__main__":
    art = entrenar_y_evaluar_modelo(exportar=True)
    print("=== MÉTRICAS VALIDACIÓN TEMPORAL FUERA DE MUESTRA (TEST = 2023) ===")
    print(art.metricas_validacion.to_string(index=False))
    print("\n=== IMPORTANCIA DE VARIABLES (MODELO OPERATIVO) ===")
    print(art.importancias.to_string(index=False))
    print("\n=== TOP 10 MAYOR PROBABILIDAD DE RIESGO ML (PRÓXIMO CICLO) ===")
    cols = ["cod_canton", "canton", "provincia", "cuadrante", "tasa_25_26_prom", "aband_fisc_2023", "prob_riesgo_ml_%", "nivel_riesgo_ml"]
    print(art.predicciones_221.sort_values("prob_riesgo_ml_%", ascending=False)[cols].head(10).to_string(index=False))
    print("\n=== DEMO SIMULACIÓN (Machala: +40% violencia y vecinos) ===")
    print(simular_escenario_canton(art, "0701", delta_hom_pct=40, delta_adol_pct=40, delta_vecinos_pct=30))
