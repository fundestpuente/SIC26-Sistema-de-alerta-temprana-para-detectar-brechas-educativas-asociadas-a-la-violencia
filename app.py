"""Aplicación Web Interactiva — Sistema de Alerta Temprana Cantonal (Ecuador 2014–2026).

Ejecución local:
    streamlit run app.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

RAIZ_REPO = Path(__file__).resolve().parent
if str(RAIZ_REPO) not in sys.path:
    sys.path.insert(0, str(RAIZ_REPO))

from src.alerta_temprana import (
    PALETA_CUADRANTES,
    RECOMENDACIONES_CLUSTER,
    cargar_geojson_homologado,
    ejecutar_backtesting_alerta,
    ejecutar_modelos_controlados,
    localizar_archivo,
)
from src.modelo_predictivo import (
    ArtefactoModeloML,
    entrenar_y_evaluar_modelo,
    simular_escenario_canton,
)

st.set_page_config(
    page_title="Alerta Temprana Educativa y Violencia — Ecuador (221 Cantones)",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Estilos limpios de tarjeta ejecutiva
st.markdown(
    """
    <style>
      .block-container { padding-top: 1.4rem; padding-bottom: 2rem; }
      div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 12px 16px;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
      }
      .badge-crit { background:#FEE2E2; color:#991B1B; padding:4px 10px; border-radius:999px; font-weight:700; font-size:0.85rem; }
      .badge-lat  { background:#FEF3C7; color:#92400E; padding:4px 10px; border-radius:999px; font-weight:700; font-size:0.85rem; }
      .badge-est  { background:#DBEAFE; color:#1E40AF; padding:4px 10px; border-radius:999px; font-weight:700; font-size:0.85rem; }
      .badge-ok   { background:#F1F5F9; color:#334155; padding:4px 10px; border-radius:999px; font-weight:700; font-size:0.85rem; }
      .card-rec {
        background: #FFFFFF;
        border-left: 4px solid #DC2626;
        border-top: 1px solid #E2E8F0;
        border-right: 1px solid #E2E8F0;
        border-bottom: 1px solid #E2E8F0;
        border-radius: 8px;
        padding: 14px 16px;
        margin-top: 8px;
      }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Cargando panel cantonal oficial (221 cantones)...")
def cargar_datos_base() -> tuple[pd.DataFrame, pd.DataFrame]:
    panel = pd.read_csv(
        localizar_archivo("panel_cantonal_violencia_educacion.csv"),
        dtype={"cod_canton": str, "cod_provincia": str},
    )
    ranking = pd.read_csv(
        localizar_archivo("ranking_221_cantones_alerta_temprana.csv"),
        dtype={"cod_canton": str, "cod_provincia": str},
    )
    return panel, ranking


@st.cache_resource(show_spinner="Entrenando y validando modelo predictivo (LR + Random Forest)...")
def cargar_modelo_ml() -> ArtefactoModeloML:
    panel, ranking = cargar_datos_base()
    return entrenar_y_evaluar_modelo(panel=panel, ranking_df=ranking, exportar=False)


@st.cache_data(show_spinner="Preparando cartografía homologada 221/221 cantones...")
def cargar_geojson_continental(_ranking: pd.DataFrame) -> dict:
    gdf = cargar_geojson_homologado(
        localizar_archivo("ecuador_cantones_adm2.geojson"), _ranking
    )
    # Ecuador continental (lon > -82) + simplificación suave para renderizado rápido en Plotly
    gdf_cont = gdf[(gdf["cod_canton"].notna()) & (gdf.geometry.representative_point().x > -82)].copy()
    gdf_cont["geometry"] = gdf_cont.geometry.simplify(0.004, preserve_topology=True)
    return json.loads(gdf_cont[["cod_canton", "canton", "geometry"]].to_json())


@st.cache_data(show_spinner="Calculando validación estadística y backtesting...")
def cargar_evidencia_estadistica(panel: pd.DataFrame, ranking: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    return ejecutar_modelos_controlados(ranking), ejecutar_backtesting_alerta(panel)


def badge_cuadrante(cuad: str) -> str:
    if "Crítica" in cuad:
        return f'<span class="badge-crit">{cuad}</span>'
    if "Latente" in cuad:
        return f'<span class="badge-lat">{cuad}</span>'
    if "Estructural" in cuad:
        return f'<span class="badge-est">{cuad}</span>'
    return f'<span class="badge-ok">{cuad}</span>'


# Carga inicial en memoria (rápida y cacheada)
panel, ranking_raw = cargar_datos_base()
artefacto = cargar_modelo_ml()
df_ml = artefacto.predicciones_221.copy()
geojson_ecu = cargar_geojson_continental(ranking_raw)

# ---------------------------------------------------------------------------
# SIDEBAR: FILTROS Y METADATOS DEL MODELO EN VIVO
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🛡️ Panel de Control")
    st.caption("Samsung Innovation Campus — Ecuador 2026 (Sección ECB)")

    reg_sel = st.selectbox("Régimen escolar", ["Todos", "Costa", "Sierra"], index=0)
    provs = ["Todas"] + sorted(df_ml["provincia"].dropna().unique().tolist())
    prov_sel = st.selectbox("Provincia", provs, index=0)

    cuad_opts = list(PALETA_CUADRANTES.keys())
    cuad_sel = st.multiselect("Cuadrante de alerta", cuad_opts, default=cuad_opts)

    riesgo_opts = ["Alto (>=60%)", "Moderado (35–60%)", "Bajo (<35%)"]
    riesgo_sel = st.multiselect("Nivel de riesgo ML (t+1)", riesgo_opts, default=riesgo_opts)

    st.divider()
    met_ens = artefacto.metricas_validacion.iloc[0]
    st.markdown("#### 🤖 Modelo Predictivo en Vivo")
    st.markdown(
        f"- **Algoritmo:** Ensamble LR + Random Forest\n"
        f"- **Validación temporal (`Test = 2023`):**\n"
        f"  - ROC-AUC Nacional: **`{met_ens['ROC_AUC_Nacional']:.3f}`**\n"
        f"  - ROC-AUC Costa: **`{met_ens['ROC_AUC_Costa']:.3f}`**\n"
        f"  - Recall (`≥50%`): **`{met_ens['Recall_50']*100:.0f}%`**\n"
        f"- **Cartografía:** `221/221` cantones (100%)"
    )
    st.info(
        "**Rigor metodológico:** Los resultados miden **asociación territorial y riesgo "
        "para priorización operativa** (MINEDUC / GADs), no causalidad individual."
    )

# Aplicar filtros globales
df_f = df_ml.copy()
if reg_sel != "Todos":
    df_f = df_f[df_f["regimen_predominante"] == reg_sel]
if prov_sel != "Todas":
    df_f = df_f[df_f["provincia"] == prov_sel]
if cuad_sel:
    df_f = df_f[df_f["cuadrante"].isin(cuad_sel)]
if riesgo_sel:
    df_f = df_f[df_f["nivel_riesgo_ml"].isin(riesgo_sel)]

# ---------------------------------------------------------------------------
# ENCABEZADO Y KPIS PRINCIPALES
# ---------------------------------------------------------------------------
st.title("🛡️ Sistema de Alerta Temprana y Priorización Territorial — Ecuador")
st.caption(
    "Brechas educativas fiscales asociadas a la violencia letal cantonal (MDI 2014–2026 · MINEDUC 2009–2025 · INEC Rev. 2024)"
)

k1, k2, k3, k4, k5 = st.columns(5)
n_crit = int((df_f["cuadrante"] == "1. Alerta Crítica").sum())
n_lat = int((df_f["cuadrante"] == "2. Alerta Latente (Temprana)").sum())
est_prio = df_f[df_f["cuadrante"].isin(["1. Alerta Crítica", "2. Alerta Latente (Temprana)"])]["est_fisc_2024"].sum()
n_alto_ml = int((df_f["prob_riesgo_ml_%"] >= 60.0).sum())

k1.metric("Cantones visibles", f"{len(df_f)} / 221")
k2.metric("Alerta Crítica", f"{n_crit}", delta="Intervención inmediata", delta_color="inverse")
k3.metric("Alerta Latente (2025–26)", f"{n_lat}", delta="Prevención temprana", delta_color="off")
k4.metric("Riesgo ML Alto (≥60%)", f"{n_alto_ml}", delta="Modelo t → t+1", delta_color="inverse")
k5.metric("Est. fiscales en alerta", f"{est_prio/1e6:.2f}M" if est_prio >= 1e6 else f"{int(est_prio):,}")

# ---------------------------------------------------------------------------
# PESTAÑAS PRINCIPALES
# ---------------------------------------------------------------------------
tab_mapa, tab_sim, tab_rank, tab_val = st.tabs(
    [
        "🗺️ Mapa Nacional y Cuadrantes",
        "🔍 Explorador y Simulador ML en Vivo",
        "🏆 Rankings y Descarga CSV",
        "📊 Validación Empírica y Modelo ML",
    ]
)

# === TAB 1: MAPA INTERACTIVO Y MATRIZ DE CUADRANTES ===
with tab_mapa:
    col_m1, col_m2 = st.columns([1.05, 1.15], gap="large")

    with col_m1:
        st.subheader("Mapa Cantonal Interactivo (Ecuador Continental)")
        capa = st.radio(
            "Capa a visualizar:",
            [
                "Cuadrante de Alerta Temprana",
                "Probabilidad de Riesgo ML (%)",
                "Tasa Homicidios 2025–2026 (/100k)",
                "Abandono Escolar Fiscal 2023 (%)",
                "Homicidios Adolescentes 12–17 (/100k)",
            ],
            horizontal=False,
        )

        hover_cols = {
            "cod_canton": True,
            "provincia": True,
            "regimen_predominante": True,
            "cuadrante": True,
            "tasa_25_26_prom": ":.1f",
            "z_score_reciente": ":+.1f",
            "aband_fisc_2023": ":.2f",
            "prob_riesgo_ml_%": ":.1f",
            "est_fisc_2024": ":,.0f",
        }
        labels_map = {
            "cod_canton": "DPA",
            "provincia": "Provincia",
            "regimen_predominante": "Régimen",
            "cuadrante": "Cuadrante",
            "tasa_25_26_prom": "Tasa hom. 25–26 (/100k)",
            "z_score_reciente": "Z-score local",
            "aband_fisc_2023": "Abandono fiscal 2023 (%)",
            "prob_riesgo_ml_%": "Prob. Riesgo ML (%)",
            "tasa_adol_24_26": "Hom. adolescentes (/100k)",
            "est_fisc_2024": "Est. fiscales 2024",
        }

        if df_f.empty:
            st.warning("No hay cantones que coincidan con los filtros actuales.")
        else:
            if capa == "Cuadrante de Alerta Temprana":
                fig_map = px.choropleth(
                    df_f,
                    geojson=geojson_ecu,
                    locations="cod_canton",
                    featureidkey="properties.cod_canton",
                    color="cuadrante",
                    color_discrete_map=PALETA_CUADRANTES,
                    category_orders={"cuadrante": list(PALETA_CUADRANTES.keys())},
                    hover_name="canton",
                    hover_data=hover_cols,
                    labels=labels_map,
                )
            else:
                col_num, escala = {
                    "Probabilidad de Riesgo ML (%)": ("prob_riesgo_ml_%", "YlOrRd"),
                    "Tasa Homicidios 2025–2026 (/100k)": ("tasa_25_26_prom", "Reds"),
                    "Abandono Escolar Fiscal 2023 (%)": ("aband_fisc_2023", "Blues"),
                    "Homicidios Adolescentes 12–17 (/100k)": ("tasa_adol_24_26", "OrRd"),
                }[capa]
                fig_map = px.choropleth(
                    df_f,
                    geojson=geojson_ecu,
                    locations="cod_canton",
                    featureidkey="properties.cod_canton",
                    color=col_num,
                    color_continuous_scale=escala,
                    hover_name="canton",
                    hover_data=hover_cols,
                    labels=labels_map,
                )

            fig_map.update_geos(fitbounds="locations", visible=False)
            fig_map.update_layout(
                margin=dict(l=0, r=0, t=8, b=0),
                height=520,
                legend=dict(orientation="h", yanchor="bottom", y=-0.06, xanchor="center", x=0.5, title=""),
                paper_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig_map, width="stretch")

    with col_m2:
        st.subheader("Matriz Bivariada de 4 Cuadrantes")
        st.caption("Tamaño de burbuja proporcional a la matrícula fiscal 2024. Pasa el cursor para inspeccionar cada cantón.")
        if not df_f.empty:
            umb_v = float(df_ml["indice_violencia"].quantile(0.65))
            umb_e = float(df_ml["indice_brecha_educ"].quantile(0.60))

            fig_sc = px.scatter(
                df_f,
                x="indice_violencia",
                y="indice_brecha_educ",
                size=df_f["est_fisc_2024"].fillna(1000).clip(lower=1000),
                size_max=42,
                color="cuadrante",
                color_discrete_map=PALETA_CUADRANTES,
                category_orders={"cuadrante": list(PALETA_CUADRANTES.keys())},
                hover_name="canton",
                hover_data={
                    "provincia": True,
                    "regimen_predominante": True,
                    "tasa_25_26_prom": ":.1f",
                    "aband_fisc_2023": ":.2f",
                    "prob_riesgo_ml_%": ":.1f",
                    "indice_violencia": ":.1f",
                    "indice_brecha_educ": ":.1f",
                },
                labels={
                    "indice_violencia": "Índice de Presión de Violencia Letal 2025–2026 (0–100)",
                    "indice_brecha_educ": "Índice de Brecha y Deterioro Educativo Fiscal (0–100)",
                    "cuadrante": "Perfil",
                },
            )
            fig_sc.add_vline(x=umb_v, line_dash="dash", line_color="#334155", opacity=0.7)
            fig_sc.add_hline(y=umb_e, line_dash="dash", line_color="#334155", opacity=0.7)
            fig_sc.update_layout(
                height=520,
                margin=dict(l=10, r=10, t=12, b=10),
                legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0, title=""),
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig_sc, width="stretch")

        # Resumen compacto por cuadrante
        res_c = (
            df_ml.groupby("cuadrante", as_index=False)
            .agg(
                Cantones=("cod_canton", "count"),
                Tasa_Hom_Med=("tasa_25_26_prom", "median"),
                Abandono_Med=("aband_fisc_2023", "median"),
                Prob_ML_Prom=("prob_riesgo_ml_%", "mean"),
                Est_Fiscales=("est_fisc_2024", "sum"),
            )
            .round({"Tasa_Hom_Med": 1, "Abandono_Med": 2, "Prob_ML_Prom": 1, "Est_Fiscales": 0})
        )
        st.dataframe(res_c, width="stretch", hide_index=True)

# === TAB 2: EXPLORADOR Y SIMULADOR ML EN VIVO ===
with tab_sim:
    opciones_c = df_ml.sort_values(["score_prioridad_critica", "canton"], ascending=[False, True]).copy()
    opciones_c["label"] = (
        opciones_c["canton"] + " (" + opciones_c["provincia"] + " · DPA " + opciones_c["cod_canton"] + ")"
    )
    default_idx = 0
    for idx_i, cod_i in enumerate(opciones_c["cod_canton"].tolist()):
        if cod_i == "0801":  # Esmeraldas como ejemplo emblemático inicial
            default_idx = idx_i
            break

    sel_label = st.selectbox(
        "Selecciona cualquiera de los 221 cantones para inspeccionar su ficha y simular escenarios:",
        opciones_c["label"].tolist(),
        index=default_idx,
    )
    fila = opciones_c[opciones_c["label"] == sel_label].iloc[0]
    cod_sel = str(fila["cod_canton"])

    # Encabezado ficha cantón
    st.markdown(
        f"### {fila['canton']} ({fila['provincia']}) &nbsp; {badge_cuadrante(fila['cuadrante'])}",
        unsafe_allow_html=True,
    )
    st.caption(
        f"Código DPA: `{cod_sel}` · Régimen: **{fila['regimen_predominante']}** · "
        f"Población 2024: **{int(fila['pob_2024']):,}** · Ruralidad: **{fila['pct_pob_rural']:.1f}%** · "
        f"Clúster: **{fila['cluster_nombre']}**"
    )

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Prob. Riesgo ML (t+1)", f"{fila['prob_riesgo_ml_%']:.1f}%", fila["nivel_riesgo_ml"])
    m2.metric("Tasa Hom. 2025–26", f"{fila['tasa_25_26_prom']:.1f}/100k", f"Z-score {fila['z_score_reciente']:+.1f}")
    m3.metric("Abandono Fiscal 2023", f"{fila['aband_fisc_2023']:.2f}%", f"{fila['delta_aband_23_pre']:+.2f} pp vs 17–19", delta_color="inverse")
    m4.metric("Var. Matrícula 19–24", f"{fila['var_mat_fisc_19_24_%']:+.1f}%", f"No prom.: {fila['noprom_fisc_2023']:.2f}%", delta_color="off")
    m5.metric("Entorno Escolar", f"{fila['tasa_adol_24_26']:.1f}/100k adol.", f"{fila['pct_horesc_rec']:.0f}% en horario 06–18h")

    rec_txt = RECOMENDACIONES_CLUSTER.get(fila["cluster_nombre"], "")
    st.markdown(
        f'<div class="card-rec"><strong>Recomendación operativa ({fila["cluster_nombre"].split(":")[0]}):</strong> {rec_txt}</div>',
        unsafe_allow_html=True,
    )

    st.divider()
    c_sim, c_traj = st.columns([0.95, 1.25], gap="large")

    with c_sim:
        st.subheader("🎛️ Simulador «¿Qué pasa si...?» (Modelo en Vivo)")
        st.caption(
            "Ajusta los controles para recalcular al instante la probabilidad de riesgo educativo "
            "del próximo ciclo lectivo usando el ensamble entrenado (LR + Random Forest)."
        )

        s_hom = st.slider("Cambio en tasa de homicidios cantonal (%)", -60, 120, 0, step=5)
        s_adol = st.slider("Cambio en homicidios de adolescentes 12–17 (%)", -60, 120, 0, step=5)
        s_vec = st.slider("Cambio en violencia de cantones vecinos — Efecto Globo (%)", -60, 120, 0, step=5)
        s_ratio = st.slider("Ajuste en saturación docente fiscal (estudiantes/docente)", -8.0, 8.0, 0.0, step=0.5)
        s_aband = st.slider("Choque en abandono fiscal previo (puntos porcentuales)", -1.5, 2.5, 0.0, step=0.1)

        sim = simular_escenario_canton(
            artefacto,
            cod_canton=cod_sel,
            delta_hom_pct=s_hom,
            delta_adol_pct=s_adol,
            delta_vecinos_pct=s_vec,
            delta_ratio_doc=s_ratio,
            delta_aband_pp=s_aband,
        )

        sc1, sc2 = st.columns(2)
        sc1.metric("Riesgo Actual (Base)", f"{sim['prob_base_%']:.1f}%")
        sc2.metric(
            "Riesgo Simulado (En Vivo)",
            f"{sim['prob_sim_%']:.1f}%",
            f"{sim['delta_prob_pp']:+.1f} pp",
            delta_color="inverse",
        )

        fig_gauge = go.Figure(
            go.Indicator(
                mode="gauge+number+delta",
                value=sim["prob_sim_%"],
                number={"suffix": "%", "font": {"size": 34}},
                delta={"reference": sim["prob_base_%"], "suffix": " pp", "increasing": {"color": "#DC2626"}, "decreasing": {"color": "#16A34A"}},
                title={"text": f"Probabilidad de Riesgo Educativo — {fila['canton']}", "font": {"size": 14}},
                gauge={
                    "axis": {"range": [0, 100]},
                    "bar": {"color": "#DC2626" if sim["prob_sim_%"] >= 60 else ("#F59E0B" if sim["prob_sim_%"] >= 35 else "#16A34A")},
                    "steps": [
                        {"range": [0, 35], "color": "#DCFCE7"},
                        {"range": [35, 60], "color": "#FEF3C7"},
                        {"range": [60, 100], "color": "#FEE2E2"},
                    ],
                    "threshold": {"line": {"color": "#0F172A", "width": 3}, "thickness": 0.75, "value": sim["prob_base_%"]},
                },
            )
        )
        fig_gauge.update_layout(height=250, margin=dict(l=20, r=20, t=42, b=10), paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_gauge, width="stretch")

    with c_traj:
        st.subheader(f"📈 Trayectoria Histórica 2014–2026: {fila['canton']}")
        sub_p = panel[panel["cod_canton"] == cod_sel].sort_values("anio")

        fig_tr = make_subplots(specs=[[{"secondary_y": True}]])
        fig_tr.add_vrect(x0=2020, x1=2021.2, fillcolor="#CBD5E1", opacity=0.32, line_width=0, annotation_text="Pandemia", annotation_position="top left")
        fig_tr.add_vrect(x0=2024.5, x1=2026.2, fillcolor="#FEE2E2", opacity=0.42, line_width=0, annotation_text="Señal 2025–26", annotation_position="top right")

        fig_tr.add_trace(
            go.Scatter(
                x=sub_p["anio"],
                y=sub_p["tasa_hom_cal_100k"],
                name="Tasa homicidios (/100k)",
                mode="lines+markers",
                line=dict(color="#DC2626", width=2.8),
                marker=dict(size=7),
            ),
            secondary_y=False,
        )
        sub_ab = sub_p.dropna(subset=["tasa_abandono_fiscal_%"])
        fig_tr.add_trace(
            go.Scatter(
                x=sub_ab["anio"],
                y=sub_ab["tasa_abandono_fiscal_%"],
                name="Abandono fiscal (%)",
                mode="lines+markers",
                line=dict(color="#0F172A", width=2.3, dash="dash"),
                marker=dict(size=6, symbol="square"),
            ),
            secondary_y=True,
        )
        fig_tr.update_yaxes(title_text="Homicidios por 100.000 hab.", secondary_y=False, color="#DC2626")
        fig_tr.update_yaxes(title_text="Abandono escolar fiscal (%)", secondary_y=True, color="#0F172A")
        fig_tr.update_xaxes(dtick=1)
        fig_tr.update_layout(
            height=355,
            margin=dict(l=10, r=10, t=20, b=10),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_tr, width="stretch")

        # Tabla de cantones vecinos (Efecto Globo)
        vecs = artefacto.vecinos_map.get(cod_sel, [])
        st.markdown(f"**Cantones colindantes (Efecto Globo — tasa promedio vecina 2025–26: `{fila['tasa_vecinos_25_26']:.1f}/100k`):**")
        if vecs:
            df_v = (
                df_ml[df_ml["cod_canton"].isin(vecs)][
                    ["canton", "provincia", "cuadrante", "tasa_25_26_prom", "aband_fisc_2023", "prob_riesgo_ml_%"]
                ]
                .sort_values("tasa_25_26_prom", ascending=False)
                .rename(
                    columns={
                        "canton": "Cantón vecino",
                        "provincia": "Provincia",
                        "cuadrante": "Cuadrante",
                        "tasa_25_26_prom": "Tasa 25–26",
                        "aband_fisc_2023": "Abandono %",
                        "prob_riesgo_ml_%": "Prob. ML %",
                    }
                )
            )
            st.dataframe(df_v, width="stretch", hide_index=True, height=195)
        else:
            st.info("Cantón insular sin vecinos terrestres contiguos.")

# === TAB 3: RANKINGS Y DESCARGA ===
with tab_rank:
    st.subheader("Rankings de Priorización Territorial y Exportación")
    vista = st.radio(
        "Seleccionar vista:",
        [
            "Top 15 Alerta Crítica",
            "Top 15 Alerta Latente (Temprana)",
            "Top 20 Mayor Probabilidad de Riesgo ML",
            "Tabla completa filtrada",
        ],
        horizontal=True,
    )

    cols_show = [
        "cod_canton",
        "canton",
        "provincia",
        "regimen_predominante",
        "cuadrante",
        "tasa_25_26_prom",
        "z_score_reciente",
        "tasa_adol_24_26",
        "aband_fisc_2023",
        "var_mat_fisc_19_24_%",
        "score_prioridad_critica",
        "prob_riesgo_ml_%",
        "nivel_riesgo_ml",
    ]
    if vista == "Top 15 Alerta Crítica":
        tabla = df_ml[df_ml["cuadrante"] == "1. Alerta Crítica"].sort_values("score_prioridad_critica", ascending=False).head(15)
    elif vista == "Top 15 Alerta Latente (Temprana)":
        tabla = df_ml[df_ml["cuadrante"] == "2. Alerta Latente (Temprana)"].sort_values("indice_violencia", ascending=False).head(15)
    elif vista == "Top 20 Mayor Probabilidad de Riesgo ML":
        tabla = df_ml.sort_values("prob_riesgo_ml_%", ascending=False).head(20)
    else:
        tabla = df_f.sort_values("score_prioridad_critica", ascending=False)

    st.dataframe(tabla[cols_show], width="stretch", hide_index=True, height=460)

    csv_bytes = tabla[cols_show].to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
    st.download_button(
        label="⬇️ Descargar esta tabla en CSV (UTF-8 para Excel)",
        data=csv_bytes,
        file_name=f"alerta_temprana_{vista.lower().replace(' ', '_')}.csv",
        mime="text/csv",
    )

# === TAB 4: VALIDACIÓN EMPÍRICA Y MODELO ML ===
with tab_val:
    st.subheader("Validación Temporal Fuera de Muestra y Evidencia Estadística")
    st.markdown(
        "El modelo predictivo se entrena estrictamente en años históricos previos (`ciclos objetivo 2016–2019 y 2022`, "
        "excluyendo `2020–2021` por flexibilización pandémica) y se evalúa fuera de muestra en el **ciclo `2023` (`221` cantones)**."
    )

    st.markdown("#### 1. Comparación de modelos supervisados y prueba de ablación (`Test = 2023`)")
    st.dataframe(artefacto.metricas_validacion, width="stretch", hide_index=True)
    st.caption(
        "Nota de ablación: incorporar las 3 variables de violencia (cantonal, adolescente 12–17 y contagio de vecinos) "
        "eleva el ROC-AUC en Régimen Costa de 0,832 → 0,845 (Random Forest), de 0,828 → 0,840 (Logística) y alcanza **0,847** en el Ensamble LR+RF."
    )

    c_imp1, c_imp2 = st.columns(2, gap="large")
    with c_imp1:
        imp_rf = artefacto.importancias.sort_values("importancia_rf", ascending=True)
        fig_rf = px.bar(
            imp_rf,
            x="importancia_rf",
            y="etiqueta",
            orientation="h",
            title="Importancia de Variables (Random Forest)",
            color_discrete_sequence=["#2563EB"],
            labels={"importancia_rf": "Importancia relativa", "etiqueta": ""},
        )
        fig_rf.update_layout(height=370, margin=dict(l=10, r=10, t=40, b=10), plot_bgcolor="#FFFFFF", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_rf, width="stretch")

    with c_imp2:
        imp_lr = artefacto.importancias.sort_values("coef_logreg_std", ascending=True)
        imp_lr["signo"] = np.where(imp_lr["coef_logreg_std"] >= 0, "Aumenta riesgo (+)", "Reduce riesgo (-)")
        fig_lr = px.bar(
            imp_lr,
            x="coef_logreg_std",
            y="etiqueta",
            orientation="h",
            color="signo",
            color_discrete_map={"Aumenta riesgo (+)": "#DC2626", "Reduce riesgo (-)": "#0EA5E9"},
            title="Dirección del Efecto — Coeficientes Estandarizados (Regresión Logística)",
            labels={"coef_logreg_std": "Coeficiente estandarizado (log-odds)", "etiqueta": "", "signo": ""},
        )
        fig_lr.add_vline(x=0, line_color="#0F172A", line_width=1)
        fig_lr.update_layout(height=370, margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", y=-0.22), plot_bgcolor="#FFFFFF", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_lr, width="stretch")

    df_ols, df_bt = cargar_evidencia_estadistica(panel, ranking_raw)
    st.markdown("#### 2. Modelos Econométricos Controlados (OLS con errores robustos HC3)")
    st.dataframe(df_ols, width="stretch", hide_index=True)

    st.markdown("#### 3. Backtesting Histórico del Detector Z-Score (`Señal 2021–2022 → Impacto 2023–2024`)")
    st.dataframe(df_bt, width="stretch", hide_index=True)
