import sqlite3
import hashlib

DB_NAME = "fintech_wallet.db"

def get_conn():
    return sqlite3.connect(DB_NAME, check_same_thread=False)

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def init_db():
    conn = get_conn()
    c = conn.cursor()
    # Bảng người dùng & cài đặt ví
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            so_du_ban_dau INTEGER DEFAULT 5000000,
            moc_lam_tron INTEGER DEFAULT 10000,
            nguong_an_toan INTEGER DEFAULT 2000000,
            bat_auto_sweep INTEGER DEFAULT 1,
            goi_dau_tu TEXT DEFAULT 'Cân bằng (8.0%/năm)'
        )
    """)
    # Bảng lịch sử giao dịch
    c.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            ngay TEXT NOT NULL,
            noi_dung TEXT NOT NULL,
            so_tien INTEGER NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)
    conn.commit()
    conn.close()

def register_user(username, password):
    conn = get_conn()
    c = conn.cursor()
    try:
        c.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username.strip().lower(), hash_password(password))
        )
        conn.commit()
        return True, "Đăng ký thành công! Bạn hãy chuyển sang tab Đăng nhập."
    except sqlite3.IntegrityError:
        return False, "Tên đăng nhập đã tồn tại, vui lòng chọn tên khác."
    finally:
        conn.close()

def login_user(username, password):
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "SELECT id, username, so_du_ban_dau, moc_lam_tron, nguong_an_toan, bat_auto_sweep, goi_dau_tu FROM users WHERE username = ? AND password_hash = ?",
        (username.strip().lower(), hash_password(password))
    )
    user = c.fetchone()
    conn.close()
    return user

def update_user_settings(user_id, so_du_ban_dau, moc_lam_tron, nguong_an_toan, bat_auto_sweep, goi_dau_tu):
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        UPDATE users
        SET so_du_ban_dau = ?, moc_lam_tron = ?, nguong_an_toan = ?, bat_auto_sweep = ?, goi_dau_tu = ?
        WHERE id = ?
    """, (int(so_du_ban_dau), int(moc_lam_tron), int(nguong_an_toan), int(bat_auto_sweep), goi_dau_tu, user_id))
    conn.commit()
    conn.close()

def add_transaction(user_id, ngay, noi_dung, so_tien):
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "INSERT INTO transactions (user_id, ngay, noi_dung, so_tien) VALUES (?, ?, ?, ?)",
        (user_id, str(ngay), noi_dung, int(so_tien))
    )
    conn.commit()
    conn.close()

def get_transactions(user_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT id, ngay, noi_dung, so_tien FROM transactions WHERE user_id = ? ORDER BY ngay DESC, id DESC", (user_id,))
    rows = c.fetchall()
    conn.close()
    return rows

def delete_transaction(tx_id, user_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("DELETE FROM transactions WHERE id = ? AND user_id = ?", (tx_id, user_id))
    conn.commit()
    conn.close()

def clear_all_transactions(user_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("DELETE FROM transactions WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()