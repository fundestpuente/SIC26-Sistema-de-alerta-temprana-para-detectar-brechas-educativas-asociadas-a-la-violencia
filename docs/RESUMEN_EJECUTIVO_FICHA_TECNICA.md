# Resumen Ejecutivo y Ficha Técnica de Resultados

**Proyecto:** Sistema de alerta temprana y priorización territorial para detectar brechas educativas asociadas a la violencia cantonal en Ecuador (2014–2026)  
**Programa:** Samsung Innovation Campus – Módulo de Python (Ecuador 2026)  
**Unidad de análisis:** 221 cantones oficiales del Ecuador (código DPA cantonal de 4 dígitos)

---

## 1. Propósito y Alcance del Sistema

El sistema integra cuatro fuentes oficiales de datos abiertos del Ecuador con la cartografía cantonal nacional para identificar cantones donde el repunte anómalo de violencia letal (homicidios intencionales) coincide con —o antecede a— incrementos del abandono escolar y caídas de matrícula en el sostenimiento fiscal, diferenciando estos territorios de aquellos donde predomina una brecha rural estructural de baja violencia.

Todos los hallazgos se formulan estrictamente como **asociación territorial y co-ocurrencia para priorización operativa** dirigida a Distritos Educativos del MINEDUC, GADs municipales, ONGs y organismos de cooperación, evitando incurrir en falacia ecológica o atribución causal individual.

---

## 2. Calidad de Datos y Decisiones de Homologación

| Fuente oficial | Cobertura temporal | Unidad / llave | Decisiones clave de limpieza y homologación |
| :--- | :---: | :--- | :--- |
| **MDI — Homicidios Intencionales** (`2014–2025` + `2026 ene–oct`) | `2014–2026` | `cod_canton` (4 dígitos) + año + mes | Homologación con diccionario oficial (`dd_2025.xlsx`). Conservación mensual para alineación escolar Costa/Sierra. En `2026` (corte enero–octubre) se anualiza la tasa (`× 12/10`) únicamente para la señal temprana adelantada. Los 5 cantones sin homicidios en el periodo se completan explícitamente con `0`. |
| **MINEDUC — Registro de Matrícula (Inicio)** | `2009–2025` (`2014–2024` en panel) | `cod_canton` + `anio_inicio` + `regimen` | Corrección de separador `;`, eliminación de filas vacías, corrección de separador de miles (`.`) en `2022–2023` y estandarización de variantes nominales. Asignación de régimen predominante cantonal (**117 Costa** / **104 Sierra**). |
| **MINEDUC — Descomposición de la Matrícula (Fin)** | `2009–2024` (`2014–2023` en panel) | `cod_canton` + `anio_inicio` | Cálculo de tasas de abandono fiscal, no promoción fiscal y variaciones interanuales en puntos porcentuales (`pp`). |
| **INEC — Proyecciones Poblacionales (Rev. 2024, Censo 2022)** | `2010–2035` (`2014–2026` en panel) | `cod_canton` + `anio` | Catálogo maestro de **221 cantones**. Aporta población total, urbana/rural y población adolescente (`12–17 años`) para calcular tasas por cada 100.000 habitantes. |
| **Cartografía (`geoBoundaries ECU ADM2`)** | Corte vigente | 224 polígonos (`221` cantones + `3` ZND) | Emparejamiento **221 de 221 cantones oficiales (100,0%)** tras resolver alias nominales (*El Empalme*, *Jujan*, *Marcelino Maridueña*, *Gral. Antonio Elizalde*, *Francisco de Orellana*, *DM Quito*) y homónimos geográficos por latitud (*Bolívar* en Carchi `0402` vs. Manabí `1302`; *Olmedo* en Loja `1116` vs. Manabí `1318`). Quedan documentadas 3 Zonas No Delimitadas (*El Piedrero*, *Las Golondrinas*, *Manga del Cura*). |

