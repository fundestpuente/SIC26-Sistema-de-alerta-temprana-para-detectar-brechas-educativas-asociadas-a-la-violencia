import { useEffect, useRef } from 'react'
import L from 'leaflet'
import { CUADRANTE_META, MAP_LAYERS, getCantonFillColor } from '../utils/model'

const VIEW_CONTINENTAL = { center: [-1.75, -78.35], zoom: 7 }
const VIEW_GALAPAGOS = { center: [-0.65, -90.55], zoom: 8 }

export default function EcuadorMap({
  geojson,
  cantonByCode,
  visibleCodes,
  selectedCode,
  layerId,
  onChangeLayer,
  onSelectCanton,
}) {
  const containerRef = useRef(null)
  const mapRef = useRef(null)
  const geoLayerRef = useRef(null)
  const layersByCodeRef = useRef({})

  // Refs frescos para evitar recrear el GeoJSON en cada cambio de estado
  const cantonByCodeRef = useRef(cantonByCode)
  const visibleCodesRef = useRef(visibleCodes)
  const selectedCodeRef = useRef(selectedCode)
  const layerIdRef = useRef(layerId)
  const onSelectRef = useRef(onSelectCanton)

  cantonByCodeRef.current = cantonByCode
  visibleCodesRef.current = visibleCodes
  selectedCodeRef.current = selectedCode
  layerIdRef.current = layerId
  onSelectRef.current = onSelectCanton

  const computeStyle = (cod) => {
    const c = cantonByCodeRef.current[cod]
    const isVisible = visibleCodesRef.current.has(cod)
    const isSelected = selectedCodeRef.current === cod
    return {
      fillColor: isVisible ? getCantonFillColor(c, layerIdRef.current) : '#E2E8F0',
      fillOpacity: isSelected ? 0.94 : isVisible ? 0.8 : 0.25,
      color: isSelected ? '#0F172A' : '#334155',
      weight: isSelected ? 2.6 : 0.7,
      opacity: isSelected ? 1 : isVisible ? 0.75 : 0.3,
    }
  }

  // Inicializar mapa Leaflet una sola vez
  useEffect(() => {
    if (!containerRef.current || mapRef.current) return
    const map = L.map(containerRef.current, {
      center: VIEW_CONTINENTAL.center,
      zoom: VIEW_CONTINENTAL.zoom,
      minZoom: 6,
      maxZoom: 12,
      zoomControl: false,
      preferCanvas: true,
    })

    L.control.zoom({ position: 'bottomright' }).addTo(map)

    L.tileLayer(
      'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}',
      {
        attribution: 'Tiles &copy; Esri · Datos: MDI, MINEDUC, INEC',
        maxZoom: 16,
      }
    ).addTo(map)

    L.tileLayer(
      'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}',
      {
        maxZoom: 16,
        opacity: 0.65,
        pane: 'overlayPane',
      }
    ).addTo(map)

    mapRef.current = map
    return () => {
      map.remove()
      mapRef.current = null
      geoLayerRef.current = null
      layersByCodeRef.current = {}
    }
  }, [])

  // Cargar GeoJSON una sola vez cuando llegue
  useEffect(() => {
    const map = mapRef.current
    if (!map || !geojson || geoLayerRef.current) return

    const layerMap = {}
    const geo = L.geoJSON(geojson, {
      style: (feature) => computeStyle(feature.properties.cod),
      onEachFeature: (feature, layer) => {
        const cod = feature.properties.cod
        layerMap[cod] = layer

        layer.on({
          mouseover: () => {
            const c = cantonByCodeRef.current[cod]
            if (!c) return
            if (selectedCodeRef.current !== cod) {
              layer.setStyle({ weight: 2.0, color: '#0F172A', fillOpacity: 0.92 })
            }
            const meta = CUADRANTE_META[c.cuadranteKey]
            const html = `
              <div style="min-width:170px">
                <div style="font-weight:700;font-size:13px;margin-bottom:2px">${c.nombre}</div>
                <div style="color:#94A3B8;font-size:11px;margin-bottom:6px">${c.provincia} · ${c.regimen}</div>
                <div style="display:flex;align-items:center;gap:6px;margin-bottom:5px">
                  <span style="width:8px;height:8px;border-radius:999px;background:${meta.color};display:inline-block"></span>
                  <span style="font-weight:600">${meta.label}</span>
                </div>
                <div style="display:grid;grid-template-columns:1fr auto;gap:2px 10px;font-size:11.5px">
                  <span style="color:#CBD5E1">Homicidios 25–26:</span><strong>${c.tasa2526}/100k</strong>
                  <span style="color:#CBD5E1">Abandono fiscal:</span><strong>${c.aband2023 ?? 'N/D'}%</strong>
                  <span style="color:#CBD5E1">Riesgo ML (t+1):</span><strong>${c.probML}%</strong>
                </div>
                <div style="color:#94A3B8;font-size:10px;margin-top:5px">Clic para abrir ficha y simulador</div>
              </div>`
            layer.bindTooltip(html, { sticky: true, direction: 'top', className: 'canton-tip', offset: [0, -8] }).openTooltip()
          },
          mouseout: () => {
            layer.setStyle(computeStyle(cod))
            layer.closeTooltip()
          },
          click: () => {
            onSelectRef.current(cod)
          },
        })
      },
    }).addTo(map)

    geoLayerRef.current = geo
    layersByCodeRef.current = layerMap
  }, [geojson])

  // Actualizar estilos instantáneamente al cambiar filtros, capa o cantón seleccionado
  useEffect(() => {
    const layerMap = layersByCodeRef.current
    if (!layerMap) return
    for (const [cod, layer] of Object.entries(layerMap)) {
      layer.setStyle(computeStyle(cod))
      if (cod === selectedCode && layer.bringToFront) {
        layer.bringToFront()
      }
    }
  }, [visibleCodes, selectedCode, layerId])

  // Volar suavemente hacia el cantón seleccionado si viene del buscador o vecinos
  useEffect(() => {
    const map = mapRef.current
    const layer = selectedCode ? layersByCodeRef.current[selectedCode] : null
    if (map && layer && layer.getBounds) {
      const bounds = layer.getBounds()
      if (bounds.isValid()) {
        map.flyToBounds(bounds, { maxZoom: 9, paddingTopLeft: [40, 40], paddingBottomRight: [40, 40], duration: 0.55 })
      }
    }
  }, [selectedCode])

  const flyTo = (v) => {
    if (mapRef.current) mapRef.current.flyTo(v.center, v.zoom, { duration: 0.6 })
  }

  return (
    <div className="relative w-full h-full">
      <div ref={containerRef} className="w-full h-full z-0" />

      {/* Selector flotante de vista (Continental / Galápagos) */}
      <div className="absolute top-3 left-3 z-[400] flex items-center gap-1.5 bg-white/95 backdrop-blur border border-slate-200 shadow-sm rounded-xl p-1">
        <button
          onClick={() => flyTo(VIEW_CONTINENTAL)}
          className="px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-100 rounded-lg transition cursor-pointer"
        >
          Ecuador Continental
        </button>
        <button
          onClick={() => flyTo(VIEW_GALAPAGOS)}
          className="px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-100 rounded-lg transition cursor-pointer"
        >
          Galápagos
        </button>
      </div>

      {/* Selector flotante de capa y leyenda */}
      <div className="absolute bottom-4 left-3 z-[400] bg-white/95 backdrop-blur border border-slate-200 shadow-md rounded-2xl p-3 max-w-xs">
        <div className="text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-2">
          Capa del mapa (221 cantones)
        </div>
        <div className="flex flex-wrap gap-1.5 mb-2.5">
          {MAP_LAYERS.map((l) => (
            <button
              key={l.id}
              onClick={() => onChangeLayer(l.id)}
              className={`px-2.5 py-1 rounded-lg text-xs font-medium border transition cursor-pointer ${
                layerId === l.id
                  ? 'bg-slate-900 text-white border-slate-900'
                  : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
              }`}
            >
              {l.label}
            </button>
          ))}
        </div>

        {layerId === 'cuadrante' ? (
          <div className="grid grid-cols-2 gap-x-3 gap-y-1 text-[11.5px] text-slate-700 pt-1.5 border-t border-slate-100">
            {Object.values(CUADRANTE_META).map((m) => (
              <div key={m.key} className="flex items-center gap-1.5">
                <span className="w-2.5 h-2.5 rounded-full shrink-0" style={{ background: m.color }} />
                <span className="truncate">{m.label}</span>
              </div>
            ))}
          </div>
        ) : (
          <div className="pt-1.5 border-t border-slate-100">
            <div
              className="h-2.5 rounded-full w-full mb-1"
              style={{
                background:
                  layerId === 'aband2023'
                    ? 'linear-gradient(90deg,#EFF6FF,#93C5FD,#3B82F6,#1D4ED8,#1E3A8A)'
                    : layerId === 'probML'
                      ? 'linear-gradient(90deg,#DCFCE7,#FDE047,#FB923C,#DC2626,#7F1D1D)'
                      : 'linear-gradient(90deg,#F8FAFC,#FED7AA,#F97316,#DC2626,#7F1D1D)',
              }}
            />
            <div className="flex justify-between text-[10.5px] text-slate-500">
              <span>Menor nivel</span>
              <span>Nivel crítico</span>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
