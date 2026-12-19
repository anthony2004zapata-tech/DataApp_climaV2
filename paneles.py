"""Vistas analíticas del atlas costero."""
import pandas as pd
import streamlit as st
from datos import CIUDADES
from logica import episodios, MESES, cambio_porcentual, diagnostico
from interfaz import (numero, signo, titulo, filas, foco_texto, grafico, filtros,
                      indicadores, hallazgo)
from graficos import barras, detalle, mapa, historia, por_dia, anomalias, tres_marzos


def portada(df,paginas):
    st.html('<div class="topline"><b>Atlas climático de la costa peruana</b><span class="estado">Serie histórica &nbsp; 1991–2024</span></div>')
    with st.container(key='portada'):
        st.html("""<div class="over">Perú &nbsp; / &nbsp; Pacífico oriental</div>
        <h1 class="gran">El Niño en la<br>costa peruana</h1>
        <div class="bajada">Explora la temperatura y la lluvia en Piura, Chiclayo, Trujillo y Lima durante tres episodios de El Niño costero.</div>""")
        st.page_link(paginas['resumen'],label='Abrir dashboard',icon=':material/arrow_forward:')
    items=[(str(df.ciudad.nunique()),'Ciudades costeras'),(str(df.anio.nunique()),'Años de historia'),
           (numero(len(df),0),'Registros diarios'),('3','Episodios comparados')]
    st.html('<div class="cifras">'+''.join(f'<div class="cifra"><b>{x}</b><span>{y}</span></div>' for x,y in items)+'</div>')
    base=episodios(df,list(CIUDADES))
    a,b=st.columns([1.8,1])
    with a, st.container(key='homechart'):
        st.subheader('Lluvia acumulada en marzo')
        grafico(tres_marzos(base,alto=225))
    with b,st.container(key='lectura'):
        f=base.loc[(base.ciudad=='Chiclayo')&(base.anio==2023)].iloc[0]
        foco_texto('Chiclayo  /  Marzo de 2023','¿Cuánto llovió en un solo día?',
            f'El 10 de marzo se concentró el <strong>{numero(100*f.pico/f.mm)} %</strong> de la lluvia del mes. En un día cayeron {numero(f.pico)} de los {numero(f.mm)} mm estimados para Chiclayo.')
        st.page_link(paginas['episodios'],label='Comparar los tres episodios',icon=':material/arrow_forward:')
    with st.expander('Equipo y metodología',icon=':material/groups:'):
        st.write('**Coordinador** · Aldo Jonathan Moscoso Collantes')
        st.write('Anthony Arthur Zapata Valentin · Gianmarco Franco Mendoza Guerrero · Tiago Bartista Souza · Jose Sebastian Bustamante Valdivia')
        st.write('Cibertec · Arquitectura de Datos Empresariales · Profesor Yan Carlos Bocanegra Pinchi')
        st.write('Cada fila corresponde a un punto y un día. ERA5 aporta las estimaciones meteorológicas y el ENFEN identifica los episodios costeros. El análisis es descriptivo. La escena de portada es ilustrativa, generada con IA.')


def resumen(df):
    titulo('General','Dashboard ejecutivo')
    q=filtros(df)
    indicadores(q)
    a,b=st.columns([1.25,1])
    with a,st.container(key='barra'):
        st.subheader('Lluvia por ciudad')
        grafico(barras(q.tabla,q.anio,q.ref,'precipitacion'))
    with b,st.container(key='panel'):
        st.subheader('Temperatura frente a la referencia')
        grafico(anomalias(q.tabla))
    st.html(f'<div class="frase"><b>Lectura del periodo.</b> {hallazgo(q)}</div>')
    st.caption('La lluvia se expresa en milímetros y la diferencia de temperatura en °C. Si la lluvia de referencia es cero, mostramos el cambio en mm.')


