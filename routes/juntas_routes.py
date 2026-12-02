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

juntas_bp = Blueprint(
    "juntas",
    __name__,
    url_prefix="/api/beneficiarios/junta"
)


TIPO = "junta"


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
    "director",
    "matriculas"
]


VALORES_POR_DEFECTO = {"activo": True, "correos": [], "matriculas": []}


# ==============================================================================================
# GET: LISTAR JUNTAS
# ==============================================================================================

@juntas_bp.route("", methods=["GET"])
def listar_juntas():


    activos = request.args.get(
        "activos",
        "true"
    ).lower() == "true"

    # Consultamos los registros mediante la función CRUD.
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
# GET: CONSULTAR JUNTA POR CÉDULA JURÍDICA
# ==============================================================================================

@juntas_bp.route("/<id_beneficiario>",methods=["GET"])

def consultar_junta(id_beneficiario):

    # Buscamos el registro en MongoDB.
    registro = crud.lee_beneficiario(
        TIPO,
        id_beneficiario
    )

    # Si no lo encontramos, devolvemos un error 404.
    if registro is None:

        return respuesta_error("Junta no encontrada.", 404)

    # Si existe, devolvemos sus datos.
    return jsonify({
        "estado": "correcto",
        "datos": a_json(registro)
    }), 200


# ==============================================================================================
# POST: REGISTRAR JUNTA
# ==============================================================================================

@juntas_bp.route("",methods=["POST"])

def registrar_junta():

    # Obtenemos el JSON enviado por Postman.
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

    problema = validar_documento(TIPO, registro)

    if problema:

        return respuesta_error(problema, 400)

    # La cédula jurídica es el _id, siempre se guarda como texto.
    registro["_id"] = str(registro["_id"]).strip()

    # Si ya existe un registro con esa cédula, devolvemos un error 409.
    if crud.lee_beneficiario(TIPO, registro["_id"]) is not None:

        return respuesta_error(
            "Ya existe una junta con la cédula jurídica {0}.".format(registro["_id"]),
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
            "No fue posible registrar la junta. Verifique los datos y la conexión.",
            400
        )

    # Si se registró correctamente, devolvemos HTTP 201.
    return jsonify({
        "estado": "correcto",
        "mensaje": "Junta registrada correctamente.",
        "tipo": TIPO,
        "id": registro["_id"]
    }), 201


# ==============================================================================================
# PUT: ACTUALIZAR JUNTA
# ==============================================================================================

@juntas_bp.route("/<id_beneficiario>",methods=["PUT"])

def actualizar_junta(id_beneficiario):

    # Obtenemos los datos que se desean modificar.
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

        return respuesta_error("Junta no encontrada.", 404)

    # La cédula jurídica es el _id y no se puede cambiar.
    if "_id" in cambios:

        if str(cambios["_id"]).strip() != id_beneficiario:

            return respuesta_error("La cédula jurídica no se puede modificar.", 400)

        # Quitamos el _id de los cambios, MongoDB no permite modificarlo.
        del cambios["_id"]

    # Rechazamos los campos que este tipo de beneficiario no usa.
    sobrantes = campos_no_permitidos(cambios, CAMPOS_PERMITIDOS)

    if sobrantes:

        return respuesta_error(
            "Campos no permitidos: {0}.".format(", ".join(sobrantes)),
            400
        )

    # El campo activo solamente puede ser true o false.
    if "activo" in cambios and not isinstance(cambios["activo"], bool):

        return respuesta_error("El campo 'activo' debe ser true o false.", 400)

    # Validamos el registro completo tal como quedaría después del cambio.
    resultante = dict(actual)
    resultante.update(cambios)

    problema = validar_documento(TIPO, resultante)

    if problema:

        return respuesta_error(problema, 400)

    # Ejecutamos la actualización en MongoDB.
    resultado = crud.actualiza_beneficiario(
        TIPO,
        id_beneficiario,
        cambios
    )

    # Si la actualización no fue exitosa.
    if not resultado:

        return respuesta_error("No se pudo actualizar la junta.", 400)

    # Si se actualizó correctamente.
    return jsonify({
        "estado": "correcto",
        "mensaje": "Junta actualizada correctamente."
    }), 200

# ==============================================================================================
# DELETE: ELIMINAR JUNTA
# ==============================================================================================

@juntas_bp.route("/<id_beneficiario>",methods=["DELETE"])

def eliminar_junta(id_beneficiario):

    # Revisamos que el registro exista.
    if crud.lee_beneficiario(TIPO, id_beneficiario) is None:

        return respuesta_error("Junta no encontrada.", 404)

    # Si ya tiene movimientos, no se elimina para no dejar datos huérfanos.
    if tiene_movimientos(TIPO, id_beneficiario):

        return respuesta_error(
            "No se puede eliminar: tiene planes, liquidaciones o distribuciones registradas. "
            "Use PUT con {\"activo\": false} para darlo de baja.",
            409
        )

    # Ejecutamos la eliminación mediante el módulo CRUD.
    resultado = crud.elimina_beneficiario(
        TIPO,
        id_beneficiario
    )

    # Si no se eliminó ningún registro.
    if not resultado:

        return respuesta_error("No se pudo eliminar la junta.", 400)

    # Si se eliminó correctamente.
    return jsonify({
        "estado": "correcto",
        "mensaje": "Junta eliminada correctamente."
    }), 200


# ==============================================================================================
# PUT: REGISTRAR LA MATRÍCULA ANUAL
# ==============================================================================================

@juntas_bp.route("/<id_beneficiario>/matricula",methods=["PUT"])

def poner_matricula_junta(id_beneficiario):

    # Obtenemos el JSON enviado por Postman.
    datos = request.get_json(silent=True)

    # Verificamos que los datos recibidos sean un objeto JSON.
    if not isinstance(datos, dict):

        return respuesta_error("Debe enviar los datos en formato JSON.", 400)

    # Validamos el año y la cantidad.
    if not entero_valido(datos.get("anio"), 1990, 2100):

        return respuesta_error("El campo 'anio' debe ser un año válido (número entero).", 400)

    if not entero_valido(datos.get("cantidad"), 0):

        return respuesta_error("El campo 'cantidad' debe ser un número entero mayor o igual a 0.", 400)

    # Revisamos que el registro exista.
    if crud.lee_beneficiario(TIPO, id_beneficiario) is None:

        return respuesta_error("Junta no encontrada.", 404)

    # Guardamos la cantidad del año mediante la función CRUD.
    resultado = crud.pone_cantidad_anual(
        TIPO,
        id_beneficiario,
        datos["anio"],
        datos["cantidad"]
    )

    # Si no se pudo guardar.
    if not resultado:

        return respuesta_error("No se pudo registrar los alumnos matriculados.", 400)

    # Si se guardó correctamente.
    return jsonify({
        "estado": "correcto",
        "mensaje": "Alumnos matriculados registrados correctamente.",
        "anio": datos["anio"],
        "cantidad": datos["cantidad"]
    }), 200



