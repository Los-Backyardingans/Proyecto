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

    if os.path.splitext(ruta)[1].lower() != '.xlsx':
        raise ValueError('El archivo debe ser un Excel con extensión .xlsx')

    try:
        libro = xlrd.open_workbook(ruta)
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

