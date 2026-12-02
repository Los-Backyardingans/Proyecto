"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: planes_routes.py
Professor....: Jorge Ruiz (york)
Student......:Ivannia Arrieta Porras
================================================================================================"""
#Se recibe el Excel del plan de inversión, valida los datos y los guarda en la base de datos (borrando el archivo temporal);
# rechaza la carga si el beneficiario no coincide o el plan ya existe, pero sí guarda los entregados fuera de plazo para rechazarlos después.

#librerias
import os
from datetime import date
from flask import Blueprint, request, jsonify

#llamado de archivos que estan dentro de la misma carpeta
from database import crud
from database.modelos import TIPOS, fecha_a_str
from routes import respuesta_error
from services.excel_service import lectura_plan
from services import validaciones


# =======================
# CREACIÓN DEL BLUEPRINT
# =======================
planes_bp = Blueprint("planes", __name__, url_prefix="/api/planes")

# Claves de los parámetros del plazo, son las mismas que se guarden en parámetros
PARAM_PLAN_INICIO = "plan_fecha_inicio"
PARAM_PLAN_LIMITE = "plan_fecha_limite"


# Borra el archivo temporal
def borra_archivo(ruta):

    if os.path.isfile(ruta):
        os.remove(ruta)