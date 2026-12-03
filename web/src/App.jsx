import { useEffect, useMemo, useState } from 'react'
import {
  Download,
  FlaskConical,
  ListOrdered,
  MapPin,
  Search,
  Shield,
  X,
} from 'lucide-react'
import EcuadorMap from './components/EcuadorMap'
import CantonDrawer from './components/CantonDrawer'
import MethodologyModal from './components/MethodologyModal'
import { CUADRANTE_META, exportarCSV, normText } from './utils/model'

export default function App() {
  const [data, setData] = useState(null)
  const [geojson, setGeojson] = useState(null)
  const [error, setError] = useState(null)

  // Estado UI ligero
  const [query, setQuery] = useState('')
  const [searchFocused, setSearchFocused] = useState(false)
  const [regimen, setRegimen] = useState('Todos')
  const [cuadranteFilter, setCuadranteFilter] = useState('todos') // 'todos' | 'critica' | 'latente' | 'estructural' | 'estable'
  const [layerId, setLayerId] = useState('cuadrante')
  const [selectedCode, setSelectedCode] = useState(null)
  const [showRankPanel, setShowRankPanel] = useState(true)
  const [rankTab, setRankTab] = useState('critica') // 'critica' | 'latente' | 'ml'
  const [showModal, setShowModal] = useState(false)

  useEffect(() => {
    Promise.all([
      fetch('./data/alerta_ecuador.json').then((r) => {
        if (!r.ok) throw new Error('No se pudo cargar alerta_ecuador.json')
        return r.json()
      }),
      fetch('./data/ecuador_cantones.geojson').then((r) => {
        if (!r.ok) throw new Error('No se pudo cargar ecuador_cantones.geojson')
        return r.json()
      }),
    ])
      .then(([payload, geo]) => {
        setData(payload)
        setGeojson(geo)
      })
      .catch((err) => setError(err.message))
  }, [])

  const cantonByCode = useMemo(() => {
    if (!data) return {}
    const map = {}
    for (const c of data.cantones) map[c.cod] = c
    return map
  }, [data])

  const filteredCantones = useMemo(() => {
    if (!data) return []
    return data.cantones.filter((c) => {
      if (regimen !== 'Todos' && c.regimen !== regimen) return false
      if (cuadranteFilter !== 'todos' && c.cuadranteKey !== cuadranteFilter) return false
      return true
    })
  }, [data, regimen, cuadranteFilter])

  const visibleCodes = useMemo(() => new Set(filteredCantones.map((c) => c.cod)), [filteredCantones])

  const searchResults = useMemo(() => {
    if (!data || !query.trim()) return []
    const q = normText(query)
    return data.cantones
      .filter((c) => normText(c.nombre).includes(q) || normText(c.provincia).includes(q) || c.cod.includes(q))
      .slice(0, 8)
  }, [data, query])

  const rankList = useMemo(() => {
    if (!data) return []
    if (rankTab === 'critica') {
      return data.cantones
        .filter((c) => c.cuadranteKey === 'critica')
        .sort((a, b) => b.scoreCritico - a.scoreCritico)
        .slice(0, 15)
    }
    if (rankTab === 'latente') {
      return data.cantones
        .filter((c) => c.cuadranteKey === 'latente')
        .sort((a, b) => b.idxViolencia - a.idxViolencia)
        .slice(0, 15)
    }
    return [...data.cantones].sort((a, b) => b.probML - a.probML).slice(0, 15)
  }, [data, rankTab])

  const selectedCanton = selectedCode ? cantonByCode[selectedCode] : null

  if (error) {
    return (
      <div className="h-screen flex items-center justify-center bg-slate-50 p-6">
        <div className="bg-white border border-red-200 rounded-2xl p-6 max-w-md text-center shadow-sm">
          <div className="text-red-600 font-bold mb-1">Error cargando los datos</div>
          <p className="text-xs text-slate-600">{error}</p>
        </div>
      </div>
    )
  }

  if (!data || !geojson) {
    return (
      <div className="h-screen flex flex-col items-center justify-center bg-slate-50 gap-3">
        <div className="w-9 h-9 border-4 border-slate-200 border-t-red-600 rounded-full animate-spin" />
        <p className="text-sm font-medium text-slate-600">Cargando mapa de los 221 cantones del Ecuador...</p>
      </div>
    )
  }

  const r = data.resumen

  return (
    <div className="h-screen flex flex-col overflow-hidden bg-slate-50">
      {/* Barra superior enfocada en el usuario */}
      <header className="bg-white border-b border-slate-200 px-4 py-2.5 flex flex-wrap items-center gap-3 z-[500] shadow-2xs">
        {/* Marca */}
        <div className="flex items-center gap-2.5 mr-1">
          <div className="w-8 h-8 rounded-xl bg-red-600 text-white flex items-center justify-center shadow-xs">
            <Shield className="w-4.5 h-4.5" />
          </div>
          <div className="leading-tight">
            <div className="text-sm font-extrabold text-slate-900 tracking-tight">EduAlerta Ecuador</div>
            <div className="text-[11px] text-slate-500">Alerta temprana educativa y violencia · 221 cantones</div>
          </div>
        </div>

        {/* Buscador instantáneo */}
        <div className="relative flex-1 min-w-[220px] max-w-sm">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
          <input
            type="text"
            value={query}
            onFocus={() => setSearchFocused(true)}
            onBlur={() => setTimeout(() => setSearchFocused(false), 180)}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Buscar cantón o provincia (ej. Machala, Durán)..."
            className="w-full pl-9 pr-8 py-1.5 text-xs bg-slate-100 hover:bg-slate-200/70 focus:bg-white border border-transparent focus:border-slate-300 rounded-xl outline-none transition"
          />
          {query && (
            <button
              onClick={() => setQuery('')}
              className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700 cursor-pointer"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          )}

          {searchFocused && searchResults.length > 0 && (
            <div className="absolute left-0 right-0 mt-1.5 bg-white border border-slate-200 rounded-xl shadow-xl overflow-hidden z-[600]">
              {searchResults.map((c) => {
                const m = CUADRANTE_META[c.cuadranteKey]
                return (
                  <button
                    key={c.cod}
                    onMouseDown={() => {
                      setSelectedCode(c.cod)
                      setQuery('')
                      setCuadranteFilter('todos')
                      setRegimen('Todos')
                    }}
                    className="w-full px-3 py-2 flex items-center justify-between hover:bg-slate-50 text-left border-b border-slate-100 last:border-0 cursor-pointer"
                  >
                    <div>
                      <div className="text-xs font-bold text-slate-900">{c.nombre}</div>
                      <div className="text-[11px] text-slate-500">
                        {c.provincia} · {c.regimen}
                      </div>
                    </div>
                    <span className={`px-2 py-0.5 rounded-full text-[10.5px] font-bold border ${m.bg} ${m.text} ${m.border}`}>
                      {m.short}
                    </span>
                  </button>
                )
              })}
            </div>
          )}
        </div>

        {/* Filtros rápidos de semáforo */}
        <div className="flex items-center gap-1.5 flex-wrap">
          <button
            onClick={() => setCuadranteFilter('todos')}
            className={`px-2.5 py-1 rounded-lg text-xs font-semibold border transition cursor-pointer ${
              cuadranteFilter === 'todos'
                ? 'bg-slate-900 text-white border-slate-900'
                : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
            }`}
          >
            Todos ({r.totalCantones})
          </button>
          {[
            ['critica', r.critica],
            ['latente', r.latente],
            ['estructural', r.estructural],
            ['estable', r.estable],
          ].map(([key, cnt]) => {
            const m = CUADRANTE_META[key]
            const active = cuadranteFilter === key
            return (
              <button
                key={key}
                onClick={() => setCuadranteFilter(active ? 'todos' : key)}
                className={`px-2.5 py-1 rounded-lg text-xs font-semibold border transition flex items-center gap-1.5 cursor-pointer ${
                  active ? m.pillActive : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
                }`}
              >
                <span
                  className="w-2 h-2 rounded-full"
                  style={{ background: active ? '#FFFFFF' : m.color }}
                />
                {m.short} ({cnt})
              </button>
            )
          })}
        </div>

        {/* Régimen y botones secundarios */}
        <div className="flex items-center gap-1.5 ml-auto">
          <select
            value={regimen}
            onChange={(e) => setRegimen(e.target.value)}
            aria-label="Filtrar por régimen"
            className="text-xs font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200/70 rounded-lg px-2.5 py-1.5 outline-none cursor-pointer"
          >
            <option value="Todos">Costa y Sierra</option>
            <option value="Costa">Solo Costa</option>
            <option value="Sierra">Solo Sierra</option>
          </select>

          <button
            onClick={() => setShowRankPanel((v) => !v)}
            className={`px-2.5 py-1.5 rounded-lg text-xs font-semibold border flex items-center gap-1.5 transition cursor-pointer ${
              showRankPanel
                ? 'bg-slate-900 text-white border-slate-900'
                : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
            }`}
          >
            <ListOrdered className="w-3.5 h-3.5" />
            <span className="hidden md:inline">Prioritarios</span>
          </button>

          <button
            onClick={() => exportarCSV(filteredCantones)}
            title="Descargar CSV filtrado"
            className="px-2.5 py-1.5 rounded-lg text-xs font-semibold border border-slate-200 bg-white text-slate-700 hover:bg-slate-50 flex items-center gap-1.5 transition cursor-pointer"
          >
            <Download className="w-3.5 h-3.5" />
            <span className="hidden lg:inline">CSV</span>
          </button>

          <button
            onClick={() => setShowModal(true)}
            className="px-2.5 py-1.5 rounded-lg text-xs font-semibold border border-slate-200 bg-white text-slate-700 hover:bg-slate-50 flex items-center gap-1.5 transition cursor-pointer"
          >
            <FlaskConical className="w-3.5 h-3.5 text-red-600" />
            <span className="hidden sm:inline">Validación</span>
          </button>
        </div>
      </header>

      {/* Cuerpo principal: Panel izquierdo opcional + Mapa protagonista + Ficha lateral */}
      <div className="flex-1 flex min-h-0 relative">
        {/* Lista compacta de cantones prioritarios */}
        {showRankPanel && (
          <aside className="hidden md:flex w-72 shrink-0 bg-white border-r border-slate-200 flex-col z-[420]">
            <div className="px-3.5 pt-3 pb-2.5 border-b border-slate-100">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-extrabold text-slate-800">Top 15 Prioritarios</span>
                <span className="text-[11px] text-slate-500">
                  {(r.estFiscalesAlerta / 1e6).toFixed(2)}M est. en alerta
                </span>
              </div>
              <div className="grid grid-cols-3 gap-1 bg-slate-100 p-0.5 rounded-lg text-[11px] font-semibold">
                {[
                  ['critica', 'Crítica'],
                  ['latente', 'Latente'],
                  ['ml', 'Riesgo ML'],
                ].map(([k, lbl]) => (
                  <button
                    key={k}
                    onClick={() => setRankTab(k)}
                    className={`py-1 rounded-md transition cursor-pointer ${
                      rankTab === k ? 'bg-white text-slate-900 shadow-2xs' : 'text-slate-600 hover:text-slate-900'
                    }`}
                  >
                    {lbl}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex-1 overflow-y-auto divide-y divide-slate-100">
              {rankList.map((c, idx) => {
                const m = CUADRANTE_META[c.cuadranteKey]
                const active = selectedCode === c.cod
                return (
                  <button
                    key={c.cod}
                    onClick={() => setSelectedCode(c.cod)}
                    className={`w-full px-3.5 py-2.5 text-left transition flex items-center justify-between gap-2 cursor-pointer ${
                      active ? 'bg-red-50/80' : 'hover:bg-slate-50'
                    }`}
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-1.5">
                        <span className="text-[11px] font-bold text-slate-400 w-4">{idx + 1}.</span>
                        <span className="text-xs font-bold text-slate-900 truncate">{c.nombre}</span>
                      </div>
                      <div className="text-[11px] text-slate-500 pl-5 truncate">
                        {c.provincia} · {c.tasa2526}/100k
                      </div>
                    </div>
                    <div className="text-right shrink-0">
                      <div className="text-xs font-extrabold" style={{ color: m.color }}>
                        {rankTab === 'ml' ? `${c.probML}%` : rankTab === 'latente' ? `${c.idxViolencia}` : `${c.scoreCritico}`}
                      </div>
                      <div className="text-[10px] text-slate-400">
                        {rankTab === 'ml' ? 'riesgo' : rankTab === 'latente' ? 'viol.' : 'score'}
                      </div>
                    </div>
                  </button>
                )
              })}
            </div>
          </aside>
        )}

        {/* Mapa protagonista */}
        <main className="flex-1 relative min-w-0">
          <EcuadorMap
            geojson={geojson}
            cantonByCode={cantonByCode}
            visibleCodes={visibleCodes}
            selectedCode={selectedCode}
            layerId={layerId}
            onChangeLayer={setLayerId}
            onSelectCanton={(cod) => setSelectedCode(cod)}
          />

          {/* Invitación sutil si todavía no ha seleccionado un cantón */}
          {!selectedCanton && (
            <div className="absolute top-3 right-3 z-[400] bg-white/95 backdrop-blur border border-slate-200 shadow-md rounded-xl px-3.5 py-2.5 max-w-xs flex items-center gap-2.5">
              <MapPin className="w-4 h-4 text-red-600 shrink-0" />
              <p className="text-xs text-slate-700 leading-snug">
                <strong>Haz clic en cualquier cantón</strong> del mapa para ver su ficha, evolución y simulador.
              </p>
            </div>
          )}
        </main>

        {/* Panel derecho deslizable de detalle + simulador */}
        {selectedCanton && (
          <CantonDrawer
            canton={selectedCanton}
            cantonByCode={cantonByCode}
            modelo={data.modelo}
            onClose={() => setSelectedCode(null)}
            onSelectCanton={(cod) => setSelectedCode(cod)}
          />
        )}
      </div>

      {/* Modal discreto de evidencia técnica y validación para jurado/profesor */}
      <MethodologyModal open={showModal} onClose={() => setShowModal(false)} data={data} />
    </div>
  )
}