### Reglas de alineación temporal y limitaciones de fuente
- **Alineación Costa vs. Sierra:** para empatar año calendario con año lectivo, en los 117 cantones de **Régimen Costa-Galápagos** el ciclo lectivo `t` agrega homicidios de **mayo (`t`) a abril (`t+1`)**; en los 104 cantones de **Régimen Sierra-Amazonía**, de **septiembre (`t`) a agosto (`t+1`)**.
- **Separación histórico vs. alerta temprana:** todas las pruebas estadísticas de violencia frente a educación se ejecutan exclusivamente sobre años con cobertura completa (`2014–2024`). Los registros de homicidios `2025–2026` se contrastan únicamente contra la línea base histórica de homicidios (`2014–2020`) como señal adelantada.
- **Desagregación educativa disponible:** los archivos administrativos históricos del MINEDUC (Inicio y Fin) vienen agregados a nivel de institución (`AMIE`) y permiten desagregar por **sostenimiento fiscal vs. particular** y **área urbana vs. rural**, pero **no incluyen desglose por nivel educativo (Inicial, EGB, Bachillerato)**. En consecuencia, el indicador principal se enfoca en el **sostenimiento fiscal cantonal**, complementado con la **tasa de homicidios de adolescentes de 12 a 17 años** como aproximación directa al riesgo en edad de Bachillerato.
- **Panel maestro resultante:** `data/clean/panel_cantonal_violencia_educacion.csv` (**2.873 filas × 49 columnas**; `221 cantones × 13 años`).

---

## 3. Validación Empírica ("Prueba de Fuego") y Backtesting

### 3.1 Contraste longitudinal y modelos multivariados controlados (OLS HC3)
Una correlación lineal plana a escala nacional mezcla realidades incompatibles (cantones rurales andinos/amazónicos con alto abandono estructural y baja violencia frente a cantones costeros en escalada criminal). Al evaluar modelos multivariados **OLS con errores estándar robustos a heterocedasticidad (`HC3`)** controlando simultáneamente por `% población rural`, `log(población 2024)`, `ratio estudiante/docente fiscal` y `régimen escolar`, se obtiene una señal clara y específica:

| Variable dependiente (`2023–2024`) | Segmento | $N$ | Predictor de violencia | $\beta$ (violencia) | $p$-valor (`HC3`) | $R^2_{\text{adj}}$ | Lectura técnica |
| :--- | :--- | :---: | :--- | :---: | :---: | :---: | :--- |
| **Abandono fiscal 2023 (%)** | Nacional | 221 | `log(1 + tasa_hom_esc)` | `+0,5461` | **0,0042** | `0,110` | Asociación positiva significativa tras controlar ruralidad, población y saturación docente. |
| **Abandono fiscal 2023 (%)** | **Régimen Costa** | 117 | `log(1 + tasa_hom_esc)` | `+0,3772` | **0,0022** | `0,186` | Señal más consistente del país; la violencia explica brechas adicionales en Costa. |
| **Abandono fiscal 2023 (%)** | Régimen Sierra | 104 | `log(1 + tasa_hom_esc)` | `+0,6159` | `0,0714` | `0,111` | Marginal; predominan factores estructurales y dispersión rural. |
| **No promovidos fiscal 2023 (%)** | Nacional | 221 | `log(1 + tasa_hom_esc)` | `+0,0407` | `0,7369` | `0,041` | **Efecto nulo:** la violencia se asocia con salida del sistema (abandono), no con reprobación interna. |

Al comparar cuartiles de escalada de homicidios (`2021–2023` vs. `2017–2019`, cantones `≥ 15.000` hab.), el abandono fiscal promedio `2023–2024` sube monótonamente desde **1,50%** en `Q1` (baja escalada) hasta **2,34%** en `Q4` (escalada extrema).

### 3.2 Desfase temporal (*Lag* $t-1 \to t$, excluyendo quiebre de pandemia `2019–2020`)
En el panel `2016–2024` (cantones `≥ 15.000` hab.), los cambios interanuales de homicidios en el periodo `t-1` muestran una señal estadísticamente significativa **en Régimen Costa** sobre el ciclo escolar siguiente `t`:
- **$\Delta$ Homicidios ($t-1$) vs. $\Delta$ Abandono fiscal ($t$):** Spearman $\rho = +0{,}087$ (**$p = 0{,}0394$**, `n = 557` cantón-año).
- **$\Delta$ Homicidios ($t-1$) vs. Variación matrícula fiscal ($t$):** Spearman $\rho = -0{,}090$ (**$p = 0{,}0219$**, `n = 649` cantón-año).
- En **Régimen Sierra**, las relaciones con desfase son estadísticamente nulas ($p = 0{,}760$ y $p = 0{,}473$).

