"""Descarga de datos y contraste independiente con otra consulta o archivo."""
from datetime import date
import pandas as pd
import streamlit as st
from requests import RequestException
from datos import consultar, convertir
from logica import limpiar
from interfaz import titulo, filtros

@st.cache_data(ttl=3600,show_spinner=False,max_entries=16)
def en_linea(ciudad, inicio, fin):
    return convertir(consultar(ciudad,inicio,fin))

def comprobar(df,q):
    foco,anio,mes,dias=q.foco,q.anio,q.mes,q.dias
    st.subheader('Contrastar una fuente con la serie histórica')
    st.write('Elige el CSV de una o varias ciudades o consulta otra vez la API. Esta comprobación conserva el análisis original.')
    modo = st.radio('Origen de la comprobación',['Archivo CSV','Open-Meteo'], horizontal=True)
    try:
        if modo=='Archivo CSV':
            archivo = st.file_uploader('Datos diarios en °C y mm. Usa ciudad, fecha (AAAA-MM-DD), temperatura y precipitacion.', type='csv')
            if archivo is None:
                st.caption('Puedes reutilizar la descarga de la pestaña Descargas.')
                return
            entrada = pd.read_csv(archivo)
        else:
            with st.form('verificar'):
                st.write(f'Consulta diaria para {foco}. El servidor conserva cada respuesta durante una hora.')
                fechas = st.date_input('Desde y hasta', (date(anio,mes,dias[0]),date(anio,mes,dias[1])),
                                       min_value=date(1991,1,1),max_value=date(2024,12,31),format='DD/MM/YYYY')
                enviar = st.form_submit_button('Consultar ERA5')
            if not enviar:
                return
            if len(fechas)!=2 or (fechas[1]-fechas[0]).days>365:
                st.warning('Elige ambas fechas y un máximo de 366 días.')
                return
            with st.spinner('Consultando la serie diaria…'):
                entrada = en_linea(foco,*fechas)
        datos, q = limpiar(entrada)
        if datos.empty:
            st.warning('Sin claves válidas. Revisa la ciudad y las fechas de 1991 a 2024.')
            return
        base = datos.merge(df,on=['ciudad','fecha'],how='left',suffixes=('','_base'),validate='one_to_one')
        for campo in ('temperatura','precipitacion'):
            base['dif_'+campo] = (base[campo]-base[campo+'_base']).round(3)
        distintas = base[['dif_temperatura','dif_precipitacion']].ne(0).any(axis=1).sum()
        aviso=st.warning if distintas or q['aceptadas']!=q['recibidas'] else st.success
        aviso(f"{len(base)} de {len(entrada)} filas admitidas. {distintas} con diferencias o valores ausentes.")
        st.dataframe(base[['ciudad','fecha','temperatura','precipitacion','dif_temperatura','dif_precipitacion']],hide_index=True)
        st.json(q,expanded=False)
    except (ValueError,KeyError,TypeError,OSError,RequestException):
        st.error('No se pudo validar la fuente. Comprueba los encabezados del CSV o la conexión. La serie local sigue disponible.')


def centro(df):
    titulo('Datos','Centro de datos')
    consulta=filtros(df)
    actual,tabla=consulta.actual,consulta.tabla
    mes,dias,ref,umbral=consulta.mes,consulta.dias,consulta.ref,consulta.umbral
    descargas,validar=st.tabs(['Descargas','Verificar fuente'])
    with descargas:
        st.subheader(f'Cobertura de {consulta.contexto}')
        st.success(f'{len(actual)} de {len(consulta.ciudades)*(dias[1]-dias[0]+1)} registros diarios disponibles para la selección.')
        st.dataframe(tabla[['ciudad','t','mm','dias_lluvia','n_t','n_p']].round(1).rename(columns={
            'ciudad':'Ciudad','t':'Media (°C)','mm':'Acumulado (mm)','dias_lluvia':'Días sobre umbral',
            'n_t':'Días con temperatura','n_p':'Días con dato (mm)'}),hide_index=True,width='stretch')
        with st.expander('Ver registros diarios'):
            texto = st.text_input('Buscar ciudad')
            seleccion=actual[actual.ciudad.str.contains(texto,case=False,regex=False)]
            if seleccion.empty:
                st.warning('Ninguna ciudad coincide con la búsqueda.')
            else:
                st.dataframe(seleccion,hide_index=True,width='stretch')
        st.caption('Las descargas incluyen todas las ciudades del filtro de ciudades. El CSV comparativo incluye la referencia y las diferencias.')
        x,y,z=st.columns(3)
        x.download_button('Diario CSV',actual.to_csv(index=False).encode('utf-8-sig'),'diario.csv','text/csv')
        y.download_button('Diario Parquet',actual.to_parquet(index=False,compression='zstd'),'diario.parquet','application/octet-stream')
        z.download_button('Comparación CSV',tabla.assign(mes=mes,desde=dias[0],hasta=dias[1],referencia=ref,umbral_mm=umbral).to_csv(index=False).encode('utf-8-sig'),'comparacion.csv','text/csv')
    with validar:
        comprobar(df,consulta)
