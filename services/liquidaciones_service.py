"""
================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: liquidaciones_service.py
Professor....: Jorge Ruiz (york)
Student......: John Abarca Barquero
================================================================================================
"""

import os

# Se usan las mismas funciones que leen los planes de inversión (.csv o .xlsx)
from services.excel_service import abre_hoja, texto, numero, anho_del_periodo

TITULO_LIQUIDACION = 'Informe de liquidación de fondos municipales otorgados'

# Posiciones en la plantilla, se cuenta desde cero (fila 1 del Excel = 0)
FIL_TITULO = 1
FIL_CODIGO = 4
FIL_INSTITUCION = 5
FIL_ENCARGADA = 6
FIL_PERIODO = 7
FIL_MONTO = 8
FIL_DETALLE = 16

COL_ROTULO = 0
COL_DATO = 1
COL_PROVEEDOR = 6
COL_FACTURA = 7
COL_REQUERIDO = 8
COL_ASIGNADO = 9
COL_FALTANTE = 10


# Borra el archivo temporal
def borra_archivo(ruta):
    try:
        if os.path.isfile(ruta):
            os.remove(ruta)
    except PermissionError as excp:
        print(excp)


# Recibe el archivo enviado a la ruta (.csv o .xlsx), lo guarda en la carpeta temp,
# lo lee igual que los planes de inversión y borra el archivo temporal.
def leer_liquidacion(archivo):
    os.makedirs('temp', exist_ok=True)
    ruta = os.getcwd() + '/temp/liquidacion_' + os.path.basename(archivo.filename)
    archivo.save(ruta)

    try:
        hoja = abre_hoja(ruta)
    finally:
        borra_archivo(ruta)

    # Comprueba que el documento corresponda a una liquidación.
    if texto(hoja, FIL_TITULO, COL_ROTULO) != TITULO_LIQUIDACION:
        raise ValueError('El archivo no corresponde a una liquidación.')

    # Extrae los datos generales de identificación.
    codigo = texto(hoja, FIL_CODIGO, COL_DATO)
    institucion = texto(hoja, FIL_INSTITUCION, COL_DATO)
    encargada = texto(hoja, FIL_ENCARGADA, COL_DATO)
    periodo = texto(hoja, FIL_PERIODO, COL_DATO)

    # Comprueba que los datos principales estén completos.
    if not codigo or not institucion or not encargada:
        raise ValueError('Faltan datos de identificación en el Excel.')

    # Obtiene el año del presupuesto que se liquida (año final del periodo).
    try:
        anio = anho_del_periodo(periodo)
    except ValueError:
        raise ValueError('El periodo del Excel no es válido.')

    # Crea el diccionario con la información general de la liquidación.
    liquidacion = {
        'codigo': codigo,
        'institucion': institucion,
        'encargada': encargada,
        'periodo': periodo,
        'anio': anio,
        'monto_asignado': numero(hoja, FIL_MONTO, COL_DATO),
        'detalle': [],
        'total_requerido': 0.0,
        'total_asignado': 0.0,
        'total_faltante': 0.0
    }

    # Recorre las filas para obtener los detalles de la liquidación.
    for fila in range(FIL_DETALLE, len(hoja)):

        # Detiene la lectura cuando encuentra la fila de totales.
        es_total = False
        for columna in range(COL_FALTANTE + 1):
            if texto(hoja, fila, columna).lower() == 'totales':
                es_total = True
        if es_total:
            break

        # Obtiene el nombre del detalle y omite las filas vacías.
        detalle = texto(hoja, fila, COL_ROTULO)
        if detalle == '':
            continue

        # Obtiene los montos requeridos, asignados y faltantes.
        requerido = numero(hoja, fila, COL_REQUERIDO)
        asignado = numero(hoja, fila, COL_ASIGNADO)
        faltante = numero(hoja, fila, COL_FALTANTE)

        # Organiza los datos de cada detalle en un diccionario.
        registro = {
            'detalle': detalle,
            'proveedor': texto(hoja, fila, COL_PROVEEDOR),
            'factura': texto(hoja, fila, COL_FACTURA),
            'requerido': requerido,
            'asignado': asignado,
            'faltante': faltante
        }

        # Agrega el registro a la lista de detalles.
        liquidacion['detalle'].append(registro)

        # Acumula los totales de los montos de cada detalle.
        liquidacion['total_requerido'] += requerido or 0
        liquidacion['total_asignado'] += asignado or 0
        liquidacion['total_faltante'] += faltante or 0

    # Comprueba que el archivo tenga al menos un detalle registrado.
    if not liquidacion['detalle']:
        raise ValueError('El Excel no contiene detalles de liquidación.')

    # Devuelve el diccionario con toda la información extraída.
    return liquidacion


# Valida los montos y calcula el resumen económico de la liquidación.
def calcular_resumen(liquidacion, tipo, monto_otorgado, monto_aplicado):

    # Convierte los montos recibidos a números decimales.
    monto_otorgado = float(monto_otorgado)
    monto_aplicado = float(monto_aplicado)

    # Comprueba que los montos no sean negativos.
    if monto_otorgado < 0 or monto_aplicado < 0:
        raise ValueError('Los montos no pueden ser negativos.')

    # Comprueba que el monto aplicado no supere el monto otorgado.
    if monto_aplicado > monto_otorgado:
        raise ValueError('El monto aplicado no puede superar el monto otorgado.')

    # Devuelve un diccionario con el resumen de los montos de la liquidación.
    return {
        'tipo_beneficiario': tipo,
        'institucion': liquidacion.get('institucion', ''),
        'monto_solicitado': liquidacion.get('total_requerido', 0),
        'monto_otorgado': monto_otorgado,
        'monto_aplicado': monto_aplicado,
        'monto_sin_usar': monto_otorgado - monto_aplicado
    }