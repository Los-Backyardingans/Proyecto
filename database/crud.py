"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: crud.py
Professor....: Jorge Ruiz (york)
Student......: Sharon Olivares Castro
================================================================================================"""


import datetime
from database.conexion import db, COLECCION
from database import modelos
from database.modelos import a_fecha, fecha_a_str, id_registro

# ------------------------------------------------------------------------------------------
# Utilidades
# ------------------------------------------------------------------------------------------
def a_fecha(valor):
    #Convierte 'dd/mm/aaaa' o 'aaaa-mm-dd' a datetime (mongoDB guarda datetime, no date)"""
    if valor is None or isinstance(valor, datetime.datetime):
        return valor
    if isinstance(valor, datetime.date):
        return datetime.datetime(valor.year, valor.month, valor.day)
    for formato in ('%d/%m/%Y', '%Y-%m-%d'):
        try:
            return datetime.datetime.strptime(valor, formato)
        except ValueError:
            pass
    raise ValueError('Fecha inválida: {0}'.format(valor))


def fecha_a_str(valor):
    return valor.strftime('%d/%m/%Y') if valor else ''


def id_registro(anio, tipo, beneficiario):

    return '{0}-{1}-{2}'.format(anio, tipo, beneficiario)


def _error(e):
    print("Error: {0} {1}".format(type(e), e))
