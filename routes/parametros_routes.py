"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: parametros_routes.py
Professor....: Jorge Ruiz (york)
Student......: Ivannia Arrieta Porras
================================================================================================"""

#librerias
from flask import Blueprint, request, jsonify

from database import crud
from routes import respuesta_error
from services import validaciones


# =============================
# CREACIÓN DEL BLUEPRINT
# =============================
parametros_bp = Blueprint("parametros", __name__, url_prefix="/api/parametros")

TOLERANCIA = 0.01


PARAMETROS = {
    "porcentaje_juntas": ("porcentaje", 50, "Porcentaje de los fondos para las juntas de educación"),
    "porcentaje_hogares": ("porcentaje", 15, "Porcentaje de los fondos para los hogares de ancianos e infantes"),
    "porcentaje_instituciones": ("porcentaje", 35, "Porcentaje de los fondos para las instituciones"),
    "plan_fecha_inicio": ("fecha", None, "Primer día para entregar el plan de inversión"),
    "plan_fecha_limite": ("fecha", None, "Último día para entregar el plan de inversión"),
    "liquidacion_fecha_inicio": ("fecha", None, "Primer día para entregar el informe de liquidación"),
    "liquidacion_fecha_limite": ("fecha", None, "Último día para entregar el informe de liquidación")
}

CLAVES_PORCENTAJES = ["porcentaje_juntas", "porcentaje_hogares", "porcentaje_instituciones"]

# Pares de fechas (inicio, límite)
PARES_FECHAS = [("plan_fecha_inicio", "plan_fecha_limite"),
                ("liquidacion_fecha_inicio", "liquidacion_fecha_limite")]


# Devuelve el valor guardado de un parámetro, o el valor por defecto si no se ha guardado
def valor_actual(clave):

    return crud.lee_parametro(clave, PARAMETROS[clave][1])


# =========================
# GET: LISTAR PARÁMETROS
# =========================
@parametros_bp.route("", methods=["GET"])
def listar_parametros():

    datos = []
    for clave in PARAMETROS:
        datos.append({
            "clave": clave,
            "valor": valor_actual(clave),
            "tipo": PARAMETROS[clave][0],
            "descripcion": PARAMETROS[clave][2]
        })

    return jsonify({
        "estado": "correcto",
        "total": len(datos),
        "datos": datos
    }), 200