def variable(df,lluvia):
    titulo('Exploración','Precipitaciones' if lluvia else 'Temperaturas')
    q=filtros(df)
    col='precipitacion' if lluvia else 'temperatura'
    clave='mm' if lluvia else 't'
    s=q.actual[q.actual.ciudad==q.foco]
    pico=s.loc[s[col].idxmax()]
    f=q.fila
    nombre='Lluvia acumulada' if lluvia else 'Temperatura media'
    if lluvia:
        indicadores(q)
        with st.container(key='bloque'):
            iz,de=st.columns([1,1.25],vertical_alignment='center')
            iz.subheader('Lluvia diaria por ciudad')
            tipo=de.radio('Vista diaria',['Mapa de calor','Serie diaria','Distribución'],horizontal=True,label_visibility='collapsed')
            grafico(detalle(q.actual,col,tipo))
            st.caption({'Mapa de calor':'Cada columna representa un día. Los tonos oscuros señalan mayor precipitación.',
                'Distribución':'La caja muestra el 50 % central. Los valores aislados se conservan para su revisión.',
                'Serie diaria':'Pasa el cursor por la línea de cada ciudad para revisar la fecha y la lluvia.'}[tipo])
        if f.mm>0:
            st.html(f'<div class="frase"><b>{q.foco}.</b> El {pico.fecha:%d/%m/%Y} se estimaron {numero(f.pico)} mm. Representan el {numero(100*f.pico/f.mm)} % de la lluvia del intervalo.</div>')
        else:
            st.info(f'ERA5 estima 0 mm en {q.foco} para todos los días elegidos.')
    else:
        a,b,c,d=st.columns(4)
        a.metric('Media del periodo',numero(f.t,2)+' °C',signo(f.dif_t,2)+' °C',delta_color='off')
        b.metric('Media de referencia',numero(f.t_ref,2)+' °C')
        c.metric('Media diaria más alta',numero(s.temperatura.max())+' °C')
        d.metric('Media diaria más baja',numero(s.temperatura.min())+' °C')
        with st.container(key='bloque'):
            iz,de=st.columns([1,1.25],vertical_alignment='center')
            iz.subheader('Temperatura media diaria')
            tipo=de.radio('Vista diaria',['Serie diaria','Mapa de calor','Distribución'],horizontal=True,label_visibility='collapsed')
            grafico(detalle(q.actual,col,tipo))
        mayor=q.tabla.loc[q.tabla.t.idxmax()]
        dif=q.tabla.loc[q.tabla.dif_t.abs().idxmax()]
        st.html(f'<div class="frase">La media más alta corresponde a <b>{mayor.ciudad}</b> ({numero(mayor.t,2)} °C). La mayor diferencia en valor absoluto frente a la referencia se observa en <b>{dif.ciudad}</b> ({signo(dif.dif_t,2)} °C).</div>')
    a,b=st.columns([1.25,1])
    with a,st.container(key='evolucion'):
        st.subheader(f'{q.foco} de 1991 a 2024')
        st.caption(f'{nombre} · Mismos días de {MESES[q.mes-1]} de cada año. La línea punteada marca la referencia.')
        grafico(historia(q.r,q.foco,clave,q.anio,f[clave+'_ref'],q.ref))
    with b,st.container(key='secundario'):
        if lluvia:
            st.subheader(f'Intensidad en {q.foco}')
            st.caption('Cada barra naranja señala un máximo positivo del intervalo.')
            grafico(por_dia(q.actual,q.foco))
        else:
            st.subheader('Comparación de medias')
            st.caption('Temperatura del aire a dos metros del suelo.')
            grafico(barras(q.tabla,q.anio,q.ref,'temperatura'))


def geografico(df):
    titulo('Exploración','Mapa de la costa peruana')
    q=filtros(df)
    a,b=st.columns([1.95,1])
    with a,st.container(key='mapa'):
        radio=st.radio('Variable del mapa',['Lluvia','Temperatura'],horizontal=True,label_visibility='collapsed')
        lluvia=radio=='Lluvia'
        from streamlit_folium import st_folium
        st_folium(mapa(q.tabla,'precipitacion' if lluvia else 'temperatura',q.contexto),
            use_container_width=True,height=452,returned_objects=[])
        st.caption('Amplía el mapa y pulsa un círculo para consultar su valor. Cartografía de Natural Earth.')
    with b,st.container(key='resumen'):
        st.subheader('Lluvia acumulada' if lluvia else 'Temperatura media')
        k,u=('mm',' mm') if lluvia else ('t',' °C')
        filas([(r.ciudad,numero(getattr(r,k))+u) for r in q.tabla.sort_values(k,ascending=False).itertuples()])
        st.caption('El radio indica la lluvia respecto al máximo visible.' if lluvia else 'En temperatura, todos los puntos usan el mismo radio.')
        st.divider()
        st.write(f'**{q.foco}** · Punto de consulta')
        lat,lon=CIUDADES[q.foco]
        st.write(f'{numero(-lat,2)}° S   /   {numero(-lon,2)}° O')
        st.caption('Cada punto representa una ubicación del modelo, no el promedio de toda la ciudad.')
    with st.expander('Coordenadas y valores sin conexión'):
        st.dataframe(pd.DataFrame([{'Ciudad':r.ciudad,'Latitud':CIUDADES[r.ciudad][0],'Longitud':CIUDADES[r.ciudad][1],
            'Media (°C)':round(r.t,2),'Lluvia (mm)':round(r.mm,1)} for r in q.tabla.itertuples()]),hide_index=True)


