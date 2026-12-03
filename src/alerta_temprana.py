"""Motor analítico del Sistema de Alerta Temprana y Priorización Territorial.

Integra las cuatro fuentes oficiales limpias del Ecuador (MDI Homicidios 2014-2026,
MINEDUC Matrícula Inicio 2009-2025, MINEDUC Fin/Abandono 2009-2024 e INEC Población
Cantonal 2010-2035) sobre los 221 cantones oficiales (código DPA de 4 dígitos).

Uso rápido por terminal (demo en vivo):
    python -m src.alerta_temprana --canton "Esmeraldas"
    python -m src.alerta_temprana --provincia "Los Ríos"
    python -m src.alerta_temprana --top 10 --cuadrante "1. Alerta Crítica"
"""

from __future__ import annotations

import argparse
import re
import unicodedata
from pathlib import Path
from typing import Iterable, Optional

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.metrics import roc_auc_score, silhouette_score
from sklearn.preprocessing import MinMaxScaler, StandardScaler

PALETA_CUADRANTES: dict[str, str] = {
    "1. Alerta Crítica": "#DC2626",
    "2. Alerta Latente (Temprana)": "#F59E0B",
    "3. Brecha Estructural": "#2563EB",
    "4. Estable": "#94A3B8",
}

RECOMENDACIONES_CLUSTER: dict[str, str] = {
    "C1: Foco Violencia Letal Armada (Prevención Situacional Escolar)": (
        "Prioridad máxima de protección situacional: corredores escolares seguros en "
        "horario 06:00–18:00 (Policía Nacional + GAD), refuerzo de DECE para detección "
        "temprana de ausentismo adolescente, protocolos de continuidad flexible/híbrida "
        "ante episodios agudos y articulación con becas de retención fiscal."
    ),
    "C2: Transición Violencia / Entorno Urbano-Mixto (Alerta Temprana)": (
        "Intervención preventiva antes de que la escalada golpee la matrícula: "
        "monitoreo mensual de asistencia en colegios fiscales de cabeceras cantonales, "
        "escuelas para familias, mediación comunitaria y vigilancia de contagio desde "
        "cantones vecinos en Alerta Crítica."
    ),
    "C3: Brecha Rural Estructural (Acceso y Retención Rural)": (
        "Política educativa estructural (no securitaria): transporte y alimentación "
        "escolar rural, conectividad, oferta de Bachillerato cercano en parroquias "
        "dispersas, nivelación pedagógica contra no promoción y transferencias "
        "condicionadas a hogares rurales."
    ),
    "C4: Baja Violencia / Estabilidad Relativa": (
        "Seguimiento rutinario semestral con tablero de control: mantener monitoreo "
        "de umbrales Z-score ante posible desplazamiento geográfico ('efecto globo') "
        "y consolidar buenas prácticas de retención escolar."
    ),
}

# Equivalencias exactas entre shapeName de geoBoundaries ECU ADM2 y el catálogo INEC
ALIAS_GEOJSON_INEC: dict[str, str] = {
    "QUITO": "DISTRITO METROPOLITANO DE QUITO",
    "PELILEO": "SAN PEDRO DE PELILEO",
    "PILLARO": "SANTIAGO DE PILLARO",
    "YAGUACHI": "SAN JACINTO DE YAGUACHI",
    "PUEBLO VIEJO": "PUEBLOVIEJO",
    "GENERAL VILLAMIL": "PLAYAS",
    "RIO VERDE": "RIOVERDE",
    "URCUQUI": "SAN MIGUEL DE URCUQUI",
    "HUACA": "SAN PEDRO DE HUACA",
    "LOGROÑO": "LOGRONO",
    "ALFREDO BAQUERIZO MORENO": "ALFREDO BAQUERIZO MORENO JUJAN",
    "EMPALME": "EL EMPALME",
    "CRNEL MARCELINO MARIDUENA": "CORONEL MARCELINO MARIDUENA",
    "GNRAL ANTONIO ELIZALDE": "GENERAL ANTONIO ELIZALDE",
    "ORELLANA": "FRANCISCO DE ORELLANA",
}

ZONAS_NO_DELIMITADAS: set[str] = {"EL PIEDRERO", "LAS GOLONDRINAS", "MANGA DEL CURA"}


