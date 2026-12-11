"""
================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: liquidaciones_routes.py
Professor....: Jorge Ruiz (york)
Student......: John Abarca Barquero
================================================================================================
"""

from flask import Blueprint, request, jsonify
from services.liquidaciones_service import leer_liquidacion, calcular_resumen
from database import crud


# Crea el Blueprint para agrupar las rutas de liquidaciones.
liquidaciones_bp = Blueprint('liquidaciones', __name__)


# Recibe un archivo Excel y devuelve los datos extraídos sin guardarlos.
@liquidaciones_bp.route('/liquidaciones/leer', methods=['POST'])
def cargar_liquidacion():

    # Comprueba que se haya enviado un archivo.
    if 'archivo' not in request.files:
        return jsonify({
            'error': 'Debe seleccionar un archivo Excel.'
        }), 400

    archivo = request.files['archivo']

    # Comprueba que el archivo tenga un nombre.
    if not archivo.filename:
        return jsonify({
            'error': 'Debe seleccionar un archivo Excel.'
        }), 400

    # Comprueba que el archivo tenga la extensión .csv o .xlsx.
    if not archivo.filename.lower().endswith(('.csv', '.xlsx')):
        return jsonify({
            'error': 'El archivo debe tener formato .csv o .xlsx.'
        }), 400

    try:
        # Lee el Excel y extrae la información de la liquidación.
        datos = leer_liquidacion(archivo)

        # Devuelve los datos extraídos en formato JSON.
        return jsonify({
            'mensaje': 'Archivo leído correctamente.',
            'liquidacion': datos
        }), 200

    # Devuelve los errores relacionados con los datos o el archivo.
    except ValueError as error:
        return jsonify({'error': str(error)}), 400

    # Devuelve otros errores internos que puedan ocurrir.
    except Exception as error:
        return jsonify({'error': str(error)}), 500


# Recibe el Excel, valida la información y guarda la liquidación.
@liquidaciones_bp.route('/liquidaciones/guardar', methods=['POST'])
def guardar_liquidacion():

    # Comprueba que se haya enviado un archivo.
    if 'archivo' not in request.files:
        return jsonify({
            'error': 'Debe seleccionar un archivo Excel.'
        }), 400

    archivo = request.files['archivo']

    # Comprueba que el archivo tenga un nombre.
    if not archivo.filename:
        return jsonify({
            'error': 'Debe seleccionar un archivo Excel.'
        }), 400

    # Comprueba que el archivo tenga la extensión .csv o .xlsx.
    if not archivo.filename.lower().endswith(('.csv', '.xlsx')):
        return jsonify({
            'error': 'El archivo debe tener formato .csv o .xlsx.'
        }), 400

    # Obtiene los datos enviados mediante el formulario.
    tipo = request.form.get('tipo', '').strip().lower()
    beneficiario = request.form.get('beneficiario', '').strip()
    fecha_entrega = request.form.get('fecha_entrega', '').strip()

    # Comprueba que el tipo de beneficiario sea válido.
    if tipo not in ['junta', 'institucion', 'hogar']:
        return jsonify({
            'error': 'Tipo de beneficiario no válido.'
        }), 400

    # Comprueba que se hayan proporcionado los datos necesarios.
    if not beneficiario or not fecha_entrega:
        return jsonify({
            'error': 'Faltan datos para guardar la liquidación.'
        }), 400

    try:
        # Busca al beneficiario en la colección correspondiente.
        registro = crud.lee_beneficiario(tipo, beneficiario)

        # Comprueba que el beneficiario esté registrado.
        if registro is None:
            return jsonify({
                'error': 'El beneficiario no está registrado.'
            }), 404

        # Lee los datos del archivo Excel.
        datos = leer_liquidacion(archivo)

        # El año que se liquida es el mismo del presupuesto del periodo del Excel
        # ("2026 - 2027" = presupuesto 2027, el que se distribuyó con anio 2027).
        anio_liquidacion = int(datos['anio'])

        # Comprueba que el año de liquidación sea válido.
        if anio_liquidacion <= 0:
            return jsonify({
                'error': 'El año de liquidación no es válido.'
            }), 400

        # Obtiene el monto aplicado que aparece en el Excel.
        monto_aplicado = float(datos['total_asignado'])

        # Comprueba que el monto aplicado no sea negativo.
        if monto_aplicado < 0:
            return jsonify({
                'error': 'El monto aplicado no puede ser negativo.'
            }), 400

        # Consulta las distribuciones aprobadas para ese año y tipo.
        distribuciones = crud.lista_distribucion(
            anio_liquidacion,
            tipo,
            'aprobado'
        )

        # Busca la distribución que corresponde al beneficiario.
        distribucion = next(
            (item for item in distribuciones
             if str(item.get('beneficiario')) == str(beneficiario)),
            None
        )

        # Comprueba que el beneficiario tenga una distribución aprobada.
        if distribucion is None:
            return jsonify({
                'error': 'El beneficiario no tiene una distribución aprobada para este año.'
            }), 404

        # Obtiene el monto que se le otorgó al beneficiario.
        monto_otorgado = float(distribucion.get('monto_otorgado', 0))

        # Comprueba que el monto aplicado no supere el monto otorgado.
        if monto_aplicado > monto_otorgado:
            return jsonify({
                'error': 'El monto aplicado supera el monto otorgado.'
            }), 400

        # Calcula cuánto dinero quedó sin utilizar.
        monto_sin_usar = monto_otorgado - monto_aplicado

        # Guarda la liquidación en la base de datos.
        resultado = crud.guarda_liquidacion(
            anio_liquidacion,
            tipo,
            beneficiario,
            fecha_entrega,
            monto_aplicado,
            datos['detalle']
        )

        # Comprueba que el proceso de guardado haya sido exitoso.
        if not resultado:
            return jsonify({
                'error': 'No se pudo guardar la liquidación.'
            }), 500

        # Devuelve la confirmación y el resumen de los montos.
        return jsonify({
            'mensaje': 'Liquidación guardada correctamente.',
            'anio': anio_liquidacion,
            'institucion': datos['institucion'],
            'monto_otorgado': monto_otorgado,
            'monto_aplicado': monto_aplicado,
            'monto_sin_usar': monto_sin_usar
        }), 201

    # Devuelve los errores relacionados con valores o datos inválidos.
    except ValueError as error:
        return jsonify({'error': str(error)}), 400

    # Devuelve otros errores internos que puedan ocurrir.
    except Exception as error:
        return jsonify({'error': str(error)}), 500


# Recibe los datos de una liquidación y genera un resumen de sus montos.
@liquidaciones_bp.route('/liquidaciones/resumen', methods=['POST'])
def resumen_liquidacion():

    # Obtiene los datos enviados en formato JSON.
    datos = request.get_json()

    # Comprueba que se hayan enviado datos.
    if not datos:
        return jsonify({
            'error': 'Debe enviar los datos de la liquidación.'
        }), 400

    try:
        # Calcula el resumen utilizando los datos recibidos.
        resumen = calcular_resumen(
            datos,
            datos.get('tipo', ''),
            datos.get('monto_otorgado', 0),
            datos.get('monto_aplicado', 0)
        )

        # Devuelve el resumen generado.
        return jsonify({
            'mensaje': 'Resumen generado correctamente.',
            'resumen': resumen
        }), 200

    # Devuelve los errores cuando los valores no son válidos.
    except (ValueError, TypeError) as error:
        return jsonify({'error': str(error)}), 400