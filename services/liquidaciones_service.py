
from openpyxl import load_workbook


def numero(valor):
    if valor is None or valor == '':
        return None

    try:
        return float(valor)
    except (ValueError, TypeError):
        return None


def leer_liquidacion(archivo):

    if hasattr(archivo, 'seek'):
        archivo.seek(0)

    libro = load_workbook(archivo, data_only=True)
    hoja = libro.active

    try:
        titulo = str(hoja['A2'].value or '').strip()

        if titulo != 'Informe de liquidación de fondos municipales otorgados':
            raise ValueError('El archivo no corresponde a una liquidación.')

        codigo = str(hoja['B5'].value or '').strip()
        institucion = str(hoja['B6'].value or '').strip()
        encargada = str(hoja['B7'].value or '').strip()
        periodo = str(hoja['B8'].value or '').strip()

        if not codigo or not institucion or not encargada:
            raise ValueError('Faltan datos de identificación en el Excel.')

        try:
            inicio, fin = periodo.split('-')
            anio = int(fin.strip())
        except (ValueError, AttributeError):
            raise ValueError('El periodo del Excel no es válido.')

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

        for fila in range(17, hoja.max_row + 1):
            valores = [
                hoja.cell(fila, columna).value
                for columna in range(1, 12)
            ]

            if any(
                str(valor or '').strip().lower() == 'totales'
                for valor in valores
            ):
                break

            detalle = hoja.cell(fila, 1).value

            if detalle is None or str(detalle).strip() == '':
                continue

            requerido = numero(hoja.cell(fila, 9).value)
            asignado = numero(hoja.cell(fila, 10).value)
            faltante = numero(hoja.cell(fila, 11).value)

            registro = {
                'detalle': str(detalle).strip(),
                'proveedor': hoja.cell(fila, 7).value,
                'factura': hoja.cell(fila, 8).value,
                'requerido': requerido,
                'asignado': asignado,
                'faltante': faltante
            }

            liquidacion['detalle'].append(registro)

            liquidacion['total_requerido'] += requerido or 0
            liquidacion['total_asignado'] += asignado or 0
            liquidacion['total_faltante'] += faltante or 0

        if not liquidacion['detalle']:
            raise ValueError('El Excel no contiene detalles de liquidación.')

        return liquidacion

    finally:
        libro.close()


def calcular_resumen(liquidacion, tipo, monto_otorgado, monto_aplicado):

    monto_otorgado = float(monto_otorgado)
    monto_aplicado = float(monto_aplicado)

    if monto_otorgado < 0 or monto_aplicado < 0:
        raise ValueError('Los montos no pueden ser negativos.')

    if monto_aplicado > monto_otorgado:
        raise ValueError('El monto aplicado no puede superar el monto otorgado.')

    return {
        'tipo_beneficiario': tipo,
        'institucion': liquidacion.get('institucion', ''),
        'monto_solicitado': liquidacion.get('total_requerido', 0),
        'monto_otorgado': monto_otorgado,
        'monto_aplicado': monto_aplicado,
        'monto_sin_usar': monto_otorgado - monto_aplicado
    }
