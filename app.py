# ----------------------------------------------------
# Aplicación principal del Sistema Ley Caldera.
# Este archivo inicia la API REST utilizando Flask,
# configura Flask-CORS y define los endpoints iniciales.
# -------------------------------------------------------

from flask import Flask, jsonify
from flask_cors import CORS


# ---------------------------------------------------------
# CREACIÓN DE LA APLICACIÓN
# ---------------------------------------------------------

app = Flask(__name__)

# Permite la comunicación desde otros orígenes.
CORS(app)


# ---------------------------------------------------------
# ENDPOINT PRINCIPAL
# ---------------------------------------------------------

@app.route("/", methods=["GET"])
def inicio():

    return jsonify({
        "nombre": "Sistema de Distribución de Fondos Ley Caldera",
        "estado": "activo",
        "tipo": "API REST",
        "tecnologia": "Python Flask"
    }), 200


# ---------------------------------------------------------
# ENDPOINT PARA VERIFICAR EL FUNCIONAMIENTO
# ---------------------------------------------------------

@app.route("/api/health", methods=["GET"])
def verificar_estado():
    return jsonify({
        "estado": "correcto",
        "mensaje": "La API está funcionando"
    }), 200


