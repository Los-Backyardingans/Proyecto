"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: instituciones_routes.py
Professor....: Jorge Ruiz (york)
Student......: Jimena Cubero Serrano
================================================================================================"""
from flask import Blueprint, request, jsonify
from database import crud
from routes import (respuesta_error,a_json,campos_no_permitidos,validar_documento,entero_valido,tiene_movimientos)


# ==============================================================================================
# CREACIÓN DEL BLUEPRINT
# ==============================================================================================

instituciones_bp = Blueprint("instituciones",__name__,url_prefix="/api/beneficiarios/institucion")

TIPO = "institucion"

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
    "funciones",
    "codigo",
    "directiva"
]


VALORES_POR_DEFECTO = {"activo": True, "codigo": None}

# ==============================================================================================
# GET: LISTAR INSTITUCIONES
# ==============================================================================================

@instituciones_bp.route("", methods=["GET"])
def listar_instituciones():

    activos = request.args.get(
        "activos",
        "true"
    ).lower() == "true"


    registros = crud.lista_beneficiarios(
        TIPO,
        solo_activos=activos
    )

    # Devolvemos la respuesta en formato JSON.
    return jsonify({
        "estado": "correcto",
        "tipo": TIPO,
        "total": len(registros),
        "datos": [a_json(registro) for registro in registros]
    }), 200

