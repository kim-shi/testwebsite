from flask import Flask, render_template, request, jsonify, session
import pymysql
import pymysql.cursors
import re
import random
import hashlib
import time

app = Flask(__name__)
app.secret_key = 'zhaopinxinxi_secret_key_2026'

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '123456',
    'database': 'zhaopinxinxi',
    'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor
}

VERIFICATION_CODES = {}

def get_db():
    return pymysql.connect(**DB_CONFIG)

def init_db():
    conn = get_db()
    c = conn.cursor()
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS jobs (
            id INT AUTO_INCREMENT PRIMARY KEY,
            title TEXT NOT NULL,
            url VARCHAR(500) UNIQUE NOT NULL,
            area VARCHAR(50) NOT NULL,
            source VARCHAR(100) NOT NULL,
            publish_time VARCHAR(20) NOT NULL,
            create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_area (area),
            INDEX idx_publish_time (publish_time)
        )
    ''')
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            phone VARCHAR(11) UNIQUE NOT NULL,
            password VARCHAR(64) NOT NULL,
            create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_phone (phone)
        )
    ''')
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS favorites (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            job_id INT NOT NULL,
            create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY uk_user_job (user_id, job_id),
            INDEX idx_user_id (user_id)
        )
    ''')
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS verify_codes (
            id INT AUTO_INCREMENT PRIMARY KEY,
            phone VARCHAR(11) NOT NULL,
            code VARCHAR(6) NOT NULL,
            create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_phone (phone)
        )
    ''')
    
    conn.commit()
    conn.close()

def md5(password):
    return hashlib.md5(password.encode()).hexdigest()

def validate_phone(phone):
    """严格验证手机号"""
    pattern = r'^1[3-9]\d{9}$'
    return re.match(pattern, phone) is not None

def generate_code():
    """生成6位验证码"""
    return ''.join([str(random.randint(0, 9)) for _ in range(6)])

def send_verification_code(phone):
    """发送验证码（模拟，实际需要接入短信服务）"""
    code = generate_code()
    VERIFICATION_CODES[phone] = {'code': code, 'expire': time.time() + 300}
    print(f"验证码: {code}")  # 控制台输出，实际项目中替换为短信发送
    return True

def verify_code(phone, code):
    """验证验证码"""
    if phone not in VERIFICATION_CODES:
        return False
    record = VERIFICATION_CODES[phone]
    if time.time() > record['expire']:
        del VERIFICATION_CODES[phone]
        return False
    if record['code'] != code:
        return False
    del VERIFICATION_CODES[phone]
    return True

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/jobs')
def get_jobs():
    area = request.args.get('area', '')
    keyword = request.args.get('keyword', '')
    page = int(request.args.get('page', 1))
    limit = int(request.args.get('limit', 20))
    offset = (page - 1) * limit
    
    conn = get_db()
    c = conn.cursor()
    
    query = "SELECT * FROM jobs WHERE 1=1"
    params = []
    
    if area:
        query += " AND area = %s"
        params.append(area)
    
    if keyword:
        query += " AND (title LIKE %s OR area LIKE %s)"
        params.extend([f'%{keyword}%', f'%{keyword}%'])
    
    query += " ORDER BY publish_time DESC, create_time DESC LIMIT %s OFFSET %s"
    params.extend([limit, offset])
    
    c.execute(query, params)
    jobs = c.fetchall()
    
    count_query = "SELECT COUNT(*) as total FROM jobs WHERE 1=1"
    count_params = []
    if area:
        count_query += " AND area = %s"
        count_params.append(area)
    if keyword:
        count_query += " AND (title LIKE %s OR area LIKE %s)"
        count_params.extend([f'%{keyword}%', f'%{keyword}%'])
    
    c.execute(count_query, count_params)
    total = c.fetchone()['total']
    
    conn.close()
    
    return jsonify({
        "jobs": jobs,
        "total": total,
        "page": page,
        "limit": limit
    })

@app.route('/api/areas')
def get_areas():
    areas = [
        {"code": "广东省", "name": "广东省"},
        {"code": "广州市", "name": "广州市"},
        {"code": "深圳市", "name": "深圳市"},
        {"code": "东莞市", "name": "东莞市"},
        {"code": "佛山市", "name": "佛山市"},
        {"code": "珠海市", "name": "珠海市"},
        {"code": "惠州市", "name": "惠州市"},
        {"code": "中山市", "name": "中山市"},
        {"code": "江门市", "name": "江门市"},
        {"code": "肇庆市", "name": "肇庆市"},
        {"code": "湛江市", "name": "湛江市"},
        {"code": "茂名市", "name": "茂名市"},
        {"code": "梅州市", "name": "梅州市"},
        {"code": "汕头市", "name": "汕头市"},
        {"code": "韶关市", "name": "韶关市"},
        {"code": "汕尾市", "name": "汕尾市"},
        {"code": "河源市", "name": "河源市"},
        {"code": "阳江市", "name": "阳江市"},
        {"code": "清远市", "name": "清远市"},
        {"code": "潮州市", "name": "潮州市"},
        {"code": "揭阳市", "name": "揭阳市"},
        {"code": "云浮市", "name": "云浮市"},
    ]
    return jsonify(areas)

