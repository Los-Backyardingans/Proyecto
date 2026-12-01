"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: modelos.py
Professor....: Jorge Ruiz (york)
Student......: Sharon
================================================================================================"""


import datetime

# Valores permitidos
TIPOS = ['junta', 'institucion', 'hogar']
ATENCION = ['temporal', 'permanente', 'ambas']
POBLACION = ['ancianos', 'infantes']
ESTADOS = ['aprobado', 'rechazado']


# ------------------------------------------------------------------------------------------
# Utilidades de fechas e identificadores
# ------------------------------------------------------------------------------------------
def a_fecha(valor):
    #Convierte 'dd/mm/aaaa' o 'aaaa-mm-dd' a datetime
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