### 3.3 Validación fuera de muestra (*Backtesting* `2021–2022 → 2023–2024`)
Para probar la utilidad real como sistema de alerta temprana sin fuga de datos, se calibró el detector local Z-score (`Z ≥ 2,0` y `≥ 5` homicidios) usando exclusivamente violencia hasta `2022` (vs. línea base `2014–2019`) y se evaluó su capacidad para anticipar el cuartil más severo (Top 25%) de deterioro educativo en `2023–2024` (cantones `≥ 15.000` hab.):

| Segmento | Objetivo futuro (`2023–2024`) | $N$ | Alertados `21–22` | Media alertados | Media no alertados | Recall | Lift vs. azar | ROC-AUC | $p$ (Mann-Whitney) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Régimen Costa** | **Alto abandono fiscal 2023 (Top 25%)** | 92 | 54 | **2,21%** | 1,70% | **78,3%** | **1,33×** | **0,725** | **0,0148** |
| **Régimen Costa** | **Caída matrícula fiscal 2024 (Top 25%)** | 92 | 54 | **4,11%** | 1,79% | **73,9%** | **1,26×** | **0,665** | **0,0077** |
| **Régimen Costa** | Alta no promoción fiscal 2023 (Top 25%) | 92 | 54 | 1,27% | 1,51% | 47,8% | 0,81× | 0,473 | `0,4401` (ns) |
| **Nacional** | Alto abandono fiscal 2023 (Top 25%) | 150 | 57 | **2,18%** | 1,83% | 50,0% | **1,32×** | 0,594 | **0,0234** |
| **Nacional** | Caída matrícula fiscal 2024 (Top 25%) | 150 | 57 | **4,03%** | 2,54% | 47,4% | **1,25×** | 0,556 | **0,0332** |

Los cantones de la Costa alertados tempranamente en `2021–2022` registraron posteriormente **más del doble de contracción de matrícula fiscal en `2024` (`4,11%` vs. `1,79%`, $p = 0{,}008$)** y un nivel significativamente superior de abandono (`2,21%` vs. `1,70%`, $p = 0{,}015$), confirmando la capacidad anticipatoria del detector.

### 3.4 Propagación espacial ("Efecto Globo", `2022–2025`)
Sobre la matriz de contiguidad espacial (*Queen*) de los 218 cantones continentales con vecinos (`872` observaciones cantón-año), el salto de violencia en cantones colindantes en `t-1` se asoció significativamente con incrementos en el cantón focal en `t`:
- **Acumulado `2022–2025`:** $\rho = +0{,}076$ (**$p = 0{,}0246$**).
- **Fase de expansión aguda:** **2022** ($\rho = +0{,}277, p < 0{,}0001$) y **2023** ($\rho = +0{,}346, p < 0{,}0001$).
- **Fase de estabilización/reconfiguración:** `2024` ($\rho = -0{,}014, p = 0{,}838$) y `2025` ($\rho = -0{,}095, p = 0{,}162$).

### 3.5 Modelo Predictivo Supervisado ($t \to t+1$) y Prueba de Ablación (`Test = 2023`)
En `src/modelo_predictivo.py` se entrenó un ensamble interpretable (**40% Regresión Logística L2 + 60% Random Forest**) para estimar la probabilidad de que un cantón caiga en el cuartil superior de abandono escolar fiscal (`Top 25%`) en el siguiente ciclo lectivo `t+1`, entrenando estrictamente sobre ciclos previos (`2016–2019` y `2022`, excluyendo `2020–2021` por pandemia) y evaluando fuera de muestra en los **221 cantones de `2023`**:

| Modelo evaluado (`Test = 2023`, 221 cantones) | ROC-AUC Nacional | ROC-AUC Costa | Average Precision | Precisión (`≥50%`) | Recall (`≥50%`) | Brier Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Ensamble LR+RF (Completo, 10 variables)** | **0,868** | **0,847** | 0,705 | 0,638 | **0,661** | 0,136 |
| Random Forest (Completo, 10 variables) | 0,874 | 0,845 | 0,680 | 0,610 | 0,643 | 0,139 |
| Regresión Logística (Completo, 10 variables) | 0,856 | 0,840 | 0,719 | 0,638 | 0,661 | 0,138 |
| Random Forest (Ablación sin violencia, 7 vars) | 0,874 | 0,832 | 0,682 | 0,706 | 0,643 | 0,133 |
| Regresión Logística (Ablación sin violencia, 7 vars) | 0,857 | 0,828 | 0,720 | 0,686 | 0,625 | 0,131 |

