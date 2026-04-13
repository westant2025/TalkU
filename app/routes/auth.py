"""
认证路由：注册 / 登录 / 登出
"""
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from ..database import get_db, hash_password

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("game.hub"))
    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, hash_password(password)),
        ).fetchone()
        db.close()
        if user:
            session["user_id"]  = user["id"]
            session["username"] = user["username"]
            session["role"]     = user["role"]
            return redirect(url_for("game.hub"))
        flash("用户名或密码错误", "error")
    return render_template("login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm  = request.form.get("confirm", "")
        if not username or not password:
            flash("用户名和密码不能为空", "error")
        elif password != confirm:
            flash("两次密码不一致", "error")
        else:
            db = get_db()
            try:
                db.execute(
                    "INSERT INTO users (username, password, role) VALUES (?,?,?)",
                    (username, hash_password(password), "user"),
                )
                db.commit()
                flash("注册成功，请登录", "success")
                return redirect(url_for("auth.login"))
            except Exception:
                flash("用户名已存在", "error")
            finally:
                db.close()
    return render_template("register.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
