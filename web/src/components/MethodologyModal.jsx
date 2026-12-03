import { X, CheckCircle2, Database, FlaskConical } from 'lucide-react'

export default function MethodologyModal({ open, onClose, data }) {
  if (!open || !data) return null

  return (
    <div className="fixed inset-0 z-[1000] bg-slate-900/55 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-2xl border border-slate-200 w-full max-w-4xl max-h-[88vh] flex flex-col overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between">
          <div>
            <h2 className="text-base font-extrabold text-slate-900 flex items-center gap-2">
              <FlaskConical className="w-5 h-5 text-red-600" />
              Evidencia Empírica, Modelo ML y Metodología
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Samsung Innovation Campus — Módulo de Python (Ecuador 2026 · Sección ECB) · 221 cantones oficiales
            </p>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-6 py-5 space-y-6 text-xs">
          {/* Fuentes */}
          <div className="grid sm:grid-cols-4 gap-2.5">
            {[
              ['MDI Homicidios', '2014–2026 (ene–oct)', 'Violencia letal mensual y contexto'],
              ['MINEDUC Inicio', '2009–2025', 'Matrícula fiscal, docentes y régimen'],
              ['MINEDUC Fin', '2009–2024', 'Abandono y no promoción fiscal'],
              ['INEC Población', 'Rev. 2024 (2010–2035)', 'Tasas por 100k y adolescentes 12–17'],
            ].map(([t, p, d]) => (
              <div key={t} className="bg-slate-50 border border-slate-200 rounded-xl p-3">
                <div className="font-bold text-slate-800 flex items-center gap-1.5">
                  <Database className="w-3.5 h-3.5 text-red-600" /> {t}
                </div>
                <div className="text-[11px] font-semibold text-slate-500 mt-0.5">{p}</div>
                <div className="text-[11px] text-slate-600 mt-1">{d}</div>
              </div>
            ))}
          </div>

          {/* 1. Validación temporal del modelo ML */}
          <div>
            <h3 className="text-sm font-bold text-slate-900 mb-1">
              1. Validación Temporal del Modelo Predictivo (Test fuera de muestra = 2023)
            </h3>
            <p className="text-slate-600 mb-2.5">
              Entrenado estrictamente en ciclos previos (2016–2019 y 2022, excluyendo 2020–2021 por pandemia) y
              evaluado en los 221 cantones de 2023. La ablación demuestra que añadir violencia cantonal, exposición
              adolescente y contagio vecino mejora consistentemente el ROC-AUC en Régimen Costa.
            </p>
            <div className="overflow-x-auto border border-slate-200 rounded-xl">
              <table className="w-full text-left">
                <thead className="bg-slate-100 text-slate-700 font-semibold">
                  <tr>
                    <th className="px-3 py-2">Modelo</th>
                    <th className="px-3 py-2 text-right">AUC Nacional</th>
                    <th className="px-3 py-2 text-right">AUC Costa</th>
                    <th className="px-3 py-2 text-right">Avg. Prec.</th>
                    <th className="px-3 py-2 text-right">Recall</th>
                    <th className="px-3 py-2 text-right">Brier</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.metricasML.map((m, idx) => (
                    <tr key={m.Modelo} className={idx === 0 ? 'bg-red-50/60 font-semibold' : ''}>
                      <td className="px-3 py-2">{m.Modelo}</td>
                      <td className="px-3 py-2 text-right">{m.ROC_AUC_Nacional.toFixed(3)}</td>
                      <td className="px-3 py-2 text-right text-red-700 font-bold">{m.ROC_AUC_Costa.toFixed(3)}</td>
                      <td className="px-3 py-2 text-right">{m.Average_Precision.toFixed(3)}</td>
                      <td className="px-3 py-2 text-right">{(m.Recall_50 * 100).toFixed(1)}%</td>
                      <td className="px-3 py-2 text-right">{m.Brier_Score.toFixed(3)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* 2. Regresiones OLS HC3 */}
          <div>
            <h3 className="text-sm font-bold text-slate-900 mb-1">
              2. Modelos Econométricos Controlados (OLS con errores robustos HC3)
            </h3>
            <p className="text-slate-600 mb-2.5">
              Controlando simultáneamente por ruralidad, población, saturación docente y régimen, la violencia letal
              se asocia significativamente con el abandono fiscal en Costa (p = 0,0022) y a nivel nacional (p = 0,0042),
              mientras que su efecto sobre no promovidos es nulo (p = 0,7369).
            </p>
            <div className="overflow-x-auto border border-slate-200 rounded-xl">
              <table className="w-full text-left">
                <thead className="bg-slate-100 text-slate-700 font-semibold">
                  <tr>
                    <th className="px-3 py-2">Variable dependiente</th>
                    <th className="px-3 py-2">Segmento</th>
                    <th className="px-3 py-2 text-right">Beta Violencia</th>
                    <th className="px-3 py-2 text-right">p-valor (HC3)</th>
                    <th className="px-3 py-2 text-right">R² aj.</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.ols.map((r, i) => (
                    <tr key={i}>
                      <td className="px-3 py-2 font-medium">{r.Variable_Dependiente}</td>
                      <td className="px-3 py-2">{r.Segmento}</td>
                      <td className="px-3 py-2 text-right">{r.Beta_Violencia}</td>
                      <td
                        className={`px-3 py-2 text-right font-bold ${
                          r.p_Violencia_HC3 < 0.05 ? 'text-red-700' : 'text-slate-500'
                        }`}
                      >
                        {r.p_Violencia_HC3.toFixed(4)}
                      </td>
                      <td className="px-3 py-2 text-right">{r.R2_Ajustado}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* 3. Backtesting Z-score */}
          <div>
            <h3 className="text-sm font-bold text-slate-900 mb-1">
              3. Backtesting Fuera de Muestra del Detector Z-Score (Señal 2021–2022 → Impacto 2023–2024)
            </h3>
            <div className="overflow-x-auto border border-slate-200 rounded-xl">
              <table className="w-full text-left">
                <thead className="bg-slate-100 text-slate-700 font-semibold">
                  <tr>
                    <th className="px-3 py-2">Segmento</th>
                    <th className="px-3 py-2">Objetivo 2023–2024</th>
                    <th className="px-3 py-2 text-right">Alertados vs. No</th>
                    <th className="px-3 py-2 text-right">Recall</th>
                    <th className="px-3 py-2 text-right">ROC-AUC</th>
                    <th className="px-3 py-2 text-right">p (Mann-Whitney)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.backtesting.map((b, i) => (
                    <tr key={i}>
                      <td className="px-3 py-2 font-medium">{b.Segmento}</td>
                      <td className="px-3 py-2">{b.Objetivo_Futuro_2023_2024}</td>
                      <td className="px-3 py-2 text-right">
                        <strong>{b.Media_Alertados}</strong> vs. {b.Media_No_Alertados}
                      </td>
                      <td className="px-3 py-2 text-right">{b['Recall_%']}%</td>
                      <td className="px-3 py-2 text-right font-bold">{b.ROC_AUC.toFixed(3)}</td>
                      <td
                        className={`px-3 py-2 text-right font-bold ${
                          b.p_MannWhitney < 0.05 ? 'text-red-700' : 'text-slate-500'
                        }`}
                      >
                        {b.p_MannWhitney.toFixed(4)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Rigor */}
          <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-3.5 text-emerald-900 flex items-start gap-2.5">
            <CheckCircle2 className="w-4 h-4 text-emerald-700 shrink-0 mt-0.5" />
            <div>
              <strong>Alineación metodológica:</strong> homicidios mensuales alineados a calendarios escolares
              Costa-Galápagos (may–abr) y Sierra-Amazonía (sep–ago), cobertura cartográfica 221/221 cantones (100%) y
              estricta prevención de falacia ecológica.
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
