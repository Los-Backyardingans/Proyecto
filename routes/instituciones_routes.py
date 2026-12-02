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

# ==============================================================================================
# GET: CONSULTAR INSTITUCIÓN POR CÉDULA JURÍDICA
# ==============================================================================================

@instituciones_bp.route("/<id_beneficiario>",methods=["GET"])

def consultar_institucion(id_beneficiario):

    # Buscamos el registro en MongoDB.
    registro = crud.lee_beneficiario(
        TIPO,
        id_beneficiario
    )

    # Si no lo encontramos, devolvemos un error 404.
    if registro is None:

        return respuesta_error("Institución no encontrada.", 404)

    # Si existe, devolvemos sus datos.
    return jsonify({
        "estado": "correcto",
        "datos": a_json(registro)
    }), 200

# ==============================================================================================
# POST: REGISTRAR INSTITUCIÓN
# ==============================================================================================

@instituciones_bp.route("",methods=["POST"])

def registrar_institucion():

    datos = request.get_json(silent=True)

    # Verificamos que se hayan enviado datos.
    if datos is None:

        return respuesta_error("Debe enviar los datos en formato JSON.", 400)

    # Verificamos que los datos recibidos sean un objeto JSON.
    if not isinstance(datos, dict):

        return respuesta_error("Los datos enviados deben ser un objeto JSON.", 400)

    # Rechazamos los campos que este tipo de beneficiario no usa.
    sobrantes = campos_no_permitidos(datos, CAMPOS_PERMITIDOS)

    if sobrantes:

        return respuesta_error(
            "Campos no permitidos: {0}.".format(", ".join(sobrantes)),
            400
        )


    registro = dict(VALORES_POR_DEFECTO)
    registro.update(datos)

    # Validamos todos los datos con las reglas de database/modelos.py.
    problema = validar_documento(TIPO, registro)

    if problema:

        return respuesta_error(problema, 400)

    registro["_id"] = str(registro["_id"]).strip()

    # Si ya existe un registro con esa cédula, devolvemos un error 409.
    if crud.lee_beneficiario(TIPO, registro["_id"]) is not None:

        return respuesta_error(
            "Ya existe una institución con la cédula jurídica {0}.".format(registro["_id"]),
            409
        )

    # Enviamos los datos al módulo CRUD para insertarlos en MongoDB.
    resultado = crud.inserta_beneficiario(
        TIPO,
        registro
    )

    # Si la inserción no se realizó correctamente.
    if not resultado:

        return respuesta_error(
            "No fue posible registrar la institución. Verifique los datos y la conexión.",
            400
        )

    # Si se registró correctamente, devolvemos HTTP 201.
    return jsonify({
        "estado": "correcto",
        "mensaje": "Institución registrada correctamente.",
        "tipo": TIPO,
        "id": registro["_id"]
    }), 201
