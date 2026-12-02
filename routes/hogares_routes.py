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

# ==============================================================================================
# GET: LISTAR HOGARES
# ==============================================================================================

@hogares_bp.route("", methods=["GET"])
def listar_hogares():

    activos = request.args.get(
        "activos",
        "true"
    ).lower() == "true"

    registros = crud.lista_beneficiarios(
        TIPO,
        solo_activos=activos
    )
    return jsonify({
        "estado": "correcto",
        "tipo": TIPO,
        "total": len(registros),
        "datos": [a_json(registro) for registro in registros]
    }), 200

# ==============================================================================================
# GET: CONSULTAR HOGAR POR CÉDULA JURÍDICA
# ==============================================================================================

@hogares_bp.route("/<id_beneficiario>",methods=["GET"])
def consultar_hogar(id_beneficiario):

    registro = crud.lee_beneficiario(
        TIPO,
        id_beneficiario
    )
    if registro is None:

        return respuesta_error("Hogar no encontrado.", 404)

    return jsonify({
        "estado": "correcto",
        "datos": a_json(registro)
    }), 200

