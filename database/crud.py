"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: crud.py
Professor....: Jorge Ruiz (york)
Student......: Sharon Olivares Castro
================================================================================================"""


import datetime
from database.conexion import db, COLECCION
from database import modelos
from database.modelos import a_fecha, fecha_a_str, id_registro

# ------------------------------------------------------------------------------------------
# Utilidades
# ------------------------------------------------------------------------------------------
def a_fecha(valor):
    #Convierte 'dd/mm/aaaa' o 'aaaa-mm-dd' a datetime (mongoDB guarda datetime, no date)"""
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


def _error(e):
    print("Error: {0} {1}".format(type(e), e))


# ------------------------------------------------------------------------------------------
# BENEFICIARIOS: tipo = 'junta' | 'institucion' | 'hogar'
# ------------------------------------------------------------------------------------------

def inserta_beneficiario(tipo, datos):
    try:
        doc = dict(datos)
        doc['personeria_vence'] = a_fecha(doc['personeria_vence'])
        doc.setdefault('activo', True)
        if tipo == 'hogar' and not 1 <= int(doc['puntos']) <= 5:
            raise ValueError('Los puntos deben estar entre 1 y 5')
        db[COLECCION[tipo]].insert_one(doc)
        return True
    except Exception as e:
        _error(e)
        return False


def lee_beneficiario(tipo, id_):
    try:
        return db[COLECCION[tipo]].find_one({'_id': id_})
    except Exception as e:
        _error(e)
        return None


def lista_beneficiarios(tipo, solo_activos=True):
    try:
        filtro = {'activo': True} if solo_activos else {}
        return list(db[COLECCION[tipo]].find(filtro).sort('nombre', 1))
    except Exception as e:
        _error(e)
        return []

def actualiza_beneficiario(tipo, id_, cambios):
    try:
        cambios = dict(cambios)
        if 'personeria_vence' in cambios:
            cambios['personeria_vence'] = a_fecha(cambios['personeria_vence'])
        if 'puntos' in cambios and not 1 <= int(cambios['puntos']) <= 5:
            raise ValueError('Los puntos deben estar entre 1 y 5')
        r = db[COLECCION[tipo]].update_one({'_id': id_}, {'$set': cambios})
        return r.matched_count > 0
    except Exception as e:
        _error(e)
        return False

def elimina_beneficiario(tipo, id_):
    try:
        r = db[COLECCION[tipo]].delete_one({'_id': id_})
        return r.deleted_count > 0
    except Exception as e:
        _error(e)
        return False

def pone_cantidad_anual(tipo, id_, anio, cantidad):
    #Matrícula por año (junta) o personas atendidas por año (hogar)
    try:
        campo = 'matriculas' if tipo == 'junta' else 'atendidos'
        db[COLECCION[tipo]].update_one({'_id': id_}, {'$pull': {campo: {'anio': int(anio)}}})
        r = db[COLECCION[tipo]].update_one(
            {'_id': id_}, {'$push': {campo: {'anio': int(anio), 'cantidad': int(cantidad)}}})
        return r.matched_count > 0
    except Exception as e:
        _error(e)
        return False


def total_cantidad_anual(tipo, anio):
    #Total de alumnos matriculados (junta) o personas atendidas (hogar) en un año.
    #Sirve para calcular el promedio por estudiante / por persona.
    try:
        campo = 'matriculas' if tipo == 'junta' else 'atendidos'
        docus = db[COLECCION[tipo]].aggregate([
            {'$match': {'activo': True}},
            {'$unwind': '$' + campo},
            {'$match': {campo + '.anio': int(anio)}},
            {'$group': {'_id': None, 'total': {'$sum': '$' + campo + '.cantidad'}}}
        ])
        for collect in docus:
            return collect['total']
        return 0
    except Exception as e:
        _error(e)
        return 0


# ------------------------------------------------------------------------------------------
# PARÁMETROS DEL SISTEMA: _id = clave
# ------------------------------------------------------------------------------------------
def lee_parametro(clave, defecto=None):
    try:
        docu = db.parametros.find_one({'_id': clave})
        return docu['valor'] if docu else defecto
    except Exception as e:
        _error(e)
        return defecto


def guarda_parametro(clave, valor, descripcion=None):
    try:
        cambios = {'valor': valor}
        if descripcion:
            cambios['descripcion'] = descripcion
        db.parametros.update_one({'_id': clave}, {'$set': cambios}, upsert=True)
        return True
    except Exception as e:
        _error(e)
        return False


def lista_parametros():
    try:
        return list(db.parametros.find().sort('_id', 1))
    except Exception as e:
        _error(e)
        return []


def elimina_parametro(clave):
    try:
        return db.parametros.delete_one({'_id': clave}).deleted_count > 0
    except Exception as e:
        _error(e)
        return False


# ------------------------------------------------------------------------------------------
# BENEFICIO LEY CALDERA POR AÑO: _id = año
# ------------------------------------------------------------------------------------------
def guarda_beneficio(anio, monto, observaciones=''):
    try:
        db.beneficio.update_one({'_id': int(anio)},
                                {'$set': {'monto': float(monto), 'observaciones': observaciones}},
                                upsert=True)
        return True
    except Exception as e:
        _error(e)
        return False


