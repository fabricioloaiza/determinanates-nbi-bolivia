"""Prueba la lógica de extraccion_viirs_cfcvg.py con un Earth Engine simulado; no valida cálculos del servidor.

Uso: python pruebas/test_viirs_cfcvg_simulado.py extraccion
"""
import importlib.util
import sys
import tempfile
from unittest.mock import MagicMock

import pandas as pd

P = sys.argv[1]
sys.path.insert(0, P)
fake = MagicMock(name="ee")
fake.EEException = Exception
fake.ImageCollection.return_value.filterDate.return_value.size.return_value.getInfo.return_value = 12
assets, started = set(), []
fake.data.listAssets.side_effect = lambda q: {"assets": [{"name": f"{q['parent']}/{a}"} for a in assets]}
fake.data.listOperations.side_effect = lambda: []


def to_asset(collection, description, assetId):
    t = MagicMock()
    t.start.side_effect = lambda: (started.append(description), assets.add(description))
    return t


fake.batch.Export.table.toAsset.side_effect = to_asset
SP = {}


def fc(a):
    o = MagicMock()
    nombre = a.split("/")[-1] if isinstance(a, str) else ""

    def props(c):
        p = {"codigo_ine": c, "viirs_pix_media_valida": 2.0, "viirs_pix_media_pond_cf": 2.1}
        for m in range(1, 13):
            p[f"viirs_orig_m{m:02d}"] = 1.0 if m == 12 else 2.0
            p[f"viirs_frac_valida_m{m:02d}"] = 0.5 if m == 12 else 1.0
            p[f"viirs_cfcvg_m{m:02d}"] = 3.0
            # Municipios terminados en 1: diciembre sin ningún píxel observado (la propiedad no llega).
            if not (m == 12 and c.endswith("1")):
                p[f"viirs_cf_m{m:02d}"] = 2.0
        return p

    o.getInfo.side_effect = lambda: {"features": [{"properties": props(c)} for c in SP.get(nombre, [])]}
    return o


fake.FeatureCollection.side_effect = fc
sys.modules["ee"] = fake
spec = importlib.util.spec_from_file_location("extraccion_gee_2023", P + "/extraccion_gee_2023.py")
base = importlib.util.module_from_spec(spec)
sys.modules["extraccion_gee_2023"] = base
spec.loader.exec_module(base)
spec2 = importlib.util.spec_from_file_location("x", P + "/extraccion_viirs_cfcvg.py")
x = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(x)
tmp = tempfile.mkdtemp()
base.SALIDAS = base.Path(tmp)

g = base.cargar_limites()
for i, p in enumerate(base.dividir(g)):
    SP[f"{x.PREFIJO}{i:02d}"] = list(p.codigo_ine)
try:
    x.main(["completo"])
    raise SystemExit("debió pedir --confirmar")
except SystemExit as e:
    assert not started, "no debe enviar sin --confirmar"
    print("sin confirmar:", e)
x.main(["completo", "--confirmar"])
assert sorted(started) == sorted(SP), started
n = len(started)
x.main(["completo", "--confirmar"])
assert len(started) == n, "reanudar no debe duplicar"
assert not any(s.startswith("viirs_2023_c") for s in started), "no debe chocar con los nombres originales"
x.main(["descargar"])
d = pd.read_csv(tmp + "/viirs_cfcvg_2023.csv", dtype={"codigo_ine": str})
assert len(d) == 343 and d.codigo_ine.nunique() == 343
assert d.viirs_media_anual_cf.eq(2.0).all(), "los meses vacíos deben ignorarse, no contarse como 0"
assert d.viirs_media_anual_orig.round(6).eq(round(23 / 12, 6)).all()
sin = d.codigo_ine.str.endswith("1")
assert d.loc[sin, "viirs_meses_sin_cobertura"].eq(1).all() and d.loc[~sin, "viirs_meses_sin_cobertura"].eq(0).all()
print(f"ok: {n} tareas, {len(d)} municipios, {int(sin.sum())} con un mes sin cobertura")
