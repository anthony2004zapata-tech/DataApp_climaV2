"""CostaPerú · Ejecutar desde la carpeta del proyecto con streamlit run app.py."""
import json
from time import perf_counter
import pandas as pd
import streamlit as st
from datos import DATOS
from interfaz import estilo, menu, pie
from paneles import portada, resumen, geografico, variable, eventos, calidad
from centro import centro

st.set_page_config(page_title='CostaPerú', page_icon=':material/waves:', layout='wide', initial_sidebar_state='auto')
estilo()

@st.cache_data(show_spinner=False,max_entries=2)
def cargar(version):
    return pd.read_parquet(DATOS/'clima.parquet')

try:
    archivo_datos = DATOS/'clima.parquet'
    inicio = perf_counter()
    with st.spinner('Leyendo la serie de la costa…'):
        df = cargar(archivo_datos.stat().st_mtime_ns)
    demora = (perf_counter()-inicio)*1000
    control = json.loads((DATOS/'calidad.json').read_text(encoding='utf-8'))
except (ValueError, OSError, KeyError):
    st.error('La serie local no está disponible. Ejecuta python preparar_datos.py desde la carpeta del proyecto.')
    st.stop()

def inicio_atlas():
    portada(df,paginas)

def dashboard():
    resumen(df)

def mapa():
    geografico(df)

def temperaturas():
    variable(df,False)

def lluvias():
    variable(df,True)

def el_nino():
    eventos(df)

def calidad_datos():
    calidad(df,control,demora)

def archivos():
    centro(df)

rutas=[
    ('inicio','Inicio','home',inicio_atlas),
    ('resumen','Dashboard ejecutivo','dashboard',dashboard),
    ('mapa','Mapa interactivo','map',mapa),
    ('temperaturas','Temperaturas','device_thermostat',temperaturas),
    ('precipitaciones','Precipitaciones','rainy',lluvias),
    ('episodios','Fenómeno El Niño','waves',el_nino),
    ('calidad','Calidad de datos','fact_check',calidad_datos),
    ('datos','Centro de datos','database',archivos),
]
paginas={ruta:st.Page(funcion,title=titulo,icon=f':material/{icono}:',url_path=ruta,default=ruta=='inicio')
         for ruta,titulo,icono,funcion in rutas}
pagina=st.navigation(list(paginas.values()),position='hidden')
menu(paginas,pagina.url_path or 'inicio')
pagina.run()
pie()
