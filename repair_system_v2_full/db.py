
import mysql.connector
import hashlib
import os

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '2835',
    'database': 'repair_requests'
}

SALT = 'repair_salt_v1'

def hash_password(password: str) -> str:
    return hashlib.sha256((SALT + password).encode('utf-8')).hexdigest()

class Database:
    def __init__(self, config=DB_CONFIG):
        self.config = config
        self.conn = mysql.connector.connect(**config)
        self.cursor = self.conn.cursor()
        self.create_tables()
        self.ensure_default_admin()

    def create_tables(self):
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(100) UNIQUE,
                password_hash VARCHAR(255),
                role VARCHAR(50)
            );
        """)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS requests (
                id INT AUTO_INCREMENT PRIMARY KEY,
                client_name VARCHAR(255),
                created_by VARCHAR(100),
                phone VARCHAR(50),
                device_type VARCHAR(100),
                model VARCHAR(100),
                problem TEXT,
                status VARCHAR(50) DEFAULT 'Новая',
                priority VARCHAR(50) DEFAULT 'Средний',
                type VARCHAR(50) DEFAULT 'Ремонт',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INT AUTO_INCREMENT PRIMARY KEY,
                request_id INT,
                author VARCHAR(100),
                message TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (request_id) REFERENCES requests(id) ON DELETE CASCADE
            );
        """)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS attachments (
                id INT AUTO_INCREMENT PRIMARY KEY,
                request_id INT,
                file_path TEXT,
                uploaded_by VARCHAR(100),
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (request_id) REFERENCES requests(id) ON DELETE CASCADE
            );
        """)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS assignments (
                id INT AUTO_INCREMENT PRIMARY KEY,
                request_id INT,
                assignee VARCHAR(100),
                role VARCHAR(50),
                FOREIGN KEY (request_id) REFERENCES requests(id) ON DELETE CASCADE
            );
        """)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS parts_requests (
                id INT AUTO_INCREMENT PRIMARY KEY,
                request_id INT,
                part_name VARCHAR(255),
                qty INT DEFAULT 1,
                status VARCHAR(50) DEFAULT 'Ожидается',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (request_id) REFERENCES requests(id) ON DELETE CASCADE
            );
        """)
        self.conn.commit()

    def ensure_default_admin(self):
        self.cursor.execute('SELECT COUNT(*) FROM users')
        c = self.cursor.fetchone()[0]
        if c == 0:
            self.create_user('admin', 'admin', 'Admin')

    # User management
    def create_user(self, username, password, role):
        ph = hash_password(password)
        try:
            self.cursor.execute('INSERT INTO users (username, password_hash, role) VALUES (%s,%s,%s)', (username, ph, role))
            self.conn.commit()
            return True
        except mysql.connector.IntegrityError:
            return False

    def verify_user(self, username, password):
        self.cursor.execute('SELECT password_hash, role FROM users WHERE username=%s', (username,))
        row = self.cursor.fetchone()
        if not row:
            return None
        stored_hash, role = row
        if stored_hash == hash_password(password):
            return role
        return None

    def list_users(self):
        self.cursor.execute('SELECT id, username, role FROM users')
        return self.cursor.fetchall()

    def delete_user(self, user_id):
        self.cursor.execute('DELETE FROM users WHERE id=%s', (user_id,))
        self.conn.commit()

    # Requests and related methods
    def fetch_requests(self, where_clause=None, params=()):
        q = "SELECT id, client_name, device_type, model, problem, status, priority, type, created_at, created_by FROM requests"
        if where_clause:
            q += " WHERE " + where_clause
        self.cursor.execute(q, params)
        return self.cursor.fetchall()

    def get_request(self, req_id):
        self.cursor.execute('SELECT * FROM requests WHERE id=%s', (req_id,))
        return self.cursor.fetchone()

    def insert_request(self, client_name, created_by, phone, device_type, model, problem, status='Новая', priority='Средний', type_='Ремонт'):
        self.cursor.execute(
            'INSERT INTO requests (client_name, created_by, phone, device_type, model, problem, status, priority, type) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)',
            (client_name, created_by, phone, device_type, model, problem, status, priority, type_)
        )
        self.conn.commit()
        return self.cursor.lastrowid

    def update_request_status(self, req_id, status):
        self.cursor.execute('UPDATE requests SET status=%s WHERE id=%s', (status, req_id))
        self.conn.commit()

    def insert_message(self, request_id, author, message):
        self.cursor.execute('INSERT INTO messages (request_id, author, message) VALUES (%s,%s,%s)', (request_id, author, message))
        self.conn.commit()

    def fetch_messages(self, request_id):
        self.cursor.execute('SELECT author, message, created_at FROM messages WHERE request_id=%s ORDER BY created_at', (request_id,))
        return self.cursor.fetchall()

    def add_attachment(self, request_id, file_path, uploaded_by):
        self.cursor.execute('INSERT INTO attachments (request_id, file_path, uploaded_by) VALUES (%s,%s,%s)', (request_id, file_path, uploaded_by))
        self.conn.commit()

    def fetch_attachments(self, request_id):
        self.cursor.execute('SELECT id, file_path, uploaded_by, uploaded_at FROM attachments WHERE request_id=%s', (request_id,))
        return self.cursor.fetchall()

    def assign(self, request_id, assignee, role):
        self.cursor.execute('INSERT INTO assignments (request_id, assignee, role) VALUES (%s,%s,%s)', (request_id, assignee, role))
        self.conn.commit()

    def fetch_assignments(self, request_id):
        self.cursor.execute('SELECT assignee, role FROM assignments WHERE request_id=%s', (request_id,))
        return self.cursor.fetchall()

    def find_duplicates(self):
        self.cursor.execute("""
            SELECT r1.id
            FROM requests r1
            JOIN requests r2 ON r1.client_name=r2.client_name AND r1.device_type=r2.device_type AND r1.model=r2.model AND r1.problem=r2.problem
            WHERE r1.id <> r2.id
            GROUP BY r1.id
        """)
        return [row[0] for row in self.cursor.fetchall()]

    def delete_request(self, req_id):
        self.cursor.execute('DELETE FROM requests WHERE id=%s', (req_id,))
        self.conn.commit()

    def create_parts_request(self, request_id, part_name, qty=1):
        self.cursor.execute('INSERT INTO parts_requests (request_id, part_name, qty) VALUES (%s,%s,%s)', (request_id, part_name, qty))
        self.conn.commit()

    def fetch_parts_requests(self, request_id):
        self.cursor.execute('SELECT part_name, qty, status, created_at FROM parts_requests WHERE request_id=%s', (request_id,))
        return self.cursor.fetchall()

# global instance
try:
    db = Database()
except Exception as e:
    print('Ошибка подключения к БД:', e)
    raise