- **Resultado de ablación:** incorporar las tres variables de violencia (tasa cantonal, homicidios adolescentes `12–17` y contagio espacial de vecinos) incrementa consistentemente el ROC-AUC en **Régimen Costa** (`0,828 → 0,840` en Logística, `0,832 → 0,845` en Random Forest y **`0,847`** en el Ensamble), y las tres presentan coeficientes estandarizados positivos (`+0,163`, `+0,121` y `+0,068`).
- **Despliegue interactivo:** `src/exportar_web.py` exporta los resultados validados, la cartografía simplificada (`221/221` cantones) y los coeficientes estandarizados del modelo a `web/public/data/`, alimentando la aplicación web interactiva en React + Leaflet (`web/`) con simulador instantáneo *"¿Qué pasa si...?"* (`0 ms`).

---

## 4. Clasificación de los 221 Cantones (Corte Violencia `2025–2026` y Educación `2023–2025`)

Umbrales bivariados: **Índice de Presión de Violencia `≥ 44,6`** (percentil 65 + filtro mínimo `≥ 5` homicidios en `2025–2026`) e **Índice de Brecha Educativa Fiscal `≥ 16,4`** (percentil 60). En el corte `2025–2026`, **104 de los 221 cantones** activan la alarma de anomalía local (`Z ≥ 2,0` y `≥ 5` casos anuales).

| Cuadrante territorial | Cantones | Tasa hom. `25–26` (mediana / 100k) | Tasa adol. `12–17` (mediana / 100k) | % en horario escolar (`06–18h`) | Abandono fiscal `2023` (mediana) | No prom. fiscal `2023` (mediana) | Ruralidad (mediana) | Estudiantes fiscales `2024` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1. Alerta Crítica** | **25** | **84,72** | **43,30** | **43,6%** | **3,12%** | 1,05% | 45,8% | **361.861** |
| **2. Alerta Latente (Temprana)** | **54** | **70,63** | **26,37** | **43,2%** | 1,39% | 1,13% | 57,7% | **1.281.918** |
| **3. Brecha Estructural** | **67** | 7,87 | 0,00 | 35,1% | **2,32%** | **1,72%** | **68,7%** | 847.469 |
| **4. Estable** | **75** | 6,54 | 0,00 | 29,7% | 1,11% | 1,39% | 64,5% | 532.042 |

> **Exposición del entorno escolar:** En los cantones de *Alerta Crítica* y *Alerta Latente*, la tasa media de homicidios de adolescentes de `12–17 años` alcanza **46,4** y **31,8 por 100k** (frente a **2,7** y **2,2** en *Brecha Estructural* y *Estable*), y más del **43%** de los homicidios ocurre en **horario escolar (`06:00–18:00`)**.

---

## 5. Rankings de Priorización Territorial (Cifras Reales)

### 5.1 Top 15 Cantones en Alerta Crítica (Intervención Inmediata)
*(Violencia letal alta/en aceleración + brecha educativa fiscal alta; ordenados por Score Compuesto de Prioridad Crítica)*

