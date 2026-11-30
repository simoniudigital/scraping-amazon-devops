"""Aplicación web del proyecto: tablero interactivo + API REST sobre los datos del scraping."""
import logging
import time

from flask import Flask, abort, g, jsonify, render_template, request

from .config import Config
from .datos import RepositorioDatos, SinDatos

INICIO = time.time()


def create_app(config: Config | None = None) -> Flask:
    config = config or Config()
    app = Flask(__name__)
    app.config["CONFIG"] = config
    app.json.ensure_ascii = False
    repo = RepositorioDatos(config.data_dir)

    logging.basicConfig(level=config.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    log = logging.getLogger("app")
    log.info("Iniciando en entorno %s (versión %s, commit %s)", config.entorno, config.version, config.commit[:7])

    @app.before_request
    def medir_inicio():
        g.inicio = time.perf_counter()

    @app.after_request
    def cabeceras(respuesta):
        respuesta.headers["X-Content-Type-Options"] = "nosniff"
        respuesta.headers["X-Frame-Options"] = "DENY"
        respuesta.headers["Referrer-Policy"] = "same-origin"
        respuesta.headers["X-App-Version"] = config.version
        if request.path.startswith("/api/"):
            respuesta.headers["Cache-Control"] = "public, max-age=300"
        log.info("%s %s %s %.1f ms", request.method, request.path, respuesta.status_code,
                 (time.perf_counter() - g.get("inicio", time.perf_counter())) * 1000)
        return respuesta

    @app.errorhandler(SinDatos)
    def sin_datos(error):
        log.error("%s", error)
        return jsonify(error="sin_datos", detalle="Aún no hay resultados de los scrapers."), 503

    @app.errorhandler(404)
    def no_encontrado(error):
        if request.path.startswith("/api/"):
            return jsonify(error="no_encontrado", ruta=request.path), 404
        return render_template("404.html"), 404

    @app.get("/")
    def inicio():
        return render_template("index.html", producto=repo.producto(), metodos=repo.metodos(), config=config)

    @app.get("/salud")
    def salud():
        """Health check: lo usan Render y el pipeline de CD para saber qué commit está desplegado."""
        repo.registros()  # falla con 503 si no hay datos
        return jsonify(estado="ok", entorno=config.entorno, version=config.version, commit=config.commit,
                       servicio=config.servicio, activo_seg=round(time.time() - INICIO))

    @app.get("/api/")
    def api_indice():
        return jsonify(endpoints={
            "/api/producto": "Ficha del producto (precio, calificación, histograma, características)",
            "/api/metodos": "Comparación de BeautifulSoup, Selenium y Scrapy",
            "/api/resenas?min_estrellas=1..5": "Reseñas destacadas, filtrables por estrellas",
            "/salud": "Estado del servicio y commit desplegado",
        })

    @app.get("/api/producto")
    def api_producto():
        return jsonify(repo.producto())

    @app.get("/api/metodos")
    def api_metodos():
        return jsonify(repo.metodos())

    @app.get("/api/resenas")
    def api_resenas():
        # Sin type=int: Flask cambiaría un valor inválido ("abc") por el valor por defecto en silencio
        texto = request.args.get("min_estrellas", "1")
        if not texto.isdigit() or not 1 <= int(texto) <= 5:
            abort(400)
        minimo = int(texto)
        lista = repo.resenas(minimo)
        return jsonify(total=len(lista), min_estrellas=minimo, resenas=lista)

    @app.errorhandler(400)
    def solicitud_invalida(error):
        return jsonify(error="parametro_invalido", detalle="min_estrellas debe ser un entero de 1 a 5"), 400

    return app
