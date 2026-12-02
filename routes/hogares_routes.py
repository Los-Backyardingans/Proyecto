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

# ==============================================================================================
# POST: REGISTRAR HOGAR
# ==============================================================================================
@hogares_bp.route("/",methods=["POST"])

def registrar_hogar():
    datos = request.get_json(silent=True)

    if datos is None:

        return respuesta_error("Debe enviar los datos en formato JSON.", 400)

    # Verificamos que los datos recibidos sean un objeto JSON.
    if not isinstance(datos, dict):

        return respuesta_error("Los datos enviados deben ser un objeto JSON.", 400)

    sobrantes = campos_no_permitidos(datos, CAMPOS_PERMITIDOS)

    if sobrantes:

        return respuesta_error(
            "Campos no permitidos: {0}.".format(", ".join(sobrantes)),
            400
        )

    registro = dict(VALORES_POR_DEFECTO)
    registro.update(datos)

    problema = validar_documento(TIPO, registro)

    if problema:
        return respuesta_error(problema, 400)

    registro["_id"] = str(registro["_id"]).strip()

    if crud.lee_beneficiario(TIPO, registro["_id"]) is not None:

        return respuesta_error(
            "Ya existe un hogar con la cédula jurídica {0}.".format(registro["_id"]),
            409
        )

    resultado = crud.inserta_beneficiario(
        TIPO,
        registro
    )

    if not resultado:
        return respuesta_error(
            "No fue posible registrar el hogar. Verifique los datos y la conexión.",
            400
        )

    return jsonify({
        "estado": "correcto",
        "mensaje": "Hogar registrado correctamente.",
        "tipo": TIPO,
        "id": registro["_id"]
    }), 201

# ==============================================================================================
# PUT: ACTUALIZAR HOGAR
# ==============================================================================================

@hogares_bp.route("/<id_beneficiario>",methods=["PUT"])
def actualizar_hogar(id_beneficiario):

    cambios = request.get_json(silent=True)

    # Validamos que se hayan enviado datos.
    if cambios is None:
        return respuesta_error("Debe enviar los cambios en formato JSON.", 400)

        # Verificamos que los cambios sean un objeto JSON.
    if not isinstance(cambios, dict):
        return respuesta_error("Los cambios deben enviarse como un objeto JSON.", 400)

    # Buscamos el registro actual.
    actual = crud.lee_beneficiario(
        TIPO,
        id_beneficiario
    )

    # Si el registro no existe.
    if actual is None:
        return respuesta_error("Hogar no encontrado.", 404)

    # La cédula jurídica es el _id y no se puede cambiar.
    if "_id" in cambios:

        if str(cambios["_id"]).strip() != id_beneficiario:
            return respuesta_error("La cédula jurídica no se puede modificar.", 400)

        del cambios["_id"]


    sobrantes = campos_no_permitidos(cambios, CAMPOS_PERMITIDOS)

    if sobrantes:

        return respuesta_error(
            "Campos no permitidos: {0}.".format(", ".join(sobrantes)),
            400
        )

    # El campo activo solamente puede ser true o false.
    if "activo" in cambios and not isinstance(cambios["activo"], bool):

        return respuesta_error("El campo 'activo' debe ser true o false.", 400)

    resultante = dict(actual)
    resultante.update(cambios)

    problema = validar_documento(TIPO, resultante)

    if problema:
        return respuesta_error(problema, 400)


    resultado = crud.actualiza_beneficiario(
        TIPO,
        id_beneficiario,
        cambios
    )

    if not resultado:

        return respuesta_error("No se pudo actualizar el hogar.", 400)

    # Si se actualizó correctamente.
    return jsonify({
        "estado": "correcto",
        "mensaje": "Hogar actualizado correctamente."
    }), 200

# ==============================================================================================
# DELETE: ELIMINAR HOGAR
# ==============================================================================================
@hogares_bp.route("/<id_beneficiario>",methods=["DELETE"])

def eliminar_hogar(id_beneficiario):

    # Revisamos que el registro exista.
    if crud.lee_beneficiario(TIPO, id_beneficiario) is None:
        return respuesta_error("Hogar no encontrado.", 404)

    if tiene_movimientos(TIPO, id_beneficiario):
        return respuesta_error(
            "No se puede eliminar: tiene planes, liquidaciones o distribuciones registradas. "
            "Use PUT con {\"activo\": false} para darlo de baja.",
            409
        )

    resultado = crud.elimina_beneficiario(
        TIPO,
        id_beneficiario
    )

    # Si no se eliminó ningún registro.
    if not resultado:
        return respuesta_error("No se pudo eliminar el hogar.", 400)

    # Si se eliminó correctamente.
    return jsonify({
        "estado": "correcto",
        "mensaje": "Hogar eliminado correctamente."
    }), 200

# ==============================================================================================
# PUT: REGISTRAR LAS PERSONAS ATENDIDAS
# ==============================================================================================
@hogares_bp.route("/<id_beneficiario>/atendidos",methods=["PUT"])

def poner_atendidos_hogar(id_beneficiario):
    datos = request.get_json(silent=True)

    if not isinstance(datos, dict):
        return respuesta_error("Debe enviar los datos en formato JSON.", 400)

        # Validamos el año y la cantidad.
    if not entero_valido(datos.get("anio"), 1990, 2100):
        return respuesta_error("El campo 'anio' debe ser un año válido (número entero).", 400)

    if not entero_valido(datos.get("cantidad"), 0):
        return respuesta_error("El campo 'cantidad' debe ser un número entero mayor o igual a 0.", 400)

        # Revisamos que el registro exista.
    if crud.lee_beneficiario(TIPO, id_beneficiario) is None:
        return respuesta_error("Hogar no encontrado.", 404)

    resultado = crud.pone_cantidad_anual(
        TIPO,
        id_beneficiario,
        datos["anio"],
        datos["cantidad"]
    )

    # Si no se pudo guardar.
    if not resultado:
        return respuesta_error("No se pudo registrar las personas atendidas.", 400)

    # Si se guardó correctamente.
    return jsonify({
        "estado": "correcto",
        "mensaje": "Personas atendidas registrados correctamente.",
        "anio": datos["anio"],
        "cantidad": datos["cantidad"]
    }), 200

