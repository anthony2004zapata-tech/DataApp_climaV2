"""Elementos de navegación y formato para todas las páginas."""
import calendar
from types import SimpleNamespace
from html import escape
import streamlit as st
from datos import BASE, CIUDADES, ENFEN
from logica import MESES, ventana, resumir, comparar, cambio_porcentual

def numero(x, dec=1):
    return f'{x:,.{dec}f}'.replace(',',' ').replace('.',',')

def signo(x,dec=1):
    return ('+' if round(x,dec)>0 else '') + numero(round(x,dec) or 0,dec)

def delta(x, base):
    pct = cambio_porcentual(x,base)
    return signo(pct)+' %' if pct is not None else signo(x-base)+' mm'

def estilo():
    st.html('<style>'+(BASE/'static'/'diseno.css').read_text(encoding='utf-8')+'</style>')

def menu(paginas, activa):
    with st.sidebar:
        st.markdown("""<div class="marca"><svg width="42" height="42" viewBox="0 0 42 42" aria-hidden="true">
        <path d="M8 20a13 13 0 0 1 26 0" fill="#ffa969"/>
        <path d="M2 22q6 -4 12 0t12 0t13 0M2 29q6 -4 12 0t12 0t13 0M7 36q4 -3 9 -1t11 0t8 -1"
        fill="none" stroke="#65e1c9" stroke-width="3.6" stroke-linecap="round"/></svg>
        <strong>Costa<span>Perú</span></strong></div>""",unsafe_allow_html=True)
        for idx, (clave,pagina) in enumerate(paginas.items()):
            encabezado={0:'General',2:'Exploración',6:'Datos'}.get(idx)
            if encabezado:
                st.html(f'<div class="grupo">{encabezado}</div>')
            with st.container(key='elegida' if clave==activa else 'nav_'+clave):
                st.page_link(pagina,width='stretch')
        st.html("""<div class="credito"><img alt="Cibertec" src="/app/static/cibertec.png">
        Lenguaje de Ciencia de Datos II<br>Grupo 2 &nbsp; · &nbsp; T4KO</div>""")

def titulo(grupo, nombre, leyenda='1991–2024'):
    st.html(f'<div class="head"><div><div class="over">{grupo}</div><h1>{nombre}</h1></div>'
            f'<span class="estado">Serie histórica &nbsp; {leyenda}</span></div>')

def foco_texto(etiqueta, titulo, texto):
    st.html(f'<div class="over">{etiqueta}</div><div class="enfoque">{titulo}</div>'
            f'<div class="historia">{texto}</div>')

def filas(items):
    st.html('<div>'+''.join(f'<div class="valor"><span>{escape(k)}</span><b>{escape(v)}</b></div>'
                             for k,v in items)+'</div>')

def grafico(fig):
    st.plotly_chart(fig,width='stretch',theme=None,config={'displaylogo':False,'displayModeBar':False,
                                                         'scrollZoom':False})

def pie():
    st.caption(f'[Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api) · ERA5, ECMWF  /  [ENFEN]({ENFEN}) · Tablas 3 y 4. Estimaciones históricas por punto de consulta. Uso académico.')

def restablecer():
    st.session_state.pop('consulta',None)
    st.session_state.reinicio=st.session_state.get('reinicio',0)+1

