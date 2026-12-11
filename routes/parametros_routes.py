"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: parametros_routes.py
Professor....: Jorge Ruiz (york)
Student......: Ivannia Arrieta Porras
================================================================================================"""
# Maneja los parámetros del sistema: porcentajes de reparto de fondops (juntas, hogares e instituciones)
# y fechas de entrega de planes y los informes de liquidaciones. GET se listan los parámetros (si no se han
# guardado, se usan los valores por defecto) y PUT los modifica, revisando
# que los porcentajes sumen 100 y que las fechas sean válidas.


#librerias
from flask import Blueprint, request, jsonify

# crud lee y guarda los parámetros en MongoDB (colección parametros)
from database import crud
# respuesta_error arma el JSON de error que usan todas las rutas
from routes import respuesta_error
# validaciones.a_fecha convierte el texto de una fecha en fecha
from services import validaciones


# =============================
# CREACIÓN DEL BLUEPRINT
# =============================
# Todas las rutas de este archivo empiezan con /api/parametros
parametros_bp = Blueprint("parametros", __name__, url_prefix="/api/parametros")

TOLERANCIA = 0.01

# Lista de los parámetros que existen en el sistema, solo estos se pueden cambiar
CLAVES = ["porcentaje_juntas", "porcentaje_hogares", "porcentaje_instituciones",
          "plan_fecha_inicio", "plan_fecha_limite",
          "liquidacion_fecha_inicio", "liquidacion_fecha_limite"]

# Tipo de cada parámetro: porcentaje o fecha
# Sirve para saber cómo revisar el valor que se recibe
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
# Se usan para revisar que el inicio no quede después del límite
PARES_FECHAS = [("plan_fecha_inicio", "plan_fecha_limite"),
                ("liquidacion_fecha_inicio", "liquidacion_fecha_limite")]

# Valor que se usa mientras no se haya guardado otro
# Los porcentajes son los de la Ley Caldera (50 %, 15 % y 35 %)
DEFECTOS = {
    "porcentaje_juntas": 50,
    "porcentaje_hogares": 15,
    "porcentaje_instituciones": 35,
    "plan_fecha_inicio": None,
    "plan_fecha_limite": None,
    "liquidacion_fecha_inicio": None,
    "liquidacion_fecha_limite": None
}

# Texto que explica cada parámetro, se muestra en el GET y se guarda en MongoDB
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

    return crud.lee_parametro(clave, DEFECTOS[clave])


# =========================
# GET: LISTAR PARÁMETROS
# =========================
# Ejemplo: GET /api/parametros
# Devuelve los 7 parámetros con su valor actual, su tipo y su descripción
@parametros_bp.route("", methods=["GET"])
def listar_parametros():

    # Se arma una lista con un diccionario por cada parámetro
    datos = []
    for clave in CLAVES:
        datos.append({
            "clave": clave,
            "valor": valor_actual(clave),
            "tipo": TIPOS[clave],
            "descripcion": DESCRIPCIONES[clave]
        })

    return jsonify({
        "estado": "correcto",
        "total": len(datos),
        "datos": datos
    }), 200

# ============================
# PUT: CAMBIAR PARÁMETROS
# ============================
# Ejemplo: PUT /api/parametros con el JSON
#   {"plan_fecha_inicio": "01/01/2026", "plan_fecha_limite": "30/11/2026"}
# Se pueden enviar uno o varios parámetros. Primero se revisa todo y
# solo si no hay errores se guarda, así no queda nada a medias.
@parametros_bp.route("", methods=["PUT"])
def actualizar_parametros():

    # Lee el JSON enviado (None si no se envió o no es JSON)
    cambios = request.get_json(silent=True)

    # Verificamos que se hayan enviado datos.
    if cambios is None:

        return respuesta_error("Debe enviar los cambios en formato JSON.", 400)

    # Debe ser un objeto JSON {clave: valor} con al menos un parámetro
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
    # Los valores correctos se pasan a "nuevos" y los problemas a "errores"
    nuevos = {}
    errores = []
    for clave in cambios:
        valor = cambios[clave]

        if TIPOS[clave] == "porcentaje":
            # Un porcentaje debe ser un número entre 0 y 100
            if type(valor) not in (int, float) or valor < 0 or valor > 100:
                errores.append("{0} debe ser un número entre 0 y 100".format(clave))
            else:
                nuevos[clave] = valor
        else:
            # Una fecha puede venir como dd/mm/aaaa o aaaa-mm-dd; se guarda siempre como dd/mm/aaaa
            try:
                nuevos[clave] = validaciones.a_fecha(valor).strftime("%d/%m/%Y")
            except ValueError:
                errores.append("{0} debe ser una fecha dd/mm/aaaa o aaaa-mm-dd".format(clave))

    # Si hubo algún error se devuelven todos juntos y no se guarda nada
    if len(errores) > 0:

        return respuesta_error("; ".join(errores), 400)

    # Los porcentajes (los nuevos y los que ya estaban guardados) deben sumar 100.
    # Primero se revisa si en este PUT viene algún porcentaje
    cambia_porcentaje = False
    for clave in nuevos:
        if TIPOS[clave] == "porcentaje":
            cambia_porcentaje = True

    if cambia_porcentaje:
        # Se suma el valor nuevo si viene en el PUT, o el que ya estaba guardado si no
        suma = 0
        for clave in CLAVES:
            if TIPOS[clave] == "porcentaje":
                if clave in nuevos:
                    suma = suma + nuevos[clave]
                else:
                    suma = suma + valor_actual(clave)

        # Se usa una tolerancia pequeña por los decimales (ej. 33.33 + 33.33 + 33.34)
        if abs(suma - 100) > 0.01:

            return respuesta_error(
                "Los porcentajes de juntas, hogares e instituciones deben sumar 100 y suman {0}.".format(suma),
                400
            )

    # La fecha de inicio no puede ser posterior a la fecha límite.
    # Se revisa cada par (plan y liquidación) solo si en este PUT viene alguna de sus fechas
    for inicio, limite in PARES_FECHAS:
        if inicio in nuevos or limite in nuevos:

            # Se toma la fecha nueva si viene en el PUT, o la que ya estaba guardada
            if inicio in nuevos:
                fecha_inicio = nuevos[inicio]
            else:
                fecha_inicio = valor_actual(inicio)

            if limite in nuevos:
                fecha_limite = nuevos[limite]
            else:
                fecha_limite = valor_actual(limite)

            # Solo se comparan si las dos fechas existen
            if fecha_inicio and fecha_limite:
                if validaciones.a_fecha(fecha_inicio) > validaciones.a_fecha(fecha_limite):

                    return respuesta_error(
                        "{0} no puede ser posterior a {1}.".format(inicio, limite),
                        400
                    )

    # cuando ya esta todo revisado, ahora sí se guarda.
    # Cada parámetro se guarda en MongoDB con su valor y su descripción
    for clave in nuevos:
        if not crud.guarda_parametro(clave, nuevos[clave], DESCRIPCIONES[clave]):

            return respuesta_error("No fue posible guardar {0}. Verifique la conexión.".format(clave), 500)

    # Se devuelve lo que se guardó
    return jsonify({
        "estado": "correcto",
        "mensaje": "Parámetros actualizados correctamente.",
        "datos": nuevos
    }), 200