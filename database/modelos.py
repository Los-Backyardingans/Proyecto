"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: modelos.py
Professor....: Jorge Ruiz (york)
Student......: Sharon
================================================================================================"""


import datetime

# Valores permitidos
TIPOS = ['junta', 'institucion', 'hogar']
ATENCION = ['temporal', 'permanente', 'ambas']
POBLACION = ['ancianos', 'infantes']
ESTADOS = ['aprobado', 'rechazado']


# ------------------------------------------------------------------------------------------
# Utilidades de fechas e identificadores
# ------------------------------------------------------------------------------------------
def a_fecha(valor):
    #Convierte 'dd/mm/aaaa' o 'aaaa-mm-dd' a datetime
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

# ------------------------------------------------------------------------------------------
# Modelos de beneficio, planes, liquidaciones y distribución
# ------------------------------------------------------------------------------------------
def modelo_beneficio(anio, monto, observaciones=''):
    #Dinero que INCOP entrega por año (Ley Caldera)
    return {'_id': int(anio), 'monto': float(monto), 'observaciones': observaciones}


def _valida_tipo(tipo):
    if tipo not in TIPOS:
        raise ValueError('Tipo de beneficiario inválido: {0}'.format(tipo))


def modelo_plan(anio, tipo, beneficiario, fecha_entrega, monto_solicitado, detalle=None):
    _valida_tipo(tipo)
    return {'_id': id_registro(anio, tipo, beneficiario),
            'anio': int(anio),
            'tipo': tipo,
            'beneficiario': beneficiario,
            'fecha_entrega': a_fecha(fecha_entrega),
            'monto_solicitado': float(monto_solicitado),
            'detalle': list(detalle or [])}


def modelo_liquidacion(anio, tipo, beneficiario, fecha_entrega, monto_aplicado, detalle=None):
    _valida_tipo(tipo)
    return {'_id': id_registro(anio, tipo, beneficiario),
            'anio': int(anio),
            'tipo': tipo,
            'beneficiario': beneficiario,
            'fecha_entrega': a_fecha(fecha_entrega),
            'monto_aplicado': float(monto_aplicado),
            'detalle': list(detalle or [])}


def modelo_distribucion(anio, tipo, beneficiario, monto_solicitado=0, monto_otorgado=0,
                        estado='aprobado', motivo=''):
    """Resultado del reparto. Si estado = 'rechazado', 'motivo' dice por qué"""
    _valida_tipo(tipo)
    if estado not in ESTADOS:
        raise ValueError('Estado inválido: {0}'.format(estado))
    return {'_id': id_registro(anio, tipo, beneficiario),
            'anio': int(anio),
            'tipo': tipo,
            'beneficiario': beneficiario,
            'monto_solicitado': float(monto_solicitado),
            'monto_otorgado': float(monto_otorgado),
            'estado': estado,
            'motivo': motivo}

# ------------------------------------------------------------------------------------------
# Piezas reutilizables
# ------------------------------------------------------------------------------------------
def modelo_persona(nombre, telefono='', correo=''):
    #Director, presidente o tesorero
    return {'nombre': nombre, 'telefono': telefono, 'correo': correo}


def modelo_cuenta(banco, numero):
    #Cuenta donde se deposita el dinero
    return {'banco': banco, 'numero': numero}


def modelo_cantidad_anual(anio, cantidad):
    #Matrícula de una junta o personas atendidas de un hogar, en un año"""
    return {'anio': int(anio), 'cantidad': int(cantidad)}


def _base(personeria, nombre, personeria_vence, distrito, ubicacion, telefonos, correos, cuenta):
    return {'_id': personeria,
            'nombre': nombre,
            'personeria_vence': personeria_vence,
            'distrito': distrito,
            'ubicacion': ubicacion,
            'telefonos': list(telefonos),
            'correos': list(correos),
            'cuenta': cuenta,
            'activo': True}

