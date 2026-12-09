
from flask import Blueprint, request, jsonify
from services.liquidaciones_service import leer_liquidacion, calcular_resumen
from database import crud


liquidaciones_bp = Blueprint('liquidaciones', __name__)


@liquidaciones_bp.route('/liquidaciones/leer', methods=['POST'])
def cargar_liquidacion():

    if 'archivo' not in request.files:
        return jsonify({
            'error': 'Debe seleccionar un archivo Excel.'
        }), 400

    archivo = request.files['archivo']

    if not archivo.filename:
        return jsonify({
            'error': 'Debe seleccionar un archivo Excel.'
        }), 400

    if not archivo.filename.lower().endswith('.xlsx'):
        return jsonify({
            'error': 'El archivo debe tener formato .xlsx.'
        }), 400

    try:
        datos = leer_liquidacion(archivo)

        return jsonify({
            'mensaje': 'Archivo leído correctamente.',
            'liquidacion': datos
        }), 200

    except ValueError as error:
        return jsonify({'error': str(error)}), 400

    except Exception as error:
        return jsonify({'error': str(error)}), 500


@liquidaciones_bp.route('/liquidaciones/guardar', methods=['POST'])
def guardar_liquidacion():

    if 'archivo' not in request.files:
        return jsonify({
            'error': 'Debe seleccionar un archivo Excel.'
        }), 400

    archivo = request.files['archivo']

    if not archivo.filename:
        return jsonify({
            'error': 'Debe seleccionar un archivo Excel.'
        }), 400

    if not archivo.filename.lower().endswith('.xlsx'):
        return jsonify({
            'error': 'El archivo debe tener formato .xlsx.'
        }), 400

    tipo = request.form.get('tipo', '').strip().lower()
    beneficiario = request.form.get('beneficiario', '').strip()
    fecha_entrega = request.form.get('fecha_entrega', '').strip()

    if tipo not in ['junta', 'institucion', 'hogar']:
        return jsonify({
            'error': 'Tipo de beneficiario no válido.'
        }), 400

    if not beneficiario or not fecha_entrega:
        return jsonify({
            'error': 'Faltan datos para guardar la liquidación.'
        }), 400

    try:
        registro = crud.lee_beneficiario(tipo, beneficiario)

        if registro is None:
            return jsonify({
                'error': 'El beneficiario no está registrado.'
            }), 404

        datos = leer_liquidacion(archivo)

        anio_presupuesto = int(datos['anio'])
        anio_liquidacion = anio_presupuesto - 1

        if anio_liquidacion <= 0:
            return jsonify({
                'error': 'El año de liquidación no es válido.'
            }), 400

        monto_aplicado = float(datos['total_asignado'])

        if monto_aplicado < 0:
            return jsonify({
                'error': 'El monto aplicado no puede ser negativo.'
            }), 400

        distribuciones = crud.lista_distribucion(
            anio_liquidacion,
            tipo,
            'aprobado'
        )

        distribucion = next(
            (item for item in distribuciones
             if str(item.get('beneficiario')) == str(beneficiario)),
            None
        )

        if distribucion is None:
            return jsonify({
                'error': 'El beneficiario no tiene una distribución aprobada para este año.'
            }), 404

        monto_otorgado = float(distribucion.get('monto_otorgado', 0))

        if monto_aplicado > monto_otorgado:
            return jsonify({
                'error': 'El monto aplicado supera el monto otorgado.'
            }), 400

        monto_sin_usar = monto_otorgado - monto_aplicado

        resultado = crud.guarda_liquidacion(
            anio_liquidacion,
            tipo,
            beneficiario,
            fecha_entrega,
            monto_aplicado,
            datos['detalle']
        )

        if not resultado:
            return jsonify({
                'error': 'No se pudo guardar la liquidación.'
            }), 500

        return jsonify({
            'mensaje': 'Liquidación guardada correctamente.',
            'anio': anio_liquidacion,
            'institucion': datos['institucion'],
            'monto_otorgado': monto_otorgado,
            'monto_aplicado': monto_aplicado,
            'monto_sin_usar': monto_sin_usar
        }), 201

    except ValueError as error:
        return jsonify({'error': str(error)}), 400

    except Exception as error:
        return jsonify({'error': str(error)}), 500


@liquidaciones_bp.route('/liquidaciones/resumen', methods=['POST'])
def resumen_liquidacion():

    datos = request.get_json()

    if not datos:
        return jsonify({
            'error': 'Debe enviar los datos de la liquidación.'
        }), 400

    try:
        resumen = calcular_resumen(
            datos,
            datos.get('tipo', ''),
            datos.get('monto_otorgado', 0),
            datos.get('monto_aplicado', 0)
        )

        return jsonify({
            'mensaje': 'Resumen generado correctamente.',
            'resumen': resumen
        }), 200

    except (ValueError, TypeError) as error:
        return jsonify({'error': str(error)}), 400
