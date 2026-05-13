import os
from flask import Flask, send_from_directory, redirect
from flask_swagger_ui import get_swaggerui_blueprint
from app.extensions import db, ma, limiter, cache
from config import Config


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    ma.init_app(app)
    limiter.init_app(app)
    cache.init_app(app)

    from app.blueprints.customers import customers_bp
    from app.blueprints.mechanics import mechanics_bp
    from app.blueprints.service_tickets import service_tickets_bp
    from app.blueprints.inventory import inventory_bp

    app.register_blueprint(customers_bp, url_prefix='/customers')
    app.register_blueprint(mechanics_bp, url_prefix='/mechanics')
    app.register_blueprint(service_tickets_bp, url_prefix='/service-tickets')
    app.register_blueprint(inventory_bp, url_prefix='/inventory')

    SWAGGER_URL = '/api/docs'
    API_URL     = '/swagger.yaml'

    swagger_bp = get_swaggerui_blueprint(
        SWAGGER_URL,
        API_URL,
        config={'app_name': "Mechanic Shop API"}
    )
    app.register_blueprint(swagger_bp, url_prefix=SWAGGER_URL)

    @app.route('/swagger.yaml')
    def swagger_spec():
        root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return send_from_directory(root_dir, 'swagger.yaml')

    @app.route('/')
    def index():
        return redirect('/api/docs')

    with app.app_context():
        from app.models import Customer, Mechanic, ServiceTicket, Inventory
        db.create_all()

    return app