| # | DPA | Cantón | Provincia | Régimen | Pob. 2024 | Tasa hom. `25–26` (/100k) | Z-score local | Abandono fiscal `2023` | $\Delta$ Aband. vs `17–19` | Var. mat. fiscal `19–24` | Score Crítico |
| :-: | :-: | :--- | :--- | :-: | --: | --: | --: | --: | --: | --: | --: |
| 1 | `1204` | **Puebloviejo** | Los Ríos | Costa | 45.370 | 256,42 | +26,05 | 3,71% | +0,75 pp | +6,44% | **64,5** |
| 2 | `1213` | **Quinsaloma** | Los Ríos | Costa | 20.414 | 210,76 | +59,27 | 3,17% | +0,35 pp | -3,90% | **62,6** |
| 3 | `0707` | **Huaquillas** | El Oro | Costa | 59.696 | 191,84 | +24,17 | 2,74% | +1,55 pp | -0,48% | **62,0** |
| 4 | `0908` | **El Empalme** | Guayas | Costa | 87.331 | 104,76 | +16,30 | 4,15% | +2,47 pp | -8,25% | **60,9** |
| 5 | `0709` | **Pasaje** | El Oro | Costa | 86.890 | 127,95 | +38,89 | 2,37% | +0,79 pp | -9,19% | **60,7** |
| 6 | `1206` | **Urdaneta** | Los Ríos | Costa | 35.210 | 182,98 | +36,14 | 2,85% | +1,09 pp | -1,28% | **60,2** |
| 7 | `0801` | **Esmeraldas** | Esmeraldas | Costa | 231.097 | 102,27 | +20,85 | 3,12% | +0,00 pp | -20,73% | **59,8** |
| 8 | `0706` | **El Guabo** | El Oro | Costa | 63.314 | 156,68 | +29,34 | 2,77% | +0,65 pp | +2,24% | **59,0** |
| 9 | `0924` | **Lomas de Sargentillo** | Guayas | Costa | 24.409 | 165,90 | +29,27 | 2,35% | +0,81 pp | -1,32% | **58,8** |
| 10 | `0904` | **Balzar** | Guayas | Costa | 62.680 | 91,30 | +27,96 | 3,76% | +1,19 pp | -4,04% | **58,5** |
| 11 | `0920` | **San Jacinto de Yaguachi** | Guayas | Costa | 77.953 | 79,82 | +23,59 | 3,80% | +0,24 pp | -2,54% | **55,6** |
| 12 | `1321` | **Jaramijó** | Manabí | Costa | 32.223 | 70,45 | +16,42 | 0,91% | -0,47 pp | -34,43% | **54,0** |
| 13 | `0922` | **Simón Bolívar** | Guayas | Costa | 31.522 | 89,96 | +13,63 | 3,81% | +2,09 pp | +2,76% | **53,8** |
| 14 | `1207` | **Ventanas** | Los Ríos | Costa | 79.279 | 84,72 | +22,68 | 2,83% | -0,43 pp | -5,97% | **53,6** |
| 15 | `0304` | **La Troncal** | Cañar | Costa | 67.598 | 54,44 | +3,33 | 5,43% | +3,28 pp | -7,11% | **53,5** |

### 5.2 Top 15 Cantones en Alerta Latente / Temprana (Prevención Anticipada `2025–2026`)
*(Violencia en fuerte aceleración `2025–2026` donde la brecha educativa aún no supera el umbral crítico; ordenados por Índice de Presión de Violencia Letal)*

| # | DPA | Cantón | Provincia | Régimen | Pob. 2024 | Tasa hom. `25–26` (/100k) | Z-score local | Abandono fiscal `2023` | Var. mat. fiscal `19–24` | Índice Violencia | Índice Brecha Educ. |
| :-: | :-: | :--- | :--- | :-: | --: | --: | --: | --: | --: | --: | --: |
| 1 | `0207` | **Las Naves** | Bolívar | Costa | 7.297 | 256,30 | +36,19 | 0,78% | +0,32% | **99,9** | 3,5 |
| 2 | `0712` | **Santa Rosa** | El Oro | Costa | 84.807 | 129,63 | +40,69 | 1,97% | -2,83% | **93,9** | 10,9 |
| 3 | `1210` | **Buena Fe** | Los Ríos | Costa | 82.607 | 167,08 | +38,00 | 1,78% | -3,72% | **93,8** | 12,0 |
| 4 | `0907` | **Durán** | Guayas | Costa | 327.452 | 128,10 | +28,78 | 0,91% | -3,47% | **93,4** | 6,6 |
| 5 | `0701` | **Machala** | El Oro | Costa | 321.196 | 150,52 | +47,19 | 1,99% | -7,34% | **92,0** | 14,3 |
| 6 | `1201` | **Babahoyo** | Los Ríos | Costa | 191.772 | 118,38 | +36,22 | 2,38% | -5,50% | **91,3** | 14,7 |
| 7 | `0921` | **Playas** | Guayas | Costa | 65.515 | 113,44 | +36,42 | 0,80% | +12,10% | **90,2** | 3,6 |
| 8 | `1308` | **Manta** | Manabí | Costa | 287.759 | 123,00 | +38,24 | 2,40% | -0,69% | **89,2** | 12,1 |
| 9 | `1309` | **Montecristi** | Manabí | Costa | 106.147 | 115,00 | +36,14 | 1,94% | -1,18% | **88,7** | 9,6 |
| 10 | `2104` | **Shushufindi** | Sucumbíos | Sierra | 52.902 | 92,80 | +26,67 | 2,12% | +2,32% | **87,9** | 16,3 |
| 11 | `1314` | **Sucre** | Manabí | Costa | 67.831 | 100,85 | +32,66 | 1,76% | -5,28% | **87,7** | 11,7 |
| 12 | `1301` | **Portoviejo** | Manabí | Costa | 342.231 | 81,76 | +25,72 | 1,18% | -5,81% | **84,8** | 9,5 |
| 13 | `1203` | **Montalvo** | Los Ríos | Costa | 30.147 | 111,58 | +22,01 | 0,77% | +5,80% | **84,6** | 3,5 |
| 14 | `0901` | **Guayaquil** | Guayas | Costa | 2.957.527 | 78,53 | +23,40 | 1,46% | -3,15% | **83,9** | 8,9 |
| 15 | `0702` | **Arenillas** | El Oro | Costa | 33.741 | 154,07 | +16,56 | 1,72% | +1,39% | **79,9** | 12,2 |

