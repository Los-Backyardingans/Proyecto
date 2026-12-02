"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: distribuccion_routes.py
Professor....: Jorge Ruiz (york)
Student......: Raquel brenes
Descripción: Define las rutas HTTP para consultar los fondos,
calcular la distribución de juntas y consultar reportes.
================================================================================================"""

from flask import Blueprint, jsonify

from database import crud
from routes import respuesta_error

from services import distribucion_service
from services import reportes

# CREACIÓN DEL BLUEPRINT
distribucion_bp = Blueprint(
    "distribucion",
    __name__,
    url_prefix="/api/distribucion"
)

# VALIDACIÓN DEL AÑO
def validar_anio_ruta(anio):
    """Verifica que el año recibido en la URL sea válido."""
    try:
        anio = int(anio)

        if anio <= 0:
            return None

        return anio

    except (TypeError, ValueError):
        return None

# GET: CONSULTAR FONDOS GENERALES
@distribucion_bp.route("/fondos/<int:anio>", methods=["GET"])
def consultar_fondos(anio):
    """
    Consulta el beneficio anual y calcula cuánto corresponde
    a cada categoría de beneficiario.
    """
    try:
        anio = validar_anio_ruta(anio)

        if anio is None:
            return respuesta_error("El año indicado no es válido.", 400)

        fondos = distribucion_service.calcular_fondos_generales(anio)

        return jsonify({
            "estado": "correcto",
            "anio": anio,
            "fondos": fondos
        }), 200

    except ValueError as error:
        return respuesta_error(str(error), 400)

    except Exception as error:
        return respuesta_error(
            "No fue posible consultar los fondos: {0}".format(error),
            500
        )

# POST: CALCULAR DISTRIBUCIÓN DE JUNTAS
@distribucion_bp.route("/juntas/<int:anio>", methods=["POST"])
def distribuir_juntas(anio):
    """
    Calcula los montos correspondientes a las juntas
    y guarda los resultados en MongoDB.
    """
    try:
        anio = validar_anio_ruta(anio)

        if anio is None:
            return respuesta_error("El año indicado no es válido.", 400)

        # Calculamos los fondos generales del año.
        fondos = distribucion_service.calcular_fondos_generales(anio)

        # Obtenemos el fondo correspondiente a las juntas.
        fondo_juntas = fondos["fondo_juntas"]

        # Calculamos la distribución entre las juntas.
        resultados = (
            distribucion_service.calcular_distribucion_juntas(
                anio,
                fondo_juntas
            )
        )

        # Guardamos los resultados en MongoDB.
        guardado = crud.guarda_distribucion(anio, resultados)

        if not guardado:
            return respuesta_error(
                "No fue posible guardar la distribución en MongoDB.",
                500
            )

        return jsonify({
            "estado": "correcto",
            "mensaje": "Distribución de juntas calculada y guardada.",
            "anio": anio,
            "total": len(resultados),
            "datos": resultados
        }), 200

    except ValueError as error:
        return respuesta_error(str(error), 400)

    except Exception as error:
        return respuesta_error(
            "No fue posible realizar la distribución: {0}".format(error),
            500
        )

# GET: CONSULTAR RESULTADOS DE DISTRIBUCIÓN
@distribucion_bp.route("/resultados/<int:anio>", methods=["GET"])
def consultar_resultados(anio):
    """
    Consulta los resultados de distribución guardados.
    Permite filtrar por tipo de beneficiario.
    """
    try:
        anio = validar_anio_ruta(anio)

        if anio is None:
            return respuesta_error("El año indicado no es válido.", 400)

        from flask import request

        tipo = request.args.get("tipo")

        if tipo and tipo not in ("junta", "institucion", "hogar"):
            return respuesta_error(
                "El tipo debe ser junta, institucion u hogar.",
                400
            )

        resultados = reportes.generar_reporte_distribucion(
            anio,
            tipo
        )

        return jsonify({
            "estado": "correcto",
            "anio": anio,
            "total": len(resultados),
            "datos": resultados
        }), 200

    except ValueError as error:
        return respuesta_error(str(error), 400)

    except Exception as error:
        return respuesta_error(
            "No fue posible consultar los resultados: {0}".format(error),
            500
        )

# GET: CONSULTAR REPORTE DE LIQUIDACIONES
@distribucion_bp.route("/liquidaciones/<int:anio>", methods=["GET"])
def consultar_liquidaciones(anio):
    """
    Consulta el reporte de liquidaciones de un año.
    Permite filtrar por tipo de beneficiario.
    """
    try:
        anio = validar_anio_ruta(anio)

        if anio is None:
            return respuesta_error("El año indicado no es válido.", 400)

        from flask import request

        tipo = request.args.get("tipo")

        if tipo and tipo not in ("junta", "institucion", "hogar"):
            return respuesta_error(
                "El tipo debe ser junta, institucion u hogar.",
                400
            )

        resultados = reportes.generar_reporte_liquidaciones(
            anio,
            tipo
        )

        return jsonify({
            "estado": "correcto",
            "anio": anio,
            "total": len(resultados),
            "datos": resultados
        }), 200

    except ValueError as error:
        return respuesta_error(str(error), 400)

    except Exception as error:
        return respuesta_error(
            "No fue posible consultar las liquidaciones: {0}".format(error),
            500
        )

# GET: RESUMEN GENERAL DE DISTRIBUCIÓN
@distribucion_bp.route("/resumen/<int:anio>", methods=["GET"])
def consultar_resumen(anio):
    """Obtiene los totales generales de la distribución."""
    try:
        anio = validar_anio_ruta(anio)

        if anio is None:
            return respuesta_error("El año indicado no es válido.", 400)

        resumen = reportes.generar_resumen_distribucion(anio)

        return jsonify({
            "estado": "correcto",
            "resumen": resumen
        }), 200

    except ValueError as error:
        return respuesta_error(str(error), 400)

    except Exception as error:
        return respuesta_error(
            "No fue posible generar el resumen: {0}".format(error),
            500
        )

# GET: RESUMEN GENERAL DE LIQUIDACIONES
@distribucion_bp.route("/resumen-liquidaciones/<int:anio>", methods=["GET"])
def consultar_resumen_liquidaciones(anio):
    """Obtiene los totales generales de las liquidaciones."""
    try:
        anio = validar_anio_ruta(anio)

        if anio is None:
            return respuesta_error("El año indicado no es válido.", 400)

        resumen = reportes.generar_resumen_liquidaciones(anio)

        return jsonify({
            "estado": "correcto",
            "resumen": resumen
        }), 200

    except ValueError as error:
        return respuesta_error(str(error), 400)

    except Exception as error:
        return respuesta_error(
            "No fue posible generar el resumen de liquidaciones: {0}".format(error),
            500
        )
