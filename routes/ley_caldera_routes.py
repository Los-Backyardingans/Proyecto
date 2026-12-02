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


# ================================
# CREACIÓN DEL BLUEPRINT
# ================================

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

# ============================================
# GET: LISTAR LOS MONTOS DE TODOS LOS AÑOS
# ============================================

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

# ======================================
# GET: CONSULTAR EL MONTO DE UN AÑO
# ======================================

@ley_caldera_bp.route("/<int:anio>", methods=["GET"])
def consultar_fondo(anio):

    docu = crud.lee_beneficio(anio)

    # Si no lo encontramos, devolvemos un error 404.
    if docu is None:

        return respuesta_error("No hay un monto registrado para el año {0}.".format(anio), 404)

    return jsonify({
        "estado": "correcto",
        "datos": arma_fondo(docu)
    }), 200

# ======================================
# POST: REGISTRAR EL MONTO DE UN AÑO
# ======================================

@ley_caldera_bp.route("", methods=["POST"])
def registrar_fondo():

    datos = request.get_json(silent=True)

    # Verificamos que se hayan enviado datos.
    if datos is None or type(datos) != dict:

        return respuesta_error("Debe enviar los datos en formato JSON.", 400)

    if "anio" not in datos:

        return respuesta_error("Falta el año.", 400)

    if type(datos["anio"]) != int or datos["anio"] < 2000 or datos["anio"] > 2100:

        return respuesta_error("El año debe ser un número entero, por ejemplo 2027.", 400)

    problema = revisa_monto(datos)

    if problema != "":

        return respuesta_error(problema, 400)

    # Si ya existe un monto para ese año, devolvemos un error 409.
    if crud.lee_beneficio(datos["anio"]) is not None:

        return respuesta_error(
            "Ya existe un monto para el año {0}. Use el PUT para corregirlo.".format(datos["anio"]),
            409
        )

    observaciones = ""
    if "observaciones" in datos:
        observaciones = datos["observaciones"]

    guardado = crud.guarda_beneficio(datos["anio"], datos["monto"], observaciones)

    if not guardado:

        return respuesta_error("No fue posible guardar el monto. Verifique la conexión.", 500)

    # Si se registró correctamente, devolvemos HTTP 201.
    return jsonify({
        "estado": "correcto",
        "mensaje": "Monto de la Ley Caldera registrado correctamente.",
        "datos": {
            "anio": datos["anio"],
            "monto": datos["monto"],
            "observaciones": observaciones
        }
    }), 201

# =======================================
# PUT: CORREGIR EL MONTO DE UN AÑO
# =======================================

@ley_caldera_bp.route("/<int:anio>", methods=["PUT"])
def actualizar_fondo(anio):

    datos = request.get_json(silent=True)

    # Verificamos que se hayan enviado datos.
    if datos is None or type(datos) != dict:

        return respuesta_error("Debe enviar los cambios en formato JSON.", 400)

    # Buscamos el registro actual.
    actual = crud.lee_beneficio(anio)

    if actual is None:

        return respuesta_error("No hay un monto registrado para el año {0}.".format(anio), 404)

    problema = revisa_monto(datos)

    if problema != "":

        return respuesta_error(problema, 400)

    # Si no se envían observaciones, se dejan las que ya tenía.
    observaciones = actual["observaciones"]
    if "observaciones" in datos:
        observaciones = datos["observaciones"]

    guardado = crud.guarda_beneficio(anio, datos["monto"], observaciones)

    if not guardado:

        return respuesta_error("No fue posible actualizar el monto. Verifique la conexión.", 500)

    return jsonify({
        "estado": "correcto",
        "mensaje": "Monto de la Ley Caldera actualizado correctamente.",
        "datos": {
            "anio": anio,
            "monto": datos["monto"],
            "observaciones": observaciones
        }
    }), 200