@app.route('/api/crawl')
def manual_crawl():
    import subprocess
    try:
        subprocess.run(['python', 'crawler.py'], timeout=30)
        return jsonify({"status": "success", "message": "抓取完成"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

@app.route('/api/send_code', methods=['POST'])
def send_code():
    data = request.json
    phone = data.get('phone', '').strip()
    
    if not phone:
        return jsonify({"status": "error", "message": "请输入手机号"})
    
    if not validate_phone(phone):
        return jsonify({"status": "error", "message": "手机号格式不正确"})
    
    send_verification_code(phone)
    return jsonify({"status": "success", "message": "验证码已发送"})

@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    phone = data.get('phone', '').strip()
    code = data.get('code', '').strip()
    password = data.get('password', '')
    
    if not phone or not code or not password:
        return jsonify({"status": "error", "message": "请填写完整信息"})
    
    if not validate_phone(phone):
        return jsonify({"status": "error", "message": "手机号格式不正确"})
    
    if len(password) < 6:
        return jsonify({"status": "error", "message": "密码长度需至少6位"})
    
    if not verify_code(phone, code):
        return jsonify({"status": "error", "message": "验证码错误或已过期"})
    
    conn = get_db()
    c = conn.cursor()
    
    try:
        c.execute("INSERT INTO users (phone, password) VALUES (%s, %s)", (phone, md5(password)))
        conn.commit()
        conn.close()
        return jsonify({"status": "success", "message": "注册成功"})
    except pymysql.IntegrityError:
        conn.close()
        return jsonify({"status": "error", "message": "该手机号已注册"})

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    login_type = data.get('type', 'password')
    phone = data.get('phone', '').strip()
    
    if not phone:
        return jsonify({"status": "error", "message": "请输入手机号"})
    
    if not validate_phone(phone):
        return jsonify({"status": "error", "message": "手机号格式不正确"})
    
    conn = get_db()
    c = conn.cursor()
    
    if login_type == 'code':
        code = data.get('code', '').strip()
        if not verify_code(phone, code):
            conn.close()
            return jsonify({"status": "error", "message": "验证码错误或已过期"})
        
        c.execute("SELECT id, phone FROM users WHERE phone = %s", (phone,))
        user = c.fetchone()
        
        if not user:
            conn.close()
            return jsonify({"status": "error", "message": "请先注册"})
        
        session['user_id'] = user['id']
        session['username'] = user['phone']
        conn.close()
        return jsonify({"status": "success", "message": "登录成功", "username": user['phone']})
    else:
        password = data.get('password', '')
        if not password:
            conn.close()
            return jsonify({"status": "error", "message": "请输入密码"})
        
        c.execute("SELECT id, phone FROM users WHERE phone = %s AND password = %s", (phone, md5(password)))
        user = c.fetchone()
        conn.close()
        
        if user:
            session['user_id'] = user['id']
            session['username'] = user['phone']
            return jsonify({"status": "success", "message": "登录成功", "username": user['phone']})
        else:
            return jsonify({"status": "error", "message": "手机号或密码错误"})

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({"status": "success", "message": "已退出登录"})

@app.route('/api/check_login')
def check_login():
    if 'user_id' in session:
        return jsonify({"logged_in": True, "username": session.get('username')})
    return jsonify({"logged_in": False})

@app.route('/api/favorites', methods=['GET'])
def get_favorites():
    if 'user_id' not in session:
        return jsonify({"status": "error", "message": "请先登录"})
    
    conn = get_db()
    c = conn.cursor()
    
    c.execute('''
        SELECT j.* FROM jobs j
        INNER JOIN favorites f ON j.id = f.job_id
        WHERE f.user_id = %s
        ORDER BY f.create_time DESC
    ''', (session['user_id'],))
    
    jobs = c.fetchall()
    conn.close()
    
    return jsonify({"status": "success", "jobs": jobs})

@app.route('/api/favorites', methods=['POST'])
def add_favorite():
    if 'user_id' not in session:
        return jsonify({"status": "error", "message": "请先登录"})
    
    data = request.json
    job_id = data.get('job_id')
    
    if not job_id:
        return jsonify({"status": "error", "message": "参数错误"})
    
    conn = get_db()
    c = conn.cursor()
    
    try:
        c.execute("INSERT INTO favorites (user_id, job_id) VALUES (%s, %s)", (session['user_id'], job_id))
        conn.commit()
        conn.close()
        return jsonify({"status": "success", "message": "收藏成功"})
    except pymysql.IntegrityError:
        conn.close()
        return jsonify({"status": "error", "message": "已收藏"})

@app.route('/api/favorites/<int:job_id>', methods=['DELETE'])
def remove_favorite(job_id):
    if 'user_id' not in session:
        return jsonify({"status": "error", "message": "请先登录"})
    
    conn = get_db()
    c = conn.cursor()
    c.execute("DELETE FROM favorites WHERE user_id = %s AND job_id = %s", (session['user_id'], job_id))
    conn.commit()
    conn.close()
    
    return jsonify({"status": "success", "message": "取消收藏成功"})

@app.route('/api/is_favorite/<int:job_id>')
def is_favorite(job_id):
    if 'user_id' not in session:
        return jsonify({"is_favorite": False})
    
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT id FROM favorites WHERE user_id = %s AND job_id = %s", (session['user_id'], job_id))
    result = c.fetchone()
    conn.close()
    
    return jsonify({"is_favorite": result is not None})

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)
