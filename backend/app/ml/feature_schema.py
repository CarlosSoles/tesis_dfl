PREDICTORAS: tuple[str, ...] = (
    "compra_semana_soles",
    "venta_semana_soles",
    "utilidad_semana_soles",
    "margen_pct",
    "n_oc",
    "ticket_promedio_oc",
    "lead_time_prom",
    "lead_time_p90",
    "pct_oc_credito",
    "dias_diferidos_prom",
    "n_rubros_activos",
    "hhi_rubro",
    "pct_compra_rubro_top",
    "n_clientes_activos",
    "n_proveedores_activos",
    "caja_inicio_semana",
    "cxc_inicio_semana",
    "cxp_inicio_semana",
)

TARGET = "caja_objetivo_h2"
