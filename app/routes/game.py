"""
游戏路由：角色初始化、场景呈现、选择推进、轨迹图
"""
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from ..database import get_db

game_bp = Blueprint("game", __name__, url_prefix="/game")


def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated


@game_bp.route("/hub")
@login_required
def hub():
    db  = get_db()
    char = db.execute(
        "SELECT * FROM characters WHERE user_id=?", (session["user_id"],)
    ).fetchone()
    db.close()
    return render_template("hub.html", char=char)


@game_bp.route("/init", methods=["GET", "POST"])
@login_required
def init_character():
    """新玩家角色初始化"""
    db = get_db()
    char = db.execute(
        "SELECT id FROM characters WHERE user_id=?", (session["user_id"],)
    ).fetchone()
    if char:
        db.close()
        return redirect(url_for("game.play"))

    if request.method == "POST":
        name        = request.form.get("name", "").strip() or session["username"]
        background  = request.form.get("background", "普通家庭")
        personality = request.form.get("personality", "平和")
        talent      = request.form.get("talent", "均衡")

        db.execute(
            "INSERT INTO characters (user_id, name, background, personality, talent, current_node) VALUES (?,?,?,?,?,1)",
            (session["user_id"], name, background, personality, talent),
        )
        # 记录起点轨迹
        db.execute(
            "INSERT INTO trajectories (user_id, node_id) VALUES (?,1)",
            (session["user_id"],),
        )
        db.commit()
        db.close()
        return redirect(url_for("game.play"))

    db.close()
    return render_template("init_character.html")


@game_bp.route("/play")
@login_required
def play():
    db   = get_db()
    char = db.execute(
        "SELECT * FROM characters WHERE user_id=?", (session["user_id"],)
    ).fetchone()

    if not char:
        db.close()
        return redirect(url_for("game.init_character"))

    node_id = char["current_node"]
    node    = db.execute("SELECT * FROM nodes WHERE id=?", (node_id,)).fetchone()
    options = db.execute(
        "SELECT * FROM nodes WHERE parent_id=?", (node_id,)
    ).fetchall()
    db.close()

    return render_template("play.html", char=char, node=node, options=options)


@game_bp.route("/choose/<int:node_id>", methods=["POST"])
@login_required
def choose(node_id):
    db   = get_db()
    node = db.execute("SELECT * FROM nodes WHERE id=?", (node_id,)).fetchone()
    if not node:
        db.close()
        flash("节点不存在", "error")
        return redirect(url_for("game.play"))

    # 更新角色当前节点
    db.execute(
        "UPDATE characters SET current_node=? WHERE user_id=?",
        (node_id, session["user_id"]),
    )
    # 记录轨迹
    db.execute(
        "INSERT INTO trajectories (user_id, node_id) VALUES (?,?)",
        (session["user_id"], node_id),
    )
    db.commit()
    db.close()
    return redirect(url_for("game.play"))


@game_bp.route("/restart", methods=["POST"])
@login_required
def restart():
    """重置当前角色，重新开始"""
    db = get_db()
    db.execute("DELETE FROM characters    WHERE user_id=?", (session["user_id"],))
    db.execute("DELETE FROM trajectories  WHERE user_id=?", (session["user_id"],))
    db.commit()
    db.close()
    return redirect(url_for("game.init_character"))


# ── 轨迹图数据 API ─────────────────────────────────────────────
@game_bp.route("/trajectory/data")
@login_required
def trajectory_data():
    db   = get_db()
    rows = db.execute("""
        SELECT t.node_id, t.chosen_at, n.title, n.parent_id
        FROM trajectories t
        JOIN nodes n ON t.node_id = n.id
        WHERE t.user_id = ?
        ORDER BY t.id
    """, (session["user_id"],)).fetchall()
    db.close()

    nodes = []
    edges = []
    seen  = set()
    prev_id = None
    for r in rows:
        nid = r["node_id"]
        if nid not in seen:
            nodes.append({
                "id":    nid,
                "label": r["title"],
                "time":  r["chosen_at"],
            })
            seen.add(nid)
        if prev_id is not None and prev_id != nid:
            edges.append({"from": prev_id, "to": nid})
        prev_id = nid

    return jsonify({"nodes": nodes, "edges": edges})


@game_bp.route("/trajectory")
@login_required
def trajectory():
    return render_template("trajectory.html")
