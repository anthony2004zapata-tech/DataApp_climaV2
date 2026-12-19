"""Medición técnica local. No incluye red ni dibujo en navegador."""
import json
import platform
from statistics import median
from time import perf_counter
import pandas as pd
from datos import DATOS, CIUDADES
from logica import ventana, resumir, comparar

def medir(f):
    f()
    ms=[]
    for _ in range(15):
        inicio=perf_counter()
        f()
        ms.append((perf_counter()-inicio)*1000)
    return round(median(ms),2)

if __name__=='__main__':
    leer=lambda:pd.read_parquet(DATOS/'clima.parquet')
    df=leer()
    def comparar_marzo():
        m=ventana(df,list(CIUDADES),3,(1,31))
        return comparar(resumir(m,(1,31)),2023,2017)
    print(json.dumps(dict(python=platform.python_version(), sistema=platform.system(),
            repeticiones=15, lectura_csv_ms=medir(lambda:pd.read_csv(DATOS/'clima.csv',parse_dates=['fecha'])),
            lectura_parquet_ms=medir(leer), comparacion_ms=medir(comparar_marzo)),indent=2))
