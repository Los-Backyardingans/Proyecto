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
        errores.append('El periodo "{0}" no es válido, debe ser como 2022 - 2023 o 2023'.format(plan['periodo']))

    # Se comprobar el año esperado
    if anio is not None and plan['anio'] is not None:
        if plan['anio'] != int(anio):
            errores.append('El plan es del año {0} y se esperaba el año {1}'.format(plan['anio'], anio))

    # Se revisa cada línea del detalle
    if len(plan['detalle']) == 0:
        errores.append('El plan no tiene líneas de detalle')

    numero = 0
    for linea in plan['detalle']:
        numero = numero + 1
        pref = 'Línea {0}'.format(numero)

        if linea['detalle'] == '':
            errores.append('{0}: falta el detalle'.format(pref))
        if linea['proveedor'] == '':
            errores.append('{0}: falta el proveedor'.format(pref))
        if linea['proforma'] == '':
            errores.append('{0}: falta la proforma'.format(pref))

        cantidad = linea['cantidad']
        precio = linea['precio_unitario']
        subtotal = linea['subtotal']

        if cantidad is None or cantidad <= 0:
            errores.append('{0}: la cantidad debe ser un número mayor que cero'.format(pref))
        if precio is None or precio <= 0:
            errores.append('{0}: el precio debe ser un número mayor que cero'.format(pref))

        if subtotal is None:
            errores.append('{0}: el subtotal no es un número'.format(pref))
        elif cantidad is not None and precio is not None:
            if abs(subtotal - cantidad * precio) > TOLERANCIA:
                errores.append('{0}: el subtotal {1:,.2f} no coincide con cantidad x precio {2:,.2f}'
                               .format(pref, subtotal, cantidad * precio))
    # Se revisa el total
    if plan['total_excel'] is None:
        errores.append('No se encontró el total de la inversión')
    elif abs(plan['total_excel'] - plan['total_calculado']) > TOLERANCIA:
        errores.append('El total del Excel {0:,.2f} no coincide con la suma de las líneas {1:,.2f}'
                       .format(plan['total_excel'], plan['total_calculado']))
    elif plan['total_excel'] <= 0:
        errores.append('El total de la inversión debe ser mayor que cero')

    if len(errores) > 0:
        raise ValueError('; '.join(errores))
    return True

#========================================================================
#Las comprobaciones que requieren datos de la base de datos los obtienen a través de la ruta (crud.py).
#========================================================================
def valida_beneficiario_existe(beneficiario):
    #"beneficiario" es el resultado de "crud.lee_beneficiario"; es "None" si no existe.
    if not beneficiario:
        raise ValueError('El beneficiario no está registrado')
    return True


def valida_duplicado(plan_existente):
    #plan_existente es el resultado de crud.lee_plan; es None si no existe ninguno.
    #guarda_plan realiza un reemplazo sin previo aviso, por lo que la ruta debe invocar esto primero.
    if plan_existente:
        raise ValueError('Ya existe un plan de inversión de este beneficiario para ese año')
    return True

#========================================================================
# Se asegura que sin importar si el Excel o el usuario envían la fecha como texto o
# como fecha de sistema, el programa siempre trabaje con el mismo tipo de dato.
#========================================================================
def a_fecha(valor):
    #Devuelve una fecha a partir de un objeto date, datetime o de un texto con formato 'dd/mm/aaaa' o 'aaaa-mm-dd'
    if isinstance(valor, datetime):
        return valor.date()
    if hasattr(valor, 'year'):
        return valor

    for formato in ('%d/%m/%Y', '%Y-%m-%d'):
        try:
            return datetime.strptime(str(valor).strip(), formato).date()
        except ValueError:
            pass
    raise ValueError('Fecha no válida: {0}'.format(valor))


def plan_a_tiempo(fecha_entrega, fecha_inicio, fecha_limite):
    #Verdadero si la fecha de entrega se encuentra entre las fechas de apertura y cierre de los planes
    entrega = a_fecha(fecha_entrega)
    return a_fecha(fecha_inicio) <= entrega <= a_fecha(fecha_limite)


def motivo_rechazo(fecha_entrega, fecha_inicio, fecha_limite):
    #Es el texto para la distribución cuando el plan llega con retraso; '' si llega a tiempo»
    if plan_a_tiempo(fecha_entrega, fecha_inicio, fecha_limite):
        return ''
    return 'Plan entregado el {0}, fuera del plazo {1} - {2}'.format(
        a_fecha(fecha_entrega).strftime('%d/%m/%Y'),
        a_fecha(fecha_inicio).strftime('%d/%m/%Y'),
        a_fecha(fecha_limite).strftime('%d/%m/%Y'))


#========================================================================
#Prueba: python validaciones.py
#========================================================================
if __name__ == '__main__':
    import os
    from excel_service import lectura_plan

    # Carpeta Excel del proyecto, sin importar desde dónde se ejecute el script
    carpeta = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Excel')
    for nombre in os.listdir(carpeta):
        if not nombre.lower().endswith(('.csv', '.xlsx')) or nombre.startswith('~$'):
            continue
        print('==', nombre)
        try:
            valida_plan(lectura_plan(carpeta + '/' + nombre))
            print('   OK, el plan es válido')
        except ValueError as excp:
            for mensaje in str(excp).split('; '):
                print('   ERROR:', mensaje)

    print(motivo_rechazo('05/11/2026', '01/03/2026', '31/10/2026'))