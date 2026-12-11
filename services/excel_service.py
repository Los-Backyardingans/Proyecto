"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: excel_service.py
Professor....: Jorge Ruiz (york)
Student......: Ivannia Arrieta Porras
================================================================================================"""
# Este archivo es un servicio de solo lectura encargado exclusivamente de extraer los datos del Excel
# "Solicitud de Fondos para proyectos de Inversión" (Ley Caldera 8461, Municipalidad de Puntarenas) y
# devolverlos en un diccionario mediante lectura_plan().


import os
import xlrd

# Se define las posiciones en la plantilla. xlrd comienza a contar
# las filas y columnas desde cero
FIL_TITULO = 1
FIL_CODIGO = 4
FIL_INSTITUCION = 5
FIL_ENCARGADA = 6
FIL_PERIODO = 7
FIL_DESCRIPCION = 9
FIL_ENCABEZADO = 13
FIL_DETALLE = 14

COL_ROTULO = 0
COL_DATO = 1
COL_DESCRIPCION = 2
COL_PROVEEDOR = 6
COL_PROFORMA = 7
COL_CANTIDAD = 8
COL_PRECIO = 9
COL_SUBTOTAL = 10

ROTULO_TOTAL = 'Total Inversión'

#==========================================================
#Funciones genericas para abrir el excel y leer las celdas
#==========================================================

#Abre el archivo de Excel y devuelve la primera hoja. Lanza un ValueError si no es posible leerlo.
def abre_hoja(ruta):
    if not os.path.isfile(ruta):
        raise ValueError('El archivo no existe: {0}'.format(ruta))


    if os.path.splitext(ruta)[1].lower() not in ('.xlsx', '.csv'):
         raise ValueError('El archivo debe ser un Excel con extensión .xlsx')

    try:
        # Se lee toodo el archivo a memoria para que no quede abierto
        with open(ruta, 'rb') as archivo:
            contenido = archivo.read()
        libro = xlrd.open_workbook(file_contents=contenido)
        return libro.sheet_by_index(0)
    except Exception as excp:
        raise ValueError('No se pudo abrir el archivo Excel: {0}'.format(excp))

#Devuelve el valor de la celda como texto, sin espacios al principio ni al final.
def texto(hoja, fil, col):
    try:
        valor = hoja.cell(fil, col).value
    except IndexError:
        return ''


    if isinstance(valor, float) and valor == int(valor):
        valor = int(valor)

    return str(valor).strip()

#Devuelve el valor de la celda como número de punto flotante,
# o None si la celda está vacía o no es un número.
def numero(hoja, fil, col):
    try:
        valor = hoja.cell(fil, col).value
    except IndexError:
        return None

    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return float(valor)
    return None

#Funcion para agregar el calculo del año del presupuesto
def anho_del_periodo(periodo):
    try:
        inicio, fin = periodo.split('-')
        inicio = int(inicio.strip())
        fin = int(fin.strip())
    except ValueError:
        raise ValueError('El periodo "{0}" no tiene el formato aaaa - aaaa'.format(periodo))

    if fin != inicio + 1:
        raise ValueError('El periodo "{0}" debe ser de años consecutivos'.format(periodo))

    return fin


def lectura_plan(ruta):
    hoja = abre_hoja(ruta)

    if hoja.nrows < FIL_DETALLE + 1:
        raise ValueError('El archivo no tiene la estructura de un plan de inversión')

    plan = {
        'titulo': texto(hoja, FIL_TITULO, COL_ROTULO),
        'codigo': texto(hoja, FIL_CODIGO, COL_DATO),
        'institucion': texto(hoja, FIL_INSTITUCION, COL_DATO),
        'encargada': texto(hoja, FIL_ENCARGADA, COL_DATO),
        'periodo': texto(hoja, FIL_PERIODO, COL_DATO),
        'anio': None,
        'descripcion': texto(hoja, FIL_DESCRIPCION, COL_DESCRIPCION),
        'detalle': [],
        'total_excel': None,
        'total_calculado': 0.0
    }

    try:
        plan['anio'] = anho_del_periodo(plan['periodo'])
    except ValueError:
        plan['anio'] = None

    fil = FIL_DETALLE
    while fil < hoja.nrows:
        if texto(hoja, fil, COL_CANTIDAD) == ROTULO_TOTAL:
            plan['total_excel'] = numero(hoja, fil, COL_SUBTOTAL)
            break

        nombre = texto(hoja, fil, COL_ROTULO)
        if nombre != '':
            cantidad = numero(hoja, fil, COL_CANTIDAD)
            precio = numero(hoja, fil, COL_PRECIO)

            plan['detalle'].append({
                'detalle': nombre,
                'proveedor': texto(hoja, fil, COL_PROVEEDOR),
                'proforma': texto(hoja, fil, COL_PROFORMA),
                'cantidad': cantidad,
                'precio_unitario': precio,
                'subtotal': numero(hoja, fil, COL_SUBTOTAL)
            })

            if cantidad is not None and precio is not None:
                plan['total_calculado'] += cantidad * precio
        fil += 1

    return plan

#Para poder probar el lector con todos los archivos de Excel de la carpeta pruebas
if __name__ == '__main__':
    carpeta = '../pruebas'
    for archivo in sorted(os.listdir(carpeta)):
        # Skip the temporal files that Excel creates when a file is open (start with ~$)
        if archivo.lower().endswith('.xlsx') and not archivo.startswith('~$'):
            print('=' * 60)
            print('Archivo......: {0}'.format(archivo))
            try:
                datos = lectura_plan(carpeta + '/' + archivo)
                print('Código.......: {0}'.format(datos['codigo']))
                print('Institución..: {0}'.format(datos['institucion']))
                print('Periodo......: {0} (año: {1})'.format(datos['periodo'], datos['anio']))
                print('Líneas.......: {0}'.format(len(datos['detalle'])))
                print('Total Excel..: {0}'.format(datos['total_excel']))
                print('Total calc...: {0}'.format(datos['total_calculado']))
            except ValueError as excp:
                print('Error: {0}'.format(excp))
