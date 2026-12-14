# Pipeline ETL y Analítica Predictiva de Divisas (USD/MXN)

Pipeline de Ingeniería de Datos de extremo a extremo (*End-to-End*) desarrollado en Python. Extrae el tipo de cambio en tiempo real desde una API financiera, transforma y valida los datos, los almacena en la nube mediante MongoDB Atlas y ejecuta un modelo de aprendizaje automático (*Machine Learning*) para proyectar tendencias a corto plazo.

## Arquitectura del Flujo

`API Pública (ExchangeRate)` ➔ `Python (ETL & Validación)` ➔ `MongoDB Atlas (NoSQL Cloud)` ➔ `Scikit-Learn (Regresión Lineal)`

1. **Extracción (`Extract`):** Consulta la API pública (`https://er-api.com`) con manejo de excepciones de red y validación de códigos de estado HTTP.
2. **Transformación (`Transform`):** Limpia los datos mediante cláusulas de guarda (descartando valores nulos o negativos), estandariza a 2 decimales e incorpora trazabilidad temporal con marcas de tiempo en formato ISO 8601.
3. **Carga (`Load`):** Inserta los documentos estructurados en un clúster de MongoDB Atlas (`finanzas_db.tipo_cambio`), aislando las credenciales mediante módulos ignorados por el control de versiones.
4. **Analítica Predictiva (`Predict`):** Recupera el histórico reciente de MongoDB, completa ventanas de tiempo en caso de inactividad de mercado y entrena un modelo supervisado de Regresión Lineal para estimar el valor a +30 minutos.

## Instalación y Configuración

1. **Clonar el repositorio:**
   ```bash
   git clone https://github.com
   cd etl-divisas-usd-mxn
   ```

2. **Crear y activar el entorno virtual:**
   ```bash
   python -m venv .venv
   # En Windows:
   .venv\Scripts\activate
   # En macOS/Linux:
   source .venv/bin/activate
   ```

3. **Instalar dependencias:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configurar credenciales:**
   * Duplica el archivo `config.example.py` y renómbralo a `config.py`.
   * Reemplaza `<usuario>`, `<password>` y `<cluster>` con tu cadena de conexión de MongoDB Atlas.
   * Verifica que tu dirección IP esté autorizada en *Network Access* dentro de Atlas.

5. **Ejecutar el pipeline:**
   ```bash
   python pipeline_divisas.py
   ```

## Evidencia de Ejecución

> *(Nota: Una vez subido a GitHub, edita este archivo desde el ícono del lápiz en la web y arrastra aquí la captura de tu consola mostrando `registro guardado en Atlas` y `proyecto USD/MXN a +30 min: 20.14`).*

## Nota de Criterio Financiero y Técnico

El modelo de **Regresión Lineal Simple** implementado funciona exclusivamente como una **línea base (*baseline*) estadística** para detectar la pendiente inmediata en ventanas muy cortas (2 horas). Dado que los mercados cambiarios son estocásticos y altamente sensibles a eventos macroeconómicos, este modelo **no sustituye** a arquitecturas avanzadas de series de tiempo (como ARIMA, Prophet o redes LSTM) ni constituye asesoría financiera para operar en mercados reales.
