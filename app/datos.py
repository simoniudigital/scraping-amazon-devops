"""Acceso de solo lectura a los resultados de los scrapers (data/*.json)."""
import json
import re
from pathlib import Path

ARCHIVOS = {"BeautifulSoup": "producto_bs4.json", "Selenium": "producto_selenium.json",
            "Scrapy": "producto_scrapy.json"}
CAMPOS = ["titulo", "precio", "moneda", "calificacion", "num_calificaciones", "tienda",
          "disponibilidad", "categoria"]


class SinDatos(Exception):
    """No hay resultados de ningún scraper en la carpeta de datos."""


def _estrellas(texto):
    m = re.match(r"\s*(\d)", texto or "")
    return int(m.group(1)) if m else None


class RepositorioDatos:
    def __init__(self, carpeta: Path):
        self.carpeta = Path(carpeta)

    def registros(self):
        """Un registro por método disponible, en el orden BeautifulSoup, Selenium, Scrapy."""
        salida = []
        for archivo in ARCHIVOS.values():
            ruta = self.carpeta / archivo
            if ruta.exists():
                datos = json.loads(ruta.read_text(encoding="utf-8"))
                salida.extend(datos if isinstance(datos, list) else [datos])
        if not salida:
            raise SinDatos(f"No hay resultados en {self.carpeta}")
        return salida

    def producto(self):
        """Ficha del producto según el primer método disponible (BeautifulSoup)."""
        p = self.registros()[0]
        return {c: p.get(c) for c in ["asin", *CAMPOS, "caracteristicas", "histograma_pct"]}

    def metodos(self):
        return [{
            "metodo": r["metodo"],
            "fuente": r["fuente"],
            "tiempo_seg": r["tiempo_seg"],
            "campos_completos": sum(r.get(c) not in (None, "") for c in CAMPOS),
            "campos_totales": len(CAMPOS),
            "resenas": len(r.get("resenas", [])),
        } for r in self.registros()]

    def resenas(self, min_estrellas=1):
        """Reseñas del método que obtuvo más, con las estrellas como número."""
        con_mas = max(self.registros(), key=lambda r: len(r.get("resenas", [])))
        lista = [{
            "titulo": r.get("titulo"),
            "estrellas": _estrellas(r.get("estrellas")),
            "fecha": (r.get("fecha") or "").split(" el ")[-1],
            "texto": r.get("texto"),
        } for r in con_mas.get("resenas", [])]
        return [r for r in lista if (r["estrellas"] or 0) >= min_estrellas]
