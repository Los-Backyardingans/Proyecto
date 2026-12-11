"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: planes_routes.py
Professor....: Jorge Ruiz (york)
Student......:Ivannia Arrieta Porras
================================================================================================"""
#Se recibe el Excel del plan de inversión, valida los datos y los guarda en la base de datos (borrando el archivo temporal);
# rechaza la carga si el beneficiario no coincide o el plan ya existe, pero sí guarda los entregados fuera de plazo para rechazarlos después.

#librerias
import os
from datetime import date
from flask import Blueprint, request, jsonify

#llamado de archivos que estan dentro de la misma carpeta
from database import crud
from database.modelos import TIPOS, fecha_a_str
from routes import respuesta_error
from services.excel_service import lectura_plan
from services import validaciones


# =======================
# CREACIÓN DEL BLUEPRINT
# =======================
planes_bp = Blueprint("planes", __name__, url_prefix="/api/planes")

# Claves de los parámetros del plazo, son las mismas que se guarden en parámetros
PARAM_PLAN_INICIO = "plan_fecha_inicio"
PARAM_PLAN_LIMITE = "plan_fecha_limite"


# Borra el archivo temporal
def borra_archivo(ruta):

    try:
        if os.path.isfile(ruta):
            os.remove(ruta)
    except PermissionError as excp:
        # Si Windows no deja borrarlo, no se cae la petición
        print(excp)

# =========================================
# POST: CARGAR PLAN DESDE EXCEL
# =========================================
@planes_bp.route("", methods=["POST"])
def carga_plan():

    archivo = request.files.get("archivo")
    beneficiario = request.form.get("beneficiario", "").strip()
    tipo = request.form.get("tipo", "institucion").strip()
    texto_fecha = request.form.get("fecha_entrega", "").strip()
    anho_esperado = request.form.get("anio", "").strip()

    # Datos obligatorios
    if archivo is None or archivo.filename == "":
        return respuesta_error("Falta el archivo Excel del plan (campo archivo).", 400)

    if beneficiario == "":
        return respuesta_error("Falta el beneficiario (campo beneficiario).", 400)

    if tipo not in TIPOS:
        return respuesta_error("Tipo de beneficiario inválido: {0}.".format(tipo), 400)

    if anho_esperado != "" and not anho_esperado.isdigit():
        return respuesta_error("El año debe ser un número.", 400)

    # Fecha de entrega: la que se recibe o la de hoy
    try:
        if texto_fecha == "":
            fecha_entrega = date.today()
        else:
            fecha_entrega = validaciones.a_fecha(texto_fecha)
    except ValueError as excp:

        return respuesta_error(str(excp), 400)

    # Escribe el Excel en la carpeta temporal
    os.makedirs("temp", exist_ok=True)
    ruta = os.getcwd() + "/temp/" + beneficiario + "_" + os.path.basename(archivo.filename)
    with open(ruta, "wb") as buffer:
        buffer.write(archivo.read())

    # Lee y revisa el contenido del Excel, el archivo temporal siempre se borra
    try:
        plan = lectura_plan(ruta)
        if anho_esperado == "":
            validaciones.valida_plan(plan)
        else:
            validaciones.valida_plan(plan, anho_esperado)
    except ValueError as excp:
        borra_archivo(ruta)

        return respuesta_error(str(excp), 400)
    except Exception as excp:
        print(excp)
        borra_archivo(ruta)

        return respuesta_error("Error interno al leer el archivo.", 500)
    borra_archivo(ruta)

    # Revisiones que usan la base de datos
    datos_benef = crud.lee_beneficiario(tipo, beneficiario)
    try:
        validaciones.valida_beneficiario_existe(datos_benef)
    except ValueError as excp:

        return respuesta_error(str(excp), 400)

    # Las instituciones tienen código (Ins-001), debe ser el mismo que trae el Excel
    if datos_benef.get("codigo") and datos_benef["codigo"] != plan["codigo"]:
        return respuesta_error(
            "El código del Excel ({0}) no coincide con el del beneficiario ({1}).".format(
                plan["codigo"], datos_benef["codigo"]),
            400
        )

    try:
        validaciones.valida_duplicado(crud.lee_plan(plan["anio"], tipo, beneficiario))
    except ValueError as excp:

        return respuesta_error(str(excp), 409)

    # Los planes tardíos también se guardan, la distribución los rechaza indicando el motivo
    a_tiempo = None
    motivo = ""
    inicio = crud.lee_parametro(PARAM_PLAN_INICIO)
    limite = crud.lee_parametro(PARAM_PLAN_LIMITE)
    if inicio and limite:
        try:
            a_tiempo = validaciones.plan_a_tiempo(fecha_entrega, inicio, limite)
            motivo = validaciones.motivo_rechazo(fecha_entrega, inicio, limite)
        except ValueError as excp:

            print(excp)

    guardado = crud.guarda_plan(
        plan["anio"],
        tipo,
        beneficiario,
        fecha_entrega,
        plan["total_excel"],
        plan["detalle"]
    )

    if not guardado:
        return respuesta_error("No fue posible guardar el plan. Verifique la conexión.", 500)

    # Si se guardó correctamente, devolvemos HTTP 201.
    return jsonify({
        "estado": "correcto",
        "mensaje": "Plan de inversión cargado correctamente.",
        "datos": {
            "anio": plan["anio"],
            "tipo": tipo,
            "beneficiario": beneficiario,
            "codigo": plan["codigo"],
            "institucion": plan["institucion"],
            "fecha_entrega": fecha_a_str(fecha_entrega),
            "monto_solicitado": plan["total_excel"],
            "lineas": len(plan["detalle"]),
            "a_tiempo": a_tiempo,
            "motivo": motivo
        }
    }), 201

# ==============================================
# POST: CARGAR TODOS LOS PLANES DE UNA CARPETA
# ==============================================
# Carpeta del proyecto donde se dejan los Excel de los planes
CARPETA_PLANES = "Excel"

# Carga un solo Excel de la carpeta, devuelve un texto con el resultado
def carga_plan_carpeta(ruta, tipo, id_benef=""):

    # La fecha de entrega es la fecha en que se guardó el archivo en la carpeta
    fecha_entrega = date.fromtimestamp(os.path.getmtime(ruta))

    plan = lectura_plan(ruta)
    validaciones.valida_plan(plan)

    datos_benef = None
    if id_benef != "":
        # Juntas y hogares no tienen código: se indica su _id (cédula jurídica) en la URL
        datos_benef = crud.lee_beneficiario(tipo, id_benef)
        validaciones.valida_beneficiario_existe(datos_benef)
        if datos_benef.get("codigo") and datos_benef["codigo"] != plan["codigo"]:
            raise ValueError("El código del Excel ({0}) no coincide con el del beneficiario ({1}).".format(
                plan["codigo"], datos_benef["codigo"]))
    else:
        # Se busca el beneficiario cuyo campo "codigo" sea el que trae el Excel (Ins-001)
        for registro in crud.lista_beneficiarios(tipo):
            if registro.get("codigo") == plan["codigo"]:
                datos_benef = registro
        validaciones.valida_beneficiario_existe(datos_benef)

    # El _id del beneficiario (cédula jurídica) es el que se usa para guardar el plan
    beneficiario = datos_benef["_id"]
    validaciones.valida_duplicado(crud.lee_plan(plan["anio"], tipo, beneficiario))

    # Los planes tardíos también se guardan, la distribución los rechaza con el motivo
    inicio = crud.lee_parametro(PARAM_PLAN_INICIO)
    limite = crud.lee_parametro(PARAM_PLAN_LIMITE)
    motivo = ""
    if inicio and limite:
        motivo = validaciones.motivo_rechazo(fecha_entrega, inicio, limite)

    guardado = crud.guarda_plan(
        plan["anio"], tipo, beneficiario, fecha_entrega,
        plan["total_excel"], plan["detalle"]
    )
    if not guardado:
        raise ValueError("No fue posible guardar el plan en la base de datos.")

    if motivo != "":
        return "Cargado fuera de plazo: " + motivo
    return "Cargado correctamente"


@planes_bp.route("/carpeta", methods=["POST"])
def carga_planes_carpeta():

    tipo = request.args.get("tipo", "institucion").strip()
    id_benef = request.args.get("beneficiario", "").strip()
    archivo_pedido = request.args.get("archivo", "").strip()

    if tipo not in TIPOS:
        return respuesta_error("Tipo de beneficiario inválido: {0}.".format(tipo), 400)

    # Con un beneficiario (junta u hogar) se carga un solo archivo de la carpeta
    if id_benef != "" and archivo_pedido == "":
        return respuesta_error("Con beneficiario también se debe indicar el archivo (?archivo=nombre.xlsx).", 400)

    carpeta = os.getcwd() + "/" + CARPETA_PLANES
    if not os.path.isdir(carpeta):
        return respuesta_error("No existe la carpeta {0} en el proyecto.".format(CARPETA_PLANES), 404)

    resultados = []
    for nombre in sorted(os.listdir(carpeta)):
        # Solo se leen los Excel de planes de inversión (el nombre empieza con "Plan")
        # y se ignoran los temporales que crea Excel (empiezan con ~$)
        if not nombre.lower().endswith((".xlsx", ".csv")) or nombre.startswith("~$"):
            continue
        if not nombre.lower().startswith("plan"):
            continue
        if archivo_pedido != "" and nombre != archivo_pedido:
            continue

        try:
            texto = carga_plan_carpeta(carpeta + "/" + nombre, tipo, id_benef)
            correcto = True
        except ValueError as excp:
            texto = str(excp)
            correcto = False
        except Exception as excp:
            print(excp)
            texto = "Error interno al leer el archivo."
            correcto = False

        resultados.append({"archivo": nombre, "correcto": correcto, "resultado": texto})

    return jsonify({
        "estado": "correcto",
        "total": len(resultados),
        "cargados": len([r for r in resultados if r["correcto"]]),
        "datos": resultados
    }), 200

# ===============================
# GET: LISTAR PLANES DE UN AÑO
# ===============================

# Arma la lista de planes de un año en formato JSON
def lista_planes_json(anio):

    tipo = request.args.get("tipo")

    if tipo and tipo not in TIPOS:
        return respuesta_error("Tipo de beneficiario inválido: {0}.".format(tipo), 400)

    planes = []
    for plan in crud.lista_planes(anio, tipo):
        plan["fecha_entrega"] = fecha_a_str(plan.get("fecha_entrega"))
        planes.append(plan)

    return jsonify({
        "estado": "correcto",
        "anio": anio,
        "total": len(planes),
        "datos": planes
    }), 200

@planes_bp.route("/<int:anio>", methods=["GET"])
def listar_planes_anio(anio):

    return lista_planes_json(anio)

#Lista un solo año, por defecto el año siguiente, los planes son para el presupuesto del año que viene
@planes_bp.route("", methods=["GET"])
def listar_planes():

    anio = request.args.get("anio", "")

    if anio != "" and not anio.isdigit():
        return respuesta_error("El año debe ser un número.", 400)

    if anio == "":
        return lista_planes_json(date.today().year + 1)

    return lista_planes_json(int(anio))