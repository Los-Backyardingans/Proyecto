"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: app.py
Professor....: Jorge Ruiz (york)
Student......: Jimena Cubero Serrano
================================================================================================"""

from flask import Flask, jsonify
from flask_cors import CORS

#importar las rutas
from routes.distribucion_routes import distribucion_bp

# ---------------------------------------------------------
# CREATION OF THE APPLICATION
# ---------------------------------------------------------

app = Flask(__name__)

# Permite la comunicación desde otros orígenes.
CORS(app)

# Registrar las rutas de distribución
app.register_blueprint(distribucion_bp)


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
# ENDPOINT TO VERIFY FUNCTIONALITY
# ---------------------------------------------------------

@app.route("/api/health", methods=["GET"])
def verificar_estado():
    return jsonify({
        "estado": "correcto",
        "mensaje": "La API está funcionando"
    }), 200


# ---------------------------------------------------------
# HANDLING 404 ERRORS
# ---------------------------------------------------------

@app.errorhandler(404)
def error_no_encontrado(error):

    return jsonify({
        "estado": "error",
        "codigo": 404,
        "mensaje": "Endpoint no encontrado"
    }), 404


# ---------------------------------------------------------
# SERVER STARTUP
# ---------------------------------------------------------

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
