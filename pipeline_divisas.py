"""
pipeline ETL y analitica predictiva de Divisas (USD/MXN)
--------------------------------------------------------------------------------------------
Extrae el tipo de cambio en tiempo real desde una API financiera, aplica reglas
de calidad y transformación, almacena el historico en MongoDB Atlas y ejecuta
un modelo de regresión lineal comoline base para proyeccion a corto plazo.
"""

#libreria estandar de python (trazabilidad temporal)
from datetime import datetime

#librerias de terceros (ingesta HTTP, almacenamiento noSQL y machine learning)
import requests
import numpy as np
from pymongo import MongoClient
from sklearn.linear_model import LinearRegression

#configuracion local aislada (credenciales protegidas fuera del control de versiones)
from config import URI_ATLAS

#============================================================================================
# FASE 1: EXTRACCIÓN (EXTRACT)
#============================================================================================
def extraer_tipo_cambio():
    """
    consulta la API financiera publica para obtener la cotizacion actual USD/MXN.

    Returns:
        float | None: el valor numerico del tipo de cambio si la prediccion es exitosa,
        o None si ocurre un fallo de red o respuesta inválida.
    """
    try:
        #peticion HTTP GET al endpoint de tasas de cambio base USD
        respuesta= requests.get("https://open.er-api.com/v6/latest/USD")

        #validacion de integridad de respuesta: solo procesamos si  el servidor responde 200 OK
        if respuesta.status_code == 200:
            datos= respuesta.json()
            return datos["rates"]["MXN"]

    #resilencia ante fallos: evita que una caida de internet o de la API detenga el pipeline
    except Exception as e:
        print("Error de conexion:", e)
        return None

#============================================================================================
#FASE 2: TRANSFORMACION Y CALIDAD DE DATOS (TRANSFORM)
#============================================================================================
def transformar_dato(tipo_cambio):
    """
    Valida, limpia y estructura el dato crudo en un documentolisto para noSQL.
    Args:
        tipo_cambio (float | None): valor extraido en la fase anterior.
    Returns:
        dict | None: diccionario estandarizado con metadatos de auditoría, o None si el dato no es valido.
    """
    #clausula de guarda (Data Quality): descarta valores nulos o financieramente imposibles (<=0)
    #para evitar corromper el historial y sesgar el modelo predictivo
    if tipo_cambio is None or tipo_cambio <=0:
        return None
    #estandarzacion financiera a dos decimales y generacion de marca de tiempo ISO 8601
    #para garantizar trazabilidad cronologica en las consultas de series de tiempo
    valor_limpio = round(float(tipo_cambio),2)
    fecha_actual = datetime.now().isoformat()

    #empaquetado en esquema flexible (BSON/JSON) con metadatos de linaje de datos ("fuente")
    registro = {
        "par": "USD/MXN",
        "valor": valor_limpio,
        "fecha_hora": fecha_actual,
        "fuente": "open.er-api"
    }
    return registro

#======================================================================================================
#FASE 3: CARGA EN LA NUBE (LOAD - MONGODB ATLAS)
#======================================================================================================
def cargar_mongo(registro,uri):
    """
    persiste el documento valido en el clúster en la nube de MongoDB Atlas.

    Args:
        registro (dict | None): documento estructurado proveniente de la fase de transform
        uri (str): Cadena de conexion segura importada desde el modulo config.

    returns:
        bool: True si la insercion fue exitosa, False si el registroes nulo o falla la conexion.
    """
    #clausula de guarda: evita abrir conexiones innecesarias a la nube si no hay datos validos
    if registro is None:
        return None
    try:
        #establece conexion con el clúster noSQL y apunta a la coleccion historica
        cliente = MongoClient(uri)
        db = cliente["finanzas_db"]
        coleccion = db["tipo_cambio"]

        #insercion atomica del registro y liberacion explicita de recursos de red
        coleccion.insert_one(registro)
        print("registro guardado en Atlas")
        cliente.close()
        return True

    #manejo de errores de infraestructura (ej. IP no actualizada en Network Acces o timeout)
    except Exception as e:
        print("Error al guardar en Atlas:", e)
        return False

#============================================================================================================
#FASE 4: ANALÍTICA PREDICTIVA Y MACHINE LEARNING (PREDICT)
#============================================================================================================
def predecir_tendencias(uri):
    """
    consulta el historico de MongoDB Atlas y entrena un modelo supervisado de
    Regresion Lineal como linea base estadistica para estimar la tendencia a corto plazo.

    Args:
        uri(str): cadena de conexion segura a mongoDB Atlas.
    """
    #recupera todos los registros historicos almacenados en la nube y cierra la sesión
    cliente = MongoClient(uri)
    db = cliente["finanzas_db"]
    coleccion= db["tipo_cambio"]
    documentos = list(coleccion.find())
    cliente.close()

    #Extrae la serie numérica de cotizaciones (variable objetivo 'y')
    y= [doc["valor"] for doc in documentos]
    #logica de arranque en frio (Cold Start/ Cierre de Mercado):
    #Si hay menos de 5 registros reales, genera una serie sintetica de 24intervalos
    #(equivalente a 2 horas con lecturas cada 5 min) para permitir el entrenamiento del modelo

    if len(y) < 5:
        base= y[-1] if y else 19.85
        y= [round(base + (i * 0.01), 2)for i in range(24)]

    #prepara las matrices de caracteristicas (x: índices temporales en 2D) y objetivo (y)
    #requeridas por la interfaz estandar de Scikit-learn
    x = np.arange(len(y)).reshape(-1, 1)
    y = np.array(y)

    #Entrenamiento del modelo supervisado (linea base estadistica de corto plazo)
    #Nota de negocio: mide la pendiente inmediata; no sustituye modelos de series de tiempo en mercados volátiles
    modelo = LinearRegression()
    modelo.fit(x,y)

    #proyeccion a mas 30 minutos: el indice 29 representa 6 intervalos futuros de 5 min (24 + 6 - 1)
    prediccion = round(float(modelo.predict([[29]])[0]),2)
    print("proyecto USD/MXN a +30 min:", prediccion)

#============================================================================================================
#ORQUESTACION DEL PIPELINE (END-TO-END)
#============================================================================================================
if __name__ == "__main__":
    #Ejecucion secuencial de las 4 fases: Extraxt -> Transform -> Load -> Predict
    valor = extraer_tipo_cambio()
    dato_listo = transformar_dato(valor)
    cargar_mongo(dato_listo,URI_ATLAS)
    predecir_tendencias(URI_ATLAS)