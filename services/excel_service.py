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

