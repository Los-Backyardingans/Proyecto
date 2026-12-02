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
================================================================================================"""

# Importamos el módulo CRUD para consultar MongoDB.
from database import crud

# Importamos datetime para trabajar con fechas.
from datetime import datetime

# CONSTANTES DEL SISTEMA

# Porcentajes generales predeterminados del proyecto.
PORCENTAJES_DEFECTO = {
    "porcentaje_juntas": 50,
    "porcentaje_hogares": 15,
    "porcentaje_instituciones": 35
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

# DISTRIBUCIÓN DE FONDOS PARA JUNTAS
def calcular_distribucion_juntas(anio, fondo_juntas):
    # Validamos el fondo disponible.
    if isinstance(fondo_juntas, bool) or not isinstance(
            fondo_juntas, (int, float)
    ):
        raise ValueError("El fondo de juntas debe ser numérico.")

    if fondo_juntas < 0:
        raise ValueError("El fondo de juntas no puede ser negativo.")

    # Consultamos las juntas activas registradas en MongoDB.
    juntas = crud.lista_beneficiarios("junta")

    # Consultamos los planes de inversión del año correspondiente.
    planes = crud.lista_planes(anio, "junta")

    # Creamos un diccionario para localizar los planes por beneficiario.
    planes_por_beneficiario = {
        plan["beneficiario"]: plan for plan in planes
    }

    # Aquí guardaremos las juntas que cumplen las condiciones básicas.
    juntas_participantes = []

    # Aquí guardaremos los resultados de la distribución.
    resultados = []

    # Recorremos cada junta registrada.
    for junta in juntas:

        identificacion = junta["_id"]

        # Buscamos el plan de inversión de la junta.
        plan = planes_por_beneficiario.get(identificacion)

        # Si no presentó el plan, queda rechazada.
        if not plan:
            resultados.append({
                "tipo": "junta",
                "beneficiario": identificacion,
                "monto_solicitado": 0,
                "monto_otorgado": 0,
                "estado": "rechazado",
                "motivo": "No presentó el plan de inversión."
            })
            continue

        # Buscamos la matrícula correspondiente al año.
        matricula = next(
            (
                registro["cantidad"]
                for registro in junta.get("matriculas", [])
                if registro["anio"] == anio
            ),
            0
        )

        # Si no existe matrícula, no puede participar.
        if matricula <= 0:
            resultados.append({
                "tipo": "junta",
                "beneficiario": identificacion,
                "monto_solicitado": plan.get("monto_solicitado", 0),
                "monto_otorgado": 0,
                "estado": "rechazado",
                "motivo": "No tiene matrícula registrada para el año."
            })
            continue

        # Guardamos la junta que cumple las condiciones básicas.
        juntas_participantes.append({
            "identificacion": identificacion,
            "matricula": matricula,
            "plan": plan
        })

    # Sumamos las matrículas de las juntas participantes desde MongoDB.
    # La función CRUD suma todas las juntas activas con matrícula.
    # Por eso aquí calculamos el total usando las participantes elegibles.
    total_estudiantes = sum(
        junta["matricula"] for junta in juntas_participantes
    )

    # Validamos que existan estudiantes participantes.
    if total_estudiantes <= 0:
        return resultados

    # Calculamos el promedio disponible por estudiante.
    promedio_estudiante = fondo_juntas / total_estudiantes

    # Recorremos las juntas que cumplen las condiciones.
    for junta in juntas_participantes:
        # Calculamos el monto correspondiente a la junta.
        monto_otorgado = round(
            promedio_estudiante * junta["matricula"], 2
        )

        # Guardamos el resultado aprobado.
        resultados.append({
            "tipo": "junta",
            "beneficiario": junta["identificacion"],
            "monto_solicitado": junta["plan"].get("monto_solicitado", 0),
            "monto_otorgado": monto_otorgado,
            "estado": "aprobado",
            "motivo": ""
        })

    return resultados