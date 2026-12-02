"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: parametros_routes.py
Professor....: Jorge Ruiz (york)
Student......: Ivannia Arrieta Porras
================================================================================================"""

#librerias
from flask import Blueprint, request, jsonify

from database import crud
from routes import respuesta_error
from services import validaciones


# =============================
# CREACIÓN DEL BLUEPRINT
# =============================
parametros_bp = Blueprint("parametros", __name__, url_prefix="/api/parametros")

TOLERANCIA = 0.01

CLAVES = ["porcentaje_juntas", "porcentaje_hogares", "porcentaje_instituciones",
          "plan_fecha_inicio", "plan_fecha_limite",
          "liquidacion_fecha_inicio", "liquidacion_fecha_limite"]

# Tipo de cada parámetro: porcentaje o fecha
TIPOS = {
    "porcentaje_juntas": "porcentaje",
    "porcentaje_hogares": "porcentaje",
    "porcentaje_instituciones": "porcentaje",
    "plan_fecha_inicio": "fecha",
    "plan_fecha_limite": "fecha",
    "liquidacion_fecha_inicio": "fecha",
    "liquidacion_fecha_limite": "fecha"
}

# Pares de fechas (inicio, límite)
PARES_FECHAS = [("plan_fecha_inicio", "plan_fecha_limite"),
                ("liquidacion_fecha_inicio", "liquidacion_fecha_limite")]

# Para que el valor que se usa mientras no se haya guardado otro
DEFECTOS = {
    "porcentaje_juntas": 50,
    "porcentaje_hogares": 15,
    "porcentaje_instituciones": 35,
    "plan_fecha_inicio": None,
    "plan_fecha_limite": None,
    "liquidacion_fecha_inicio": None,
    "liquidacion_fecha_limite": None
}

DESCRIPCIONES = {
    "porcentaje_juntas": "Porcentaje de los fondos para las juntas de educación",
    "porcentaje_hogares": "Porcentaje de los fondos para los hogares de ancianos e infantes",
    "porcentaje_instituciones": "Porcentaje de los fondos para las instituciones",
    "plan_fecha_inicio": "Primer día para entregar el plan de inversión",
    "plan_fecha_limite": "Último día para entregar el plan de inversión",
    "liquidacion_fecha_inicio": "Primer día para entregar el informe de liquidación",
    "liquidacion_fecha_limite": "Último día para entregar el informe de liquidación"
}

# Devuelve el valor guardado de un parámetro, o el valor por defecto si no se ha guardado
def valor_actual(clave):

    return crud.lee_parametro(clave, DEFECTOS[clave][1])


# =========================
# GET: LISTAR PARÁMETROS
# =========================
@parametros_bp.route("", methods=["GET"])
def listar_parametros():

    datos = []
    for clave in CLAVES:
        datos.append({
            "clave": clave,
            "valor": valor_actual(clave),
            "tipo": TIPOS[clave][0],
            "descripcion": DESCRIPCIONES[clave][2]
        })

    return jsonify({
        "estado": "correcto",
        "total": len(datos),
        "datos": datos
    }), 200

# ==============================================================================================
# PUT: CAMBIAR PARÁMETROS
# ==============================================================================================
@parametros_bp.route("", methods=["PUT"])
def actualizar_parametros():

    cambios = request.get_json(silent=True)

    # Verificamos que se hayan enviado datos.
    if cambios is None:

        return respuesta_error("Debe enviar los cambios en formato JSON.", 400)

    if type(cambios) != dict or len(cambios) == 0:

        return respuesta_error("Los cambios deben enviarse como un objeto JSON con al menos un parámetro.", 400)

    # Rechazamos los parámetros que no existen.
    desconocidos = []
    for clave in cambios:
        if clave not in CLAVES:
            desconocidos.append(clave)

    if len(desconocidos) > 0:

        return respuesta_error(
            "Parámetros no permitidos: {0}. Los permitidos son: {1}.".format(
                ", ".join(desconocidos), ", ".join(CLAVES)),
            400
        )

    # Revisamos cada valor recibido. Las fechas se dejan como dd/mm/aaaa.
    nuevos = {}
    errores = []
    for clave in cambios:
        valor = cambios[clave]

        if TIPOS[clave] == "porcentaje":
            if type(valor) not in (int, float) or valor < 0 or valor > 100:
                errores.append("{0} debe ser un número entre 0 y 100".format(clave))
            else:
                nuevos[clave] = valor
        else:
            try:
                nuevos[clave] = validaciones.a_fecha(valor).strftime("%d/%m/%Y")
            except ValueError:
                errores.append("{0} debe ser una fecha dd/mm/aaaa o aaaa-mm-dd".format(clave))

    if len(errores) > 0:

        return respuesta_error("; ".join(errores), 400)

    # Los porcentajes (los nuevos y los que ya estaban guardados) deben sumar 100.
    cambia_porcentaje = False
    for clave in nuevos:
        if TIPOS[clave] == "porcentaje":
            cambia_porcentaje = True

    if cambia_porcentaje:
        suma = 0
        for clave in CLAVES:
            if TIPOS[clave] == "porcentaje":
                if clave in nuevos:
                    suma = suma + nuevos[clave]
                else:
                    suma = suma + valor_actual(clave)

        if abs(suma - 100) > 0.01:

            return respuesta_error(
                "Los porcentajes de juntas, hogares e instituciones deben sumar 100 y suman {0}.".format(suma),
                400
            )

    # La fecha de inicio no puede ser posterior a la fecha límite.
    for inicio, limite in PARES_FECHAS:
        if inicio in nuevos or limite in nuevos:

            if inicio in nuevos:
                fecha_inicio = nuevos[inicio]
            else:
                fecha_inicio = valor_actual(inicio)

            if limite in nuevos:
                fecha_limite = nuevos[limite]
            else:
                fecha_limite = valor_actual(limite)

            if fecha_inicio and fecha_limite:
                if validaciones.a_fecha(fecha_inicio) > validaciones.a_fecha(fecha_limite):

                    return respuesta_error(
                        "{0} no puede ser posterior a {1}.".format(inicio, limite),
                        400
                    )

    # Ya está todo revisado, ahora sí se guarda.
    for clave in nuevos:
        if not crud.guarda_parametro(clave, nuevos[clave], DESCRIPCIONES[clave]):

            return respuesta_error("No fue posible guardar {0}. Verifique la conexión.".format(clave), 500)

    return jsonify({
        "estado": "correcto",
        "mensaje": "Parámetros actualizados correctamente.",
        "datos": nuevos
    }), 200