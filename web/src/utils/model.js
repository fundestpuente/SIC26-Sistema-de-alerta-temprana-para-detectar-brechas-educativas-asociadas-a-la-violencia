export const CUADRANTE_META = {
  critica: {
    key: 'critica',
    label: 'Alerta Crítica',
    short: 'Crítica',
    color: '#DC2626',
    bg: 'bg-red-50',
    text: 'text-red-700',
    border: 'border-red-200',
    pillActive: 'bg-red-600 text-white border-red-600',
    desc: 'Violencia letal alta o en aceleración junto con abandono escolar fiscal elevado. Requiere intervención inmediata.',
  },
  latente: {
    key: 'latente',
    label: 'Alerta Latente',
    short: 'Latente',
    color: '#F59E0B',
    bg: 'bg-amber-50',
    text: 'text-amber-800',
    border: 'border-amber-200',
    pillActive: 'bg-amber-500 text-white border-amber-500',
    desc: 'Violencia disparada en 2025–2026 donde la brecha educativa aún no explota. Ventana clave de prevención temprana.',
  },
  estructural: {
    key: 'estructural',
    label: 'Brecha Estructural',
    short: 'Estructural',
    color: '#2563EB',
    bg: 'bg-blue-50',
    text: 'text-blue-700',
    border: 'border-blue-200',
    pillActive: 'bg-blue-600 text-white border-blue-600',
    desc: 'Abandono fiscal alto con baja violencia letal. Responde principalmente a acceso rural y barreras socioeconómicas.',
  },
  estable: {
    key: 'estable',
    label: 'Estable',
    short: 'Estable',
    color: '#94A3B8',
    bg: 'bg-slate-100',
    text: 'text-slate-700',
    border: 'border-slate-200',
    pillActive: 'bg-slate-600 text-white border-slate-600',
    desc: 'Niveles contenidos de violencia y abandono fiscal. Seguimiento semestral ante posible contagio vecino.',
  },
}

export const MAP_LAYERS = [
  { id: 'cuadrante', label: 'Semáforo de Alerta', unit: '' },
  { id: 'probML', label: 'Riesgo ML (t+1)', unit: '%' },
  { id: 'tasa2526', label: 'Homicidios 2025–26', unit: '/100k' },
  { id: 'aband2023', label: 'Abandono Fiscal', unit: '%' },
  { id: 'tasaAdol', label: 'Adolescentes 12–17', unit: '/100k' },
]

function lerpColor(hexA, hexB, t) {
  const c = Math.max(0, Math.min(1, t))
  const a = [parseInt(hexA.slice(1, 3), 16), parseInt(hexA.slice(3, 5), 16), parseInt(hexA.slice(5, 7), 16)]
  const b = [parseInt(hexB.slice(1, 3), 16), parseInt(hexB.slice(3, 5), 16), parseInt(hexB.slice(5, 7), 16)]
  const r = Math.round(a[0] + (b[0] - a[0]) * c)
  const g = Math.round(a[1] + (b[1] - a[1]) * c)
  const bl = Math.round(a[2] + (b[2] - a[2]) * c)
  return `rgb(${r}, ${g}, ${bl})`
}

function multiRamp(stops, value, maxVal) {
  const t = Math.max(0, Math.min(1, value / maxVal))
  const scaled = t * (stops.length - 1)
  const idx = Math.min(Math.floor(scaled), stops.length - 2)
  return lerpColor(stops[idx], stops[idx + 1], scaled - idx)
}

export function getCantonFillColor(canton, layerId) {
  if (!canton) return '#E2E8F0'
  if (layerId === 'cuadrante') {
    return CUADRANTE_META[canton.cuadranteKey]?.color || '#CBD5E1'
  }
  if (layerId === 'probML') {
    return multiRamp(['#DCFCE7', '#FDE047', '#FB923C', '#DC2626', '#7F1D1D'], canton.probML ?? 0, 95)
  }
  if (layerId === 'tasa2526') {
    return multiRamp(['#F8FAFC', '#FED7AA', '#F97316', '#DC2626', '#7F1D1D'], Math.log1p(canton.tasa2526 ?? 0), Math.log1p(220))
  }
  if (layerId === 'aband2023') {
    return multiRamp(['#EFF6FF', '#93C5FD', '#3B82F6', '#1D4ED8', '#1E3A8A'], canton.aband2023 ?? 0, 6.0)
  }
  if (layerId === 'tasaAdol') {
    return multiRamp(['#FFF7ED', '#FDBA74', '#EA580C', '#B91C1C', '#7F1D1D'], Math.log1p(canton.tasaAdol ?? 0), Math.log1p(120))
  }
  return '#CBD5E1'
}

