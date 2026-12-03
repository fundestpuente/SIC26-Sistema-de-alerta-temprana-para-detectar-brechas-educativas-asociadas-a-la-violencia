import { useState } from 'react'

export default function TrajectoryChart({ serie = [] }) {
  const [hoverIdx, setHoverIdx] = useState(null)

  if (!serie.length) return null

  const W = 380
  const H = 178
  const pad = { top: 22, right: 36, bottom: 26, left: 36 }
  const plotW = W - pad.left - pad.right
  const plotH = H - pad.top - pad.bottom

  const maxHom = Math.max(25, ...serie.map((d) => d.hom || 0)) * 1.15
  const abandVals = serie.map((d) => d.aband).filter((v) => v !== null && v !== undefined)
  const maxAb = Math.max(4.5, ...abandVals) * 1.18

  const xPos = (i) => pad.left + (i / Math.max(1, serie.length - 1)) * plotW
  const yHom = (v) => pad.top + plotH - (Math.max(0, v) / maxHom) * plotH
  const yAb = (v) => pad.top + plotH - (Math.max(0, v) / maxAb) * plotH

  const homPath = serie.map((d, i) => `${i === 0 ? 'M' : 'L'} ${xPos(i).toFixed(1)} ${yHom(d.hom).toFixed(1)}`).join(' ')
  const homArea = `${homPath} L ${xPos(serie.length - 1).toFixed(1)} ${(pad.top + plotH).toFixed(1)} L ${xPos(0).toFixed(1)} ${(pad.top + plotH).toFixed(1)} Z`

  const abPoints = serie
    .map((d, i) => (d.aband !== null && d.aband !== undefined ? { i, ...d } : null))
    .filter(Boolean)
  const abPath = abPoints.map((d, idx) => `${idx === 0 ? 'M' : 'L'} ${xPos(d.i).toFixed(1)} ${yAb(d.aband).toFixed(1)}`).join(' ')

  const idx2020 = serie.findIndex((d) => d.anio === 2020)
  const idx2021 = serie.findIndex((d) => d.anio === 2021)
  const idx2025 = serie.findIndex((d) => d.anio === 2025)
  const active = hoverIdx !== null ? serie[hoverIdx] : null

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-3">
      <div className="flex items-center justify-between mb-1.5">
        <span className="text-xs font-semibold text-slate-700">Evolución histórica 2014–2026</span>
        <div className="flex items-center gap-3 text-[11px] text-slate-500">
          <span className="flex items-center gap-1">
            <span className="w-2.5 h-0.5 bg-red-600 inline-block rounded" /> Homicidios /100k
          </span>
          <span className="flex items-center gap-1">
            <span className="w-2.5 h-0.5 bg-slate-800 border-b border-dashed border-slate-800 inline-block" /> Abandono %
          </span>
        </div>
      </div>

      <div className="relative">
        <svg viewBox={`0 0 ${W} ${H}`} className="w-full h-auto overflow-visible select-none">
          <defs>
            <linearGradient id="homGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#DC2626" stopOpacity="0.22" />
              <stop offset="100%" stopColor="#DC2626" stopOpacity="0.01" />
            </linearGradient>
          </defs>

          {/* Bandas de contexto */}
          {idx2020 >= 0 && idx2021 >= 0 && (
            <rect
              x={xPos(idx2020) - 4}
              y={pad.top}
              width={xPos(idx2021) - xPos(idx2020) + 8}
              height={plotH}
              fill="#CBD5E1"
              opacity="0.32"
              rx="3"
            />
          )}
          {idx2025 >= 0 && (
            <rect
              x={xPos(idx2025) - 6}
              y={pad.top}
              width={xPos(serie.length - 1) - xPos(idx2025) + 12}
              height={plotH}
              fill="#FEE2E2"
              opacity="0.65"
              rx="3"
            />
          )}

          {/* Líneas horizontales de guía */}
          {[0, 0.5, 1].map((frac, idx) => {
            const y = pad.top + plotH * (1 - frac)
            return (
              <g key={idx}>
                <line x1={pad.left} y1={y} x2={W - pad.right} y2={y} stroke="#E2E8F0" strokeWidth="1" />
                <text x={pad.left - 5} y={y + 3} textAnchor="end" fontSize="9" fill="#DC2626">
                  {Math.round(maxHom * frac)}
                </text>
                <text x={W - pad.right + 5} y={y + 3} textAnchor="start" fontSize="9" fill="#475569">
                  {(maxAb * frac).toFixed(1)}%
                </text>
              </g>
            )
          })}

          {/* Etiquetas de bandas */}
          {idx2020 >= 0 && (
            <text x={xPos(idx2020) + 12} y={pad.top - 6} textAnchor="middle" fontSize="8.5" fill="#64748B" fontWeight="600">
              Pandemia
            </text>
          )}
          {idx2025 >= 0 && (
            <text x={(xPos(idx2025) + xPos(serie.length - 1)) / 2} y={pad.top - 6} textAnchor="middle" fontSize="8.5" fill="#B91C1C" fontWeight="700">
              Alerta 25–26
            </text>
          )}

          {/* Área + Curva de Homicidios */}
          <path d={homArea} fill="url(#homGrad)" />
          <path d={homPath} fill="none" stroke="#DC2626" strokeWidth="2.2" strokeLinejoin="round" />

          {/* Curva de Abandono */}
          {abPath && <path d={abPath} fill="none" stroke="#0F172A" strokeWidth="1.8" strokeDasharray="4 3" />}
          {abPoints.map((d) => (
            <circle key={`ab-${d.anio}`} cx={xPos(d.i)} cy={yAb(d.aband)} r="2.6" fill="#0F172A" />
          ))}

          {/* Puntos de homicidios */}
          {serie.map((d, i) => (
            <circle
              key={`h-${d.anio}`}
              cx={xPos(i)}
              cy={yHom(d.hom)}
              r={hoverIdx === i ? 4.5 : 2.6}
              fill="#DC2626"
              stroke="#FFFFFF"
              strokeWidth="1"
            />
          ))}

          {/* Eje X años */}
          {serie.map((d, i) =>
            d.anio % 2 === 0 ? (
              <text key={`x-${d.anio}`} x={xPos(i)} y={H - 7} textAnchor="middle" fontSize="9" fill="#64748B">
                {String(d.anio).slice(2)}
              </text>
            ) : null
          )}

          {/* Guía vertical y zonas interactivas de hover */}
          {hoverIdx !== null && (
            <line
              x1={xPos(hoverIdx)}
              y1={pad.top}
              x2={xPos(hoverIdx)}
              y2={pad.top + plotH}
              stroke="#94A3B8"
              strokeWidth="1"
              strokeDasharray="2 2"
            />
          )}
          {serie.map((d, i) => (
            <rect
              key={`hit-${d.anio}`}
              x={xPos(i) - plotW / serie.length / 2}
              y={pad.top}
              width={plotW / serie.length}
              height={plotH}
              fill="transparent"
              onMouseEnter={() => setHoverIdx(i)}
              onMouseLeave={() => setHoverIdx(null)}
              className="cursor-crosshair"
            />
          ))}
        </svg>

        {active && (
          <div className="mt-1.5 flex items-center justify-between text-[11px] bg-slate-900 text-slate-100 rounded-lg px-2.5 py-1.5">
            <span className="font-bold">Año {active.anio}</span>
            <span>
              Homicidios: <strong className="text-red-300">{active.hom}/100k</strong>
            </span>
            <span>
              Abandono:{' '}
              <strong className="text-sky-200">{active.aband !== null ? `${active.aband}%` : 'Pendiente (alerta)'}</strong>
            </span>
          </div>
        )}
      </div>
    </div>
  )
}