# ------------------------------------------------------------------------------------------
# Modelos de beneficiarios
# ------------------------------------------------------------------------------------------
def modelo_junta(personeria, nombre, personeria_vence, distrito, ubicacion,
                 telefonos, cuenta, director, correos=(), matriculas=None):
    docu = _base(personeria, nombre, personeria_vence, distrito, ubicacion, telefonos, correos, cuenta)
    docu['director'] = director
    docu['matriculas'] = list(matriculas or [])
    return docu


def modelo_institucion(personeria, nombre, personeria_vence, distrito, ubicacion,
                       telefonos, correos, cuenta, funciones, presidente, tesorero, codigo=None):
    docu = _base(personeria, nombre, personeria_vence, distrito, ubicacion, telefonos, correos, cuenta)
    docu['funciones'] = funciones
    docu['codigo'] = codigo
    docu['directiva'] = {'presidente': presidente, 'tesorero': tesorero}
    return docu


def modelo_hogar(personeria, nombre, personeria_vence, distrito, ubicacion,
                 telefonos, correos, cuenta, atencion, poblacion, puntos, horario,
                 presidente, tesorero, disponibilidad='', atendidos=None):
    docu = _base(personeria, nombre, personeria_vence, distrito, ubicacion, telefonos, correos, cuenta)
    docu['atencion'] = atencion
    docu['poblacion'] = poblacion
    docu['puntos'] = puntos
    docu['horario'] = horario
    docu['disponibilidad'] = disponibilidad
    docu['atendidos'] = list(atendidos or [])
    docu['directiva'] = {'presidente': presidente, 'tesorero': tesorero}
    return docu


# ------------------------------------------------------------------------------------------
# Validación: lanza ValueError con todos los problemas encontrados
# ------------------------------------------------------------------------------------------
def valida_beneficiario(tipo, docu):
    if tipo not in TIPOS:
        raise ValueError('Tipo de beneficiario inválido: {0}'.format(tipo))

    requeridos = ['_id', 'nombre', 'personeria_vence', 'distrito', 'ubicacion', 'telefonos', 'cuenta']
    if tipo == 'junta':
        requeridos += ['director']
    elif tipo == 'institucion':
        requeridos += ['correos', 'funciones', 'directiva']
    else:
        requeridos += ['correos', 'atencion', 'poblacion', 'puntos', 'horario', 'directiva']

    errores = []
    for campo in requeridos:
        if docu.get(campo) in (None, '', [], {}):
            errores.append('Falta el campo "{0}"'.format(campo))

    # Cuenta bancaria
    if docu.get('cuenta') and not (docu['cuenta'].get('banco') and docu['cuenta'].get('numero')):
        errores.append('La cuenta debe tener banco y número')

    # Director (juntas)
    if tipo == 'junta' and docu.get('director') and not docu['director'].get('nombre'):
        errores.append('El director debe tener nombre')

    # Presidente y tesorero (instituciones y hogares)
    if tipo in ('institucion', 'hogar') and docu.get('directiva'):
        for cargo in ('presidente', 'tesorero'):
            if not (docu['directiva'].get(cargo) or {}).get('nombre'):
                errores.append('Falta el {0} de la junta directiva'.format(cargo))

    # Hogares: valores permitidos y puntos de 1 a 5
    if tipo == 'hogar':
        if docu.get('atencion') and docu['atencion'] not in ATENCION:
            errores.append('Atención debe ser: {0}'.format(', '.join(ATENCION)))
        if docu.get('poblacion') and docu['poblacion'] not in POBLACION:
            errores.append('Población debe ser: {0}'.format(', '.join(POBLACION)))
        puntos = docu.get('puntos')
        if puntos is not None and (not isinstance(puntos, int) or not 1 <= puntos <= 5):
            errores.append('Los puntos deben estar entre 1 y 5')

    # Cantidades por año (matrículas / atendidos)
    for campo in ('matriculas', 'atendidos'):
        for item in docu.get(campo, []):
            if 'anio' not in item or item.get('cantidad', -1) < 0:
                errores.append('"{0}" debe tener año y una cantidad mayor o igual a 0'.format(campo))
                break

    if errores:
        raise ValueError('; '.join(errores))
    return True
