# Sistema de alerta temprana y priorización territorial para detectar brechas educativas asociadas a la violencia cantonal en Ecuador
**Análisis espacio-temporal de los 221 cantones con datos abiertos oficiales (2014–2026), modelo predictivo en Python y plataforma web interactiva**

[![Demo en Vivo](https://img.shields.io/badge/Demo%20en%20Vivo-Vercel-000000?logo=vercel&logoColor=white)](https://edualerta-ecuador.vercel.app)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Node.js](https://img.shields.io/badge/Node.js-18%2B-339933?logo=node.js&logoColor=white)
![React](https://img.shields.io/badge/React-19%20%2B%20Leaflet-61DAFB?logo=react&logoColor=0F172A)
![Cobertura](https://img.shields.io/badge/Cobertura-221%2F221%20Cantones-DC2626)

> 🌐 **Aplicación Web en Vivo:** [**https://edualerta-ecuador.vercel.app**](https://edualerta-ecuador.vercel.app) *(Mapa interactivo de los 221 cantones, fichas territoriales y simulador predictivo ML en tiempo real)*

**Curso:** Samsung Innovation Campus – Módulo de Python (Ecuador 2026)  
**Sección:** `ECB`

---

## 👥 Integrantes del Grupo
- **Mesias Mariscal** *(Líder)*
- **Erick Obando**
- **Giandree Rios**
- **Roy Laaz**
- **Santiago Ulcuango**

---

## 📝 Descripción del Proyecto
Este proyecto desarrolla un pipeline modular de ingeniería de datos en **Python**, un sistema analítico validado con **modelos econométricos y Machine Learning**, y una **aplicación web interactiva (`EduAlerta Ecuador`)** para identificar **cantones del Ecuador (`221` cantones oficiales)** donde el repunte anómalo de violencia letal (homicidios intencionales) coincide con —o antecede a— aumentos del abandono escolar y caídas de matrícula en el sostenimiento fiscal, diferenciando estos territorios de la deserción rural estructural histórica.

### Fuentes Oficiales Integradas (Llave territorial `cod_canton` DPA de 4 dígitos)
1. **Violencia letal — Ministerio del Interior (`2014–2026`):** [Homicidios Intencionales (Datos Abiertos)](https://www.datosabiertos.gob.ec/dataset/homicidios-intencionales) — conteo mensual cantonal, perfil situacional (arma, horario escolar `06:00–18:00`, víctimas adolescentes `12–17`) y señal adelantada `2025–2026`.
2. **Matrícula Inicio — MINEDUC (`2009–2025`):** [Registro de Matrícula (Datos Abiertos)](https://www.datosabiertos.gob.ec/dataset/registro-de-matricula-mineduc) — matrícula fiscal vs. particular, saturación docente y régimen escolar predominante (**117 Costa** / **104 Sierra**).
3. **Matrícula Fin — MINEDUC (`2009–2024`):** [Descomposición de la Matrícula (Datos Abiertos)](https://www.datosabiertos.gob.ec/dataset/descomposicion-de-la-matricula-mineduc) — promovidos, no promovidos y tasas de abandono escolar fiscal.
4. **Demografía — INEC (`2010–2035`):** [Proyecciones Poblacionales Revisión 2024](https://www.ecuadorencifras.gob.ec/proyecciones-poblacionales/) — población cantonal, urbana/rural y adolescentes `12–17` para tasas por cada 100.000 habitantes.
5. **Cartografía oficial:** Polígonos cantonales `geoBoundaries ECU ADM2` homologados al **100% (`221/221` cantones oficiales + 3 Zonas No Delimitadas documentadas)**.

---

## 🖥️ Vista Previa de la Aplicación Web (`EduAlerta Ecuador`)

La interfaz en `web/` consume archivos JSON/GeoJSON optimizados exportados desde Python (`src/exportar_web.py`), ofreciendo navegación fluida tipo mapa interactivo sin servidor pesado y con simulador predictivo en `0 ms`:

### 1. Mapa Nacional Interactivo (`221/221` cantones) y Top 15 Prioritarios
![Mapa nacional interactivo EduAlerta Ecuador](docs/screenshots/01_mapa_nacional.png)

### 2. Ficha por Cantón, Trayectoria `2014–2026` y Simulador ML «¿Qué pasa si...?» en Vivo
![Ficha de Esmeraldas y simulador interactivo](docs/screenshots/02_ficha_simulador_esmeraldas.png)

### 3. Modal Técnico de Validación Empírica (ML, Ablación, OLS `HC3` y Backtesting)
![Modal de validación técnica y modelos](docs/screenshots/03_validacion_metodologia.png)

---

## 🔎 Principales Hallazgos Empíricos
> Consulta el informe completo en tercera persona con todas las tablas y Top 15 en [docs/RESUMEN_EJECUTIVO_FICHA_TECNICA.md](docs/RESUMEN_EJECUTIVO_FICHA_TECNICA.md).

- **Señal robusta en Régimen Costa (OLS `HC3`):** Controlando por ruralidad, población y saturación docente, la violencia letal se asocia significativamente con el abandono fiscal (**`p = 0,0022`** en Costa; **`p = 0,0042`** nacional), mientras que su asociación con la no promoción académica es nula (`p = 0,7369`), diferenciando salida del sistema frente a reprobación interna.
- **Desfase temporal (*Lag* `t-1 → t`) y Backtesting (`2021–2022 → 2023–2024`):** En Régimen Costa (`N = 92` cantones ≥ 15.000 hab.), el detector Z-score anticipó el cuartil de mayor abandono fiscal 2023 con **ROC-AUC = `0,725`** y **Recall = `78,3%`** (`p = 0,015`), y el de contracción de matrícula fiscal 2024 con **ROC-AUC = `0,665`** (**`-4,11%` vs. `-1,79%`**, `p = 0,008`).
- **Modelo Predictivo Supervisado (`t → t+1`, Ensamble LR + Random Forest):** Validado temporalmente fuera de muestra en `2023` (**ROC-AUC = `0,868`** nacional; **`0,847`** en Costa, superando la ablación sin violencia en Costa: `0,828 → 0,840` en Logística y `0,832 → 0,845` en Random Forest).
- **Propagación espacial (*"Efecto Globo"* `2022–2025`):** Significativa en acumulado ($\rho = +0{,}076, p = 0{,}0246$) y muy fuerte durante la expansión aguda `2022` ($\rho = +0{,}277$) y `2023` ($\rho = +0{,}346, p < 0{,}0001$).
- **Priorización territorial `2025–2026`:** **25 cantones en Alerta Crítica** (`361.861` estudiantes fiscales) y **54 en Alerta Latente / Temprana** (`1.281.918` estudiantes fiscales), con exposición adolescente (`12–17`) de `17×` a `21×` superior a los cantones estables o rurales estructurales.

| Mapa Coroplético Analítico (`221/221`) | Validación Backtesting Fuera de Muestra |
| :---: | :---: |
| ![Mapa analítico 221 cantones](graphs/05_integrador/grafica_3_mapa_coropletico_ecuador_alerta.png) | ![Backtesting Costa](graphs/05_integrador/grafica_6_backtesting_alerta_temprana.png) |

---

## 📂 Arquitectura y Estructura del Proyecto

El repositorio sigue las convenciones de **Cookiecutter Data Science** combinadas con un frontend desacoplado (`web/`): separa datos crudos inmutables (`data/raw/`) de datos procesados (`data/clean/`), encapsula la lógica reutilizable en un paquete Python (`src/`), mantiene notebooks numerados en orden cronológico (`notebooks/01`–`05`) y desacopla la interfaz web en `web/` (que consume archivos JSON/GeoJSON generados desde Python sin requerir un servidor backend).

```text
SIC26-Sistema-de-alerta-temprana-para-detectar-brechas-educativas-asociadas-a-la-violencia/
│
├── data/
│   ├── raw/                                          # Fuentes crudas pesadas (ignoradas en Git) + cartografía oficial
│   │   ├── .gitkeep
│   │   └── ecuador_cantones_adm2.geojson             # Polígonos cantonales (2,92 MB, versionado)
│   └── clean/                                        # Datasets limpios por módulo, panel maestro y salidas ML
│       ├── mdi_homicidios_cantonal_mensual.csv
│       ├── mineduc_inicio_cantonal.csv
│       ├── mineduc_fin_cantonal.csv
│       ├── inec_poblacion_cantonal.csv
│       ├── panel_cantonal_violencia_educacion.csv
│       ├── ranking_221_cantones_alerta_temprana.csv
│       ├── diccionario_panel_maestro.csv
│       ├── predicciones_ml_221_cantones.csv
│       └── metricas_modelo_ml.csv
│
├── docs/                                             # Documentación técnica, diccionarios y capturas
│   ├── RESUMEN_EJECUTIVO_FICHA_TECNICA.md            # Informe ejecutivo oficial (tercera persona)
│   ├── diccionarios/                                 # Diccionarios oficiales de variables (MDI y MINEDUC)
│   │   ├── mdi_homicidios_intencionales_dd_2025.xlsx
│   │   ├── mineduc_diccionario_registroadministrativohistorico_2009-2023inicio.xlsx
│   │   └── mineduc_diccionario_registroadministrativohistorico_2009-2022fin.xlsx
│   └── screenshots/                                  # Capturas de la aplicación web usadas en este README
│       ├── 01_mapa_nacional.png
│       ├── 02_ficha_simulador_esmeraldas.png
│       └── 03_validacion_metodologia.png
│
├── graphs/                                           # Gráficos generados por cada módulo (22 PNG)
│   ├── 01_mdi_homicidios/                            # 4 gráficas (Módulo 1)
│   ├── 02_mineduc_inicio/                            # 4 gráficas (Módulo 2)
│   ├── 03_mineduc_fin/                               # 4 gráficas (Módulo 3)
│   ├── 04_inec_poblacion/                            # 2 gráficas (Módulo 4)
│   └── 05_integrador/                                # 8 gráficas (Módulo 5: mapa 221/221, backtesting, trayectorias)
│
├── notebooks/                                        # Notebooks ETL (01–04) e Integrador Validado (05)
│   ├── 01_ETL_Auditoria_MDI_Homicidios_2014_2026.ipynb
│   ├── 02_ETL_Auditoria_MINEDUC_Inicio_2009_2025.ipynb
│   ├── 03_ETL_Auditoria_MINEDUC_Fin_Abandono_2009_2024.ipynb
│   ├── 04_ETL_Auditoria_INEC_Poblacion_2010_2035.ipynb
│   └── 05_Integrador_Sistema_Alerta_Temprana_Ecuador.ipynb
│
├── src/                                              # Paquete Python modular reutilizable
│   ├── __init__.py                                   # Exportaciones perezosas del paquete
│   ├── __main__.py                                   # Punto de entrada CLI (`python -m src`)
│   ├── alerta_temprana.py                            # Panel, Z-score, cuadrantes, K-Means, OLS HC3, backtesting, GeoJSON
│   ├── modelo_predictivo.py                          # Modelo ML supervisado Ensamble (LR + Random Forest)
│   └── exportar_web.py                               # Exportador Python -> JSON/GeoJSON ligeros para `web/`
│
├── web/                                              # Aplicación web interactiva (Node.js + React + Tailwind + Leaflet)
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   ├── vite.config.js
│   ├── public/data/                                  # Datos estáticos optimizados generados por `src/exportar_web.py`
│   │   ├── alerta_ecuador.json                       # 348 KB (221 cantones, series, validación y pesos ML)
│   │   └── ecuador_cantones.geojson                  # 222 KB (221 cantones simplificados)
│   └── src/
│       ├── main.jsx
│       ├── index.css
│       ├── App.jsx
│       ├── utils/model.js                            # Paletas, simulador 0 ms con pesos de Python y descarga CSV
│       └── components/
│           ├── EcuadorMap.jsx                        # Mapa Leaflet 221 cantones (Esri Light Gray sin API key)
│           ├── CantonDrawer.jsx                      # Ficha ciudadana, recomendaciones, simulador y vecinos
│           ├── TrajectoryChart.jsx                   # Gráfica SVG dual 2014–2026
│           └── MethodologyModal.jsx                  # Modal de evidencia estadística y validación ML
│
├── .gitignore                                        # Excluye data/raw/* (salvo GeoJSON), .venv/, web/node_modules/, web/dist/
├── requirements.txt                                  # Dependencias exactas del entorno Python
└── README.md
```

---

## ⚙️ Guía Completa de Instalación y Ejecución (Paso a Paso)

Cualquier persona puede reproducir el proyecto completo en su computadora siguiendo estos pasos.

### 0. Prerrequisitos
- **Git** instalado (`git --version`)
- **Python 3.10 o superior** (probado en Python `3.13`) — necesario para notebooks, CLI, modelos ML y exportación de datos (`python --version`)
- **Node.js 18 o superior** (incluye `npm`, probado en Node `24`) — necesario solo para ejecutar la interfaz web interactiva (`node --version`)

---

### 1. Clonar el repositorio
```bash
git clone https://github.com/fundestpuente/SIC26-Sistema-de-alerta-temprana-para-detectar-brechas-educativas-asociadas-a-la-violencia.git
cd SIC26-Sistema-de-alerta-temprana-para-detectar-brechas-educativas-asociadas-a-la-violencia
```

---

### 2. Ejecutar la Aplicación Web Interactiva (`web/`) *(más rápido — listo en 1 minuto)*
> **Nota:** No necesitas configurar Python si únicamente deseas abrir y explorar el mapa interactivo, porque los datos procesados ya vienen exportados en `web/public/data/`.

```bash
cd web
npm install
npm run dev
```
Abre en tu navegador: **`http://localhost:5173/`**

Para compilar la versión estática de producción (genera `web/dist/`, lista para publicar gratis en **Vercel**, **Netlify** o **GitHub Pages**):
```bash
npm run build
npm run preview
```

---

### 3. Configurar el Entorno Virtual de Python (`venv`) e Instalar Dependencias
Recomendamos crear un entorno virtual aislado (`.venv`) en la raíz del proyecto para no mezclar paquetes con el Python global del sistema.

#### En Windows (PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```
> **Si PowerShell bloquea la activación del entorno**, ejecuta una sola vez:  
> `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`  
> y vuelve a correr `.\.venv\Scripts\Activate.ps1`.

#### En macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

---

### 4. Ejecutar el Motor Analítico, el Modelo ML y los Notebooks (con `.venv` activo)

#### A. Consulta rápida por terminal (CLI de Python)
```bash
# Ficha completa de un cantón específico (por nombre o código DPA de 4 dígitos)
python -m src.alerta_temprana --canton "Esmeraldas"
python -m src.alerta_temprana --canton "0907"

# Top 15 cantones en Alerta Crítica o filtrar por provincia
python -m src.alerta_temprana --cuadrante "Crítica" --top 15
python -m src.alerta_temprana --provincia "Los Ríos"
```

#### B. Re-entrenar y validar el Modelo ML (`t → t+1`) y actualizar la web
```bash
# 1. Entrena Ensamble LR+RF, imprime validación temporal (Test=2023) y actualiza CSVs en data/clean/
python -m src.modelo_predictivo

# 2. Regenera los archivos ligeros alerta_ecuador.json y ecuador_cantones.geojson en web/public/data/
python -m src.exportar_web
```

#### C. Abrir y ejecutar el Notebook Integrador (Módulo 5)
Funciona directamente usando los CSV limpios incluidos en `data/clean/` y la cartografía en `data/raw/ecuador_cantones_adm2.geojson`:
```bash
jupyter notebook notebooks/05_Integrador_Sistema_Alerta_Temprana_Ecuador.ipynb
```
*(También puedes abrirlo en **VS Code** con la extensión de Jupyter seleccionando el intérprete `.venv`, o ejecutarlo completo desde terminal con `python -m nbconvert --to notebook --execute --inplace notebooks/05_Integrador_Sistema_Alerta_Temprana_Ecuador.ipynb`).*

#### D. (Opcional) Re-ejecutar los Notebooks ETL `01` a `04` desde los archivos crudos
Los archivos crudos pesan ~190 MB en conjunto, por lo que están excluidos de Git (`.gitignore`). Si deseas correr los ETL `01` a `04` desde cero:
1. Descarga las bases oficiales desde los 4 enlaces de la sección **Fuentes Oficiales Integradas**.
2. Colócalas dentro de `data/raw/`.
3. Ejecuta los notebooks `01` → `02` → `03` → `04` en orden; cada uno regenerará su respectivo CSV limpio en `data/clean/`.

---

## ✅ Herramientas Implementadas
- **Lenguaje principal y ciencia de datos:** Python 3.10+ (`pandas`, `numpy`, `scipy`, `statsmodels`, `scikit-learn`, `geopandas`, `matplotlib`, `seaborn`, `openpyxl`)
- **Interfaz web interactiva (`web/`):** Node.js 18+, React 19, Vite 6, Tailwind CSS v4, Leaflet 1.9, Lucide Icons
- **Entorno y control de versiones:** Jupyter Notebook / VS Code, entornos virtuales (`venv`), Git + GitHub

---

## 🌱 Impacto y Uso Responsable
Esta herramienta reproducible basada en datos abiertos oficiales apoya a **Distritos Educativos del MINEDUC, GADs municipales, ONGs y organismos de cooperación** en la priorización territorial preventiva, diferenciando territorios que requieren intervención situacional en entornos escolares (*Alerta Crítica* y *Alerta Latente*) de aquellos que demandan fortalecimiento educativo y acceso rural estructural (*Brecha Estructural*).

> **Nota ética y metodológica:** Todos los resultados representan **asociaciones territoriales a nivel cantonal** para focalización de recursos públicos; no deben interpretarse como causalidad individual (prevención de falacia ecológica).
