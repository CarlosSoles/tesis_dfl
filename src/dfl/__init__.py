"""Paquete del sistema DFL para la tesis de Grupo Cimenta.

Módulos:
    config      rutas, parámetros del negocio y listas cerradas de variables
    io          carga de las hojas del libro Excel
    cleaning    reglas de depuración y bitácora
    features    panel semanal, panel por rubro y dataset de modelado
    validation  controles de integridad y anti-fuga
    eda         tablas, figuras y diagnósticos
"""

from . import cleaning, config, eda, features, io, validation  # noqa: F401

__all__ = ["config", "io", "cleaning", "features", "validation", "eda"]
__version__ = "0.1.0"
