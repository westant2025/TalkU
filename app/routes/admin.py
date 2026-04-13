"""
管理员路由：节点内容维护、用户管理
"""
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from ..database import get_db, hash_password
from functools import wraps

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("role") != "admin":
            flash("无权访问管理后台", "error")
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated


# ── 仪表盘 ─────────────────────────────────────────────────────
@admin_bp.route("/")
@admin_required
def dashboard():
    db = get_db()
    stats = {
        "users":  db.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "nodes":  db.execute("SELECT COUNT(*) FROM nodes").fetchone()[0],
        "plays":  db.execute("SELECT COUNT(DISTINCT user_id) FROM trajectories").fetchone()[0],
    }
    db.close()
    return render_template("admin/dashboard.html", stats=stats)


# ── 用户管理 ──────────────────────────────────────────────────
@admin_bp.route("/users")
@admin_required
def users():
    db    = get_db()
    users = db.execute("SELECT id, username, role FROM users ORDER BY id").fetchall()
    db.close()
    return render_template("admin/users.html", users=users)


@admin_bp.route("/users/<int:uid>/toggle_role", methods=["POST"])
@admin_required
def toggle_role(uid):
    db   = get_db()
    user = db.execute("SELECT role FROM users WHERE id=?", (uid,)).fetchone()
    if user:
        new_role = "admin" if user["role"] == "user" else "user"
        db.execute("UPDATE users SET role=? WHERE id=?", (new_role, uid))
        db.commit()
    db.close()
    return redirect(url_for("admin.users"))


@admin_bp.route("/users/<int:uid>/delete", methods=["POST"])
@admin_required
def delete_user(uid):
    if uid == session.get("user_id"):
        flash("不能删除当前登录账号", "error")
        return redirect(url_for("admin.users"))
    db = get_db()
    db.execute("DELETE FROM trajectories WHERE user_id=?", (uid,))
    db.execute("DELETE FROM characters   WHERE user_id=?", (uid,))
    db.execute("DELETE FROM users        WHERE id=?",      (uid,))
    db.commit()
    db.close()
    return redirect(url_for("admin.users"))


# ── 节点管理 ──────────────────────────────────────────────────
@admin_bp.route("/nodes")
@admin_required
def nodes():
    db    = get_db()
    nodes = db.execute("SELECT * FROM nodes ORDER BY parent_id, id").fetchall()
    db.close()
    return render_template("admin/nodes.html", nodes=nodes)


@admin_bp.route("/nodes/new", methods=["GET", "POST"])
@admin_required
def new_node():
    db = get_db()
    if request.method == "POST":
        parent_id   = int(request.form.get("parent_id", 0))
        title       = request.form.get("title", "").strip()
        content     = request.form.get("content", "").strip()
        option_text = request.form.get("option_text", "").strip()
        node_type   = request.form.get("node_type", "story")
        if title and content:
            db.execute(
                "INSERT INTO nodes (parent_id, title, content, option_text, node_type) VALUES (?,?,?,?,?)",
                (parent_id, title, content, option_text, node_type),
            )
            db.commit()
            db.close()
            flash("节点创建成功", "success")
            return redirect(url_for("admin.nodes"))
        flash("标题和内容不能为空", "error")

    all_nodes = db.execute("SELECT id, title FROM nodes ORDER BY id").fetchall()
    db.close()
    return render_template("admin/node_form.html", node=None, all_nodes=all_nodes)


@admin_bp.route("/nodes/<int:nid>/edit", methods=["GET", "POST"])
@admin_required
def edit_node(nid):
    db   = get_db()
    node = db.execute("SELECT * FROM nodes WHERE id=?", (nid,)).fetchone()
    if not node:
        db.close()
        flash("节点不存在", "error")
        return redirect(url_for("admin.nodes"))

    if request.method == "POST":
        parent_id   = int(request.form.get("parent_id", 0))
        title       = request.form.get("title", "").strip()
        content     = request.form.get("content", "").strip()
        option_text = request.form.get("option_text", "").strip()
        node_type   = request.form.get("node_type", "story")
        db.execute(
            "UPDATE nodes SET parent_id=?, title=?, content=?, option_text=?, node_type=? WHERE id=?",
            (parent_id, title, content, option_text, node_type, nid),
        )
        db.commit()
        db.close()
        flash("节点已更新", "success")
        return redirect(url_for("admin.nodes"))

    all_nodes = db.execute("SELECT id, title FROM nodes ORDER BY id").fetchall()
    db.close()
    return render_template("admin/node_form.html", node=node, all_nodes=all_nodes)


@admin_bp.route("/nodes/<int:nid>/delete", methods=["POST"])
@admin_required
def delete_node(nid):
    db = get_db()
    # 将子节点的父节点重置为 0
    db.execute("UPDATE nodes SET parent_id=0 WHERE parent_id=?", (nid,))
    db.execute("DELETE FROM nodes WHERE id=?", (nid,))
    db.commit()
    db.close()
    flash("节点已删除", "success")
    return redirect(url_for("admin.nodes"))
