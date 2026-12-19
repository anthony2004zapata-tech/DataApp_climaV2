# CostaPerú | Atlas de El Niño costero

Proyecto aplicativo del grupo 2, Lenguaje de Ciencia de Datos II, Cibertec.
El tablero compara la lluvia acumulada y la temperatura media entre años para cuatro puntos del Perú. La serie histórica abarca 1991 a 2024. Una fila corresponde a una ciudad y una fecha en hora de Lima.

## Ejecutar en Windows

Extrae la carpeta completa en una ruta corta. Por ejemplo, C:\Clima. Con Python 3.12 instalado, abre INICIAR.cmd en esta carpeta. La primera instalación requiere Internet. Para usar VS Code, elige Archivo > Abrir carpeta y selecciona Costa_El_Nino, donde se encuentran app.py y requirements.txt. En una terminal de PowerShell ejecuta, por separado:

    py -3.12 --version
    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe -m streamlit run app.py --server.address=127.0.0.1

Si el entorno existe, omite el segundo comando. Sigue la URL local que muestra Streamlit. Ctrl+C detiene la ejecución. También puedes elegir el intérprete .venv en VS Code y pulsar F5 con la extensión Python Debugger instalada. La versión probada es Python 3.12.10. Para reproducir las versiones transitivas de la prueba en Windows, instala requirements-lock.txt en un entorno nuevo.

## Un recorrido por las ocho páginas

1. En Inicio selecciona Abrir dashboard. La opción Equipo y metodología identifica a los integrantes y las fuentes.
2. En Dashboard ejecutivo deja marzo de 2023 con las cuatro ciudades y los 31 días. Las tarjetas muestran Chiclayo. En Comparar con, cambia Media 1991–2020 por 2017. La lluvia acumulada baja un 30,2 % y el máximo diario aumenta un 32,0 %. Filtros permite cambiar los días, el umbral y las ciudades.
3. El Mapa interactivo muestra las cuatro ubicaciones. Puedes cambiar entre lluvia y temperatura. Si no se cargan los recursos del mapa, despliega la tabla de coordenadas.
4. Temperaturas muestra series diarias y la evolución de la ciudad destacada durante 34 años.
5. En Precipitaciones revisa el mapa de calor. El 10 de marzo de 2023 se estimaron 58,6 mm en Chiclayo. Prueba también Serie diaria y Distribución.
6. Fenómeno El Niño compara los marzos completos de 1998, 2017 y 2023. La vista conserva el periodo de estudio independientemente de los filtros generales.
7. Calidad de datos revisa el calendario, las claves y los valores nulos. Muestra el almacenamiento y el tiempo de lectura de la sesión.
8. En Centro de datos descarga Diario CSV. En Verificar fuente vuelve a cargarlo. El archivo completo de marzo de 2023 tiene 124 filas. La alternativa Open-Meteo consulta la API y puede reflejar revisiones del proveedor.

Las vistas analíticas comparten la selección dentro de la misma sesión. Filtros > Restablecer filtros recupera los valores iniciales. El cambio de mes vuelve a seleccionar todos sus días comparables.

## Organización

- app.py registra y ejecuta las páginas con st.navigation.
- interfaz.py gestiona los filtros, el menú, las variaciones y la lectura automática.
- paneles.py reúne las vistas de análisis. graficos.py usa Plotly y Folium.
- centro.py permite exportar, subir y verificar datos.
- datos.py y preparar_datos.py realizan la consulta y la preparación. logica.py contiene las reglas y agregaciones.
- static contiene el diseño, la marca institucional y la imagen de portada generada con IA con fines ilustrativos. Mantén la carpeta .streamlit con su config.toml para servir estos recursos al ejecutar desde la raíz del proyecto.

## Reconstrucción y control

    .\.venv\Scripts\python.exe preparar_datos.py
    .\.venv\Scripts\python.exe -m unittest discover -s tests -v
    .\.venv\Scripts\python.exe medir.py

El primer comando reconstruye el conjunto a partir de los cuatro JSON conservados y de datos/enfen.csv. Con la opción --actualizar vuelve a consultar la API y reemplaza los archivos si la validación del lote tiene éxito. Guarda una copia antes de refrescar si necesitas reproducir este corte. El registro calidad.json conserva las consultas UTC, los tamaños y las huellas SHA-256. El cronómetro mide medianas de 15 repeticiones tras una ejecución de calentamiento. El tiempo de lectura excluye el navegador y la red.

## Fuentes y alcance

- [API histórica de Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api), ERA5 de ECMWF, a través de Open-Meteo. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Los datos originales se filtran, normalizan y agregan por ciudad. Las coordenadas son puntos de consulta. Las celdas de reanálisis no equivalen a estaciones.
- [Nota Técnica ENFEN 01-2024](https://enfen.imarpe.gob.pe/notas-tecnicas/), tablas 3 y 4. Transcripción de 29 intervalos que intersectan la serie. El programa expande los meses y asigna la magnitud del episodio. Sin episodio catalogado no equivale a una medición neutral del ICEN.
- [Natural Earth, países 1:50 millones](https://www.naturalearthdata.com/downloads/50m-cultural-vectors/50m-admin-0-countries/), polígono de Perú en datos/peru.geojson. Uso ilustrativo.
- La media de referencia incluye todos los años de 1991 a 2020. Para febrero se comparan 28 días. Para el resumen no se admiten periodos incompletos. La diferencia se calcula antes de redondear. El umbral es estrictamente mayor que el valor elegido. Este análisis histórico no atribuye causalidad ni emite alertas.

## Opción de publicación

Sube el contenido de esta carpeta a tu repositorio conservando datos/ y .streamlit/config.toml. Excluye .venv y __pycache__. En [Streamlit Community Cloud](https://share.streamlit.io/) selecciona el repositorio y la rama real, archivo principal app.py, Python 3.12. Verifica la carga y la descarga con el caso anterior. El despliegue probado para la entrega es local.