def filtros(df):
    """Los valores viajan entre páginas por separado de las claves de los widgets."""
    prev=st.session_state.get('consulta',{})
    prefijo=str(st.session_state.get('reinicio',0))
    with st.container(key='filtros'):
        a,b,c,d,e = st.columns([1.05,.85,1.26,1.06,1],vertical_alignment='bottom')
        mes = MESES.index(a.selectbox('Mes',[m.capitalize() for m in MESES],
            index=prev.get('mes',3)-1,key='mes'+prefijo).lower())+1
        opciones = list(range(2024,1990,-1))
        anio = b.selectbox('Año de análisis',opciones,index=opciones.index(prev.get('anio',2023)),key='anio'+prefijo)
        refs=['1991-2020']+[a for a in opciones if a!=anio]
        idx=refs.index(prev['ref']) if prev.get('ref') in refs else 0
        otro = c.selectbox('Comparar con',refs,index=idx,key='ref'+prefijo+str(anio),
                          format_func=lambda a:'Media 1991–2020' if isinstance(a,str) else str(a))
        with e.popover('Filtros',icon=':material/tune:',width='stretch'):
            ciudades = st.multiselect('Ciudades',list(CIUDADES),default=prev.get('ciudades',list(CIUDADES)),key='ciudades'+prefijo)
            tope = calendar.monthrange(2001,mes)[1]
            intervalo=prev['dias'] if prev.get('mes')==mes else (1,tope)
            dias = st.slider('Días del mes',1,tope,intervalo,key='dias'+prefijo+str(mes))
            if mes==2:
                st.caption('Se comparan los primeros 28 días de febrero.')
            umbral = st.number_input('Lluvia superior a (mm/día)',0,250,prev.get('umbral',10),1,key='umbral'+prefijo)
            st.caption('El umbral sirve para explorar los datos. No es una alerta oficial.')
            st.button('Restablecer filtros',on_click=restablecer,icon=':material/restart_alt:')
        if not ciudades:
            st.warning('Abre Filtros y selecciona por lo menos una ciudad.')
            st.stop()
        elegido=prev.get('foco','Chiclayo')
        foco=d.selectbox('Indicadores de',ciudades,index=ciudades.index(elegido) if elegido in ciudades else 0,key='foco'+prefijo)
    st.session_state.consulta=dict(mes=mes,anio=anio,ref=otro,dias=dias,umbral=umbral,ciudades=ciudades,foco=foco)
    vista = ventana(df, ciudades, mes, dias)
    r = resumir(vista, dias, umbral)
    tabla = comparar(r,anio,otro).set_index('ciudad').reindex(ciudades).reset_index()
    if tabla[['t','mm','t_ref','mm_ref']].isna().any().any():
        st.warning('Cobertura incompleta. Cambia de periodo o verifica la fuente.')
        st.stop()
    actual = vista[vista.anio==anio]
    fila = tabla.loc[tabla.ciudad==foco].iloc[0]
    ref = 'media 1991–2020' if isinstance(otro,str) else str(otro)
    contexto = f'{dias[0]}–{dias[1]} de {MESES[mes-1]} de {anio}'
    st.html(f'<div class="head"><div class="clave"><b>{foco}</b> &nbsp; / &nbsp; {contexto} &nbsp; · &nbsp; Base de comparación: {ref} &nbsp; · &nbsp; {len(ciudades)} '+('ciudad' if len(ciudades)==1 else 'ciudades')+f'</div><span class="tag">{fila.evento} · ENFEN</span></div>')
    return SimpleNamespace(foco=foco,mes=mes,anio=anio,otro=otro,dias=dias,umbral=umbral,ciudades=ciudades,
        ref=ref,contexto=contexto,fila=fila,tabla=tabla,actual=actual,r=r)

def indicadores(q):
    f = q.fila
    a,b,c,d = st.columns(4)
    a.metric(':material/device_thermostat: Temperatura media',numero(f.t,2)+' °C',signo(f.dif_t,2)+' °C',delta_color='off')
    b.metric(':material/water_drop: Lluvia acumulada',numero(f.mm)+' mm',delta(f.mm,f.mm_ref),delta_color='off')
    c.metric(f':material/calendar_month: Días sobre {q.umbral} mm',int(f.dias_lluvia),signo(f.dif_dias_lluvia)+' días',delta_color='off')
    d.metric(':material/rainy: Máximo diario',numero(f.pico)+' mm',delta(f.pico,f.pico_ref),delta_color='off')

def hallazgo(q):
    f=q.fila
    def frase(a,b):
        n=cambio_porcentual(a,b)
        if n is None:
            return f'pasó de 0 a {numero(a)} mm'
        if abs(n)<.05:
            return 'se mantuvo estable al redondear a un decimal'
        return ('aumentó' if n>0 else 'disminuyó')+f' un {numero(abs(n))} %'
    base='la '+q.ref if isinstance(q.otro,str) else str(q.otro)
    inicio=f'En {q.foco}, la lluvia acumulada {frase(f.mm,f.mm_ref)} frente a {base}'
    cierre=f'el máximo diario {frase(f.pico,f.pico_ref)}.'
    parte=''
    if f.mm>0:
        dia=int(q.actual.loc[q.actual.ciudad==q.foco].nlargest(1,'precipitacion').iloc[0].dia)
        parte=f' El {dia} de {MESES[q.mes-1]} concentró el {numero(100*f.pico/f.mm)} % del total.'
    return inicio + (', mientras que ' if f.dif_mm*f.dif_pico<0 else ' y ') + cierre + parte
