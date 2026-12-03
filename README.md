# Sistema de alerta temprana y priorización territorial para detectar brechas educativas asociadas a la violencia cantonal en Ecuador
Análisis espacio-temporal de los 221 cantones con datos abiertos oficiales (2014–2026)

Curso: Samsung Innovation Campus – Módulo de Python (Ecuador 2026).  
Sección: ECB

---

## 👥 Integrantes del Grupo
- Mesias Mariscal (Líder)
- Erick Obando
- Giandree Rios
- Roy Laaz
- Santiago Ulcuango

---

## 📝 Descripción del Proyecto
Este proyecto desarrolla un pipeline modular en Python y un **sistema analítico validado de alerta temprana** orientado a identificar **cantones del Ecuador (221 cantones oficiales)** donde el repunte anómalo de violencia letal (homicidios intencionales) coincide con —o antecede a— caídas de matrícula y aumentos del abandono escolar en el sostenimiento fiscal, diferenciando la deserción asociada a violencia de la deserción rural estructural.

El flujo integra cuatro fuentes oficiales de datos abiertos del Ecuador bajo una llave territorial homologada (`cod_canton` de 4 dígitos, DPA) y las consolida en un módulo integrador y un paquete Python reutilizable (`src/alerta_temprana.py`):

1. **Módulo 1 — Violencia letal (MDI, 2014–2026):** Homicidios intencionales mensuales por cantón, perfil situacional (arma, horario escolar `06:00–18:00`, víctimas adolescentes `12–17`) y señal adelantada `2025–2026`.
2. **Módulo 2 — Registro de Matrícula Inicio (MINEDUC, 2009–2025):** Matrícula al inicio del año lectivo por cantón, sostenimiento fiscal, saturación docente y régimen escolar (**117 Costa** / **104 Sierra**).
3. **Módulo 3 — Descomposición de la Matrícula Fin (MINEDUC, 2009–2024):** Promovidos, no promovidos y tasas de abandono escolar fiscal al cierre del ciclo lectivo.
4. **Módulo 4 — Proyecciones Poblacionales Cantonales (INEC, Revisión 2024):** Población cantonal `2010–2035` (urbana, rural y adolescentes `12–17 años`) para cálculo de tasas por cada 100.000 habitantes.
5. **Módulo 5 — Integrador del Sistema de Alerta Temprana:** Panel espacio-temporal maestro (`2.873 × 49`), alineación de calendarios Costa/Sierra, modelos multivariados OLS (`HC3`), *backtesting* fuera de muestra (`2021–2022 → 2023–2024`), detector de anomalías Z-score, matriz bivariada de 4 cuadrantes, clustering K-Means (`k = 4`), cartografía **221/221 cantones (100%)** y análisis espacial de desplazamiento (*"Efecto Globo"*).

### 🔎 Principales Hallazgos Empíricos (Ver [Ficha Técnica Completa](docs/RESUMEN_EJECUTIVO_FICHA_TECNICA.md))
- **Señal robusta en Régimen Costa (OLS `HC3`):** Controlando por ruralidad, población y saturación docente, la violencia letal se asocia significativamente con el abandono fiscal (`p = 0,0022` en Costa; `p = 0,0042` nacional), mientras su asociación con no promoción académica es nula (`p = 0,7369`).
- **Backtesting fuera de muestra (`2021–2022 → 2023–2024`):** En Régimen Costa (`N = 92` cantones ≥ 15.000 hab.), el detector Z-score anticipó el cuartil más severo de abandono fiscal 2023 con **ROC-AUC = 0,725** y **Recall = 78,3%** (`p = 0,015`) y el de contracción de matrícula fiscal 2024 con **ROC-AUC = 0,665** (**-4,11% vs. -1,79%**, `p = 0,008`).
- **Modelo predictivo supervisado (`t → t+1`, Ensamble LR + Random Forest):** Validado temporalmente fuera de muestra en `2023` (**ROC-AUC = 0,868** nacional; **0,847** en Régimen Costa, mejorando la ablación sin violencia en Costa), desplegado en vivo en `app.py` con simulador *"¿Qué pasa si...?"*.
- **Priorización territorial `2025–2026`:** **25 cantones en Alerta Crítica** (361.861 estudiantes fiscales) y **54 cantones en Alerta Latente / Temprana** (1.281.918 estudiantes fiscales), con exposición adolescente `17×–21×` superior a los cantones estables o de brecha estructural rural.

---

## ⚙️ Instrucciones de Instalación y Ejecución

### Requisitos
- Python 3.10+ (probado en Python 3.13)
- Librerías incluidas en `requirements.txt`
- Jupyter Notebook, VS Code con la extensión de Jupyter o Google Colab

---

### 🪜 Pasos de Ejecución

1. Clonar el repositorio y ubicarte en la carpeta del proyecto:
   ```bash
   git clone https://github.com/fundestpuente/SIC26-Sistema-de-alerta-temprana-para-detectar-brechas-educativas-asociadas-a-la-violencia.git
   cd SIC26-Sistema-de-alerta-temprana-para-detectar-brechas-educativas-asociadas-a-la-violencia
   ```

2. Instalar dependencias:
   ```bash
   pip install -r requirements.txt
   ```