def lee_beneficio(anio):
    try:
        return db.beneficio.find_one({'_id': int(anio)})
    except Exception as e:
        _error(e)
        return None


def lista_beneficios():
    try:
        return list(db.beneficio.find().sort('_id', -1))
    except Exception as e:
        _error(e)
        return []


def elimina_beneficio(anio):
    try:
        return db.beneficio.delete_one({'_id': int(anio)}).deleted_count > 0
    except Exception as e:
        _error(e)
        return False


# ------------------------------------------------------------------------------------------
# PLANES DE INVERSIÓN: anio = año del presupuesto (el año siguiente a la entrega)
# ------------------------------------------------------------------------------------------
def guarda_plan(anio, tipo, beneficiario, fecha_entrega, monto_solicitado, detalle=None):
    """Inserta o reemplaza el plan de un beneficiario (para la carga desde Excel)"""
    try:
        docu = {'_id': id_registro(anio, tipo, beneficiario),
                'anio': int(anio),
                'tipo': tipo,
                'beneficiario': beneficiario,
                'fecha_entrega': a_fecha(fecha_entrega),
                'monto_solicitado': float(monto_solicitado),
                'detalle': detalle or []}
        db.planes.replace_one({'_id': docu['_id']}, docu, upsert=True)
        return True
    except Exception as e:
        _error(e)
        return False


def lee_plan(anio, tipo, beneficiario):
    try:
        return db.planes.find_one({'_id': id_registro(anio, tipo, beneficiario)})
    except Exception as e:
        _error(e)
        return None


def lista_planes(anio, tipo=None):
    try:
        filtro = {'anio': int(anio)}
        if tipo:
            filtro['tipo'] = tipo
        return list(db.planes.find(filtro))
    except Exception as e:
        _error(e)
        return []


def elimina_plan(anio, tipo, beneficiario):
    try:
        return db.planes.delete_one({'_id': id_registro(anio, tipo, beneficiario)}).deleted_count > 0
    except Exception as e:
        _error(e)
        return False


# ------------------------------------------------------------------------------------------
# INFORMES DE LIQUIDACIÓN: anio = año liquidado (el año anterior a la entrega)
# ------------------------------------------------------------------------------------------
def guarda_liquidacion(anio, tipo, beneficiario, fecha_entrega, monto_aplicado, detalle=None):
    try:
        docu = {'_id': id_registro(anio, tipo, beneficiario),
                'anio': int(anio),
                'tipo': tipo,
                'beneficiario': beneficiario,
                'fecha_entrega': a_fecha(fecha_entrega),
                'monto_aplicado': float(monto_aplicado),
                'detalle': detalle or []}
        db.liquidaciones.replace_one({'_id': docu['_id']}, docu, upsert=True)
        return True
    except Exception as e:
        _error(e)
        return False


def lee_liquidacion(anio, tipo, beneficiario):
    try:
        return db.liquidaciones.find_one({'_id': id_registro(anio, tipo, beneficiario)})
    except Exception as e:
        _error(e)
        return None


def lista_liquidaciones(anio, tipo=None):
    try:
        filtro = {'anio': int(anio)}
        if tipo:
            filtro['tipo'] = tipo
        return list(db.liquidaciones.find(filtro))
    except Exception as e:
        _error(e)
        return []


def elimina_liquidacion(anio, tipo, beneficiario):
    try:
        return db.liquidaciones.delete_one({'_id': id_registro(anio, tipo, beneficiario)}).deleted_count > 0
    except Exception as e:
        _error(e)
        return False


# ------------------------------------------------------------------------------------------
# DISTRIBUCIÓN DE FONDOS: resultado del proceso. _id igual que planes y liquidaciones
# ------------------------------------------------------------------------------------------
def guarda_distribucion(anio, resultados):
    """Reemplaza la distribución de un año.
       resultados = lista de diccionarios con:
         tipo, beneficiario, monto_solicitado, monto_otorgado,
         estado ('aprobado' o 'rechazado'), motivo (por qué se rechazó)"""
    try:
        docus = []
        for r in resultados:
            docus.append({'_id': id_registro(anio, r['tipo'], r['beneficiario']),
                          'anio': int(anio),
                          'tipo': r['tipo'],
                          'beneficiario': r['beneficiario'],
                          'monto_solicitado': float(r.get('monto_solicitado', 0)),
                          'monto_otorgado': float(r.get('monto_otorgado', 0)),
                          'estado': r['estado'],
                          'motivo': r.get('motivo', '')})
        db.distribucion.delete_many({'anio': int(anio)})
        if docus:
            db.distribucion.insert_many(docus)
        return True
    except Exception as e:
        _error(e)
        return False


def lista_distribucion(anio, tipo=None, estado=None):
    try:
        filtro = {'anio': int(anio)}
        if tipo:
            filtro['tipo'] = tipo
        if estado:
            filtro['estado'] = estado
        return list(db.distribucion.find(filtro))
    except Exception as e:
        _error(e)
        return []


def elimina_distribucion(anio):
    try:
        return db.distribucion.delete_many({'anio': int(anio)}).deleted_count
    except Exception as e:
        _error(e)
        return 0
