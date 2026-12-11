"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: distribucion_service.py
Professor....: Jorge Ruiz (york)
Student......: Raquel brenes
Descripción:
    Contiene las funciones encargadas de preparar y calcular
    la distribución de los fondos entre los beneficiarios.

    Los cálculos utilizan los datos almacenados en MongoDB
    mediante las funciones del módulo CRUD.
    Incluye juntas (por estudiante), hogares (puntos, disponibilidad,
    personas atendidas y monto igual) e instituciones (porcentaje fijo
    y monto igual), y el motivo de rechazo de quienes no participan.
================================================================================================"""

# Importamos el módulo CRUD para consultar MongoDB.
from database import crud

# Importamos datetime para trabajar con fechas.
from datetime import datetime

# Funciones para revisar si un plan o una liquidación se entregó a tiempo.
from services import validaciones

# CONSTANTES DEL SISTEMA

# Porcentajes generales predeterminados del proyecto.
PORCENTAJES_DEFECTO = {
    "porcentaje_juntas": 50,
    "porcentaje_hogares": 15,
    "porcentaje_instituciones": 35
}

# Hogares: el porcentaje por puntos y el de disponibilidad van de 1 % a 3 %.
PORCENTAJE_MAXIMO_HOGARES = 3

# Instituciones: porcentaje fijo de cada una sobre el fondo de instituciones,
# en el mismo orden del enunciado. Se busca por el código de la institución.
# Lo que sobra (54 %) se reparte en partes iguales.
PORCENTAJES_INSTITUCIONES = {
    "Ins-001": 5,      # Deportes del cantón
    "Ins-002": 4,      # Limpieza playa
    "Ins-003": 2,      # IMAS
    "Ins-004": 2,      # CCSS
    "Ins-005": 2,      # Bomberos
    "Ins-006": 1.5,    # ICT
    "Ins-007": 1.5,    # CATUP
    "Ins-008": 1.5,    # MOPT
    "Ins-009": 2,      # Casa de la Cultura
    "Ins-010": 10,     # Parque Marino
    "Ins-011": 1,      # Cruz Roja
    "Ins-012": 10,     # Mantenimiento vial
    "Ins-013": 2,      # Museo Marítimo
    "Ins-014": 1.5     # Biblioteca Cantonal
}

# FUNCIONES AUXILIARES
def convertir_fecha(valor):
    if not valor:
        return None

    # Si ya es una fecha datetime, no necesitamos convertirla.
    if isinstance(valor, datetime):
        return valor

    # Validamos que el dato recibido sea texto.
    if not isinstance(valor, str):
        raise ValueError("La fecha debe ser un texto válido.")

    # Intentamos convertir la fecha usando los formatos permitidos.
    for formato in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(valor, formato)
        except ValueError:
            continue

    raise ValueError("El formato de la fecha no es válido.")


def obtener_porcentajes():
    porcentajes = {}

    # Consultamos cada porcentaje en MongoDB.
    for clave, defecto in PORCENTAJES_DEFECTO.items():

        valor = crud.lee_parametro(clave, defecto)

        # Convertimos el porcentaje a número.
        try:
            if isinstance(valor, bool):
                raise ValueError

            valor = float(valor)

        except (TypeError, ValueError):
            raise ValueError(
                "El parámetro {} no contiene un porcentaje válido.".format(clave)
            )

        # Verificamos que esté dentro del rango permitido.
        if not 0 <= valor <= 100:
            raise ValueError(
                "El porcentaje {} debe estar entre 0 y 100.".format(clave)
            )

        porcentajes[clave] = valor

    # Verificamos que la suma sea igual a 100%.
    suma = sum(porcentajes.values())

    if abs(suma - 100) > 0.01:
        raise ValueError(
            "Los porcentajes generales deben sumar 100%. "
            "Actualmente suman {}%.".format(suma)
        )

    return porcentajes


def calcular_fondo_categoria(monto_total, porcentaje):

    # Validamos el monto total.
    if isinstance(monto_total, bool) or not isinstance(
        monto_total, (int, float)
    ):
        raise ValueError("El monto total debe ser numérico.")

    if monto_total < 0:
        raise ValueError("El monto total no puede ser negativo.")

    # Validamos el porcentaje.
    if isinstance(porcentaje, bool) or not isinstance(
        porcentaje, (int, float)
    ):
        raise ValueError("El porcentaje debe ser numérico.")

    if porcentaje < 0 or porcentaje > 100:
        raise ValueError("El porcentaje debe estar entre 0 y 100.")

    # Aplicamos la fórmula de distribución.
    return round(monto_total * porcentaje / 100, 2)

# DISTRIBUCIÓN GENERAL DE LOS FONDOS
def calcular_fondos_generales(anio):
    # Validamos el año recibido.
    if isinstance(anio, bool) or not isinstance(anio, int) or anio <= 0:
        raise ValueError("El año debe ser un número entero válido.")

    # Consultamos el beneficio económico del año.
    beneficio = crud.lee_beneficio(anio)

    if not beneficio:
        raise ValueError(
            "No existe un beneficio Ley Caldera registrado "
            "para el año {}.".format(anio)
        )

    # Obtenemos el monto total disponible.
    try:
        monto_total = float(beneficio.get("monto", 0))
    except (TypeError, ValueError):
        raise ValueError("El monto del beneficio no es válido.")

    if monto_total <= 0:
        raise ValueError(
            "El monto del beneficio debe ser mayor que cero."
        )

    # Consultamos los porcentajes generales.
    porcentajes = obtener_porcentajes()

    # Calculamos el dinero asignado a cada categoría.
    fondos = {
        "anio": anio,
        "monto_total": round(monto_total, 2),

        "juntas": calcular_fondo_categoria(
            monto_total,
            porcentajes["porcentaje_juntas"]
        ),

        "hogares": calcular_fondo_categoria(
            monto_total,
            porcentajes["porcentaje_hogares"]
        ),

        "instituciones": calcular_fondo_categoria(
            monto_total,
            porcentajes["porcentaje_instituciones"]
        )
    }

    return fondos

# REQUISITOS PARA PARTICIPAR EN LA DISTRIBUCIÓN
def cantidad_del_anio(registros, anio):
    # Busca la cantidad (matrícula o personas atendidas) que corresponde al año.
    for registro in registros:
        if registro.get("anio") == anio:
            return registro.get("cantidad", 0)
    return 0


def prepara_revision(tipo, anio):
    # Consulta una sola vez todo lo que se necesita para revisar los requisitos
    # de los beneficiarios de un tipo.
    revision = {
        "anio": anio,
        "tipo": tipo,
        "planes": {},
        "recibieron": {},
        "liquidaciones": {},
        "plan_inicio": crud.lee_parametro("plan_fecha_inicio"),
        "plan_limite": crud.lee_parametro("plan_fecha_limite"),
        "liq_inicio": crud.lee_parametro("liquidacion_fecha_inicio"),
        "liq_limite": crud.lee_parametro("liquidacion_fecha_limite")
    }

    # Planes de inversión del año del presupuesto.
    for plan in crud.lista_planes(anio, tipo):
        revision["planes"][plan["beneficiario"]] = plan

    # Quiénes recibieron dinero el año anterior: esos deben haber liquidado.
    for registro in crud.lista_distribucion(anio - 1, tipo, "aprobado"):
        revision["recibieron"][registro["beneficiario"]] = registro

    # Informes de liquidación del año anterior.
    for liquidacion in crud.lista_liquidaciones(anio - 1, tipo):
        revision["liquidaciones"][liquidacion["beneficiario"]] = liquidacion

    return revision


def motivo_rechazo(revision, beneficiario):
    # Devuelve el motivo por el que el beneficiario no participa, o "" si cumple.
    identificacion = beneficiario["_id"]
    plan = revision["planes"].get(identificacion)
    anio_anterior = revision["anio"] - 1

    # 1. Debe presentar el plan de inversión.
    if not plan:
        return "No presentó el plan de inversión."

    # 2. El plan debe entregarse dentro del plazo (parámetros del sistema).
    if revision["plan_inicio"] and revision["plan_limite"]:
        motivo = validaciones.motivo_rechazo(
            plan["fecha_entrega"], revision["plan_inicio"], revision["plan_limite"]
        )
        if motivo != "":
            return motivo + "."

    # 3. La personería jurídica debe estar vigente cuando entrega el plan.
    vence = beneficiario.get("personeria_vence")
    if vence:
        if validaciones.a_fecha(vence) < validaciones.a_fecha(plan["fecha_entrega"]):
            return "La personería jurídica venció el {0}.".format(
                validaciones.a_fecha(vence).strftime("%d/%m/%Y")
            )

    # 4. Si recibió dinero el año anterior, debe haber entregado la liquidación.
    if identificacion in revision["recibieron"]:
        liquidacion = revision["liquidaciones"].get(identificacion)

        if not liquidacion:
            return "No entregó el informe de liquidación del año {0}.".format(anio_anterior)

        if revision["liq_inicio"] and revision["liq_limite"]:
            a_tiempo = validaciones.plan_a_tiempo(
                liquidacion["fecha_entrega"], revision["liq_inicio"], revision["liq_limite"]
            )
            if not a_tiempo:
                return "Informe de liquidación entregado el {0}, fuera del plazo {1} - {2}.".format(
                    validaciones.a_fecha(liquidacion["fecha_entrega"]).strftime("%d/%m/%Y"),
                    revision["liq_inicio"],
                    revision["liq_limite"]
                )

    return ""


def rechazado(tipo, identificacion, plan, motivo):
    # Arma el resultado de un beneficiario que no participa.
    monto_solicitado = 0
    if plan:
        monto_solicitado = plan.get("monto_solicitado", 0)

    return {
        "tipo": tipo,
        "beneficiario": identificacion,
        "monto_solicitado": monto_solicitado,
        "monto_otorgado": 0,
        "estado": "rechazado",
        "motivo": motivo
    }


def aprobado(tipo, identificacion, plan, monto_otorgado):
    # Arma el resultado de un beneficiario que sí recibe dinero.
    return {
        "tipo": tipo,
        "beneficiario": identificacion,
        "monto_solicitado": plan.get("monto_solicitado", 0),
        "monto_otorgado": round(monto_otorgado, 2),
        "estado": "aprobado",
        "motivo": ""
    }


def valida_fondo(fondo, nombre):
    # El fondo de cada categoría debe ser un número mayor o igual a cero.
    if isinstance(fondo, bool) or not isinstance(fondo, (int, float)):
        raise ValueError("El fondo de {0} debe ser numérico.".format(nombre))

    if fondo < 0:
        raise ValueError("El fondo de {0} no puede ser negativo.".format(nombre))


# DISTRIBUCIÓN DE FONDOS PARA JUNTAS
def calcular_distribucion_juntas(anio, fondo_juntas):
    valida_fondo(fondo_juntas, "juntas")

    # Consultamos las juntas activas y lo necesario para revisar requisitos.
    juntas = crud.lista_beneficiarios("junta")
    revision = prepara_revision("junta", anio)

    # Aquí guardaremos las juntas que cumplen y los resultados.
    juntas_participantes = []
    resultados = []

    for junta in juntas:
        identificacion = junta["_id"]
        plan = revision["planes"].get(identificacion)

        # Revisamos plan, plazos, personería y liquidación.
        motivo = motivo_rechazo(revision, junta)

        # Buscamos la matrícula correspondiente al año.
        matricula = cantidad_del_anio(junta.get("matriculas", []), anio)

        if motivo == "" and matricula <= 0:
            motivo = "No tiene matrícula registrada para el año {0}.".format(anio)

        if motivo != "":
            resultados.append(rechazado("junta", identificacion, plan, motivo))
            continue

        juntas_participantes.append({
            "identificacion": identificacion,
            "matricula": matricula,
            "plan": plan
        })

    # Sumamos solo las matrículas de las juntas que participan.
    total_estudiantes = sum(junta["matricula"] for junta in juntas_participantes)

    if total_estudiantes <= 0:
        return resultados

    # Monto por estudiante = fondo de juntas / total de estudiantes.
    promedio_estudiante = fondo_juntas / total_estudiantes

    for junta in juntas_participantes:
        resultados.append(aprobado(
            "junta",
            junta["identificacion"],
            junta["plan"],
            promedio_estudiante * junta["matricula"]
        ))

    return resultados


# DISTRIBUCIÓN DE FONDOS PARA HOGARES
def porcentaje_por_puntos(puntos):
    # Convierte los puntos (1 a 5) a un porcentaje de 1 % a 3 %.
    # 1 punto = 1 %, 2 = 1.5 %, 3 = 2 %, 4 = 2.5 %, 5 = 3 %
    return 1 + (puntos - 1) * 0.5


def porcentaje_disponibilidad(hogar):
    # La disponibilidad se registra en el hogar como un porcentaje de 1 a 3.
    # Si no está definida, el hogar no recibe el monto por disponibilidad.
    valor = hogar.get("disponibilidad", "")
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return 0
    return valor


def calcular_distribucion_hogares(anio, fondo_hogares):
    # Sigue el mismo cálculo del Excel Distribucion_Hogares:
    #   1. Por cada hogar se aparta el 3 % para puntos y el 3 % para disponibilidad.
    #   2. Cada hogar recibe su % por puntos y su % por disponibilidad (1 % a 3 %).
    #   3. Lo que queda después de apartar se reparte por persona atendida.
    #   4. Lo apartado que no se usó se reparte en partes iguales.
    valida_fondo(fondo_hogares, "hogares")

    hogares = crud.lista_beneficiarios("hogar")
    revision = prepara_revision("hogar", anio)

    participantes = []
    resultados = []

    for hogar in hogares:
        identificacion = hogar["_id"]
        plan = revision["planes"].get(identificacion)

        motivo = motivo_rechazo(revision, hogar)

        atendidos = cantidad_del_anio(hogar.get("atendidos", []), anio)

        if motivo == "" and atendidos <= 0:
            motivo = "No tiene personas atendidas registradas para el año {0}.".format(anio)

        if motivo != "":
            resultados.append(rechazado("hogar", identificacion, plan, motivo))
            continue

        participantes.append({
            "identificacion": identificacion,
            "plan": plan,
            "atendidos": atendidos,
            "monto_puntos": fondo_hogares * porcentaje_por_puntos(hogar.get("puntos", 1)) / 100,
            "monto_disponibilidad": fondo_hogares * porcentaje_disponibilidad(hogar) / 100
        })

    cantidad = len(participantes)
    if cantidad == 0:
        return resultados

    # Lo que se aparta para puntos y para disponibilidad (el máximo de cada hogar).
    apartado = fondo_hogares * PORCENTAJE_MAXIMO_HOGARES / 100 * cantidad
    if apartado * 2 > fondo_hogares:
        raise ValueError(
            "Hay demasiados hogares ({0}) para apartar el {1} % de puntos y de "
            "disponibilidad a cada uno.".format(cantidad, PORCENTAJE_MAXIMO_HOGARES)
        )

    # Lo que realmente se usó en puntos y disponibilidad.
    usado = sum(h["monto_puntos"] + h["monto_disponibilidad"] for h in participantes)

    # Lo apartado que no se usó se reparte igual entre todos.
    sin_usar = apartado * 2 - usado
    monto_igual = sin_usar / cantidad

    # Lo que queda se reparte por persona atendida.
    restante = fondo_hogares - apartado * 2
    total_atendidos = sum(h["atendidos"] for h in participantes)
    monto_por_persona = restante / total_atendidos

    for hogar in participantes:
        monto = (hogar["monto_puntos"] + hogar["monto_disponibilidad"]
                 + monto_por_persona * hogar["atendidos"] + monto_igual)
        resultados.append(aprobado("hogar", hogar["identificacion"], hogar["plan"], monto))

    return resultados


# DISTRIBUCIÓN DE FONDOS PARA INSTITUCIONES
def porcentaje_institucion(institucion):
    # Porcentaje fijo según el código; 0 si la institución no está en la lista.
    return PORCENTAJES_INSTITUCIONES.get(institucion.get("codigo"), 0)


def calcular_distribucion_instituciones(anio, fondo_instituciones):
    # Cada institución recibe su porcentaje fijo (Deportes 5 %, Casa de la Cultura 2 %...)
    # sobre el fondo de instituciones. Lo que sobra, incluido el porcentaje de las
    # que fueron rechazadas, se reparte en partes iguales entre las que participan.
    valida_fondo(fondo_instituciones, "instituciones")

    instituciones = crud.lista_beneficiarios("institucion")
    revision = prepara_revision("institucion", anio)

    participantes = []
    resultados = []

    for institucion in instituciones:
        identificacion = institucion["_id"]
        plan = revision["planes"].get(identificacion)

        motivo = motivo_rechazo(revision, institucion)

        if motivo != "":
            resultados.append(rechazado("institucion", identificacion, plan, motivo))
            continue

        participantes.append({
            "identificacion": identificacion,
            "plan": plan,
            "monto_fijo": fondo_instituciones * porcentaje_institucion(institucion) / 100
        })

    cantidad = len(participantes)
    if cantidad == 0:
        return resultados

    # Monto sobrante / número de instituciones que participan.
    sobrante = fondo_instituciones - sum(i["monto_fijo"] for i in participantes)
    monto_igual = sobrante / cantidad

    for institucion in participantes:
        resultados.append(aprobado(
            "institucion",
            institucion["identificacion"],
            institucion["plan"],
            institucion["monto_fijo"] + monto_igual
        ))

    return resultados


# DISTRIBUCIÓN COMPLETA DE UN AÑO
CALCULOS = {
    "junta": ("juntas", calcular_distribucion_juntas),
    "hogar": ("hogares", calcular_distribucion_hogares),
    "institucion": ("instituciones", calcular_distribucion_instituciones)
}


def calcular_distribucion(anio, tipo):
    # Calcula la distribución de un tipo de beneficiario usando el beneficio del año.
    if tipo not in CALCULOS:
        raise ValueError("El tipo debe ser junta, institucion u hogar.")

    fondos = calcular_fondos_generales(anio)
    clave, funcion = CALCULOS[tipo]

    return funcion(anio, fondos[clave])