def normalizar_texto(texto: object) -> str:
    """Convierte texto a mayúsculas ASCII sin tildes ni caracteres especiales."""
    if pd.isna(texto):
        return ""
    s = str(texto).upper().strip()
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    s = re.sub(r"[^A-Z0-9 ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def encontrar_raiz_proyecto(inicio: Optional[Path] = None) -> Path:
    """Encuentra automáticamente la raíz del repositorio buscando data/clean."""
    origen = Path(inicio).resolve() if inicio else Path.cwd().resolve()
    candidatos = [origen, *origen.parents, Path(__file__).resolve().parents[1]]
    for carpeta in candidatos:
        if (carpeta / "data" / "clean").exists():
            return carpeta
    return origen


def localizar_archivo(nombre: str, extras: Optional[Iterable[str | Path]] = None) -> Path:
    """Localiza un archivo en el repositorio local, carpetas relativas o Google Drive."""
    raiz = encontrar_raiz_proyecto()
    carpetas: list[Path] = [
        raiz / "data" / "clean",
        raiz / "data" / "raw",
        raiz / "docs",
        raiz / "docs" / "diccionarios",
        Path("."),
        Path("output"),
        Path("data/clean"),
        Path("data/raw"),
        Path("../data/clean"),
        Path("../data/raw"),
    ]
    if extras:
        carpetas.extend(Path(p) for p in extras)
    for carpeta in carpetas:
        ruta = carpeta / nombre
        if ruta.exists():
            return ruta
    raise FileNotFoundError(
        f"No se encontró '{nombre}'. Verificado desde raíz '{raiz}' y rutas relativas."
    )


def construir_panel_maestro(
    extras: Optional[Iterable[str | Path]] = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Construye el panel cantonal 221 x 13 años (2014-2026) alineando Costa y Sierra.

    Reglas de alineación escolar:
      - Costa-Galápagos (año lectivo t a t+1): homicidios de mayo(t) a abril(t+1).
      - Sierra-Amazonía (año lectivo t a t+1): homicidios de septiembre(t) a agosto(t+1).
      - Año calendario 2026 (corte ene-oct): tasa anualizada multiplicando por 12/10.
    """
    mdi = pd.read_csv(
        localizar_archivo("mdi_homicidios_cantonal_mensual.csv", extras),
        dtype={"cod_canton": str, "cod_provincia": str},
    )
    mini = pd.read_csv(
        localizar_archivo("mineduc_inicio_cantonal.csv", extras),
        dtype={"cod_canton": str, "cod_provincia": str},
    )
    mfin = pd.read_csv(
        localizar_archivo("mineduc_fin_cantonal.csv", extras),
        dtype={"cod_canton": str, "cod_provincia": str},
    )
    inec = pd.read_csv(
        localizar_archivo("inec_poblacion_cantonal.csv", extras),
        dtype={"cod_canton": str, "cod_provincia": str},
    )

    for df in (mdi, mini, mfin, inec):
        df["cod_canton"] = df["cod_canton"].str.strip().str.zfill(4)
        if "cod_provincia" in df.columns:
            df["cod_provincia"] = df["cod_provincia"].str.strip().str.zfill(2)

    reg_cat = (
        mini[mini["anio_inicio"] >= 2022]
        .sort_values("anio_inicio")
        .groupby("cod_canton", as_index=False)
        .agg(
            regimen_predominante=("regimen_predominante", "last"),
            pct_matricula_costa=("pct_matricula_costa", "last"),
        )
    )
    cat_221 = (
        inec[inec["anio"] == 2024][["cod_canton", "canton", "cod_provincia", "provincia"]]
        .drop_duplicates()
        .merge(reg_cat, on="cod_canton", how="left")
    )
    cat_221["regimen_predominante"] = cat_221["regimen_predominante"].fillna("Sierra")

    mdi_reg = mdi.merge(cat_221[["cod_canton", "regimen_predominante"]], on="cod_canton", how="inner")
    mdi_reg["anio_lectivo_inicio"] = np.where(
        mdi_reg["regimen_predominante"] == "Costa",
        np.where(mdi_reg["mes"] >= 5, mdi_reg["anio"], mdi_reg["anio"] - 1),
        np.where(mdi_reg["mes"] >= 9, mdi_reg["anio"], mdi_reg["anio"] - 1),
    )

    mdi_lec = (
        mdi_reg.groupby(["cod_canton", "anio_lectivo_inicio"], as_index=False)
        .agg(
            hom_ciclo=("homicidios_total", "sum"),
            hom_arma_fuego_ciclo=("hom_arma_fuego", "sum"),
            hom_via_publica_ciclo=("hom_via_publica", "sum"),
            hom_horario_escolar_ciclo=("hom_horario_escolar_06_18", "sum"),
            hom_adol_12_17_ciclo=("hom_adolescentes_12_17", "sum"),
        )
        .rename(columns={"anio_lectivo_inicio": "anio"})
    )

    mdi_cal = mdi_reg.groupby(["cod_canton", "anio"], as_index=False).agg(
        hom_calendario=("homicidios_total", "sum"),
        hom_arma_fuego_cal=("hom_arma_fuego", "sum"),
        hom_via_publica_cal=("hom_via_publica", "sum"),
        hom_horario_escolar_cal=("hom_horario_escolar_06_18", "sum"),
        hom_adol_12_17_cal=("hom_adolescentes_12_17", "sum"),
    )

    grid = pd.MultiIndex.from_product(
        [sorted(cat_221["cod_canton"].unique()), range(2014, 2027)],
        names=["cod_canton", "anio"],
    ).to_frame(index=False)

    panel = (
        grid.merge(cat_221, on="cod_canton", how="left")
        .merge(
            inec[
                [
                    "cod_canton",
                    "anio",
                    "poblacion_total",
                    "pob_urbana",
                    "pob_rural",
                    "pct_pob_rural",
                    "pob_adolescentes_12_17",
                ]
            ],
            on=["cod_canton", "anio"],
            how="left",
        )
        .merge(mdi_cal, on=["cod_canton", "anio"], how="left")
        .merge(mdi_lec, on=["cod_canton", "anio"], how="left")
        .merge(
            mini[
                [
                    "cod_canton",
                    "anio_inicio",
                    "est_total",
                    "est_fiscal",
                    "est_particular",
                    "pct_fiscal",
                    "pct_rural",
                    "docentes_total",
                    "ratio_est_doc",
                    "ratio_fiscal",
                    "pct_est_saturados_25",
                    "var_est_anual_%",
                    "var_fiscal_anual_%",
                ]
            ].rename(columns={"anio_inicio": "anio"}),
            on=["cod_canton", "anio"],
            how="left",
        )
        .merge(
            mfin[
                [
                    "cod_canton",
                    "anio_inicio",
                    "est_fin_total",
                    "abandono_total",
                    "no_promovidos_total",
                    "tasa_abandono_%",
                    "tasa_no_promovidos_%",
                    "est_fin_fiscal",
                    "abandono_fiscal",
                    "tasa_abandono_fiscal_%",
                    "tasa_no_prom_fiscal_%",
                    "dif_abandono_fiscal_pp",
                ]
            ].rename(columns={"anio_inicio": "anio"}),
            on=["cod_canton", "anio"],
            how="left",
        )
    )

    hom_cols = [c for c in panel.columns if c.startswith("hom_")]
    panel[hom_cols] = panel[hom_cols].fillna(0).astype(int)

    factor_anual = np.where(panel["anio"] == 2026, 12.0 / 10.0, 1.0)
    panel["tasa_hom_cal_100k"] = (
        panel["hom_calendario"] * factor_anual / panel["poblacion_total"] * 100_000
    ).round(2)
    panel["tasa_hom_ciclo_100k"] = (
        panel["hom_ciclo"] / panel["poblacion_total"] * 100_000
    ).round(2)
    panel["tasa_hom_adol_cal_100k"] = (
        panel["hom_adol_12_17_cal"] * factor_anual / panel["pob_adolescentes_12_17"] * 100_000
    ).round(2)
    panel["pct_arma_fuego_cal"] = np.where(
        panel["hom_calendario"] > 0,
        (panel["hom_arma_fuego_cal"] / panel["hom_calendario"] * 100).round(2),
        0.0,
    )
    panel["pct_via_publica_cal"] = np.where(
        panel["hom_calendario"] > 0,
        (panel["hom_via_publica_cal"] / panel["hom_calendario"] * 100).round(2),
        0.0,
    )
    panel["pct_horario_escolar_cal"] = np.where(
        panel["hom_calendario"] > 0,
        (panel["hom_horario_escolar_cal"] / panel["hom_calendario"] * 100).round(2),
        0.0,
    )

    return panel, cat_221


def detectar_anomalias_locales(
    panel: pd.DataFrame,
    cat_221: pd.DataFrame,
    z_umbral: float = 2.0,
    min_casos: int = 5,
    piso_std: float = 3.0,
) -> pd.DataFrame:
    """Detecta brotes locales de violencia 2025-2026 vs línea base propia 2014-2020."""
    base_hist = (
        panel[panel["anio"].between(2014, 2020)]
        .groupby("cod_canton")["tasa_hom_cal_100k"]
        .agg(["mean", "std"])
        .reset_index()
    )
    base_hist.columns = ["cod_canton", "media_14_20", "std_14_20"]
    base_hist["std_ajust"] = base_hist["std_14_20"].clip(lower=piso_std)

    p25_26 = panel[panel["anio"].isin([2025, 2026])].pivot(
        index="cod_canton",
        columns="anio",
        values=["hom_calendario", "tasa_hom_cal_100k", "tasa_hom_adol_cal_100k"],
    )
    p25_26.columns = [f"{a}_{b}" for a, b in p25_26.columns]
    p25_26 = p25_26.reset_index()

    anom = cat_221.merge(base_hist, on="cod_canton").merge(p25_26, on="cod_canton")
    anom["tasa_25_26_prom"] = (
        (anom["tasa_hom_cal_100k_2025"] + anom["tasa_hom_cal_100k_2026"]) / 2.0
    ).round(2)
    anom["z_score_2025"] = (
        (anom["tasa_hom_cal_100k_2025"] - anom["media_14_20"]) / anom["std_ajust"]
    ).round(2)
    anom["z_score_2026"] = (
        (anom["tasa_hom_cal_100k_2026"] - anom["media_14_20"]) / anom["std_ajust"]
    ).round(2)
    anom["z_score_reciente"] = (
        (anom["tasa_25_26_prom"] - anom["media_14_20"]) / anom["std_ajust"]
    ).round(2)
    anom["alerta_anomalia"] = (anom["z_score_reciente"] >= z_umbral) & (
        (anom["hom_calendario_2025"] >= min_casos)
        | (anom["hom_calendario_2026"] >= min_casos)
    )
    return anom


def clasificar_cuadrantes_y_clusters(
    panel: pd.DataFrame,
    cat_221: pd.DataFrame,
    q_viol: float = 0.65,
    q_educ: float = 0.60,
    min_hom_25_26: int = 5,
    k_clusters: int = 4,
) -> dict[str, object]:
    """Calcula índices compuestos, matriz de 4 cuadrantes y clustering K-Means."""
    pre = (
        panel[panel["anio"].isin([2017, 2018, 2019])]
        .groupby("cod_canton", as_index=False)
        .agg(
            tasa_hom_pre=("tasa_hom_ciclo_100k", "mean"),
            aband_fisc_pre=("tasa_abandono_fiscal_%", "mean"),
            noprom_fisc_pre=("tasa_no_prom_fiscal_%", "mean"),
            est_fisc_2019=("est_fiscal", "last"),
        )
    )
    esc = (
        panel[panel["anio"].isin([2021, 2022, 2023])]
        .groupby("cod_canton", as_index=False)
        .agg(
            tasa_hom_esc=("tasa_hom_ciclo_100k", "mean"),
            aband_fisc_esc=("tasa_abandono_fiscal_%", "mean"),
            aband_fisc_2023=("tasa_abandono_fiscal_%", "last"),
            noprom_fisc_2023=("tasa_no_prom_fiscal_%", "last"),
        )
    )
    ini24 = panel[panel["anio"] == 2024][
        [
            "cod_canton",
            "est_fiscal",
            "ratio_fiscal",
            "pct_est_saturados_25",
            "pct_pob_rural",
            "poblacion_total",
        ]
    ].rename(columns={"est_fiscal": "est_fisc_2024", "poblacion_total": "pob_2024"})

    long_df = cat_221.merge(pre, on="cod_canton").merge(esc, on="cod_canton").merge(ini24, on="cod_canton")
    long_df["delta_hom_100k"] = (long_df["tasa_hom_esc"] - long_df["tasa_hom_pre"]).round(2)
    long_df["delta_aband_fisc_pp"] = (long_df["aband_fisc_esc"] - long_df["aband_fisc_pre"]).round(3)
    long_df["delta_aband_23_pre"] = (long_df["aband_fisc_2023"] - long_df["aband_fisc_pre"]).round(3)
    long_df["delta_noprom_23_pre"] = (long_df["noprom_fisc_2023"] - long_df["noprom_fisc_pre"]).round(3)
    long_df["var_mat_fisc_19_24_%"] = (
        (long_df["est_fisc_2024"] - long_df["est_fisc_2019"])
        / long_df["est_fisc_2019"].replace(0, np.nan)
        * 100
    ).round(2)
    long_df["perfil_urbano"] = np.where(
        long_df["pct_pob_rural"] < 35,
        "Urbano (<35% rural)",
        np.where(long_df["pct_pob_rural"] < 65, "Intermedio (35-65%)", "Rural (>=65% rural)"),
    )

    anom = detectar_anomalias_locales(panel, cat_221)
    ctx_rec = (
        panel[panel["anio"].between(2023, 2026)]
        .groupby("cod_canton", as_index=False)
        .agg(
            hom_23_26=("hom_calendario", "sum"),
            fuego_23_26=("hom_arma_fuego_cal", "sum"),
            viapub_23_26=("hom_via_publica_cal", "sum"),
            horesc_23_26=("hom_horario_escolar_cal", "sum"),
            adol_23_26=("hom_adol_12_17_cal", "sum"),
            tasa_adol_24_26=("tasa_hom_adol_cal_100k", "mean"),
        )
    )
    ctx_rec["pct_fuego_rec"] = np.where(
        ctx_rec["hom_23_26"] > 0, ctx_rec["fuego_23_26"] / ctx_rec["hom_23_26"] * 100, 0.0
    )
    ctx_rec["pct_viapub_rec"] = np.where(
        ctx_rec["hom_23_26"] > 0, ctx_rec["viapub_23_26"] / ctx_rec["hom_23_26"] * 100, 0.0
    )
    ctx_rec["pct_horesc_rec"] = np.where(
        ctx_rec["hom_23_26"] > 0, ctx_rec["horesc_23_26"] / ctx_rec["hom_23_26"] * 100, 0.0
    )

    m221 = long_df.merge(
        anom[
            [
                "cod_canton",
                "media_14_20",
                "hom_calendario_2025",
                "tasa_hom_cal_100k_2025",
                "hom_calendario_2026",
                "tasa_hom_cal_100k_2026",
                "tasa_25_26_prom",
                "z_score_reciente",
                "alerta_anomalia",
            ]
        ],
        on="cod_canton",
    ).merge(ctx_rec, on="cod_canton")

    mm = MinMaxScaler()
    m221["log_tasa_25_26"] = np.log1p(m221["tasa_25_26_prom"].clip(lower=0))
    m221["z_pos"] = m221["z_score_reciente"].clip(lower=0, upper=25)
    m221["log_tasa_adol"] = np.log1p(m221["tasa_adol_24_26"].fillna(0).clip(lower=0))

    v_scaled = mm.fit_transform(m221[["log_tasa_25_26", "z_pos", "log_tasa_adol"]])
    m221["indice_violencia"] = (
        (0.50 * v_scaled[:, 0] + 0.30 * v_scaled[:, 1] + 0.20 * v_scaled[:, 2]) * 100
    ).round(1)

    m221["aband_23_c"] = m221["aband_fisc_2023"].fillna(m221["aband_fisc_2023"].median()).clip(0, 10)
    m221["deter_aband"] = m221["delta_aband_23_pre"].fillna(0).clip(0, 5)
    m221["caida_mat_pos"] = (-m221["var_mat_fisc_19_24_%"].fillna(0)).clip(0, 35)

    e_scaled = mm.fit_transform(m221[["aband_23_c", "deter_aband", "caida_mat_pos"]])
    m221["indice_brecha_educ"] = (
        (0.45 * e_scaled[:, 0] + 0.30 * e_scaled[:, 1] + 0.25 * e_scaled[:, 2]) * 100
    ).round(1)

    umb_v = float(m221["indice_violencia"].quantile(q_viol))
    umb_e = float(m221["indice_brecha_educ"].quantile(q_educ))
    tiene_masa = (m221["hom_calendario_2025"] + m221["hom_calendario_2026"]) >= min_hom_25_26

    m221["cuadrante"] = np.where(
        (m221["indice_violencia"] >= umb_v) & tiene_masa & (m221["indice_brecha_educ"] >= umb_e),
        "1. Alerta Crítica",
        np.where(
            (m221["indice_violencia"] >= umb_v) & tiene_masa & (m221["indice_brecha_educ"] < umb_e),
            "2. Alerta Latente (Temprana)",
            np.where(
                m221["indice_brecha_educ"] >= umb_e,
                "3. Brecha Estructural",
                "4. Estable",
            ),
        ),
    )
    m221["score_prioridad_critica"] = (
        0.55 * m221["indice_violencia"] + 0.45 * m221["indice_brecha_educ"]
    ).round(1)

    feat_clust = [
        "log_tasa_25_26",
        "pct_fuego_rec",
        "pct_viapub_rec",
        "pct_horesc_rec",
        "log_tasa_adol",
        "aband_23_c",
        "caida_mat_pos",
        "pct_pob_rural",
        "ratio_fiscal",
    ]
    X_raw = m221[feat_clust].copy().fillna(m221[feat_clust].median())
    X_std = StandardScaler().fit_transform(X_raw)

    sil_scores = {
        k: round(float(silhouette_score(X_std, KMeans(n_clusters=k, random_state=42, n_init=20).fit_predict(X_std))), 3)
        for k in (3, 4, 5)
    }

    km = KMeans(n_clusters=k_clusters, random_state=42, n_init=30).fit(X_std)
    m221["cluster_id"] = km.labels_

    prof = (
        m221.groupby("cluster_id")
        .agg(
            cantones=("cod_canton", "count"),
            tasa_25_26=("tasa_25_26_prom", "mean"),
            pct_fuego=("pct_fuego_rec", "mean"),
            pct_horesc=("pct_horesc_rec", "mean"),
            tasa_adol=("tasa_adol_24_26", "mean"),
            aband_2023=("aband_fisc_2023", "mean"),
            noprom_2023=("noprom_fisc_2023", "mean"),
            var_mat=("var_mat_fisc_19_24_%", "mean"),
            pct_rural=("pct_pob_rural", "mean"),
            ratio_fisc=("ratio_fiscal", "mean"),
        )
        .round(2)
    )

    orden_v = prof["tasa_25_26"].sort_values(ascending=False).index.tolist()
    c_max_v, c_sec_v = orden_v[0], orden_v[1]
    rest = orden_v[2:]
    c_rur = prof.loc[rest, "pct_rural"].idxmax()
    c_est = [c for c in rest if c != c_rur][0]

    mapa_cluster = {
        c_max_v: "C1: Foco Violencia Letal Armada (Prevención Situacional Escolar)",
        c_sec_v: "C2: Transición Violencia / Entorno Urbano-Mixto (Alerta Temprana)",
        c_rur: "C3: Brecha Rural Estructural (Acceso y Retención Rural)",
        c_est: "C4: Baja Violencia / Estabilidad Relativa",
    }
    m221["cluster_nombre"] = m221["cluster_id"].map(mapa_cluster)
    prof["perfil"] = prof.index.map(mapa_cluster)

    return {
        "m221": m221,
        "long_df": long_df,
        "anom": anom,
        "prof": prof,
        "sil_scores": sil_scores,
        "umb_v": umb_v,
        "umb_e": umb_e,
    }


def cargar_geojson_homologado(geojson_path: str | Path, m221: pd.DataFrame):
    """Empareja los 221 cantones oficiales INEC con geoBoundaries ECU ADM2 (100% cobertura).

    Resuelve tanto alias nominales (El Empalme, Jujan, Francisco de Orellana, etc.) como
    homónimos geográficos (Bolívar en Carchi vs Manabí; Olmedo en Loja vs Manabí)
    mediante latitud del centroide.
    """
    import geopandas as gpd

    gdf = gpd.read_file(geojson_path).copy()
    gdf["key_norm"] = gdf["shapeName"].apply(normalizar_texto).replace(ALIAS_GEOJSON_INEC)

    # Desambiguación geográfica de homónimos exactos usando latitud de punto representativo
    cent_y = gdf.geometry.representative_point().y
    gdf["cod_canton_geo"] = pd.Series(pd.NA, index=gdf.index, dtype="object")

    # Bolívar: Carchi (0402, lat > 0) vs Manabí (1302, lat < 0)
    mask_bol = gdf["key_norm"] == "BOLIVAR"
    gdf.loc[mask_bol & (cent_y > 0), "cod_canton_geo"] = "0402"
    gdf.loc[mask_bol & (cent_y <= 0), "cod_canton_geo"] = "1302"

    # Olmedo: Manabí (1318, lat > -2.5) vs Loja (1116, lat <= -2.5)
    mask_olm = gdf["key_norm"] == "OLMEDO"
    gdf.loc[mask_olm & (cent_y > -2.5), "cod_canton_geo"] = "1318"
    gdf.loc[mask_olm & (cent_y <= -2.5), "cod_canton_geo"] = "1116"

    # Mapeo único para los demás 217 cantones no homónimos
    m221_c = m221.copy()
    m221_c["key_norm"] = m221_c["canton"].apply(normalizar_texto)
    unicos = m221_c[~m221_c["key_norm"].isin({"BOLIVAR", "OLMEDO"})].drop_duplicates("key_norm")
    mapa_cod = dict(zip(unicos["key_norm"], unicos["cod_canton"]))
    gdf["cod_canton"] = gdf["cod_canton_geo"].fillna(gdf["key_norm"].map(mapa_cod))

    cols_merge = [
        "cod_canton",
        "canton",
        "provincia",
        "regimen_predominante",
        "cuadrante",
        "cluster_nombre",
        "tasa_25_26_prom",
        "aband_fisc_2023",
        "noprom_fisc_2023",
        "z_score_reciente",
        "score_prioridad_critica",
    ]
    gdf_m = gdf.merge(m221[cols_merge], on="cod_canton", how="left")
    gdf_m["es_znd"] = gdf_m["key_norm"].isin(ZONAS_NO_DELIMITADAS)
    return gdf_m


def ejecutar_backtesting_alerta(
    panel: pd.DataFrame,
    z_umbral: float = 2.0,
    min_casos: int = 5,
    min_pob: int = 15_000,
) -> pd.DataFrame:
    """Validación fuera de muestra (backtesting): ¿alertas 2021-2022 anticipaban deterioro 2023-2024?

    Usa exclusivamente violencia hasta 2022 (Z-score 2021-2022 vs línea base 2014-2019)
    para evaluar su capacidad predictiva sobre resultados educativos posteriores (2023-2024).
    """
    base = (
        panel[panel["anio"].between(2014, 2019)]
        .groupby("cod_canton")["tasa_hom_cal_100k"]
        .agg(["mean", "std"])
        .reset_index()
    )
    base.columns = ["cod_canton", "media_14_19", "std_14_19"]
    base["std_ajust"] = base["std_14_19"].clip(lower=3.0)

    sig_21_22 = (
        panel[panel["anio"].isin([2021, 2022])]
        .groupby("cod_canton", as_index=False)
        .agg(
            tasa_21_22=("tasa_hom_cal_100k", "mean"),
            hom_21_22_max=("hom_calendario", "max"),
            regimen=("regimen_predominante", "first"),
            pob_2022=("poblacion_total", "last"),
        )
    )

    pre_edu = (
        panel[panel["anio"].isin([2017, 2018, 2019])]
        .groupby("cod_canton", as_index=False)
        .agg(aband_pre=("tasa_abandono_fiscal_%", "mean"), est_2019=("est_fiscal", "last"))
    )
    fut_23 = panel[panel["anio"] == 2023][
        ["cod_canton", "tasa_abandono_fiscal_%", "tasa_no_prom_fiscal_%", "dif_abandono_fiscal_pp"]
    ].rename(
        columns={
            "tasa_abandono_fiscal_%": "aband_2023",
            "tasa_no_prom_fiscal_%": "noprom_2023",
            "dif_abandono_fiscal_pp": "dif_aband_2023",
        }
    )
    fut_24 = panel[panel["anio"] == 2024][["cod_canton", "est_fiscal", "var_fiscal_anual_%"]].rename(
        columns={"est_fiscal": "est_2024", "var_fiscal_anual_%": "var_mat_2024"}
    )

    bt = (
        sig_21_22.merge(base, on="cod_canton")
        .merge(pre_edu, on="cod_canton")
        .merge(fut_23, on="cod_canton")
        .merge(fut_24, on="cod_canton")
    )
    bt["z_21_22"] = (bt["tasa_21_22"] - bt["media_14_19"]) / bt["std_ajust"]
    bt["alerta_21_22"] = (bt["z_21_22"] >= z_umbral) & (bt["hom_21_22_max"] >= min_casos)
    bt["delta_aband_23_pre"] = bt["aband_2023"] - bt["aband_pre"]
    bt["caida_mat_2024"] = -bt["var_mat_2024"]

    bt = bt[bt["pob_2022"] >= min_pob].copy()

    resultados = []
    objetivos = [
        ("aband_2023", "Alto abandono fiscal 2023 (Top 25%)"),
        ("noprom_2023", "Alta no promoción fiscal 2023 (Top 25%)"),
        ("dif_aband_2023", "Repunte anual de abandono 2023 (Top 25%)"),
        ("caida_mat_2024", "Caída anual matrícula fiscal 2024 (Top 25%)"),
    ]
    for seg_lbl, sub in [
        ("Nacional (>=15k hab)", bt),
        ("Régimen Costa (>=15k hab)", bt[bt["regimen"] == "Costa"]),
        ("Régimen Sierra (>=15k hab)", bt[bt["regimen"] == "Sierra"]),
    ]:
        for col_y, desc_y in objetivos:
            d = sub[["z_21_22", "alerta_21_22", col_y]].dropna()
            if len(d) < 20 or d["alerta_21_22"].sum() < 3:
                continue
            corte = d[col_y].quantile(0.75)
            y_bin = (d[col_y] >= corte).astype(int)
            pred = d["alerta_21_22"].astype(int)
            tp = int(((pred == 1) & (y_bin == 1)).sum())
            n_pred = int(pred.sum())
            n_pos = int(y_bin.sum())
            tasa_base = n_pos / len(d)
            prec = tp / n_pred if n_pred else 0.0
            rec = tp / n_pos if n_pos else 0.0
            lift = prec / tasa_base if tasa_base > 0 else np.nan
            auc = roc_auc_score(y_bin, d["z_21_22"]) if y_bin.nunique() == 2 else np.nan
            g_alerta = d.loc[d["alerta_21_22"], col_y]
            g_no = d.loc[~d["alerta_21_22"], col_y]
            _, p_mw = stats.mannwhitneyu(g_alerta, g_no, alternative="greater")
            resultados.append(
                {
                    "Segmento": seg_lbl,
                    "Objetivo_Futuro_2023_2024": desc_y,
                    "N": len(d),
                    "Alertados_21_22": n_pred,
                    "Media_Alertados": round(float(g_alerta.mean()), 2),
                    "Media_No_Alertados": round(float(g_no.mean()), 2),
                    "Precision_%": round(prec * 100, 1),
                    "Recall_%": round(rec * 100, 1),
                    "Lift_vs_Azar": round(float(lift), 2),
                    "ROC_AUC": round(float(auc), 3),
                    "p_MannWhitney": round(float(p_mw), 4),
                }
            )
    return pd.DataFrame(resultados)


def ejecutar_modelos_controlados(m221: pd.DataFrame) -> pd.DataFrame:
    """Regresiones OLS con errores estándar robustos (HC3) controlando ruralidad, población y saturación."""
    import statsmodels.api as sm

    df = m221.copy()
    df["log_tasa_esc"] = np.log1p(df["tasa_hom_esc"].clip(lower=0))
    df["log_pob"] = np.log(df["pob_2024"].clip(lower=1))
    df["es_costa"] = (df["regimen_predominante"] == "Costa").astype(float)

    especificaciones = [
        ("Abandono fiscal 2023 (%)", "aband_fisc_2023", "Nacional (221)", ["log_tasa_esc", "pct_pob_rural", "log_pob", "ratio_fiscal", "es_costa"]),
        ("Abandono fiscal 2023 (%)", "aband_fisc_2023", "Régimen Costa (117)", ["log_tasa_esc", "pct_pob_rural", "log_pob", "ratio_fiscal"]),
        ("Abandono fiscal 2023 (%)", "aband_fisc_2023", "Régimen Sierra (104)", ["log_tasa_esc", "pct_pob_rural", "log_pob", "ratio_fiscal"]),
        ("No promovidos fiscal 2023 (%)", "noprom_fisc_2023", "Nacional (221)", ["log_tasa_esc", "pct_pob_rural", "log_pob", "ratio_fiscal", "es_costa"]),
        ("Δ Abandono 2023 vs 2017-19 (pp)", "delta_aband_23_pre", "Régimen Costa (117)", ["delta_hom_100k", "pct_pob_rural", "log_pob", "ratio_fiscal"]),
        ("Δ Abandono 2023 vs 2017-19 (pp)", "delta_aband_23_pre", "Régimen Sierra (104)", ["delta_hom_100k", "pct_pob_rural", "log_pob", "ratio_fiscal"]),
    ]

    filas = []
    for nombre_y, col_y, seg, x_cols in especificaciones:
        sub = df if "Nacional" in seg else df[df["regimen_predominante"] == ("Costa" if "Costa" in seg else "Sierra")]
        d = sub[[col_y, *x_cols]].dropna()
        X = sm.add_constant(d[x_cols])
        modelo = sm.OLS(d[col_y], X).fit(cov_type="HC3")
        var_viol = x_cols[0]
        filas.append(
            {
                "Variable_Dependiente": nombre_y,
                "Segmento": seg,
                "N": int(modelo.nobs),
                "Predictor_Violencia": var_viol,
                "Beta_Violencia": round(float(modelo.params[var_viol]), 4),
                "p_Violencia_HC3": round(float(modelo.pvalues[var_viol]), 4),
                "Beta_Ruralidad": round(float(modelo.params["pct_pob_rural"]), 4),
                "p_Ruralidad_HC3": round(float(modelo.pvalues["pct_pob_rural"]), 4),
                "R2_Ajustado": round(float(modelo.rsquared_adj), 3),
            }
        )
    return pd.DataFrame(filas)


def consultar_canton(
    consulta: str,
    ranking_df: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    """Busca uno o más cantones por código DPA (4 dígitos) o nombre parcial."""
    if ranking_df is None:
        ranking_df = pd.read_csv(
            localizar_archivo("ranking_221_cantones_alerta_temprana.csv"),
            dtype={"cod_canton": str, "cod_provincia": str},
        )
    df = ranking_df.copy()
    q_norm = normalizar_texto(consulta)
    if consulta.strip().isdigit():
        cod = consulta.strip().zfill(4)
        return df[df["cod_canton"] == cod]
    return df[df["canton"].apply(normalizar_texto).str.contains(q_norm, na=False)]


def imprimir_ficha_canton(consulta: str, ranking_df: Optional[pd.DataFrame] = None) -> None:
    """Imprime en consola una ficha ejecutiva de alerta temprana para un cantón."""
    res = consultar_canton(consulta, ranking_df)
    if res.empty:
        print(f"No se encontró ningún cantón coincidente con '{consulta}'.")
        return
    for _, r in res.iterrows():
        rec = RECOMENDACIONES_CLUSTER.get(r["cluster_nombre"], "Seguimiento territorial.")
        print("=" * 78)
        print(f"CANTÓN: {r['canton']} ({r['provincia']}) | DPA: {r['cod_canton']} | Régimen: {r['regimen_predominante']}")
        print(f"CUADRANTE : {r['cuadrante']} (Score Prioridad Crítica: {r['score_prioridad_critica']:.1f}/100)")
        print(f"CLÚSTER   : {r['cluster_nombre']}")
        print("-" * 78)
        print(
            f"Violencia 2025-26 : Tasa prom. {r['tasa_25_26_prom']:.1f}/100k | "
            f"Z-score local: {r['z_score_reciente']:+.1f} | "
            f"Índice Violencia: {r['indice_violencia']:.1f}/100"
        )
        print(
            f"Contexto 2023-26  : Arma de fuego {r['pct_fuego_rec']:.1f}% | "
            f"Horario escolar {r['pct_horesc_rec']:.1f}% | "
            f"Tasa adolescentes 12-17: {r['tasa_adol_24_26']:.1f}/100k"
        )
        print(
            f"Educación Fiscal  : Abandono 2023: {r['aband_fisc_2023']:.2f}% "
            f"(Δ vs 17-19: {r['delta_aband_23_pre']:+.2f} pp) | "
            f"No prom.: {r['noprom_fisc_2023']:.2f}% | "
            f"Var. Matr. 19-24: {r['var_mat_fisc_19_24_%']:+.1f}%"
        )
        print(
            f"Demografía        : Población 2024: {int(r['pob_2024']):,} | "
            f"Ruralidad: {r['pct_pob_rural']:.1f}% | Ratio Est/Doc Fiscal: {r['ratio_fiscal']:.1f}"
        )
        print(f"RECOMENDACIÓN     : {rec}")
    print("=" * 78)


def _cli() -> None:
    parser = argparse.ArgumentParser(
        description="Consulta rápida del Sistema de Alerta Temprana Cantonal (Ecuador)."
    )
    parser.add_argument("--canton", type=str, help="Nombre o código DPA del cantón (ej. 'Durán' o '0907').")
    parser.add_argument("--provincia", type=str, help="Filtrar cantones de una provincia.")
    parser.add_argument("--cuadrante", type=str, help="Filtrar por texto del cuadrante (ej. 'Crítica' o 'Latente').")
    parser.add_argument("--top", type=int, default=10, help="Número de cantones a listar (default: 10).")
    args = parser.parse_args()

    df = pd.read_csv(
        localizar_archivo("ranking_221_cantones_alerta_temprana.csv"),
        dtype={"cod_canton": str, "cod_provincia": str},
    )
    if args.canton:
        imprimir_ficha_canton(args.canton, df)
        return
    if args.provincia:
        q = normalizar_texto(args.provincia)
        df = df[df["provincia"].apply(normalizar_texto).str.contains(q, na=False)]
    if args.cuadrante:
        q = normalizar_texto(args.cuadrante)
        df = df[df["cuadrante"].apply(normalizar_texto).str.contains(q, na=False)]

    cols = [
        "cod_canton",
        "canton",
        "provincia",
        "cuadrante",
        "tasa_25_26_prom",
        "z_score_reciente",
        "aband_fisc_2023",
        "score_prioridad_critica",
    ]
    print(df.sort_values("score_prioridad_critica", ascending=False)[cols].head(args.top).to_string(index=False))


if __name__ == "__main__":
    _cli()