3. **Ejecutar la Aplicación Web Interactiva (React + Leaflet — ultrarrápida, enfocada al usuario):**
   ```bash
   cd web
   npm install
   npm run dev
   ```
   Se abre en `http://localhost:5173` (mapa fluido de los 221 cantones, búsqueda instantánea, ficha ciudadana por cantón, trayectoria `2014–2026`, cantones colindantes y simulador ML `0 ms`).  
   *(Para regenerar el JSON y GeoJSON optimizados desde Python tras actualizar datos: `python -m src.exportar_web`. Alternativa Python en Streamlit: `streamlit run app.py`).*

4. Ejecutar el notebook integrador (100% reproducible desde `data/clean/` y `data/raw/ecuador_cantones_adm2.geojson`):
   ```bash
   jupyter notebook notebooks/05_Integrador_Sistema_Alerta_Temprana_Ecuador.ipynb
   ```

5. **Demo rápida por terminal (consulta interactiva de cantones o re-entrenamiento ML):**
   ```bash
   python -m src.alerta_temprana --canton "Esmeraldas"
   python -m src.alerta_temprana --cuadrante "Crítica" --top 15
   python -m src.modelo_predictivo
   ```
   *(Para re-ejecutar los ETL `01` a `04` desde cero, descargar los archivos crudos desde los portales oficiales en `data/raw/`, omitidos de Git por su tamaño).*

---

## 📂 Estructura del Proyecto
```text
SIC26-Sistema-de-alerta-temprana-para-detectar-brechas-educativas-asociadas-a-la-violencia/
│
├── web/                                              # App web ultrarrápida (Node + React + Tailwind + Leaflet)
│   ├── public/data/                                  # JSON y GeoJSON optimizados exportados desde Python
│   └── src/                                          # Mapa interactivo, ficha por cantón, simulador 0 ms y modal técnico
├── .streamlit/config.toml                            # Configuración visual del tablero alternativo en Streamlit
├── app.py                                            # Tablero alternativo en Python (Streamlit)
│
├── data/
│   ├── raw/                                          # Fuentes crudas pesadas (ignoradas en Git) + cartografía
│   │   └── ecuador_cantones_adm2.geojson
│   └── clean/                                        # CSVs limpios por módulo y outputs finales (221 cantones)
│       ├── mdi_homicidios_cantonal_mensual.csv
│       ├── mineduc_inicio_cantonal.csv
│       ├── mineduc_fin_cantonal.csv
│       ├── inec_poblacion_cantonal.csv
│       ├── panel_cantonal_violencia_educacion.csv
│       ├── ranking_221_cantones_alerta_temprana.csv
│       ├── predicciones_ml_221_cantones.csv
│       ├── metricas_modelo_ml.csv
│       └── diccionario_panel_maestro.csv
│
├── docs/                                             # Resumen ejecutivo, ficha técnica y diccionarios oficiales
│   ├── RESUMEN_EJECUTIVO_FICHA_TECNICA.md
│   ├── mdi_homicidios_intencionales_dd_2025.xlsx
│   ├── mineduc_diccionario_registroadministrativohistorico_2009-2023inicio.xlsx
│   └── mineduc_diccionario_registroadministrativohistorico_2009-2022fin.xlsx
│
├── graphs/                                           # Gráficos generados por módulo (22 PNG)
│   ├── 01_mdi_homicidios/                            # 4 gráficas
│   ├── 02_mineduc_inicio/                            # 4 gráficas
│   ├── 03_mineduc_fin/                               # 4 gráficas
│   ├── 04_INEC_Poblacion_Cantonal/                   # 2 gráficas
│   └── 05_integrador/                                # 8 gráficas (incluye mapa 221/221, backtesting y trayectorias)
│
├── notebooks/                                        # Notebooks ETL (01–04) e Integrador Validado (05)
│   ├── 01_ETL_Auditoria_MDI_Homicidios_2014_2026.ipynb
│   ├── 02_ETL_Auditoria_MINEDUC_Inicio_2009_2025.ipynb
│   ├── 03_ETL_Auditoria_MINEDUC_Fin_Abandono_2009_2024.ipynb
│   ├── 04_ETL_Auditoria_INEC_Poblacion_2010_2035.ipynb
│   └── 05_Integrador_Sistema_Alerta_Temprana_Ecuador.ipynb
│
├── src/                                              # Paquete Python modular del sistema de alerta temprana
│   ├── __init__.py
│   ├── __main__.py
│   ├── alerta_temprana.py
│   ├── modelo_predictivo.py
│   └── exportar_web.py
│
├── requirements.txt                                  # Dependencias del entorno
├── .gitignore
└── README.md
```

---

## ✅ Herramientas Implementadas
- **Lenguaje:** Python 3.13+
- **Librerías principales:** `pandas`, `numpy`, `matplotlib`, `seaborn`, `plotly`, `streamlit`, `scipy`, `statsmodels`, `scikit-learn`, `geopandas`, `openpyxl`
- **Entorno y versionado:** Jupyter Notebook / Google Colab / VS Code, Git + GitHub

---

## 🌱 Impacto del Proyecto
Brindar una herramienta reproducible y validada empíricamente basada en datos abiertos oficiales que apoye a **Distritos Educativos del MINEDUC, GADs municipales, ONGs y organismos de cooperación** en la priorización territorial preventiva, diferenciando territorios que requieren intervención situacional en entornos escolares (*Alerta Crítica* y *Alerta Latente*) de aquellos que demandan fortalecimiento educativo y acceso rural estructural.
