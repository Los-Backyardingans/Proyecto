"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: ley_caldera_routes.py
Professor....: Jorge Ruiz (york)
Student......: Ivannia Arrieta Porras
================================================================================================"""
#librerias
from flask import Blueprint, request, jsonify

from database import crud
from routes import respuesta_error


# ==============================================================================================
# CREACIÓN DEL BLUEPRINT
# ==============================================================================================

ley_caldera_bp = Blueprint("ley_caldera", __name__, url_prefix="/api/ley-caldera")


# Convierte un documento de MongoDB en un diccionario para devolver
def arma_fondo(docu):

    return {
        "anio": docu["_id"],
        "monto": docu["monto"],
        "observaciones": docu["observaciones"]
    }


# Revisa el monto y las observaciones recibidos. Devuelve un mensaje de error, o "" si está bien
def revisa_monto(datos):

    if "monto" not in datos:
        return "Falta el monto."

    if type(datos["monto"]) not in (int, float) or datos["monto"] <= 0:
        return "El monto debe ser un número mayor que cero."

    if "observaciones" in datos and type(datos["observaciones"]) != str:
        return "Las observaciones deben ser texto."

    return ""

# ==============================================================================================
# GET: LISTAR LOS MONTOS DE TODOS LOS AÑOS
# ==============================================================================================

@ley_caldera_bp.route("", methods=["GET"])
def listar_fondos():

    fondos = []
    for docu in crud.lista_beneficios():
        fondos.append(arma_fondo(docu))

    return jsonify({
        "estado": "correcto",
        "total": len(fondos),
        "datos": fondos
    }), 200
