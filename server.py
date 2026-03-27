import http.server
import socketserver
import json
import sqlite3
import urllib.parse
from datetime import datetime
import os
import secrets

PORT = int(os.environ.get("PORT", 8000))
DB_FILE = "ncc_database.sqlite"

# Initialize Database
def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            reg_no TEXT,
            email TEXT UNIQUE,
            wing TEXT,
            status TEXT DEFAULT 'Pending',
            date TEXT,
            drill_marks INTEGER DEFAULT 0,
            camp_count INTEGER DEFAULT 0,
            cert_count INTEGER DEFAULT 0,
            rank TEXT DEFAULT 'Cadet'
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS leave_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cadet_name TEXT,
            cadet_email TEXT,
            reg_no TEXT,
            leave_type TEXT,
            from_date TEXT,
            to_date TEXT,
            reason TEXT,
            status TEXT DEFAULT 'Pending',
            remarks TEXT DEFAULT '',
            submitted_on TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cadet_email TEXT,
            cadet_name TEXT,
            reg_no TEXT,
            parade_date TEXT,
            parade_type TEXT DEFAULT 'Parade',
            status TEXT DEFAULT 'Absent',
            marked_by TEXT DEFAULT 'ANO',
            marked_on TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS schedules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            date TEXT,
            time TEXT,
            location TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            description TEXT,
            date TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS gallery (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT,
            caption TEXT,
            date TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS att_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_date TEXT,
            session_token TEXT,
            parade_type TEXT DEFAULT 'Parade',
            started_by TEXT DEFAULT 'ANO',
            started_at TEXT,
            closed INTEGER DEFAULT 0
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS notices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message TEXT,
            date TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS enquiries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            reg_no TEXT,
            message TEXT,
            date TEXT,
            status TEXT DEFAULT 'Unread'
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cadet_email TEXT,
            item_name TEXT,
            issue_date TEXT,
            return_date TEXT,
            status TEXT DEFAULT 'Issued'
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS awards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cadet_email TEXT,
            award_name TEXT,
            awarded_on TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_db()

class NCCRequestHandler(http.server.SimpleHTTPRequestHandler):
    def _send_json(self, data, code=200):
        self.send_response(code)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))

    def do_POST(self):
        try:
            parsed_path = urllib.parse.urlparse(self.path)
            content_length = int(self.headers.get('Content-Length', 0))
            post_raw = self.rfile.read(content_length).decode('utf-8')
            try: data = json.loads(post_raw)
            except: data = {}

            if parsed_path.path == '/api/register':
                conn = sqlite3.connect(DB_FILE); c = conn.cursor()
                date_str = datetime.now().strftime("%Y-%m-%d %H:%M")
                try:
                    c.execute('INSERT INTO applications (name, reg_no, email, wing, status, date) VALUES (?, ?, ?, ?, ?, ?)',
                              (data.get('name', ''), data.get('reg_no', ''), data.get('email', ''), data.get('wing', ''), 'Pending', date_str))
                    conn.commit(); res = {"success": True, "message": "Application submitted."}
                except: res = {"success": False, "message": "Email already registered."}
                conn.close(); self._send_json(res)

            elif parsed_path.path == '/api/login':
                email, pwd = data.get('email', ''), data.get('password', '')
                if email == 'admin@ncc.in' and pwd == 'ncc123':
                     self._send_json({"success": True, "role": "admin"})
                     return
                conn = sqlite3.connect(DB_FILE); conn.row_factory = sqlite3.Row; c = conn.cursor()
                c.execute('SELECT * FROM applications WHERE email = ?', (email,))
                u = c.fetchone(); conn.close()
                if u: self._send_json({"success": True, "role": "cadet", "data": dict(u)})
                else: self._send_json({"success": False, "message": "Invalid Login"}, 401)

            elif parsed_path.path == '/api/leave':
                conn = sqlite3.connect(DB_FILE); c = conn.cursor()
                c.execute('''INSERT INTO leave_requests (cadet_name, cadet_email, reg_no, leave_type, from_date, to_date, reason, submitted_on) 
                             VALUES (?,?,?,?,?,?,?,?)''',
                          (data.get('cadet_name'), data.get('cadet_email'), data.get('reg_no'), data.get('leave_type'), 
                           data.get('from_date'), data.get('to_date'), data.get('reason'), datetime.now().strftime("%Y-%m-%d")))
                conn.commit(); conn.close(); self._send_json({"success": True})

            elif parsed_path.path == '/api/admin/leave/action':
                conn = sqlite3.connect(DB_FILE); c = conn.cursor()
                lid = data.get('leave_id')
                c.execute('UPDATE leave_requests SET status=?, remarks=? WHERE id=?', (data.get('status'), data.get('remarks',''), lid))
                conn.commit(); conn.close(); self._send_json({"success": True, "message": f"Leave application {data.get('status')}."})

            elif parsed_path.path == '/api/admin/enroll/approve':
                conn = sqlite3.connect(DB_FILE); c = conn.cursor()
                email = data.get('email')
                c.execute('UPDATE applications SET status=? WHERE email=?', ('Active', email))
                conn.commit(); conn.close(); self._send_json({"success": True})

            elif parsed_path.path == '/api/admin/schedule/post':
                conn = sqlite3.connect(DB_FILE); c = conn.cursor()
                c.execute('INSERT INTO schedules (title, date, time, location) VALUES (?,?,?,?)', (data.get('title'), data.get('date'), data.get('time'), data.get('location')))
                conn.commit(); conn.close(); self._send_json({"success": True})

            elif parsed_path.path == '/api/admin/activity/post':
                conn = sqlite3.connect(DB_FILE); c = conn.cursor()
                c.execute('INSERT INTO activities (title, description, date) VALUES (?,?,?)', (data.get('title'), data.get('description'), data.get('date')))
                conn.commit(); conn.close(); self._send_json({"success": True})

            elif parsed_path.path == '/api/admin/gallery/post':
                conn = sqlite3.connect(DB_FILE); c = conn.cursor()
                c.execute('INSERT INTO gallery (url, caption, date) VALUES (?,?,?)', (data.get('url'), data.get('caption'), data.get('date')))
                conn.commit(); conn.close(); self._send_json({"success": True})

            elif parsed_path.path == '/api/enquiry':
                conn = sqlite3.connect(DB_FILE); c = conn.cursor()
                c.execute('INSERT INTO enquiries (name, email, reg_no, message, date) VALUES (?,?,?,?,?)', 
                          (data.get('name'), data.get('email'), data.get('reg_no'), data.get('message'), datetime.now().strftime("%Y-%m-%d %H:%M")))
                conn.commit(); conn.close(); self._send_json({"success": True, "message": "Enquiry sent to HQ."})

            elif parsed_path.path == '/api/admin/enquiry/action':
                conn = sqlite3.connect(DB_FILE); c = conn.cursor()
                eid = data.get('id'); c.execute('UPDATE enquiries SET status=? WHERE id=?', (data.get('status'), eid))
                conn.commit(); conn.close(); self._send_json({"success": True})

            elif parsed_path.path == '/api/admin/inventory/issue':
                conn = sqlite3.connect(DB_FILE); c = conn.cursor()
                c.execute('INSERT INTO inventory (cadet_email, item_name, issue_date) VALUES (?,?,?)', (data.get('email'), data.get('item'), datetime.now().strftime("%Y-%m-%d")))
                conn.commit(); conn.close(); self._send_json({"success": True})

            elif parsed_path.path == '/api/admin/award/issue':
                conn = sqlite3.connect(DB_FILE); c = conn.cursor()
                c.execute('INSERT INTO awards (cadet_email, award_name, awarded_on) VALUES (?,?,?)', (data.get('email'), data.get('award'), datetime.now().strftime("%Y-%m-%d")))
                conn.commit(); conn.close(); self._send_json({"success": True})

            elif parsed_path.path == '/api/admin/cadet/update':
                conn = sqlite3.connect(DB_FILE); c = conn.cursor()
                c.execute('''UPDATE applications SET name=?, reg_no=?, wing=?, status=?, drill_marks=?, camp_count=?, cert_count=?, rank=? WHERE email=?''',
                          (data.get('name'), data.get('reg_no'), data.get('wing'), data.get('status'), data.get('drill_marks'), data.get('camp_count'), data.get('cert_count'), data.get('rank'), data.get('email')))
                conn.commit(); conn.close(); self._send_json({"success": True})

            elif parsed_path.path == '/api/forgot-details':
                email = data.get('email', '')
                conn = sqlite3.connect(DB_FILE); conn.row_factory = sqlite3.Row; c = conn.cursor()
                c.execute('SELECT name, reg_no, email, wing, rank FROM applications WHERE email = ?', (email,))
                u = c.fetchone(); conn.close()
                if u: self._send_json({"success": True, "data": dict(u)})
                else: self._send_json({"success": False, "message": "Email not found."}, 404)

            elif parsed_path.path == '/api/admin/notice':
                conn = sqlite3.connect(DB_FILE); c = conn.cursor()
                c.execute('INSERT INTO notices (message, date) VALUES (?, ?)', (data.get('message'), datetime.now().strftime("%H:%M")))
                conn.commit(); conn.close(); self._send_json({"success": True})

            elif parsed_path.path == '/api/attendance/session/start':
                now = datetime.now(); today = now.strftime("%Y-%m-%d")
                conn = sqlite3.connect(DB_FILE); c = conn.cursor()
                c.execute('SELECT COUNT(*) FROM att_sessions WHERE closed=0')
                if c.fetchone()[0] > 0:
                     conn.close(); self._send_json({"success": False, "message": "Battalion Error: An active session is already ongoing in the HQ Database. Close the existing session before initializing a new one."}, 400)
                     return
                token = secrets.token_hex(8).upper(); ptype = data.get('parade_type', 'Parade')
                c.execute('INSERT INTO att_sessions (session_date, session_token, parade_type, started_at) VALUES (?, ?, ?, ?)', (today, token, ptype, now.strftime("%H:%M:%S")))
                sid = c.lastrowid
                conn.commit(); conn.close(); self._send_json({"success": True, "session_token": token, "session_id": sid, "message": "Battalion Fall-In Initialized."})

            elif parsed_path.path == '/api/attendance/qr-scan':
                parts = str(data.get('qr_data')).split('|')
                if len(parts) < 5: self._send_json({"success": False}, 400); return
                reg, email, token = parts[1], parts[2], parts[4]; today = datetime.now().strftime("%Y-%m-%d")
                conn = sqlite3.connect(DB_FILE); conn.row_factory = sqlite3.Row; c = conn.cursor()
                c.execute('SELECT id, session_token FROM att_sessions WHERE closed=0')
                s = c.fetchone()
                if s and s['session_token'] == token:
                    sid = s['id']
                    c.execute('SELECT name FROM applications WHERE reg_no=?', (reg,)); u = c.fetchone()
                    c.execute('INSERT OR REPLACE INTO attendance (cadet_email, cadet_name, reg_no, parade_date, status, session_id) VALUES (?,?,?,?,?,?)', (email, (u['name'] if u else 'Cadet'), reg, today, 'Present', sid))
                    conn.commit(); self._send_json({"success": True, "cadet_name": (u['name'] if u else 'Cadet')})
                else: self._send_json({"success": False, "message": "Invalid or expired Fall-In token."}, 403)
                conn.close()

            elif parsed_path.path == '/api/attendance/session/close':
                conn = sqlite3.connect(DB_FILE); c = conn.cursor()
                c.execute('SELECT id, session_date FROM att_sessions WHERE closed=0 ORDER BY id DESC LIMIT 1')
                row_s = c.fetchone()
                if row_s:
                    sid, sess_date = row_s[0], row_s[1]
                    # GLOBAL SHUTDOWN: Close all active sessions to prevent hanging states
                    c.execute('UPDATE att_sessions SET closed=1 WHERE closed=0')
                    c.execute('''
                        INSERT INTO attendance (cadet_email, cadet_name, reg_no, parade_date, status, session_id)
                        SELECT email, name, reg_no, ?, 'Absent', ? FROM applications
                        WHERE email NOT IN (SELECT cadet_email FROM attendance WHERE session_id = ?)
                    ''', (sess_date, sid, sid))
                    dismissed = c.rowcount
                    conn.commit(); conn.close()
                    self._send_json({"success": True, "message": f"Fall-In Closed. Dismissed {dismissed} cadets."})
                else:
                    conn.close(); self._send_json({"success": False, "message": "No active session found in the battalion registry."}, 400)
            else:
                self.send_error(404, "Not Found")
        except Exception as e:
            print(f"POST Error: {e}")
            try: self._send_json({"success": False, "error": str(e)}, 500)
            except: pass

    def do_GET(self):
        try:
            parsed_path = urllib.parse.urlparse(self.path)
            if parsed_path.path == '/api/admin/data':
                conn = sqlite3.connect(DB_FILE); conn.row_factory = sqlite3.Row; c = conn.cursor()
                c.execute('SELECT * FROM applications ORDER BY id DESC'); apps = [dict(r) for r in c.fetchall()]
                c.execute('SELECT * FROM leave_requests ORDER BY id DESC'); lvs = [dict(r) for r in c.fetchall()]
                conn.close(); self._send_json({"applications": apps, "leaves": lvs})
            elif parsed_path.path == '/api/notices':
                conn = sqlite3.connect(DB_FILE); conn.row_factory = sqlite3.Row; c = conn.cursor()
                c.execute('SELECT * FROM notices ORDER BY id DESC'); data = [dict(r) for r in c.fetchall()]; conn.close(); self._send_json(data)
            elif parsed_path.path == '/api/cadet/enquiries':
                params = urllib.parse.parse_qs(parsed_path.query); email = params.get('email', [''])[0]
                conn = sqlite3.connect(DB_FILE); conn.row_factory = sqlite3.Row; c = conn.cursor()
                c.execute('SELECT * FROM enquiries WHERE email = ? ORDER BY id DESC', (email,)); data = [dict(r) for r in c.fetchall()]; conn.close(); self._send_json(data)
            elif parsed_path.path == '/api/admin/enquiries':
                conn = sqlite3.connect(DB_FILE); conn.row_factory = sqlite3.Row; c = conn.cursor()
                c.execute('SELECT * FROM enquiries ORDER BY id DESC'); data = [dict(r) for r in c.fetchall()]; conn.close(); self._send_json(data)
            elif parsed_path.path == '/api/attendance/session':
                now = datetime.now(); today = now.strftime("%Y-%m-%d"); is_allowed = now.weekday() in [4, 5]
                conn = sqlite3.connect(DB_FILE); conn.row_factory = sqlite3.Row; c = conn.cursor()
                c.execute('SELECT * FROM att_sessions WHERE closed=0')
                s = c.fetchone(); conn.close()
                if s: self._send_json({"active": True, "session_id": s['id'], "session_token": s['session_token'], "parade_type": s['parade_type'], "is_allowed_day": is_allowed})
                else: self._send_json({"active": False, "is_allowed_day": is_allowed})
            elif parsed_path.path == '/api/attendance':
                q = urllib.parse.parse_qs(parsed_path.query); email = q.get('email', [''])[0]
                conn = sqlite3.connect(DB_FILE); conn.row_factory = sqlite3.Row; c = conn.cursor()
                c.execute('SELECT * FROM attendance WHERE cadet_email=? ORDER BY parade_date DESC', (email,))
                rs = [dict(r) for r in c.fetchall()]; total = len(rs); present = sum(1 for r in rs if r['status'] == 'Present')
                pct = round((present / total) * 100) if total > 0 else 0
                conn.close(); self._send_json({"records": rs, "percentage": pct, "total": total, "present": present})
            elif parsed_path.path == '/api/schedules':
                conn = sqlite3.connect(DB_FILE); conn.row_factory = sqlite3.Row; c = conn.cursor()
                c.execute('SELECT * FROM schedules ORDER BY date DESC'); ss = [dict(r) for r in c.fetchall()]; conn.close(); self._send_json({"schedules": ss})
            elif parsed_path.path == '/api/activities':
                conn = sqlite3.connect(DB_FILE); conn.row_factory = sqlite3.Row; c = conn.cursor()
                c.execute('SELECT * FROM activities ORDER BY date DESC'); acs = [dict(r) for r in c.fetchall()]; conn.close(); self._send_json({"activities": acs})
            elif parsed_path.path == '/api/gallery':
                conn = sqlite3.connect(DB_FILE); conn.row_factory = sqlite3.Row; c = conn.cursor()
                c.execute('SELECT * FROM gallery ORDER BY id DESC'); gs = [dict(r) for r in c.fetchall()]; conn.close(); self._send_json({"gallery": gs})
            elif parsed_path.path == '/api/admin/intel/attendance':
                conn = sqlite3.connect(DB_FILE); conn.row_factory = sqlite3.Row; c = conn.cursor()
                c.execute('SELECT parade_date, COUNT(*) as count FROM attendance WHERE status="Present" GROUP BY parade_date ORDER BY parade_date DESC LIMIT 7')
                rs = [dict(r) for r in c.fetchall()]; conn.close(); self._send_json({"trends": rs})
            elif parsed_path.path == '/api/admin/inventory/data':
                conn = sqlite3.connect(DB_FILE); conn.row_factory = sqlite3.Row; c = conn.cursor()
                c.execute('SELECT count(*) as total, item_name FROM inventory GROUP BY item_name'); stats = [dict(r) for r in c.fetchall()]
                c.execute('SELECT applications.name, inventory.* FROM inventory JOIN applications ON inventory.cadet_email = applications.email'); items = [dict(r) for r in c.fetchall()]
                conn.close(); self._send_json({"stats": stats, "items": items})
            elif parsed_path.path == '/api/awards':
                q = urllib.parse.parse_qs(parsed_path.query); email = q.get('email', [''])[0]
                conn = sqlite3.connect(DB_FILE); conn.row_factory = sqlite3.Row; c = conn.cursor()
                c.execute('SELECT * FROM awards WHERE cadet_email=? ORDER BY awarded_on DESC', (email,))
                as_ = [dict(r) for r in c.fetchall()]; conn.close(); self._send_json({"awards": as_})
            else:
                super().do_GET()
        except Exception as e:
            print(f"GET Error: {e}")
            try: self.send_error(500, str(e))
            except: pass

class MyServer(socketserver.TCPServer):
    allow_reuse_address = True

if __name__ == "__main__":
    init_db()
    with MyServer(("", PORT), NCCRequestHandler) as httpd:
        print(f"Battalion Command Hub LIVE on port {PORT}")
        try: httpd.serve_forever()
        except KeyboardInterrupt: pass
        finally: httpd.server_close()
