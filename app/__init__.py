"""
Flask 主应用入口
"""
from flask import Flask
from .database import init_db

def create_app():
    app = Flask(__name__)
    app.secret_key = "talku-secret-2026"

    # 初始化数据库
    with app.app_context():
        init_db()

    # 注册蓝图
    from .routes.auth    import auth_bp
    from .routes.game    import game_bp
    from .routes.admin   import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(game_bp)
    app.register_blueprint(admin_bp)

    return app
