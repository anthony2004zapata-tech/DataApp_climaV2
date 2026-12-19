import unittest
from unittest.mock import patch
from pathlib import Path
import pandas as pd
import requests
from streamlit.testing.v1 import AppTest
from datos import BASE, DATOS, CIUDADES, convertir, consultar, leer_paquete
from logica import limpiar, enriquecer, dias_completos, ventana, resumir, comparar, calendario
from preparar_datos import construir

class Costa(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=pd.read_parquet(DATOS/'clima.parquet')
        cls.marzo=resumir(ventana(cls.base,list(CIUDADES),3,(1,31)),(1,31))

    def test_integridad_calendario(self):
        self.assertEqual(dias_completos(self.base,list(CIUDADES)),(0,0))
        self.assertFalse(self.base.duplicated(['ciudad','fecha']).any())
        self.assertEqual(len(self.base),49676)

    def test_unidades(self):
        registro=leer_paquete(DATOS/'origen')[0]
        registro['respuesta']['daily_units']['precipitation_sum']='inch'
        with self.assertRaises(ValueError):
            convertir(registro)

    def test_esquema(self):
        with self.assertRaisesRegex(ValueError,'precipitacion'):
            limpiar(self.base.drop(columns='precipitacion'))

    def test_claves_y_conflictos(self):
        a=[' PiURa ','2023-03-01',24,1]
        b=['Piura','2023-03-02',24,2]
        d,q=limpiar(pd.DataFrame([a,a,b,[*b[:3],3],[a[0],'2023-02-31',24,1]],columns=['ciudad','fecha','temperatura','precipitacion']))
        self.assertEqual((d.ciudad.tolist(),q['repetidas'],q['filas_en_conflicto'],q['clave_invalida']),(['Piura'],1,2,1))

    def test_parcial_no_es_cero(self):
        dos=self.base.iloc[:2].copy()
        dos.loc[dos.index[0],'precipitacion']=-1
        d,q=limpiar(dos)
        s=resumir(enriquecer(d),(1,2))
        self.assertTrue(pd.isna(s.mm.iloc[0]) and pd.notna(s.t.iloc[0]))
        self.assertEqual(q['lluvia_negativa'],1)

    def test_umbral_estricto(self):
        d=self.base.iloc[:3].copy()
        d['precipitacion']=[0,10,10.1]
        self.assertEqual(resumir(d,(1,3),10).dias_lluvia.iloc[0],1)

    def test_limites_enfen(self):
        c=calendario().set_index('periodo').evento
        self.assertEqual([c[x] for x in ['1998-03','2017-03','2023-02','2023-03','2024-02','2024-03']],
            ['Niño extraordinario','Niño moderado','Sin episodio catalogado','Niño fuerte','Niño fuerte','Sin episodio catalogado'])

    def test_sin_referencia_parcial(self):
        parcial=self.marzo[self.marzo.anio!=1992]
        self.assertTrue(comparar(parcial,2023,'1991-2020').mm_ref.isna().all())

    def test_diferencias_y_cambio_de_orden(self):
        r=comparar(self.marzo,2023,2017).set_index('ciudad')
        self.assertAlmostEqual(r.loc['Chiclayo','dif_mm'],-101.3)
        self.assertAlmostEqual(r.loc['Piura','dif_mm'],-425)
        self.assertEqual((r.mm.idxmax(),r.mm_ref.idxmax()),('Chiclayo','Piura'))

    @patch('requests.Session.get',side_effect=requests.Timeout('tiempo agotado'))
    def test_corte_red_conserva_archivo(self, get):
        antes=(DATOS/'clima.parquet').read_bytes()
        with self.assertRaises(requests.Timeout):
            construir(True)
        self.assertEqual(antes,(DATOS/'clima.parquet').read_bytes())

    def test_flujo_usuario(self):
        a=AppTest.from_string("""from paneles import resumen
from datos import DATOS
import pandas as pd
resumen(pd.read_parquet(DATOS/'clima.parquet'))
""",default_timeout=25).run()
        self.assertFalse(a.exception)
        self.assertIn('234,5',a.metric[1].value)
        next(x for x in a.selectbox if x.label=='Comparar con').set_value(2017)
        a.run()
        self.assertIn('30,2',a.metric[1].delta)
        a.multiselect[0].set_value(['Piura']).run()
        self.assertIn('206,3',a.metric[1].value)
        a.multiselect[0].set_value([]).run()
        self.assertTrue(a.warning)
        self.assertFalse(a.exception)

    def test_porcentaje(self):
        from logica import cambio_porcentual
        self.assertIsNone(cambio_porcentual(10,0))
        self.assertAlmostEqual(cambio_porcentual(58.6,44.4),31.98198198)

    def test_episodios(self):
        from logica import episodios
        m=episodios(self.base,list(CIUDADES))
        self.assertEqual(len(m),12)
        self.assertEqual(m.loc[m.mm.idxmax(),'ciudad'],'Chiclayo')
        self.assertAlmostEqual(m.mm.max(),748.0)

    def test_diagnostico(self):
        from logica import diagnostico
        d=diagnostico(pd.concat([self.base.iloc[1:],self.base.iloc[-1:]]))
        self.assertEqual((d['faltan'],d['duplicados']),(1,1))
        self.assertLess(d['cobertura'],100)

    def test_inicio(self):
        a=AppTest.from_file(str(BASE/'app.py'),default_timeout=20).run()
        self.assertFalse(a.exception)
        self.assertGreaterEqual(len(a.get('page_link')),8)

if __name__=='__main__':
    unittest.main()
