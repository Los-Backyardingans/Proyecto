#=======================================================
# Imports
#=======================================================
from flask import jsonify
from database import modelos
from database.conexion import db

#=======================================================
# Respuestas
#=======================================================

def respuesta_error(mensaje, codigo):

    return jsonify({
        "estado": "error",
        "mensaje": mensaje
    }), codigo

def a_json(docu):

    resultado = dict(docu)
    resultado["personeria_vence"] = modelos.fecha_a_str(resultado.get("personeria_vence"))
    return resultado


# =======================================================
# Validación
# =======================================================

def campos_no_permitidos(datos, permitidos):
    return sorted(campo for campo in datos if campo not in permitidos)


def validar_documento(tipo, docu):
    try:
        # Revisa campos obligatorios, cuenta, director o directiva, puntos, atención
        modelos.valida_beneficiario(tipo, docu)

        # Revisa que la fecha de vencimiento tenga formato dd/mm/aaaa o aaaa-mm-dd.
        modelos.a_fecha(docu["personeria_vence"])

    except ValueError as error:
        return str(error)


    except (AttributeError, TypeError):
        return "La estructura de los datos enviados no es válida."

    return None


def entero_valido(valor, minimo, maximo=None):
    if isinstance(valor, bool) or not isinstance(valor, int):
        return False

    if valor < minimo:
        return False

    return maximo is None or valor <= maximo


# =====================================================
# MOVIMIENTOS DEL BENEFICIARIO
# =====================================================

def tiene_movimientos(tipo, id_beneficiario):
    filtro = {"tipo": tipo, "beneficiario": id_beneficiario}

    return (
            db.planes.find_one(filtro) is not None
            or db.liquidaciones.find_one(filtro) is not None
            or db.distribucion.find_one(filtro) is not None
    )

