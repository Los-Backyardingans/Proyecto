"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: distribucion_routes.py
Professor....: Jorge Ruiz (york)
Student......: Raquel brenes
Descripción: Define las rutas HTTP para consultar los fondos,
calcular la distribución (juntas, hogares e instituciones),
consultar los rechazados y los reportes.
================================================================================================"""
from flask import Blueprint, jsonify, request

from database import crud
from routes import respuesta_error

from services import distribucion_service
from services import reportes

# CREACIÓN DEL BLUEPRINT
distribucion_bp = Blueprint(
    "distribucion",__name__,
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

# POST: CALCULAR LA DISTRIBUCIÓN DE UN TIPO (juntas, hogares o instituciones)
# Ejemplo: POST /api/distribucion/juntas/2027
TIPOS_RUTA = {
    "juntas": "junta",
    "hogares": "hogar",
    "instituciones": "institucion"
}


@distribucion_bp.route("/<tipo_ruta>/<int:anio>", methods=["POST"])
def distribuir_tipo(tipo_ruta, anio):
    """
    Calcula los montos de un tipo de beneficiario
    y guarda los resultados en MongoDB.
    """
    try:
        anio = validar_anio_ruta(anio)

        if anio is None:
            return respuesta_error("El año indicado no es válido.", 400)

        if tipo_ruta not in TIPOS_RUTA:
            return respuesta_error(
                "Use /juntas, /hogares o /instituciones.", 404
            )

        tipo = TIPOS_RUTA[tipo_ruta]

        # Calculamos la distribución con el fondo que le toca a ese tipo.
        resultados = distribucion_service.calcular_distribucion(anio, tipo)

        # guarda_distribucion reemplaza todo el año, por eso se vuelven a
        # guardar también los resultados de los otros tipos ya calculados.
        otros = []
        for registro in crud.lista_distribucion(anio):
            if registro["tipo"] != tipo:
                otros.append(registro)

        guardado = crud.guarda_distribucion(anio, otros + resultados)

        if not guardado:
            return respuesta_error(
                "No fue posible guardar la distribución en MongoDB.",
                500
            )

        return jsonify({
            "estado": "correcto",
            "mensaje": "Distribución de {0} calculada y guardada.".format(tipo_ruta),
            "anio": anio,
            "total": len(resultados),
            # Se devuelve con el nombre de cada beneficiario para mostrarlo en pantalla.
            "datos": reportes.generar_reporte_distribucion(anio, tipo)
        }), 200

    except ValueError as error:
        return respuesta_error(str(error), 400)

    except Exception as error:
        return respuesta_error(
            "No fue posible realizar la distribución: {0}".format(error),
            500
        )


# POST: CALCULAR LA DISTRIBUCIÓN DE TODOS LOS TIPOS
@distribucion_bp.route("/todos/<int:anio>", methods=["POST"])
def distribuir_todos(anio):
    """Calcula y guarda juntas, hogares e instituciones de un año."""
    try:
        anio = validar_anio_ruta(anio)

        if anio is None:
            return respuesta_error("El año indicado no es válido.", 400)

        # Primero se calculan los tres; si uno falla no se guarda ninguno.
        calculados = {}
        for tipo in ("junta", "hogar", "institucion"):
            calculados[tipo] = distribucion_service.calcular_distribucion(anio, tipo)

        todos = calculados["junta"] + calculados["hogar"] + calculados["institucion"]
        if not crud.guarda_distribucion(anio, todos):
            return respuesta_error(
                "No fue posible guardar la distribución en MongoDB.",
                500
            )

        return jsonify({
            "estado": "correcto",
            "mensaje": "Distribución del año calculada y guardada.",
            "anio": anio,
            "resumen": reportes.generar_resumen_distribucion(anio),
            "datos": reportes.generar_reporte_distribucion(anio)
        }), 200

    except ValueError as error:
        return respuesta_error(str(error), 400)

    except Exception as error:
        return respuesta_error(
            "No fue posible realizar la distribución: {0}".format(error),
            500
        )


# GET: BENEFICIARIOS QUE NO APLICAN Y POR QUÉ
@distribucion_bp.route("/rechazados/<int:anio>", methods=["GET"])
def consultar_rechazados(anio):
    """
    Consulta los beneficiarios que no participan en la distribución
    y el motivo por el que se rechazó su plan de inversión.
    """
    try:
        anio = validar_anio_ruta(anio)

        if anio is None:
            return respuesta_error("El año indicado no es válido.", 400)

        tipo = request.args.get("tipo")

        if tipo and tipo not in ("junta", "institucion", "hogar"):
            return respuesta_error(
                "El tipo debe ser junta, institucion u hogar.",
                400
            )

        rechazados = []
        for registro in reportes.generar_reporte_distribucion(anio, tipo):
            if registro["estado"] == "rechazado":
                rechazados.append(registro)

        return jsonify({
            "estado": "correcto",
            "anio": anio,
            "total": len(rechazados),
            "datos": rechazados
        }), 200

    except ValueError as error:
        return respuesta_error(str(error), 400)

    except Exception as error:
        return respuesta_error(
            "No fue posible consultar los rechazados: {0}".format(error),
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