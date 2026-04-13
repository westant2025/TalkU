"""
数据库初始化与工具函数
"""
import sqlite3
import hashlib
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "talku.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def init_db():
    conn = get_db()
    c = conn.cursor()

    # 用户属性表
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT    NOT NULL UNIQUE,
            password TEXT    NOT NULL,
            role     TEXT    NOT NULL DEFAULT 'user'   -- 'user' | 'admin'
        )
    """)

    # 节点内容表  (树形结构，parent_id=0 表示根节点)
    c.execute("""
        CREATE TABLE IF NOT EXISTS nodes (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            parent_id   INTEGER NOT NULL DEFAULT 0,
            title       TEXT    NOT NULL,
            content     TEXT    NOT NULL,
            option_text TEXT    NOT NULL DEFAULT '',   -- 父节点跳转到此节点时显示的选项文字
            node_type   TEXT    NOT NULL DEFAULT 'story' -- 'story' | 'end'
        )
    """)

    # 用户轨迹表
    c.execute("""
        CREATE TABLE IF NOT EXISTS trajectories (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            node_id     INTEGER NOT NULL,
            chosen_at   TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (node_id) REFERENCES nodes(id)
        )
    """)

    # 用户角色属性表（游戏内初始属性）
    c.execute("""
        CREATE TABLE IF NOT EXISTS characters (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL UNIQUE,
            name        TEXT    NOT NULL DEFAULT '',
            background  TEXT    NOT NULL DEFAULT '',   -- 家庭背景
            personality TEXT    NOT NULL DEFAULT '',   -- 性格
            talent      TEXT    NOT NULL DEFAULT '',   -- 天赋
            current_node INTEGER NOT NULL DEFAULT 1,   -- 当前所在节点
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    conn.commit()

    # 写入默认管理员账号（若不存在）
    existing = c.execute("SELECT id FROM users WHERE username='admin'").fetchone()
    if not existing:
        c.execute(
            "INSERT INTO users (username, password, role) VALUES (?,?,?)",
            ("admin", hash_password("admin123"), "admin"),
        )
        conn.commit()

    # 写入示例节点数据（若节点表为空）
    node_count = c.execute("SELECT COUNT(*) FROM nodes").fetchone()[0]
    if node_count == 0:
        _seed_nodes(c)
        conn.commit()

    conn.close()


def _seed_nodes(c):
    """写入初始示例节点树"""
    nodes = [
        # (id, parent_id, title, content, option_text, node_type)
        (1,  0, "人生起点",
         "你来到了这个世界。第一个重要的选择摆在眼前——你的成长环境。",
         "", "story"),

        (2,  1, "书香门第",
         "你出生于一个读书人家庭，家中藏书万册，父母皆是学者。童年的你浸润在文字与智慧中成长。\n\n"
         "少年时期，你面临新的选择……",
         "选择：书香门第", "story"),

        (3,  1, "平凡农家",
         "你出生于一个普通农村家庭，父母勤劳朴实，生活简单而充实。土地和汗水是你最初的老师。\n\n"
         "少年时期，你面临新的选择……",
         "选择：平凡农家", "story"),

        (4,  1, "商贾之家",
         "你出生于一个经营有道的商人家庭，从小见识了人情冷暖与商场起伏。金钱与人脉是家族的底色。\n\n"
         "少年时期，你面临新的选择……",
         "选择：商贾之家", "story"),

        # 书香门第分支
        (5,  2, "苦读登科",
         "你发奋苦读，以优异成绩考入名校。象牙塔中，知识与理想交织，未来一片光明。",
         "专心苦读，考取功名", "story"),

        (6,  2, "弃文从艺",
         "你对文学艺术产生浓厚兴趣，放弃了父母期望的学术之路，投身创作。道路坎坷，但内心自由。",
         "弃文从艺，追求热爱", "story"),

        # 平凡农家分支
        (7,  3, "进城务工",
         "你背起行囊进入城市，用双手打拼。生活艰辛，但你在城市里扎下了根。",
         "进城务工，打拼未来", "story"),

        (8,  3, "扎根故土",
         "你选择留在家乡，学习现代农业技术，带领乡亲们走上致富路。",
         "扎根故土，建设家乡", "story"),

        # 商贾之家分支
        (9,  4, "继承家业",
         "你接手了父辈的生意，在商场中磨砺成长，将家族事业发扬光大。",
         "继承家业，发扬光大", "story"),

        (10, 4, "另辟蹊径",
         "你不满足于守成，用家族的资本押注一个全新的方向。创业路上充满风险与机遇。",
         "另辟蹊径，创业创新", "story"),

        # 终局节点示例
        (11, 5, "学者之路",
         "你成为了一名受人尊敬的学者，著书立说，桃李满天下。\n\n【人生终章：智慧传承】",
         "留在学术，著书立说", "end"),

        (12, 5, "仕途之路",
         "你步入仕途，心怀天下，在岗位上兢兢业业服务于民。\n\n【人生终章：为民服务】",
         "投身仕途，服务社会", "end"),

        (13, 6, "知名作家",
         "你的作品感动了无数人，成为时代的精神符号。\n\n【人生终章：文字不朽】",
         "坚持创作，成就名作", "end"),

        (14, 7, "创业成功",
         "多年打拼后，你创办了自己的公司，成为了城市里成功的企业家。\n\n【人生终章：白手起家】",
         "积累经验，自立门户", "end"),

        (15, 8, "乡村振兴",
         "你带领家乡走上了富裕之路，获得了国家乡村振兴荣誉称号。\n\n【人生终章：造福一方】",
         "深耕农业，振兴乡村", "end"),
    ]
    c.executemany(
        "INSERT INTO nodes (id, parent_id, title, content, option_text, node_type) VALUES (?,?,?,?,?,?)",
        nodes,
    )
