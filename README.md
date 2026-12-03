# Sistema de alerta temprana y priorización territorial para detectar brechas educativas asociadas a la violencia cantonal en Ecuador
Análisis espacio-temporal de los 221 cantones con datos abiertos oficiales (2014–2026)

Curso: Samsung Innovation Campus – Módulo de Python (Ecuador 2026).  
Sección: EC...

---

## 👥 Integrantes del Grupo
- Mesias Mariscal (Líder)
- Erick Obando
- Giandree Rios
- Roy Laaz
- Santiago Ulcuango

---

## 📝 Descripción del Proyecto
Este proyecto desarrolla un pipeline modular de datos y un sistema analítico de alerta temprana orientado a identificar **cantones del Ecuador (221 cantones)** donde el repunte anómalo de violencia letal (homicidios intencionales) coincide con —o antecede a— caídas de matrícula y aumentos del abandono escolar, diferenciando la deserción asociada a violencia de la deserción rural estructural.

El flujo integra cuatro fuentes oficiales de datos abiertos del Ecuador bajo una llave territorial homologada (`cod_canton` de 4 dígitos, DPA) y las consolida en un quinto módulo integrador:

1. **Módulo 1 — Violencia letal (MDI, 2014–2026):** Homicidios intencionales mensuales por cantón, perfil situacional y señal adelantada 2025–2026.
2. **Módulo 2 — Registro de Matrícula Inicio (MINEDUC, 2009–2025):** Matrícula al inicio del año lectivo por cantón, sostenimiento fiscal y régimen escolar (Costa vs. Sierra).
3. **Módulo 3 — Descomposición de la Matrícula Fin (MINEDUC, 2009–2024):** Promovidos, no promovidos y tasas de abandono escolar al cierre del ciclo lectivo.
4. **Módulo 4 — Proyecciones Poblacionales Cantonales (INEC, Revisión 2024):** Población cantonal 2010–2035 (incluyendo desglose urbano/rural y adolescentes 12–17 años) para cálculo de tasas por cada 100.000 habitantes.
5. **Módulo 5 — Integrador del Sistema de Alerta Temprana:** Panel espacio-temporal maestro de 221 cantones, alineación de calendarios Costa/Sierra, validación empírica, detector de anomalías sobre línea base propia, matriz bivariada de 4 cuadrantes (*Crítica, Latente, Estructural, Estable*), clustering territorial y mapas coropléticos de Ecuador.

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

3. Ejecutar el notebook integrador (usa directamente los CSV limpios en `data/clean/` y la cartografía en `data/raw/ecuador_cantones_adm2.geojson`):
   ```bash
   jupyter notebook notebooks/05_Integrador_Sistema_Alerta_Temprana_Ecuador.ipynb
   ```
   *(Para re-ejecutar los ETL `01` a `04` desde cero, descargar los archivos crudos desde los portales oficiales en `data/raw/`, omitidos de Git por su tamaño).*

---

## 📂 Estructura del Proyecto
```text
SIC26-Sistema-de-alerta-temprana-para-detectar-brechas-educativas-asociadas-a-la-violencia/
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
│       └── diccionario_panel_maestro.csv
│
├── docs/                                             # Diccionarios oficiales de variables
│   ├── mdi_homicidios_intencionales_dd_2025.xlsx
│   ├── mineduc_diccionario_registroadministrativohistorico_2009-2023inicio.xlsx
│   └── mineduc_diccionario_registroadministrativohistorico_2009-2022fin.xlsx
│
├── graphs/                                           # Gráficos generados por módulo (19 PNG)
│   ├── 01_mdi_homicidios/
│   ├── 02_mineduc_inicio/
│   ├── 03_mineduc_fin/
│   ├── 04_INEC_Poblacion_Cantonal/
│   └── 05_integrador/
│
├── notebooks/                                        # Notebooks ETL (01–04) e Integrador (05)
│   ├── 01_ETL_Auditoria_MDI_Homicidios_2014_2026.ipynb
│   ├── 02_ETL_Auditoria_MINEDUC_Inicio_2009_2025.ipynb
│   ├── 03_ETL_Auditoria_MINEDUC_Fin_Abandono_2009_2024.ipynb
│   ├── 04_ETL_Auditoria_INEC_Poblacion_2010_2035.ipynb
│   └── 05_Integrador_Sistema_Alerta_Temprana_Ecuador.ipynb
│
├── src/                                              # Módulos Python reutilizables
├── requirements.txt                                  # Dependencias del entorno
├── .gitignore
└── README.md
```

---

## ✅ Herramientas Implementadas
- **Lenguaje:** Python 3.13+
- **Librerías principales:** `pandas`, `numpy`, `matplotlib`, `seaborn`, `scipy`, `scikit-learn`, `geopandas`, `openpyxl`
- **Entorno y versionado:** Jupyter Notebook / Google Colab / VS Code, Git + GitHub

---

## 🌱 Impacto del Proyecto
Brindar una herramienta reproducible basada en datos abiertos oficiales que apoye a **Distritos Educativos del MINEDUC, GADs municipales, ONGs y organismos de cooperación** en la priorización territorial preventiva, diferenciando territorios que requieren intervención situacional en entornos escolares (*Alerta Crítica* y *Alerta Latente*) de aquellos que demandan fortalecimiento educativo y acceso rural estructural.
