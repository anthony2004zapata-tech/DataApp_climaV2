"""Reglas compartidas entre la preparación, el tablero y las pruebas."""
import numpy as np
import pandas as pd
from datos import CIUDADES, DATOS, INICIO, FIN

COLS = ['ciudad', 'fecha', 'temperatura', 'precipitacion']
MESES = ('enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre').split()

def limpiar(datos):
    faltan = set(COLS) - set(datos.columns)
    if faltan:
        raise ValueError('Faltan columnas: ' + ', '.join(sorted(faltan)))
    df = datos[COLS].copy()
    q = {'recibidas':len(df)}
    nombres = {c.casefold(): c for c in CIUDADES}
    df['ciudad'] = df.ciudad.astype('string').str.strip().str.casefold().map(nombres)
    df['fecha'] = pd.to_datetime(df.fecha, format='%Y-%m-%d', errors='coerce')
    mala = df.ciudad.isna() | ~df.fecha.between(INICIO, FIN)
    q['clave_invalida'] = int(mala.sum())
    df = df.loc[~mala].copy()
    for col in COLS[2:]:
        df[col] = pd.to_numeric(df[col], errors='coerce').replace([np.inf, -np.inf], np.nan)
    q['lluvia_negativa'] = int(df.precipitacion.lt(0).sum())
    df.loc[df.precipitacion.lt(0), 'precipitacion'] = np.nan
    extremo = df.temperatura.lt(-90) | df.temperatura.gt(60)
    q['temperatura_fuera_rango'] = int(extremo.sum())
    df.loc[extremo,'temperatura'] = np.nan
    q['repetidas'] = int(df.duplicated().sum())
    df = df.drop_duplicates()
    conflicto = df.duplicated(['ciudad', 'fecha'], keep=False)
    q['filas_en_conflicto'] = int(conflicto.sum())
    df = df.loc[~conflicto].sort_values(['ciudad','fecha']).reset_index(drop=True)
    q['sin_temperatura'] = int(df.temperatura.isna().sum())
    q['sin_precipitacion'] = int(df.precipitacion.isna().sum())
    q['aceptadas'] = len(df)
    return df, q

def calendario(archivo=DATOS/'enfen.csv'):
    """Expande los intervalos cerrados de las tablas 3 y 4 a una fila por mes."""
    meses = pd.period_range(INICIO, FIN, freq='M')
    tabla = pd.DataFrame({'periodo': meses.astype(str), 'evento':'Sin episodio catalogado'})
    for r in pd.read_csv(archivo).itertuples(index=False):
        seleccion = tabla.periodo.between(r.inicio, r.fin)
        if not seleccion.any() or tabla.loc[seleccion,'evento'].ne('Sin episodio catalogado').any():
            raise ValueError('Intervalo ENFEN vacío o superpuesto.')
        tabla.loc[seleccion,'evento'] = f'{r.fase} {r.magnitud.lower()}'
    return tabla

def enriquecer(df):
    df = df.copy()
    df['periodo'] = df.fecha.dt.strftime('%Y-%m')
    df = df.merge(calendario(), how='left', on='periodo', validate='many_to_one').drop(columns='periodo')
    df['ciudad'] = df.ciudad.astype('category')
    df['evento'] = df.evento.astype('category')
    df['anio'] = df.fecha.dt.year.astype('int16')
    df['mes'] = df.fecha.dt.month.astype('int8')
    df['dia'] = df.fecha.dt.day.astype('int8')
    return df

def ventana(df, ciudades, mes, dias):
    return df.loc[df.ciudad.isin(ciudades) & df.mes.eq(mes) & df.dia.between(*dias)].copy()

def resumir(vista, dias, umbral=10):
    """Cada ciudad-año pesa una vez. Los totales y promedios exigen días completos."""
    esperados = dias[1]-dias[0]+1
    g = vista.assign(supera=vista.precipitacion.gt(umbral)).groupby(['ciudad','anio'], observed=True)
    r = g.agg(t=('temperatura','mean'), mm=('precipitacion','sum'), n_t=('temperatura','count'),
              n_p=('precipitacion','count'), dias_lluvia=('supera','sum'), pico=('precipitacion','max'),
              evento=('evento','first')).reset_index()
    r.loc[r.n_t.ne(esperados),'t'] = np.nan
    r.loc[r.n_p.ne(esperados), ['mm','dias_lluvia','pico']] = np.nan
    return r

def comparar(resumen, anio, otro):
    actual = resumen.loc[resumen.anio.eq(anio)].set_index('ciudad').copy()
    columnas = ['mm','t','dias_lluvia','pico']
    if otro == '1991-2020':
        base = resumen.loc[resumen.anio.between(1991,2020)]
        g = base.groupby('ciudad',observed=True)[columnas]
        ref = g.mean().where(g.count().eq(30))
    else:
        ref = resumen.loc[resumen.anio.eq(int(otro))].set_index('ciudad')[columnas]
    salida = actual.join(ref.add_suffix('_ref'),validate='one_to_one')
    for c in columnas:
        salida['dif_'+c] = salida[c] - salida[c+'_ref']
    return salida.reset_index()

def dias_completos(df, ciudades, inicio=INICIO, fin=FIN):
    esperadas = pd.MultiIndex.from_product([ciudades, pd.date_range(inicio,fin)], names=COLS[:2])
    reales = pd.MultiIndex.from_frame(df[COLS[:2]])
    return len(esperadas.difference(reales)), len(reales.difference(esperadas))

def cambio_porcentual(actual, referencia):
    """Una base nula no admite una variación relativa."""
    if pd.isna(actual) or pd.isna(referencia) or referencia == 0:
        return None
    return 100 * (actual - referencia) / referencia

def episodios(df, ciudades, umbral=10):
    """Compara únicamente los tres marzos completos del estudio."""
    marzo = resumir(ventana(df, ciudades, 3, (1, 31)), (1, 31), umbral)
    return pd.concat([comparar(marzo, a, '1991-2020') for a in (1998,2017,2023)],
                     ignore_index=True)

def diagnostico(df):
    """Recalcula la cobertura de las claves presentes en el archivo abierto."""
    faltan, sobran = dias_completos(df,list(CIUDADES))
    total = len(CIUDADES)*len(pd.date_range(INICIO, FIN))
    return {'esperado':total, 'faltan':faltan, 'sobran':sobran,
            'duplicados':int(df.duplicated(COLS[:2]).sum()),
            'nulos':int(df[COLS].isna().sum().sum()),
            'cobertura':100*(total-faltan)/total}

