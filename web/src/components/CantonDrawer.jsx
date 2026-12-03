import { useEffect, useState } from 'react'
import {
  AlertTriangle,
  ArrowRight,
  Compass,
  RotateCcw,
  ShieldAlert,
  SlidersHorizontal,
  Users,
  X,
} from 'lucide-react'
import TrajectoryChart from './TrajectoryChart'
import { CUADRANTE_META, simularRiesgoCanton } from '../utils/model'

export default function CantonDrawer({ canton, cantonByCode, modelo, onClose, onSelectCanton }) {
  const [deltaHomPct, setDeltaHomPct] = useState(0)
  const [deltaVecPct, setDeltaVecPct] = useState(0)
  const [deltaAdolPct, setDeltaAdolPct] = useState(0)
  const [deltaRatio, setDeltaRatio] = useState(0)
  const [deltaAband, setDeltaAband] = useState(0)
  const [showSim, setShowSim] = useState(false)

  // Reiniciar sliders al cambiar de cantón
  useEffect(() => {
    setDeltaHomPct(0)
    setDeltaVecPct(0)
    setDeltaAdolPct(0)
    setDeltaRatio(0)
    setDeltaAband(0)
  }, [canton?.cod])

  if (!canton) return null

  const meta = CUADRANTE_META[canton.cuadranteKey] || CUADRANTE_META.estable
  const sim = simularRiesgoCanton(canton, modelo, {
    deltaHomPct,
    deltaAdolPct,
    deltaVecPct,
    deltaRatio,
    deltaAband,
  })
  const hayCambios =
    deltaHomPct !== 0 || deltaVecPct !== 0 || deltaAdolPct !== 0 || deltaRatio !== 0 || deltaAband !== 0

  const vecinosInfo = (canton.vecinos || [])
    .map((cod) => cantonByCode[cod])
    .filter(Boolean)
    .sort((a, b) => b.tasa2526 - a.tasa2526)

  const probColor =
    sim.probSim >= 60 ? 'bg-red-600' : sim.probSim >= 35 ? 'bg-amber-500' : 'bg-emerald-500'

  return (
    <aside className="w-full sm:w-[440px] shrink-0 bg-slate-50 border-l border-slate-200 h-full flex flex-col z-[450] shadow-xl">
      {/* Header */}
      <div className="bg-white px-5 py-4 border-b border-slate-200 flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <h2 className="text-lg font-extrabold text-slate-900 truncate">{canton.nombre}</h2>
            <span className={`px-2.5 py-0.5 rounded-full text-xs font-bold border ${meta.bg} ${meta.text} ${meta.border}`}>
              {meta.label}
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            {canton.provincia} · Régimen <strong className="text-slate-700">{canton.regimen}</strong> · DPA{' '}
            <code className="text-[11px] bg-slate-100 px-1 rounded">{canton.cod}</code> ·{' '}
            {canton.pob.toLocaleString('es-EC')} hab. ({canton.rural}% rural)
          </p>
        </div>
        <button
          onClick={onClose}
          title="Cerrar ficha"
          className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition cursor-pointer shrink-0"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* Contenido con scroll */}
      <div className="flex-1 overflow-y-auto px-5 py-4 space-y-4">
        {/* Explicación en lenguaje claro */}
        <div className={`rounded-xl border px-3.5 py-2.5 text-xs leading-relaxed ${meta.bg} ${meta.text} ${meta.border}`}>
          {meta.desc}
        </div>

        {/* 3 KPIs clave entendibles */}
        <div className="grid grid-cols-3 gap-2.5">
          <div className="bg-white border border-slate-200 rounded-xl p-3">
            <div className="text-[11px] font-medium text-slate-500">Homicidios 25–26</div>
            <div className="text-lg font-extrabold text-slate-900 mt-0.5">
              {canton.tasa2526}
              <span className="text-[10px] font-medium text-slate-400"> /100k</span>
            </div>
            <div className="text-[11px] font-semibold text-red-600 mt-0.5">
              Z: {canton.zScore >= 0 ? `+${canton.zScore}` : canton.zScore}
            </div>
          </div>

          <div className="bg-white border border-slate-200 rounded-xl p-3">
            <div className="text-[11px] font-medium text-slate-500">Abandono fiscal</div>
            <div className="text-lg font-extrabold text-slate-900 mt-0.5">
              {canton.aband2023 !== null ? `${canton.aband2023}%` : 'N/D'}
            </div>
            <div className="text-[11px] text-slate-500 mt-0.5">
              Matr. 19–24:{' '}
              <strong className={canton.varMat1924 < 0 ? 'text-red-600' : 'text-emerald-600'}>
                {canton.varMat1924 > 0 ? `+${canton.varMat1924}%` : `${canton.varMat1924}%`}
              </strong>
            </div>
          </div>

          <div className="bg-white border border-slate-200 rounded-xl p-3">
            <div className="text-[11px] font-medium text-slate-500">Riesgo ML (t+1)</div>
            <div className="text-lg font-extrabold text-slate-900 mt-0.5">{canton.probML}%</div>
            <div className="w-full h-1.5 bg-slate-100 rounded-full mt-1.5 overflow-hidden">
              <div
                className={`h-full rounded-full ${
                  canton.probML >= 60 ? 'bg-red-600' : canton.probML >= 35 ? 'bg-amber-500' : 'bg-emerald-500'
                }`}
                style={{ width: `${Math.min(100, canton.probML)}%` }}
              />
            </div>
          </div>
        </div>

        {/* Acción recomendada */}
        <div className="bg-white border border-slate-200 border-l-4 border-l-red-600 rounded-xl p-3.5">
          <div className="flex items-center gap-1.5 text-xs font-bold text-slate-800 mb-1">
            <ShieldAlert className="w-4 h-4 text-red-600" />
            Acción recomendada ({canton.clusterCode})
          </div>
          <p className="text-xs text-slate-600 leading-relaxed">{canton.recomendacion}</p>
        </div>

        {/* Gráfica histórica 2014–2026 */}
        <TrajectoryChart serie={canton.serie} />

        {/* Simulador instantáneo 0ms */}
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
          <button
            onClick={() => setShowSim((v) => !v)}
            className="w-full px-3.5 py-3 flex items-center justify-between text-left hover:bg-slate-50 transition cursor-pointer"
          >
            <div className="flex items-center gap-2">
              <SlidersHorizontal className="w-4 h-4 text-red-600" />
              <div>
                <div className="text-xs font-bold text-slate-800">Simulador «¿Qué pasa si...?» en vivo</div>
                <div className="text-[11px] text-slate-500">
                  Prueba escenarios al instante con el modelo entrenado (0 ms)
                </div>
              </div>
            </div>
            <span className="text-xs font-semibold text-red-600">{showSim ? 'Ocultar' : 'Abrir'}</span>
          </button>

          {showSim && (
            <div className="px-3.5 pb-4 pt-2 border-t border-slate-100 space-y-3">
              {/* Medidor de resultado instantáneo */}
              <div className="bg-slate-900 text-white rounded-xl p-3">
                <div className="flex items-center justify-between text-xs text-slate-300">
                  <span>Probabilidad simulada próximo ciclo</span>
                  {hayCambios && (
                    <button
                      onClick={() => {
                        setDeltaHomPct(0)
                        setDeltaVecPct(0)
                        setDeltaAdolPct(0)
                        setDeltaRatio(0)
                        setDeltaAband(0)
                      }}
                      className="flex items-center gap-1 text-[11px] text-sky-300 hover:text-white cursor-pointer"
                    >
                      <RotateCcw className="w-3 h-3" /> Restablecer
                    </button>
                  )}
                </div>
                <div className="flex items-baseline gap-2.5 mt-1">
                  <span className="text-2xl font-extrabold">{sim.probSim}%</span>
                  <span className="text-xs text-slate-400">base: {sim.probBase}%</span>
                  {sim.deltaPp !== 0 && (
                    <span
                      className={`text-xs font-bold px-2 py-0.5 rounded-full ${
                        sim.deltaPp > 0 ? 'bg-red-500/20 text-red-300' : 'bg-emerald-500/20 text-emerald-300'
                      }`}
                    >
                      {sim.deltaPp > 0 ? `+${sim.deltaPp}` : sim.deltaPp} pp
                    </span>
                  )}
                </div>
                <div className="w-full h-2 bg-slate-700 rounded-full mt-2 overflow-hidden">
                  <div className={`h-full transition-all duration-150 ${probColor}`} style={{ width: `${Math.min(100, sim.probSim)}%` }} />
                </div>
              </div>

              {/* Sliders */}
              <SliderRow
                label="Violencia letal cantonal"
                value={deltaHomPct}
                min={-60}
                max={120}
                step={5}
                display={`${deltaHomPct >= 0 ? '+' : ''}${deltaHomPct}% (${sim.homSim}/100k)`}
                onChange={setDeltaHomPct}
              />
              <SliderRow
                label="Violencia en cantones vecinos (Efecto Globo)"
                value={deltaVecPct}
                min={-60}
                max={120}
                step={5}
                display={`${deltaVecPct >= 0 ? '+' : ''}${deltaVecPct}% (${sim.vecSim}/100k)`}
                onChange={setDeltaVecPct}
              />
              <SliderRow
                label="Exposición adolescente (12–17 años)"
                value={deltaAdolPct}
                min={-60}
                max={120}
                step={5}
                display={`${deltaAdolPct >= 0 ? '+' : ''}${deltaAdolPct}% (${sim.adolSim}/100k)`}
                onChange={setDeltaAdolPct}
              />
              <SliderRow
                label="Saturación docente fiscal (est./docente)"
                value={deltaRatio}
                min={-8}
                max={8}
                step={0.5}
                display={`${deltaRatio >= 0 ? '+' : ''}${deltaRatio} (${sim.ratioSim} est/doc)`}
                onChange={setDeltaRatio}
              />
              <SliderRow
                label="Variación de abandono base (pp)"
                value={deltaAband}
                min={-1.5}
                max={2.5}
                step={0.1}
                display={`${deltaAband >= 0 ? '+' : ''}${deltaAband.toFixed(1)} pp (${sim.abandSim}%)`}
                onChange={setDeltaAband}
              />
            </div>
          )}
        </div>

        {/* Entorno escolar */}
        <div className="bg-white border border-slate-200 rounded-xl p-3.5">
          <div className="flex items-center gap-1.5 text-xs font-bold text-slate-800 mb-2.5">
            <Users className="w-4 h-4 text-slate-600" />
            Contexto escolar y situacional
          </div>
          <div className="grid grid-cols-2 gap-2 text-xs">
            <MiniStat label="Estudiantes fiscales" value={canton.estFiscal.toLocaleString('es-EC')} />
            <MiniStat label="Ratio est. / docente" value={`${canton.ratioFiscal}`} />
            <MiniStat label="Hom. adolescentes 12–17" value={`${canton.tasaAdol} / 100k`} />
            <MiniStat label="En horario escolar (06–18h)" value={`${canton.pctHorEsc}%`} />
            <MiniStat label="Uso de arma de fuego" value={`${canton.pctFuego}%`} />
            <MiniStat label="No promovidos fiscal" value={canton.noprom2023 !== null ? `${canton.noprom2023}%` : 'N/D'} />
          </div>
        </div>

        {/* Cantones vecinos (Efecto Globo) */}
        <div className="bg-white border border-slate-200 rounded-xl p-3.5">
          <div className="flex items-center justify-between mb-2">
            <span className="flex items-center gap-1.5 text-xs font-bold text-slate-800">
              <Compass className="w-4 h-4 text-slate-600" />
              Cantones colindantes ({vecinosInfo.length})
            </span>
            <span className="text-[11px] text-slate-500">Prom. vecinos: {canton.tasaVecinos}/100k</span>
          </div>
          {vecinosInfo.length ? (
            <div className="flex flex-wrap gap-1.5">
              {vecinosInfo.map((v) => {
                const vm = CUADRANTE_META[v.cuadranteKey]
                return (
                  <button
                    key={v.cod}
                    onClick={() => onSelectCanton(v.cod)}
                    className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-slate-50 hover:bg-slate-100 border border-slate-200 text-xs text-slate-700 transition cursor-pointer"
                  >
                    <span className="w-2 h-2 rounded-full" style={{ background: vm.color }} />
                    <span className="font-medium">{v.nombre}</span>
                    <span className="text-[10.5px] text-slate-400">{v.tasa2526}</span>
                    <ArrowRight className="w-3 h-3 text-slate-400" />
                  </button>
                )
              })}
            </div>
          ) : (
            <p className="text-xs text-slate-500">Territorio insular sin límites terrestres contiguos.</p>
          )}
        </div>

        <div className="flex items-start gap-2 text-[11px] text-slate-500 pb-2">
          <AlertTriangle className="w-3.5 h-3.5 shrink-0 mt-0.5 text-slate-400" />
          <span>
            Indicadores agregados a nivel cantonal para priorización preventiva (MINEDUC / GADs). Reflejan
            asociación territorial, no causalidad individual.
          </span>
        </div>
      </div>
    </aside>
  )
}

function MiniStat({ label, value }) {
  return (
    <div className="bg-slate-50 rounded-lg px-2.5 py-2">
      <div className="text-[10.5px] text-slate-500">{label}</div>
      <div className="text-xs font-bold text-slate-800 mt-0.5">{value}</div>
    </div>
  )
}

function SliderRow({ label, value, min, max, step, display, onChange }) {
  return (
    <div>
      <div className="flex items-center justify-between text-[11.5px] mb-1">
        <span className="text-slate-700 font-medium">{label}</span>
        <span className="font-bold text-slate-900">{display}</span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(parseFloat(e.target.value))}
        className="w-full accent-red-600 h-1.5 bg-slate-200 rounded-lg cursor-pointer"
      />
    </div>
  )
}
