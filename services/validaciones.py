"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: validaciones.py
Professor....: Jorge Ruiz (york)
Student......: Ivannia Arrieta Porras
================================================================================================"""

#Este archivo valida los datos del plan de inversión antes de guardarlos (sin tocar archivos ni la base de datos
# directamente), asegurando que sea el formulario correcto del año siguiente, que esté completo,que los cálculos cuadren
# y que se haya entregado a tiempo;sitodo está bien devuelve True y si hay errores lanza un ValueError para
#  frenar el registro.