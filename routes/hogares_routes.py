"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: hogares_routes.py
Professor....: Jorge Ruiz (york)
Student......: Jimena Cubero Serrano
================================================================================================"""

from flask import Blueprint, request, jsonify
from database import crud
from routes import (respuesta_error,a_json,campos_no_permitidos,validar_documento,entero_valido,tiene_movimientos)


# ==============================================================================================
# CREACIÓN DEL BLUEPRINT
# ==============================================================================================

hogares_bp = Blueprint("hogares",__name__,url_prefix="/api/beneficiarios/hogar")


TIPO = "hogar"

CAMPOS_PERMITIDOS = [
    "_id",
    "nombre",
    "personeria_vence",
    "distrito",
    "ubicacion",
    "telefonos",
    "correos",
    "cuenta",
    "activo",
    "atencion",
    "poblacion",
    "puntos",
    "horario",
    "disponibilidad",
    "atendidos",
    "directiva"
]

VALORES_POR_DEFECTO = {"activo": True, "disponibilidad": "", "atendidos": []}

