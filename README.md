# Sistema de Alerta Temprana y Priorización Territorial
Detección de brechas educativas asociadas a la violencia cantonal en Ecuador (2014–2026)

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
Este proyecto desarrolla un pipeline modular de datos y un prototipo analítico orientado a identificar **cantones del Ecuador (221 cantones)** donde el repunte anómalo de violencia letal (homicidios intencionales) coincide con —o antecede a— caídas de matrícula y aumentos del abandono escolar, diferenciando la deserción asociada a violencia de la deserción rural estructural.

El flujo de trabajo integra cuatro fuentes oficiales de datos abiertos del Ecuador bajo una llave territorial homologada (`cod_canton` de 4 dígitos, DPA):

1. **Violencia letal (MDI, 2014–2026):** Homicidios intencionales mensuales por cantón y perfil situacional *(Módulo 1 — implementado)*.
2. **Registro de Matrícula — Inicio (MINEDUC):** Matrícula al inicio del año lectivo por cantón y régimen escolar *(en desarrollo)*.
3. **Descomposición de la Matrícula — Fin (MINEDUC):** Promovidos, no promovidos y abandono escolar al cierre *(en desarrollo)*.
4. **Proyecciones Poblacionales Cantonales (INEC, Revisión 2024):** Denominador oficial (2010–2035) para tasas por cada 100.000 habitantes *(en desarrollo)*.

---

## ⚙️ Instrucciones de Instalación y Ejecución

### Requisitos
- Python 3.13+ (compatible con 3.10+)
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

3. Colocar los archivos crudos descargados de los portales oficiales en `data/raw/` (no versionados en Git por su tamaño) o utilizar directamente los CSV limpios disponibles en `data/clean/`.

4. Abrir los notebooks del proyecto:
   ```bash
   jupyter notebook notebooks/01_ETL_Auditoria_MDI_Homicidios_2014_2026.ipynb
   ```
   o abrirlos directamente desde VS Code / Google Colab.

---

## 📂 Estructura del Proyecto
```text
SIC26-Sistema-de-alerta-temprana-para-detectar-brechas-educativas-asociadas-a-la-violencia/
│
├── data/
│   ├── raw/                                          # Fuentes oficiales crudas (ignoradas en Git)
│   └── clean/                                        # CSVs limpios por módulo (contrato común 221 cantones)
│       └── mdi_homicidios_cantonal_mensual.csv
│
├── docs/                                             # Diccionarios de variables y fichas técnicas
│   └── mdi_homicidios_intencionales_dd_2025.xlsx
│
├── graphs/                                           # Gráficos generados por módulo
│   └── 01_mdi_homicidios/
│       ├── grafica_1_evolucion_nacional_mdi_2014_2026.png
│       ├── grafica_2_comparacion_mensual_mdi_2022_2026.png
│       ├── grafica_3_top15_cantones_mdi_2022_2026.png
│       └── grafica_4_adolescentes_y_perfil_situacional_mdi.png
│
├── notebooks/                                        # Notebooks ETL y análisis integrador
│   └── 01_ETL_Auditoria_MDI_Homicidios_2014_2026.ipynb
│
├── src/                                              # Módulos Python reutilizables (limpieza, tasas, alertas)
├── requirements.txt                                  # Dependencias del entorno
├── .gitignore
└── README.md
```

---

## ✅ Herramientas Implementadas
- **Lenguaje:** Python 3.13+
- **Librerías principales:** `pandas`, `numpy`, `matplotlib`, `seaborn`, `scipy`, `scikit-learn`, `openpyxl`
- **Entorno y versionado:** Jupyter Notebook / Google Colab / VS Code, Git + GitHub

---

## 🌱 Impacto del Proyecto
Brindar una herramienta reproducible basada en datos abiertos oficiales que apoye a **Distritos Educativos del MINEDUC, GADs municipales, ONGs y organismos de cooperación** en la priorización territorial preventiva, diferenciando territorios que requieren intervención situacional en entornos escolares de aquellos que demandan fortalecimiento educativo y acceso rural estructural.
