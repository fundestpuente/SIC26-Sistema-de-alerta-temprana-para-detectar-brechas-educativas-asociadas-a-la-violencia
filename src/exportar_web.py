"""Exporta los resultados del motor Python y modelo ML a JSON ligero para la web (`web/`).

Ejecución:
    python -m src.exportar_web
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from .alerta_temprana import (
    RECOMENDACIONES_CLUSTER,
    cargar_geojson_homologado,
    ejecutar_backtesting_alerta,
    ejecutar_modelos_controlados,
    encontrar_raiz_proyecto,
    localizar_archivo,
)
from .modelo_predictivo import (
    ETIQUETAS_FEATURES,
    FEATURES_ML,
    entrenar_y_evaluar_modelo,
)


def _redondear_coords(obj, dec: int = 4):
    if isinstance(obj, float):
        return round(obj, dec)
    if isinstance(obj, list):
        return [_redondear_coords(x, dec) for x in obj]
    return obj


def _cuadrante_key(cuad: str) -> str:
    if "Crítica" in cuad:
        return "critica"
    if "Latente" in cuad:
        return "latente"
    if "Estructural" in cuad:
        return "estructural"
    return "estable"


def exportar_datos_web(destino: Path | None = None) -> tuple[Path, Path]:
    raiz = encontrar_raiz_proyecto()
    out_dir = destino if destino else (raiz / "web" / "public" / "data")
    out_dir.mkdir(parents=True, exist_ok=True)

    panel = pd.read_csv(
        localizar_archivo("panel_cantonal_violencia_educacion.csv"),
        dtype={"cod_canton": str, "cod_provincia": str},
    ).replace([np.inf, -np.inf], np.nan)
    ranking = pd.read_csv(
        localizar_archivo("ranking_221_cantones_alerta_temprana.csv"),
        dtype={"cod_canton": str, "cod_provincia": str},
    )

    art = entrenar_y_evaluar_modelo(panel=panel, ranking_df=ranking, exportar=False)
    df_ml = art.predicciones_221.copy()
    df_ols = ejecutar_modelos_controlados(ranking)
    df_bt = ejecutar_backtesting_alerta(panel)

    # Series históricas 2014-2026 por cantón
    series_por_canton: dict[str, list[dict]] = {}
    for cod, grp in panel.sort_values("anio").groupby("cod_canton"):
        pts = []
        for _, r in grp.iterrows():
            pts.append(
                {
                    "anio": int(r["anio"]),
                    "hom": round(float(r["tasa_hom_cal_100k"]), 1) if pd.notna(r["tasa_hom_cal_100k"]) else 0.0,
                    "aband": round(float(r["tasa_abandono_fiscal_%"]), 2) if pd.notna(r["tasa_abandono_fiscal_%"]) else None,
                    "est": int(r["est_fiscal"]) if pd.notna(r["est_fiscal"]) else None,
                }
            )
        series_por_canton[str(cod)] = pts

    # Parámetros reales del modelo logístico entrenado (para simulador instantáneo 0ms)
    scaler = art.modelo_lr.named_steps["sc"]
    lr_est = art.modelo_lr.named_steps["m"]
    modelo_params = {
        "features": FEATURES_ML,
        "etiquetas": [ETIQUETAS_FEATURES[f] for f in FEATURES_ML],
        "mean": [round(float(x), 6) for x in scaler.mean_],
        "scale": [round(float(x), 6) for x in scaler.scale_],
        "coef": [round(float(x), 6) for x in lr_est.coef_[0]],
        "intercept": round(float(lr_est.intercept_[0]), 6),
        "medianas": {k: round(float(v), 4) for k, v in art.medianas_imputacion.items()},
    }

    cantones_list = []
    for _, r in df_ml.sort_values(["score_prioridad_critica", "canton"], ascending=[False, True]).iterrows():
        cod = str(r["cod_canton"])
        cluster_full = str(r["cluster_nombre"])
        cluster_code = cluster_full.split(":")[0].strip()
        cantones_list.append(
            {
                "cod": cod,
                "nombre": str(r["canton"]),
                "provincia": str(r["provincia"]),
                "regimen": str(r["regimen_predominante"]),
                "pob": int(r["pob_2024"]) if pd.notna(r["pob_2024"]) else 0,
                "rural": round(float(r["pct_pob_rural"]), 1) if pd.notna(r["pct_pob_rural"]) else 0.0,
                "estFiscal": int(r["est_fisc_2024"]) if pd.notna(r["est_fisc_2024"]) else 0,
                "cuadrante": str(r["cuadrante"]),
                "cuadranteKey": _cuadrante_key(str(r["cuadrante"])),
                "cluster": cluster_full,
                "clusterCode": cluster_code,
                "recomendacion": RECOMENDACIONES_CLUSTER.get(cluster_full, ""),
                "scoreCritico": round(float(r["score_prioridad_critica"]), 1),
                "idxViolencia": round(float(r["indice_violencia"]), 1),
                "idxEduc": round(float(r["indice_brecha_educ"]), 1),
                "tasa2526": round(float(r["tasa_25_26_prom"]), 1),
                "zScore": round(float(r["z_score_reciente"]), 1),
                "tasaAdol": round(float(r["tasa_adol_24_26"]), 1) if pd.notna(r["tasa_adol_24_26"]) else 0.0,
                "pctFuego": round(float(r["pct_fuego_rec"]), 1),
                "pctHorEsc": round(float(r["pct_horesc_rec"]), 1),
                "tasaVecinos": round(float(r["tasa_vecinos_25_26"]), 1),
                "aband2023": round(float(r["aband_fisc_2023"]), 2) if pd.notna(r["aband_fisc_2023"]) else None,
                "deltaAband": round(float(r["delta_aband_23_pre"]), 2) if pd.notna(r["delta_aband_23_pre"]) else 0.0,
                "noprom2023": round(float(r["noprom_fisc_2023"]), 2) if pd.notna(r["noprom_fisc_2023"]) else None,
                "varMat1924": round(float(r["var_mat_fisc_19_24_%"]), 1) if pd.notna(r["var_mat_fisc_19_24_%"]) else 0.0,
                "varFiscalClip": round(float(r["var_fiscal_clip"]), 2),
                "ratioFiscal": round(float(r["ratio_fiscal"]), 1) if pd.notna(r["ratio_fiscal"]) else 16.0,
                "probML": round(float(r["prob_riesgo_ml_%"]), 1),
                "probLR": round(float(r["prob_logreg_%"]), 1),
                "probRF": round(float(r["prob_rf_%"]), 1),
                "nivelML": str(r["nivel_riesgo_ml"]),
                "vecinos": art.vecinos_map.get(cod, []),
                "serie": series_por_canton.get(cod, []),
            }
        )

    resumen = {
        "totalCantones": len(cantones_list),
        "critica": int((df_ml["cuadrante"] == "1. Alerta Crítica").sum()),
        "latente": int((df_ml["cuadrante"] == "2. Alerta Latente (Temprana)").sum()),
        "estructural": int((df_ml["cuadrante"] == "3. Brecha Estructural").sum()),
        "estable": int((df_ml["cuadrante"] == "4. Estable").sum()),
        "riesgoMLAlto": int((df_ml["prob_riesgo_ml_%"] >= 60.0).sum()),
        "estFiscalesAlerta": int(
            df_ml[df_ml["cuadrante"].isin(["1. Alerta Crítica", "2. Alerta Latente (Temprana)"])]["est_fisc_2024"].sum()
        ),
        "umbViolencia": round(float(df_ml["indice_violencia"].quantile(0.65)), 1),
        "umbEduc": round(float(df_ml["indice_brecha_educ"].quantile(0.60)), 1),
    }

    payload = {
        "resumen": resumen,
        "modelo": modelo_params,
        "metricasML": art.metricas_validacion.to_dict(orient="records"),
        "importancias": art.importancias.to_dict(orient="records"),
        "ols": df_ols.to_dict(orient="records"),
        "backtesting": df_bt[df_bt["Segmento"].str.contains("Costa|Nacional")].to_dict(orient="records"),
        "cantones": cantones_list,
    }

    json_path = out_dir / "alerta_ecuador.json"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # Exportar GeoJSON optimizado (221/221 cantones homologados, ~280 KB)
    gdf = cargar_geojson_homologado(localizar_archivo("ecuador_cantones_adm2.geojson"), ranking)
    gdf_clean = gdf[gdf["cod_canton"].notna()].drop_duplicates("cod_canton").copy()
    gdf_clean["geometry"] = gdf_clean.geometry.simplify(0.008, preserve_topology=True)
    geo_dict = json.loads(gdf_clean[["cod_canton", "canton", "provincia", "geometry"]].to_json())
    for feat in geo_dict["features"]:
        feat["geometry"]["coordinates"] = _redondear_coords(feat["geometry"]["coordinates"], 4)
        feat["properties"] = {
            "cod": feat["properties"]["cod_canton"],
            "nombre": feat["properties"]["canton"],
            "provincia": feat["properties"]["provincia"],
        }

    geo_path = out_dir / "ecuador_cantones.geojson"
    geo_path.write_text(json.dumps(geo_dict, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    print(f"Exportado JSON    : {json_path} ({json_path.stat().st_size / 1024:.1f} KB)")
    print(f"Exportado GeoJSON : {geo_path} ({geo_path.stat().st_size / 1024:.1f} KB, {len(geo_dict['features'])} cantones)")
    return json_path, geo_path


if __name__ == "__main__":
    exportar_datos_web()
