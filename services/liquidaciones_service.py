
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

from openpyxl import load_workbook


# Convierte un valor a número decimal. Si está vacío o no es válido, devuelve None.
def numero(valor):
    if valor is None or valor == '':
        return None

    try:
        return float(valor)
    except (ValueError, TypeError):
        return None


# Lee el archivo Excel y extrae la información de la liquidación.
def leer_liquidacion(archivo):

    # Regresa el archivo al inicio para poder leerlo correctamente.
    if hasattr(archivo, 'seek'):
        archivo.seek(0)

    # Abre el Excel y selecciona la hoja activa.
    libro = load_workbook(archivo, data_only=True)
    hoja = libro.active

    try:
        # Comprueba que el documento corresponda a una liquidación.
        titulo = str(hoja['A2'].value or '').strip()

        if titulo != 'Informe de liquidación de fondos municipales otorgados':
            raise ValueError('El archivo no corresponde a una liquidación.')

        # Extrae los datos generales de identificación.
        codigo = str(hoja['B5'].value or '').strip()
        institucion = str(hoja['B6'].value or '').strip()
        encargada = str(hoja['B7'].value or '').strip()
        periodo = str(hoja['B8'].value or '').strip()

        # Comprueba que los datos principales estén completos.
        if not codigo or not institucion or not encargada:
            raise ValueError('Faltan datos de identificación en el Excel.')

        # Obtiene el año final del periodo indicado en el Excel.
        try:
            inicio, fin = periodo.split('-')
            anio = int(fin.strip())
        except (ValueError, AttributeError):
            raise ValueError('El periodo del Excel no es válido.')

        # Crea el diccionario con la información general de la liquidación.
        liquidacion = {
            'codigo': codigo,
            'institucion': institucion,
            'encargada': encargada,
            'periodo': periodo,
            'anio': anio,
            'monto_asignado': numero(hoja['B9'].value),
            'detalle': [],
            'total_requerido': 0.0,
            'total_asignado': 0.0,
            'total_faltante': 0.0
        }

        # Recorre las filas del Excel para obtener los detalles de la liquidación.
        for fila in range(17, hoja.max_row + 1):
            valores = [
                hoja.cell(fila, columna).value
                for columna in range(1, 12)
            ]

            # Detiene la lectura cuando encuentra la fila de totales.
            if any(
                str(valor or '').strip().lower() == 'totales'
                for valor in valores
            ):
                break

            # Obtiene el nombre del detalle y omite las filas vacías.
            detalle = hoja.cell(fila, 1).value

            if detalle is None or str(detalle).strip() == '':
                continue

            # Obtiene los montos requeridos, asignados y faltantes.
            requerido = numero(hoja.cell(fila, 9).value)
            asignado = numero(hoja.cell(fila, 10).value)
            faltante = numero(hoja.cell(fila, 11).value)

            # Organiza los datos de cada detalle en un diccionario.
            registro = {
                'detalle': str(detalle).strip(),
                'proveedor': hoja.cell(fila, 7).value,
                'factura': hoja.cell(fila, 8).value,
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

        # Comprueba que el Excel tenga al menos un detalle registrado.
        if not liquidacion['detalle']:
            raise ValueError('El Excel no contiene detalles de liquidación.')

        # Devuelve el diccionario con toda la información extraída.
        return liquidacion

    # Cierra el archivo Excel al finalizar el proceso, incluso si ocurre un error.
    finally:
        libro.close()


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
