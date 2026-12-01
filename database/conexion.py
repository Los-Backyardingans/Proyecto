"""================================================================================================
Institute....: Universidad Técnica Nacional
Headquarters.: Pacífico
Career.......: Tecnologías de la Información
Period.......: 3-2026
Document.....: conexion.py
Professor....: Jorge Ruiz (york)
Student......: Sharon Olivares Castro
================================================================================================"""

import pymongo

conex = pymongo.MongoClient(host=['127.0.0.1:27017'], username='admin', password='parda99*')
db = conex.Municipalidad_Puntarenas

COLECCION = {'junta': 'juntas',
             'institucion': 'instituciones',
             'hogar': 'hogares'}

def prueba_conexion():
    try:
        conex.admin.command('ping')
        print('Conexión exitosa a la base de datos: {0}'.format(db.name))
        return True
    except Exception as e:
        print("Error: {0} {1}".format(type(e), e))
        return False