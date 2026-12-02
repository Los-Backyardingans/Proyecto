"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: reportes.py
Professor....: Jorge Ruiz (york)
Student......: Raquel brenes
Descripción: Genera reportes de distribución de fondos y liquidaciones
por año y tipo de beneficiario.
================================================================================================"""

from database import crud

# Tipos de beneficiarios permitidos en el sistema.
TIPOS_VALIDOS = ("junta", "institucion", "hogar")


def validar_anio(anio):
    """Comprueba que el año sea un número entero válido."""
    if isinstance(anio, bool):
        raise ValueError("El año debe ser un número entero.")

    try:
        anio = int(anio)
    except (TypeError, ValueError):
        raise ValueError("El año debe ser un número entero.")

    if anio <= 0:
        raise ValueError("El año debe ser mayor que cero.")

    return anio


def validar_tipo(tipo):
    """Comprueba que el tipo de beneficiario sea válido."""
    if tipo is not None and tipo not in TIPOS_VALIDOS:
        raise ValueError(
            "Tipo inválido. Utilice: junta, institucion u hogar."
        )

    return tipo


def obtener_nombres_beneficiarios(tipo):
    """
    Consulta los beneficiarios activos y construye una relación
    entre su identificación y su nombre.
    """
    beneficiarios = crud.lista_beneficiarios(tipo)

    return {
        beneficiario.get("_id"): beneficiario.get("nombre", "Sin nombre")
        for beneficiario in beneficiarios
    }


def generar_reporte_distribucion(anio, tipo=None):
    """
    Genera el reporte de distribución de fondos.

    Presenta:
    - Tipo de beneficiario.
    - Nombre del beneficiario.
    - Monto solicitado.
    - Monto otorgado.
    - Estado de la distribución.
    - Motivo, cuando exista.
    """
    anio = validar_anio(anio)
    tipo = validar_tipo(tipo)

    tipos = [tipo] if tipo else TIPOS_VALIDOS
    resultados = []

    for tipo_actual in tipos:

        # Consulta los resultados guardados en MongoDB.
        registros = crud.lista_distribucion(anio, tipo_actual)

        # Obtiene los nombres de los beneficiarios.
        nombres = obtener_nombres_beneficiarios(tipo_actual)

        for registro in registros:
            identificacion = registro.get("beneficiario")

            resultados.append({
                "anio": anio,
                "tipo": tipo_actual,
                "beneficiario": identificacion,
                "nombre": nombres.get(
                    identificacion, identificacion
                ),
                "monto_solicitado": registro.get(
                    "monto_solicitado", 0
                ),
                "monto_otorgado": registro.get(
                    "monto_otorgado", 0
                ),
                "estado": registro.get("estado", ""),
                "motivo": registro.get("motivo", "")
            })

    return resultados


def generar_reporte_liquidaciones(anio, tipo=None):
    """
    Genera el reporte de liquidaciones.

    Presenta:
    - Tipo de beneficiario.
    - Nombre del beneficiario.
    - Monto solicitado.
    - Monto otorgado.
    - Monto aplicado.
    - Monto sin usar.

    Si no existe un informe de liquidación, los montos
    aplicado y sin usar se dejan como None.
    """
    anio = validar_anio(anio)
    tipo = validar_tipo(tipo)

    tipos = [tipo] if tipo else TIPOS_VALIDOS
    resultados = []

    for tipo_actual in tipos:

        # Consulta la distribución y las liquidaciones del año.
        distribuciones = crud.lista_distribucion(
            anio, tipo_actual
        )

        liquidaciones = crud.lista_liquidaciones(
            anio, tipo_actual
        )

        nombres = obtener_nombres_beneficiarios(tipo_actual)

        # Organiza las liquidaciones por identificación.
        liquidaciones_por_beneficiario = {
            registro.get("beneficiario"): registro
            for registro in liquidaciones
        }

        for distribucion in distribuciones:

            identificacion = distribucion.get("beneficiario")

            liquidacion = liquidaciones_por_beneficiario.get(
                identificacion
            )

            monto_otorgado = float(
                distribucion.get("monto_otorgado", 0)
            )

            # Si existe liquidación, calcula el monto sin usar.
            if liquidacion is not None:
                monto_aplicado = float(
                    liquidacion.get("monto_aplicado", 0)
                )
                monto_sin_usar = (
                    monto_otorgado - monto_aplicado
                )
            else:
                monto_aplicado = None
                monto_sin_usar = None

            resultados.append({
                "anio": anio,
                "tipo": tipo_actual,
                "beneficiario": identificacion,
                "nombre": nombres.get(
                    identificacion, identificacion
                ),
                "monto_solicitado": distribucion.get(
                    "monto_solicitado", 0
                ),
                "monto_otorgado": monto_otorgado,
                "monto_aplicado": monto_aplicado,
                "monto_sin_usar": monto_sin_usar,
                "liquidacion_entregada": liquidacion is not None
            })

    return resultados

def generar_resumen_distribucion(anio, tipo=None):
    """
    Calcula los totales generales de una distribución.
    """
    registros = generar_reporte_distribucion(anio, tipo)

    return {
        "anio": validar_anio(anio),
        "cantidad_beneficiarios": len(registros),
        "total_solicitado": sum(
            float(r["monto_solicitado"]) for r in registros
        ),
        "total_otorgado": sum(
            float(r["monto_otorgado"]) for r in registros
        ),
        "aprobados": sum(
            1 for r in registros if r["estado"] == "aprobado"
        ),
        "rechazados": sum(
            1 for r in registros if r["estado"] == "rechazado"
        )
    }


def generar_resumen_liquidaciones(anio, tipo=None):
    """
    Calcula los totales de los informes de liquidación.
    """
    registros = generar_reporte_liquidaciones(anio, tipo)

    liquidaciones_entregadas = [
        r for r in registros if r["liquidacion_entregada"]
    ]

    return {
        "anio": validar_anio(anio),
        "cantidad_beneficiarios": len(registros),
        "liquidaciones_entregadas": len(
            liquidaciones_entregadas
        ),
        "liquidaciones_pendientes": (
            len(registros) - len(liquidaciones_entregadas)
        ),
        "total_solicitado": sum(
            float(r["monto_solicitado"]) for r in registros
        ),
        "total_otorgado": sum(
            float(r["monto_otorgado"]) for r in registros
        ),
        "total_aplicado": sum(
            r["monto_aplicado"]
            for r in liquidaciones_entregadas
        ),
        "total_sin_usar": sum(
            r["monto_sin_usar"]
            for r in liquidaciones_entregadas
        )
    }