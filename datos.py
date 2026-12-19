"""Acceso a fuentes y trazabilidad. Cada llamada conserva sus propios parámetros."""
from datetime import datetime, timezone
import json
from pathlib import Path
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE = Path(__file__).resolve().parent
DATOS = BASE / 'datos'
CIUDADES = {'Piura': (-5.19, -80.63), 'Chiclayo': (-6.77, -79.84),
            'Trujillo': (-8.11, -79.03), 'Lima': (-12.05, -77.04)}
URL = 'https://archive-api.open-meteo.com/v1/archive'
ENFEN = 'https://enfen.imarpe.gob.pe/download/nota-tecnica-enfen-01-2024-definicion-operacional-de-los-eventos-el-nino-costero-y-la-nina-costera-en-el-peru/'
INICIO, FIN = '1991-01-01', '2024-12-31'

def consultar(ciudad, inicio=INICIO, fin=FIN):
    lat, lon = CIUDADES[ciudad]
    parametros = dict(latitude=lat, longitude=lon, start_date=str(inicio), end_date=str(fin),
                      daily='temperature_2m_mean,precipitation_sum', timezone='America/Lima', models='era5')
    reintentos = Retry(total=2, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504),
                       allowed_methods={'GET'}, respect_retry_after_header=False)
    with requests.Session() as sesion:
        sesion.mount('https://', HTTPAdapter(max_retries=reintentos))
        respuesta = sesion.get(URL, params=parametros, timeout=(10, 90))
        respuesta.raise_for_status()
        contenido = respuesta.json()
    return {'ciudad': ciudad, 'fuente': URL, 'consulta_utc': datetime.now(timezone.utc).isoformat(),
            'parametros': parametros, 'respuesta': contenido}

def convertir(registro):
    r = registro['respuesta']
    u = r['daily_units']
    if (u['temperature_2m_mean'], u['precipitation_sum']) != ('°C', 'mm'):
        raise ValueError('Unidades diferentes de °C y mm.')
    if r['timezone'] != 'America/Lima' or registro['parametros']['models'] != 'era5':
        raise ValueError('Revise el modelo y la zona horaria.')
    d = r['daily']
    return pd.DataFrame({'ciudad': registro['ciudad'], 'fecha': d['time'],
                         'temperatura': d['temperature_2m_mean'], 'precipitacion': d['precipitation_sum']})

def leer_paquete(carpeta):
    registros = []
    for ciudad in CIUDADES:
        registro = json.loads((carpeta / f'{ciudad}.json').read_text(encoding='utf-8'))
        p = registro['parametros']
        if registro['ciudad'] != ciudad or CIUDADES[ciudad] != (p['latitude'], p['longitude']):
            raise ValueError(f'El origen no coincide con la ciudad {ciudad}.')
        registros.append(registro)
    return registros

def descargar(carpeta):
    carpeta.mkdir(exist_ok=True, parents=True)
    for ciudad in CIUDADES:
        registro = consultar(ciudad)
        n = len(convertir(registro))
        print(ciudad, n, 'días', flush=True)
        (carpeta / f'{ciudad}.json').write_text(json.dumps(registro, ensure_ascii=False), encoding='utf-8')
