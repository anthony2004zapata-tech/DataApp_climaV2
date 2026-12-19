"""Comparación por ciudad, series diarias y ubicación geográfica."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datos import CIUDADES, DATOS
import json

AZUL, TURQUESA, NARANJA = '#173e66', '#007c83', '#c2521c'
PALETA = {'Piura': '#066f93','Chiclayo': '#c1501d','Trujillo': '#178064','Lima': '#684b9e'}

def formato(fig, y, altura=350):
    fig.update_layout(height=altura, margin=dict(l=66,r=26,t=48,b=40),
                      paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', separators=',.',
                      font=dict(color='#35556c',size=13,family='Arial'), legend_title_text='',
                      legend=dict(orientation='h', y=1.03, yanchor='bottom', x=0))
    fig.update_yaxes(gridcolor='#e0e9ed', title_text=y, zeroline=False,automargin=True)
    fig.update_xaxes(title_text=None,automargin=True)
    return fig

def barras(tabla, anio, otro, variable):
    lluvia = variable=='precipitacion'
    k, unidad = ('mm','mm') if lluvia else ('t','°C')
    fig = go.Figure()
    for serie, nombre, color in [(k,str(anio),TURQUESA if lluvia else NARANJA),
                                  (k+'_ref',str(otro),'#93acc5')]:
        fig.add_bar(x=tabla.ciudad.astype(str), y=tabla[serie], name=nombre, marker_color=color,
                    texttemplate='%{y:.1f}', textposition='outside', cliponaxis=False,
                    hovertemplate='%{x}  %{y:.1f} '+unidad+'<extra>'+nombre+'</extra>')
    fig.update_layout(barmode='group',barcornerradius=4,bargap=.29,bargroupgap=.07)
    fig.update_yaxes(range=[0,max(1,tabla[[k,k+'_ref']].max().max()*1.19)])
    return formato(fig,unidad,270).update_layout(margin=dict(l=50,r=12,t=43,b=29))

def detalle(df, variable, tipo):
    unidad = 'mm/día' if variable=='precipitacion' else '°C'
    if tipo=='Serie diaria':
        fig = px.line(df, x='dia', y=variable, color='ciudad', markers=True, color_discrete_map=PALETA)
        fig.update_traces(hovertemplate='Día %{x} · %{y:.1f} '+unidad)
        fig.update_xaxes(dtick=1 if df.dia.nunique()<20 else 2)
    elif tipo=='Distribución':
        fig = px.box(df, x='ciudad', y=variable, color='ciudad', points='outliers', color_discrete_map=PALETA)
        fig.update_layout(showlegend=False)
    else:
        z = df.pivot(index='ciudad',columns='dia',values=variable).dropna(how='all')
        traza = go.Heatmap(z=z.values,x=z.columns,y=z.index.astype(str),
                          colorscale=['#edf5f5','#68c8bd','#007882','#103c5e'] if variable=='precipitacion' else 'OrRd',
                          xgap=1,ygap=3,colorbar_title=unidad,
                          hovertemplate='%{y}, día %{x} · %{z:.1f} '+unidad+'<extra></extra>')
        fig = go.Figure(traza)
        fig.update_xaxes(dtick=1 if len(z.columns)<20 else 2)
        unidad = None
    if tipo=='Mapa de calor':
        fig.update_layout(margin=dict(l=94,r=18,t=20,b=44))
    return formato(fig,unidad,265).update_layout(margin=dict(l=80,r=18,t=40 if tipo=='Serie diaria' else 14,b=33))

def mapa(tabla, variable, periodo):
    import folium
    lluvia = variable=='precipitacion'
    m = folium.Map(location=[-8.55,-78.8],zoom_start=6, tiles=None,control_scale=True,
                   min_zoom=4,max_zoom=9,background_color='#d8edf4')
    m.get_root().header.add_child(folium.Element('<style>.leaflet-container{background:#d8edf4!important;}</style>'))
    peru = json.loads((DATOS/'peru.geojson').read_text(encoding='utf-8'))
    folium.GeoJson(peru, name='Perú', style_function=lambda f: {
        'fillColor':'#f5f4e9','fillOpacity':1,'color':'#769497','weight':1.5}).add_to(m)
    for lat,lon,texto in [(-9,-84,'Océano Pacífico'),(-8,-75.6,'PERÚ')]:
        folium.Marker([lat,lon], icon=folium.DivIcon(icon_size=(136,24),
            html=f'<span style="color:#506f7e;font:italic 15px Arial">{texto}</span>')).add_to(m)
    maximo = max(tabla.mm.max(),1)
    for r in tabla.itertuples():
        valor = f'{r.mm:.1f} mm' if lluvia else f'{r.t:.1f} °C'
        valor = valor.replace(".",",")
        etiqueta = f'{r.ciudad} · {valor} · {periodo}'
        tam = 6+17*(r.mm/maximo)**.5 if lluvia else 10
        folium.CircleMarker(CIUDADES[r.ciudad],radius=tam, color='white',weight=2,fill=True,
                            fill_color=TURQUESA if lluvia else NARANJA,fill_opacity=.92,
                            tooltip=etiqueta, popup=etiqueta).add_to(m)
        folium.Marker(CIUDADES[r.ciudad],icon=folium.DivIcon(icon_anchor=(-24,12),icon_size=(165,30),
            html=f'<span style="color:#103c5e;background:white;padding:4px;font:600 14px Arial">{r.ciudad}  {valor}</span>')).add_to(m)
    return m

def historia(r, foco, clave, anio, referencia, texto):
    """Evolución interanual para una ciudad y un mismo intervalo de cada año."""
    datos = r.loc[r.ciudad.eq(foco)].sort_values('anio')
    lluvia = clave == 'mm'
    unidad = 'mm' if lluvia else '°C'
    color = TURQUESA if lluvia else NARANJA
    fig = go.Figure()
    fig.add_scatter(x=datos.anio, y=datos[clave], mode='lines+markers',
        marker=dict(size=[10 if a==anio else 5 for a in datos.anio],
                    color=[AZUL if a==anio else color for a in datos.anio]),
        line=dict(color=color, width=2.6),
        fill='tozeroy' if lluvia else 'none', fillcolor='rgba(0,136,130,0.08)',
        hovertemplate='%{x} · %{y:.2f} '+unidad+'<extra></extra>', showlegend=False)
    fig.add_hline(y=referencia, line_dash='dot', line_color='#728da3', line_width=1.7)
    fig.update_xaxes(tickmode='array',tickvals=[1991,1998,2005,2012,2017,2023])
    fig.update_layout(showlegend=False)
    return formato(fig,unidad,274).update_layout(margin=dict(l=55,r=20,t=14,b=36))

def tres_marzos(datos, clave='mm', alto=285):
    """Colores fijos por año. Se resalta el episodio más reciente."""
    unidad = '°C' if clave=='t' else 'mm'
    fig=go.Figure()
    for anio,color in [(1998,'#174867'),(2017,'#18a296'),(2023,'#ec884f')]:
        y=datos[datos.anio.eq(anio)].set_index('ciudad')
        y=y.reindex([c for c in CIUDADES if c in y.index])
        fig.add_bar(x=y.index.astype(str), y=y[clave],name=str(anio),marker_color=color,
            hovertemplate='%{x} · %{y:.2f} '+unidad+'<extra>'+str(anio)+'</extra>')
    fig.update_layout(bargap=.34,bargroupgap=.10,barcornerradius=4)
    return formato(fig,unidad,alto).update_layout(margin=dict(l=60,t=40,r=12,b=30))

def por_dia(datos,ciudad):
    dia=datos.loc[datos.ciudad.eq(ciudad)].sort_values('dia')
    fig=go.Figure(go.Bar(x=dia.dia,y=dia.precipitacion,
        marker_color=['#e17840' if x==dia.precipitacion.max() and x>0 else '#038684' for x in dia.precipitacion],
        hovertemplate='Día %{x} · %{y:.1f} mm<extra></extra>'))
    fig.update_xaxes(dtick=2 if len(dia)>18 else 1,tick0=1)
    fig.update_layout(barcornerradius=3)
    return formato(fig,'mm/día',270).update_layout(margin=dict(l=52,r=12,t=12,b=35))

def anomalias(tabla):
    s=tabla.sort_values('dif_t')
    col=['#c85c31' if v > 0 else '#007982' for v in s.dif_t]
    fig=go.Figure(go.Bar(x=s.dif_t,y=s.ciudad.astype(str),orientation='h',marker_color=col,
        text=[f'{v:+.2f} °C'.replace('.',',') for v in s.dif_t],texttemplate='%{text}',textposition='outside',cliponaxis=False,
        hovertemplate='%{y} · %{text}<extra></extra>'))
    radio=max(abs(s.dif_t).max(),0.1)
    fig.update_xaxes(range=[min(0,s.dif_t.min())-radio*.48,max(0,s.dif_t.max())+radio*.51],
                     zerolinecolor='#9badbf',gridcolor='#ecf1f4')
    return formato(fig,None,270).update_layout(showlegend=False,margin=dict(l=80,r=14,t=12,b=35),barcornerradius=3)
