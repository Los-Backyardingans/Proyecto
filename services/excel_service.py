"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: excel_service.py
Professor....: Jorge Ruiz (york)
Student......: Ivannia Arrieta Porras
================================================================================================"""
# Este archivo es un servicio de solo lectura encargado exclusivamente de extraer los datos del
# "Solicitud de Fondos para proyectos de Inversión" (Ley Caldera 8461, Municipalidad de Puntarenas)
# y devolverlos en un diccionario mediante lectura_plan().
# Lee archivos .csv y archivos de Excel .xlsx

#librerias
import os
import xlrd

# Se define las posiciones en la plantilla. Se comienza a contar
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

# Extensiones permitidas
EXTENSIONES = ['.csv', '.xlsx']

# Codificaciones con las que Excel guarda los .csv, Se usa en lee_csv() para que las tildes y la ñ se lean bien.
# utf-8-sig = "CSV UTF-8", cp1252 = "CSV (delimitado por comas)", cp850 = "CSV (MS-DOS)"
CODIFICACIONES = ['utf-8-sig', 'cp1252', 'cp850']

#==========================================================
#Funciones genericas para abrir el archivo y leer las celdas
#==========================================================

# Lee un archivo .csv y devuelve sus filas como una lista de listas.
# Cada línea se separa por punto y coma
def lee_csv(ruta):
    lineas = []

    # Se prueba cada codificación hasta que las tildes se lean bien
    # (todas las plantillas tienen la palabra "Código")
    for codificacion in CODIFICACIONES:
        try:
            archivo = open(ruta, mode='r', encoding=codificacion)
            lineas = archivo.readlines()
            archivo.close()
        except UnicodeDecodeError:  #con esta tabla da error, se prueba la siguiente
            continue

        if 'ó' in ''.join(lineas):
            break                   # las tildes salieron bien, se queda con esta

    filas = []
    for linea in lineas:
        celdas = linea.rstrip('\r\n').split(';')
        fila = []
        for celda in celdas:
            fila.append(celda.strip())
        filas.append(fila)

    return filas


# Lee la primera hoja de un Excel con xlrd (como en class_03_06.py) y devuelve
# sus filas como una lista de listas, igual que lee_csv.
def lee_excel(ruta):
    # Se lee toodo el archivo a memoria para que no quede abierto
    archivo = open(ruta, 'rb')
    contenido = archivo.read()
    archivo.close()

    libro = xlrd.open_workbook(file_contents=contenido)
    hoja = libro.sheet_by_index(0)

    filas = []
    for fil in range(hoja.nrows):
        fila = []
        for col in range(hoja.ncols):
            fila.append(hoja.cell(fil, col).value)
        filas.append(fila)

    return filas


# Abre el archivo y devuelve sus filas. Lanza un ValueError si no es posible leerlo.
def abre_hoja(ruta):
    if not os.path.isfile(ruta):
        raise ValueError('El archivo no existe: {0}'.format(ruta))

    if os.path.splitext(ruta)[1].lower() not in EXTENSIONES:
        raise ValueError('El archivo debe tener extensión .csv o .xlsx')

    try:
        # Un archivo de Excel (.xlsx) es un zip y siempre empieza con las letras PK.
        # Así se lee bien aunque un Excel se haya guardado con extensión .csv
        archivo = open(ruta, 'rb')
        inicio = archivo.read(2)
        archivo.close()

        if inicio == b'PK':
            return lee_excel(ruta)
        return lee_csv(ruta)
    except Exception as excp:
        raise ValueError('No se pudo abrir el archivo: {0}'.format(excp))


#Devuelve el valor de la celda como texto, sin espacios al principio ni al final.
def texto(hoja, fil, col):
    try:
        valor = hoja[fil][col]
    except IndexError:
        return ''

    if isinstance(valor, float) and valor == int(valor):
        valor = int(valor)

    return str(valor).strip()


#Convierte un texto como "1 678 500,00" o "7299000" en número.
# En los .csv de Excel en español la coma es el decimal y el espacio separa los miles.
def a_numero(valor):
    valor = valor.replace(' ', '').replace('\xa0', '').replace('₡', '')
    if ',' in valor:
        valor = valor.replace('.', '').replace(',', '.')
    return float(valor)


#Devuelve el valor de la celda como número de punto flotante,
# o None si la celda está vacía o no es un número.
def numero(hoja, fil, col):
    try:
        valor = hoja[fil][col]
    except IndexError:
        return None

    # Excel ya lo trae como número
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return float(valor)

    # El .csv lo trae como texto
    if isinstance(valor, str) and valor.strip() != '':
        try:
            return a_numero(valor)
        except ValueError:
            return None
    return None

#Funcion para agregar el calculo del año del presupuesto.
# Acepta "2026 - 2027" (devuelve 2027) o solo el año del presupuesto "2027"
def anho_del_periodo(periodo):
    # Algunos archivos traen guion largo (–) en lugar de guion normal
    periodo = str(periodo).replace('–', '-').strip()

    # Si solo viene un año, ese es el año del presupuesto
    if periodo.isdigit():
        return int(periodo)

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

    if len(hoja) < FIL_DETALLE + 1:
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
    while fil < len(hoja):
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

#Para poder probar el lector con los planes de inversión de la carpeta Excel del proyecto
if __name__ == '__main__':
    carpeta = os.path.dirname(os.path.abspath(__file__)) + '/../Excel'
    for archivo in sorted(os.listdir(carpeta)):
        nombre, extension = os.path.splitext(archivo)

        # Solo los planes (el nombre empieza con "Plan") y se ignoran los temporales de Excel (~$)
        if extension.lower() in EXTENSIONES and nombre.lower().startswith('plan'):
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