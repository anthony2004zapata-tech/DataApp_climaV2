"""Reconstrucción local por defecto. --actualizar descarga las cuatro series."""
import argparse
import hashlib
import json
import shutil
from tempfile import TemporaryDirectory
from pathlib import Path
import pandas as pd
from requests import RequestException
from datos import DATOS, CIUDADES, convertir, descargar, leer_paquete
from logica import limpiar, enriquecer, dias_completos, resumir, ventana, comparar

def construir(actualizar=False):
    # El lote candidato se valida antes de sustituir ningún archivo del conjunto entregado.
    with TemporaryDirectory(dir=DATOS) as temp:
        destino = Path(temp)
        fuente = destino/'origen' if actualizar else DATOS/'origen'
        if actualizar:
            descargar(fuente)
        lote = leer_paquete(fuente)
        bruto = pd.concat([convertir(r) for r in lote], ignore_index=True)
        limpio, q = limpiar(bruto)
        faltan, sobran = dias_completos(limpio, list(CIUDADES))
        q.update(fechas_ausentes=faltan, fechas_ajenas=sobran)
        if faltan or sobran or q['sin_temperatura'] or q['sin_precipitacion'] or q['clave_invalida']:
            raise ValueError('Lote incompleto. Se conserva la copia anterior. ' + str(q))
        final = enriquecer(limpio)
        q['memoria_original'] = int(bruto.memory_usage(deep=True).sum())
        q['memoria_final'] = int(final.memory_usage(deep=True).sum())
        final.to_csv(destino/'clima.csv', index=False)
        final.to_parquet(destino/'clima.parquet', index=False, compression='zstd')
        pd.testing.assert_frame_equal(pd.read_parquet(destino/'clima.parquet'),final,check_categorical=False)
        q['bytes_csv'] = (destino/'clima.csv').stat().st_size
        q['bytes_parquet'] = (destino/'clima.parquet').stat().st_size
        q['origen'] = {r['ciudad']:r['consulta_utc'] for r in lote}
        q['sha256'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in [*fuente.glob('*.json'), DATOS/'enfen.csv', destino/'clima.csv', destino/'clima.parquet']}
        (destino/'calidad.json').write_text(json.dumps(q, indent=2, ensure_ascii=False), encoding='utf-8')
        r = resumir(ventana(final, list(CIUDADES), 3, (1,31)), (1,31))
        pd.concat([comparar(r,a,'1991-2020') for a in (1998,2017,2023)]).to_csv(
            destino/'marzos.csv',index=False,float_format='%.6f')
        if actualizar:
            (DATOS/'origen').mkdir(exist_ok=True)
            for p in fuente.glob('*.json'):
                p.replace(DATOS/'origen'/p.name)
        for p in destino.iterdir():
            if p.is_file():
                p.replace(DATOS/p.name)
        print('Registros validados:',len(final),'| Parquet:',q['bytes_parquet'],'bytes')

if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--actualizar', action='store_true', help='Consultar la API de Open-Meteo')
    try:
        construir(parser.parse_args().actualizar)
    except (RequestException, ValueError, OSError, TypeError, KeyError) as error:
        raise SystemExit(f'No se completó la preparación: {error}')
