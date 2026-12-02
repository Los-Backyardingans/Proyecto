"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: validaciones.py
Professor....: Jorge Ruiz (york)
Student......: Ivannia Arrieta Porras
================================================================================================"""
#Este archivo valida los datos del plan de inversión antes de guardarlos (sin tocar archivos ni la base de datos
# directamente), asegurando que sea el formulario correcto del año siguiente, que esté completo,que los cálculos cuadren
# y que se haya entregado a tiempo;sitodo está bien devuelve True y si hay errores lanza un ValueError para
#  frenar el registro.

from datetime import datetime

TITULO_PLAN = 'Solicitud de Fondos para proyectos de Inversión'
TOLERANCIA = 0.01


#========================================
# Plan validation
#========================================
#Verifica el plan leído desde el archivo Excel.
def valida_plan(plan, anio=None):
    errores = []

   # Comprueba el título; si no es el plano, los demás elementos se encuentran en otras ubicaciones.
    if plan['titulo'].lower() != TITULO_PLAN.lower():
        raise ValueError('El archivo no es el formulario "{0}" (¿es otro documento, por ejemplo un '
                         'informe de liquidación?)'.format(TITULO_PLAN))

    # Se comprueba el encabezado
    if plan['codigo'] == '':
        errores.append('Falta el código asignado')
    if plan['institucion'] == '':
        errores.append('Falta la institución')
    if plan['encargada'] == '':
        errores.append('Falta la encargada')
    if plan['periodo'] == '':
        errores.append('Falta el periodo')
    elif plan['anio'] is None:
        errores.append('El periodo "{0}" no es válido, debe ser como 2022 - 2023'.format(plan['periodo']))


    if len(errores) > 0:
        raise ValueError('; '.join(errores))
    return True