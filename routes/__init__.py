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
