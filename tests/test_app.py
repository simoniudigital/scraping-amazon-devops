"""Pruebas de la aplicación web (Flask) con datos de prueba en una carpeta temporal."""
import json

import pytest

from app import create_app
from app.config import Config
from comun import armar_producto
from scraper_beautifulsoup import parsear


@pytest.fixture
def carpeta_datos(tmp_path, html_producto):
    producto = armar_producto("BeautifulSoup", parsear(html_producto), 1.5)
    (tmp_path / "producto_bs4.json").write_text(json.dumps(producto, ensure_ascii=False), encoding="utf-8")
    scrapy = dict(producto, metodo="Scrapy", fuente="HTML guardado (captcha en vivo)", tiempo_seg=4.0)
    (tmp_path / "producto_scrapy.json").write_text(json.dumps([scrapy], ensure_ascii=False), encoding="utf-8")
    return tmp_path


@pytest.fixture
def cliente(carpeta_datos):
    config = Config(entorno="test", data_dir=carpeta_datos, version="9.9.9", commit="abc1234def")
    return create_app(config).test_client()


def test_salud_informa_version_y_commit(cliente):
    r = cliente.get("/salud")
    assert r.status_code == 200
    datos = r.get_json()
    assert datos["estado"] == "ok"
    assert datos["version"] == "9.9.9"
    assert datos["commit"] == "abc1234def"
    assert datos["entorno"] == "test"


def test_salud_sin_datos_responde_503(tmp_path):
    cliente = create_app(Config(data_dir=tmp_path)).test_client()
    r = cliente.get("/salud")
    assert r.status_code == 503
    assert r.get_json()["error"] == "sin_datos"


def test_api_producto(cliente):
    datos = cliente.get("/api/producto").get_json()
    assert datos["titulo"] == "Set de prueba de 3 lienzos decorativos"
    assert datos["precio"] == 120500.5
    assert datos["moneda"] == "COP"
    assert datos["histograma_pct"]["5"] == 80


def test_api_metodos(cliente):
    metodos = cliente.get("/api/metodos").get_json()
    assert [m["metodo"] for m in metodos] == ["BeautifulSoup", "Scrapy"]
    assert metodos[0]["campos_completos"] == metodos[0]["campos_totales"] == 8
    assert metodos[1]["fuente"] == "HTML guardado (captcha en vivo)"


@pytest.mark.parametrize("minimo, titulos", [(1, ["Muy bonito", "Llegó tarde"]), (4, ["Muy bonito"])])
def test_api_resenas_filtra_por_estrellas(cliente, minimo, titulos):
    datos = cliente.get(f"/api/resenas?min_estrellas={minimo}").get_json()
    assert [r["titulo"] for r in datos["resenas"]] == titulos
    assert datos["total"] == len(titulos)
    assert datos["resenas"][0]["estrellas"] == 5


@pytest.mark.parametrize("valor", ["0", "6", "abc"])
def test_api_resenas_rechaza_valores_invalidos(cliente, valor):
    r = cliente.get(f"/api/resenas?min_estrellas={valor}")
    assert r.status_code == 400
    assert r.get_json()["error"] == "parametro_invalido"


def test_api_ruta_inexistente_responde_json(cliente):
    r = cliente.get("/api/no-existe")
    assert r.status_code == 404
    assert r.get_json()["error"] == "no_encontrado"


def test_pagina_principal(cliente):
    r = cliente.get("/")
    html = r.get_data(as_text=True)
    assert r.status_code == 200
    assert "Set de prueba de 3 lienzos decorativos" in html
    assert "$120.500" in html
    assert "versión 9.9.9" in html and "abc1234" in html
    assert 'style="width:80%"' in html


def test_cabeceras_de_seguridad(cliente):
    r = cliente.get("/api/producto")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
    assert r.headers["X-App-Version"] == "9.9.9"


def test_escapa_html(carpeta_datos):
    ruta = carpeta_datos / "producto_bs4.json"
    producto = json.loads(ruta.read_text(encoding="utf-8"))
    producto["titulo"] = "<script>alert(1)</script>"
    ruta.write_text(json.dumps(producto), encoding="utf-8")
    html = create_app(Config(data_dir=carpeta_datos)).test_client().get("/").get_data(as_text=True)
    assert "<script>alert(1)" not in html


def test_version_sale_del_archivo_version():
    from app.config import RAIZ, Config
    esperado = (RAIZ / "VERSION").read_text(encoding="utf-8").strip()
    assert Config().version == esperado
    assert esperado.count(".") == 2