export function normText(str) {
  return String(str || '')
    .normalize('NFKD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .trim()
}

/**
 * Simulador en tiempo real (0 ms) usando los parámetros exactos del modelo logístico
 * entrenado en Python (StandardScaler + LogisticRegression) anclado a la probabilidad
 * base del Ensamble LR+RF de cada cantón.
 */
export function simularRiesgoCanton(canton, modelo, { deltaHomPct = 0, deltaAdolPct = 0, deltaVecPct = 0, deltaRatio = 0, deltaAband = 0 }) {
  const baseProb = Math.max(0.5, Math.min(99.5, canton.probML ?? 50)) / 100
  const baseLogit = Math.log(baseProb / (1 - baseProb))

  const idxOf = (name) => modelo.features.indexOf(name)

  const homBase = Math.max(0, canton.tasa2526 ?? 0)
  const adolBase = Math.max(0, canton.tasaAdol ?? 0)
  const vecBase = Math.max(0, canton.tasaVecinos ?? 0)
  const ratioBase = canton.ratioFiscal ?? modelo.medianas.ratio_fiscal ?? 16
  const abandBase = canton.aband2023 ?? modelo.medianas['tasa_abandono_fiscal_%'] ?? 1.8

  const homSim = Math.max(0, homBase * (1 + deltaHomPct / 100))
  const adolSim = Math.max(0, adolBase * (1 + deltaAdolPct / 100))
  const vecSim = Math.max(0, vecBase * (1 + deltaVecPct / 100))
  const ratioSim = Math.max(5, ratioBase + deltaRatio)
  const abandSim = Math.max(0, abandBase + deltaAband)

  const deltas = [
    ['log_tasa_hom', Math.log1p(homSim) - Math.log1p(homBase)],
    ['log_tasa_adol', Math.log1p(adolSim) - Math.log1p(adolBase)],
    ['log_tasa_vecinos', Math.log1p(vecSim) - Math.log1p(vecBase)],
    ['ratio_fiscal', ratioSim - ratioBase],
    ['tasa_abandono_fiscal_%', abandSim - abandBase],
  ]

  let deltaLogit = 0
  for (const [feat, rawDiff] of deltas) {
    const i = idxOf(feat)
    if (i >= 0 && modelo.scale[i] > 0) {
      deltaLogit += (rawDiff / modelo.scale[i]) * modelo.coef[i]
    }
  }

  const simProb = (1 / (1 + Math.exp(-(baseLogit + deltaLogit)))) * 100
  const rounded = Math.round(simProb * 10) / 10
  return {
    probBase: canton.probML,
    probSim: rounded,
    deltaPp: Math.round((rounded - canton.probML) * 10) / 10,
    homSim: Math.round(homSim * 10) / 10,
    adolSim: Math.round(adolSim * 10) / 10,
    vecSim: Math.round(vecSim * 10) / 10,
    ratioSim: Math.round(ratioSim * 10) / 10,
    abandSim: Math.round(abandSim * 100) / 100,
  }
}

export function exportarCSV(cantones, filename = 'alerta_temprana_ecuador.csv') {
  const headers = [
    'cod_canton',
    'canton',
    'provincia',
    'regimen',
    'cuadrante',
    'cluster',
    'tasa_hom_25_26',
    'z_score_local',
    'tasa_adolescentes_12_17',
    'abandono_fiscal_2023_%',
    'var_matricula_19_24_%',
    'prob_riesgo_ml_%',
    'score_prioridad_critica',
    'estudiantes_fiscales_2024',
  ]
  const rows = cantones.map((c) => [
    c.cod,
    `"${c.nombre}"`,
    `"${c.provincia}"`,
    c.regimen,
    `"${c.cuadrante}"`,
    `"${c.clusterCode}"`,
    c.tasa2526,
    c.zScore,
    c.tasaAdol,
    c.aband2023 ?? '',
    c.varMat1924,
    c.probML,
    c.scoreCritico,
    c.estFiscal,
  ])
  const csv = '\uFEFF' + [headers.join(','), ...rows.map((r) => r.join(','))].join('\n')
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}