---

## 6. Recomendaciones Diferenciadas por Clúster Territorial (K-Means, $k = 4$)

| Clúster territorial | Cantones | Estudiantes fiscales `2024` | Perfil cuantitativo promedio | Línea de intervención recomendada |
| :--- | :---: | --: | :--- | :--- |
| **C1: Foco Violencia Letal Armada** | **75** | 1.656.035 | Tasa `87,3/100k`, `88,1%` arma de fuego, `42,3%` horario escolar, adol. `38,4/100k`, abandono `2,13%`, ratio est/doc `22,2`. | **Prevención situacional escolar prioritaria:** corredores escolares seguros en franja `06:00–18:00` (Policía + GAD), refuerzo de equipos DECE para alerta temprana de ausentismo adolescente, protocolos de continuidad flexible/híbrida ante episodios agudos y becas de retención fiscal. |
| **C2: Transición Violencia / Urbano-Mixto** | **76** | 1.161.351 | Tasa `15,9/100k`, `59,4%` arma de fuego, abandono `2,59%`, no prom. `2,06%`, ruralidad `63,4%`. | **Prevención temprana y contención:** monitoreo mensual de asistencia en colegios fiscales de cabeceras cantonales, escuelas para familias, mediación comunitaria y vigilancia activa de desplazamiento desde cantones colindantes en *Alerta Crítica*. |
| **C3: Brecha Rural Estructural** | **38** | 151.625 | Tasa `10,1/100k`, adol. `0,54/100k`, caída matrícula `-15,1%`, ruralidad `71,6%`, ratio est/doc `13,7`. | **Política educativa estructural (no securitaria):** transporte y alimentación escolar rural, conectividad, oferta de Bachillerato cercano en parroquias dispersas, nivelación pedagógica y transferencias condicionadas a hogares rurales. |
| **C4: Baja Violencia / Estabilidad Relativa** | **32** | 54.279 | Tasa `2,2/100k`, adol. `0,0/100k`, matrícula `+7,4%`, ruralidad `65,3%`. | **Seguimiento preventivo:** revisión semestral mediante tablero Z-score ante eventual contagio espacial (*efecto globo*) y consolidación de buenas prácticas de retención. |

---

## 7. Limitaciones y Uso Responsable

1. **Sin falacia ecológica:** el análisis es ecológico a nivel cantonal; respalda la priorización territorial de recursos públicos, pero no permite inferir causalidad individual en estudiantes específicos.
2. **Proxy de violencia letal:** los homicidios intencionales son el indicador más limpio y de menor subregistro en Ecuador (`2014–2026`), pero no reflejan directamente extorsiones (*"vacunas"*), amenazas o violencias no letales.
3. **Corte parcial `2026`:** las tasas de `2026` provienen de registros enero–octubre anualizados (`× 12/10`) y deben actualizarse cuando el Ministerio del Interior publique el cierre anual definitivo.
4. **Cobertura institucional `AMIE`:** al no existir desagregación por nivel educativo en los archivos históricos abiertos de matrícula Inicio/Fin, futuras versiones podrán incorporar microdatos de Bachillerato si el MINEDUC habilita dicha desagregación cantonal.