def eventos(df):
    titulo('Exploración','El Niño costero','Marzo de 1998, 2017 y 2023')
    with st.container(key='filtros'):
        a,b,c=st.columns([1.1,1,1])
        foco=a.selectbox('Ciudad destacada',list(CIUDADES),index=1,key='localidad_eventos')
        clave=b.selectbox('Indicador',['Lluvia acumulada','Temperatura media','Máximo diario'])
        anio=c.selectbox('Año destacado',[2023,2017,1998])
    k,u,dec={'Lluvia acumulada':('mm','mm',1),'Temperatura media':('t','°C',2),'Máximo diario':('pico','mm',1)}[clave]
    total=episodios(df,list(CIUDADES))
    ciudad=total.loc[total.ciudad.eq(foco)].set_index('anio')
    a,b=st.columns([1.7,1])
    with a,st.container(key='panel'):
        st.subheader(f'{clave} en los tres marzos')
        grafico(tres_marzos(total,k,305))
        st.caption('Cada barra cubre 31 días. La clasificación del ENFEN corresponde al episodio costero completo.')
    with b,st.container(key='resumen'):
        f=ciudad.loc[anio]
        foco_texto(f'{foco}   /   Marzo de {anio}',f'{numero(f[k],dec)} {u}',
            f'{f.evento} según el ENFEN. Diferencia de <strong>{signo(f["dif_"+k],dec)} {u}</strong> frente a la media de marzo de 1991 a 2020.')
        filas([(str(a)+' · '+str(ciudad.loc[a,'evento']).split()[-1],numero(ciudad.loc[a,k],dec)+' '+u) for a in ciudad.index])
        st.caption('La media histórica incluye años con y sin episodios.')
    elegido=total.loc[total.anio.eq(anio)].sort_values(k,ascending=False).iloc[0]
    st.html(f'<div class="frase">En marzo de {anio}, <b>{elegido.ciudad}</b> presentó el valor más alto de las cuatro ciudades para este indicador ({numero(elegido[k],dec)} {u}). La comparación describe los episodios sin atribuirles por sí sola una causa.</div>')
    with st.expander('Ver las doce combinaciones de ciudad y año'):
        st.dataframe(total[['ciudad','anio','evento','mm','t','pico','dif_mm','dif_t']].round(2),hide_index=True)
        st.download_button('Descargar los tres marzos',total.to_csv(index=False).encode('utf-8-sig'),'tres_marzos.csv','text/csv')


def calidad(df,control,ms):
    titulo('Datos','Calidad y rendimiento')
    q=diagnostico(df)
    a,b,c,d=st.columns(4)
    a.metric('Registros',numero(len(df),0))
    b.metric('Cobertura de fechas',numero(q['cobertura'],2)+' %')
    c.metric('Claves duplicadas',q['duplicados'])
    d.metric('Valores ausentes',q['nulos'])
    if any(q[x] for x in ['duplicados','nulos','faltan','sobran']):
        st.warning('El archivo tiene incidencias. Revisa la fuente antes de comparar.')
    else:
        st.success('Calendario completo. Cada combinación de ciudad y fecha aparece una sola vez.')
    a,b=st.columns([1.04,1])
    with a,st.container(key='control'):
        st.subheader('Verificación del lote')
        filas([('Filas recibidas',numero(control['recibidas'],0)),('Claves no válidas',str(control['clave_invalida'])),
               ('Lecturas en conflicto',str(control['filas_en_conflicto'])),('Lluvia negativa',str(control['lluvia_negativa'])),
               ('Temperatura fuera de rango',str(control['temperatura_fuera_rango'])),('Días ausentes',str(q['faltan']))])
        st.caption('Los controles del lote proceden de calidad.json. Los indicadores superiores se recalculan al abrir la página.')
    with b,st.container(key='resumen'):
        ahorro=100*(1-control['bytes_parquet']/control['bytes_csv'])
        foco_texto('Almacenamiento',f'{numero(ahorro)} % menos espacio','El archivo Parquet conserva los tipos de datos y usa compresión Zstandard.')
        filas([('Archivo CSV',numero(control['bytes_csv']/1000)+' kB'),('Archivo Parquet',numero(control['bytes_parquet']/1000)+' kB'),
               ('Memoria de la tabla',numero(df.memory_usage(deep=True).sum()/1e6,2)+' MB'),('Lectura en esta sesión',numero(ms,2)+' ms')])
        st.caption('Incluye el acceso a la caché. Para comparar tiempos de lectura sin interfaz, ejecuta medir.py.')
    with st.expander('Registro de origen y huellas de los archivos'):
        st.json(control)

