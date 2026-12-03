"""Paquete principal del Sistema de Alerta Temprana Cantonal (Ecuador 2014-2026)."""

__all__ = [
    "PALETA_CUADRANTES",
    "RECOMENDACIONES_CLUSTER",
    "cargar_geojson_homologado",
    "clasificar_cuadrantes_y_clusters",
    "construir_panel_maestro",
    "consultar_canton",
    "detectar_anomalias_locales",
    "ejecutar_backtesting_alerta",
    "ejecutar_modelos_controlados",
    "encontrar_raiz_proyecto",
    "imprimir_ficha_canton",
    "localizar_archivo",
    "normalizar_texto",
]


def __getattr__(name: str):
    if name in __all__:
        from . import alerta_temprana

        return getattr(alerta_temprana, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
