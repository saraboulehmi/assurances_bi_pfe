from flask import Flask, render_template   
from config.config import Config
from flask_cors import CORS

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    CORS(app)

    @app.route('/')                        
    def index():
        return render_template('index.html')

    from app.routes.auth_routes       import auth_bp
    from app.routes.dashboard_routes  import dashboard_bp
    from app.routes.sinistres_routes  import sinistres_bp
    from app.routes.fraudes_routes    import fraudes_bp
    from app.routes.climatique_routes import climatique_bp
    from app.routes.admin_routes      import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(sinistres_bp)
    app.register_blueprint(fraudes_bp)
    app.register_blueprint(climatique_bp)
    app.register_blueprint(admin_bp)

    return app
 