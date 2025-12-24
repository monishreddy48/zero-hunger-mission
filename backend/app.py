# app.py — UPDATED for Option A (store ID file as Base64, added fields & validations)
from flask import Flask, request, jsonify
from flask_cors import CORS
from db import get_db_connection
import base64
import re

app = Flask(__name__)
CORS(app)

EMAIL_RE = re.compile(r"^[^@]+@[^@]+\.[^@]+$")

def json_error(msg, code=400):
    return jsonify({"error": msg}), code

# -------------------- HELPERS --------------------
def email_valid(email):
    return bool(email and EMAIL_RE.match(email))

def user_by_email(cursor, email):
    cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
    return cursor.fetchone()

# -------------------- USER REGISTER --------------------
@app.route('/register', methods=['POST'])
def register():
    data = request.get_json() or {}
    name = (data.get('name') or '').strip()
    email = (data.get('email') or '').strip().lower()
    password = data.get('password') or ''
    role = data.get('role', 'donor')
    # Optional extra fields
    experience = data.get('experience')  # NGO only
    area = data.get('area')              # NGO or donor address
    idfile_b64 = data.get('idfile_b64')  # base64 string of uploaded ID (optional)

    if not name or not email or not password:
        return json_error("name, email and password are required", 400)
    if not email_valid(email):
        return json_error("invalid email format", 400)

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        # check duplicate
        if user_by_email(cursor, email):
            cursor.close(); conn.close()
            return json_error("Email already registered", 409)

        # Insert into users. Add extra columns if role == ngo or area provided.
        cursor.execute("""
            INSERT INTO users (name, email, password, role, experience, area, idfile_b64, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            name, email, password, role,
            experience if role == 'ngo' else None,
            area if role != 'admin' else None,
            idfile_b64 if idfile_b64 else None,
            'pending' if role == 'ngo' else 'approved' if role == 'donor' else 'approved'
        ))
        conn.commit()

        # Return created user (minimal)
        cursor.execute("SELECT id, name, email, role, status, experience, area FROM users WHERE email=%s", (email,))
        new_user = cursor.fetchone()
        cursor.close(); conn.close()
        return jsonify({"message": "User registered successfully!", "user": new_user})
    except Exception as e:
        cursor.close(); conn.close()
        return json_error(str(e), 500)

# -------------------- USER LOGIN --------------------
@app.route('/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    email = (data.get('email') or '').strip().lower()
    password = data.get('password') or ''

    if not email or not password:
        return json_error("email and password required", 400)

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id, name, email, role, status, experience, area FROM users WHERE email=%s AND password=%s", (email, password))
        user = cursor.fetchone()
        cursor.close(); conn.close()
        if user:
            return jsonify({"message": "Login successful", "user": user})
        return json_error("Invalid email or password", 401)
        if user['status'] == 'blocked':
            return jsonify({"error": "Your account has been blocked by admin"}), 403

    except Exception as e:
        cursor.close(); conn.close()
        return json_error(str(e), 500)
# -------------------- ADMIN LOGIN --------------------
@app.route('/admin_login', methods=['POST'])
def admin_login():
    data = request.get_json() or {}
    email = (data.get('email') or '').strip().lower()
    password = data.get('password') or ''

    if not email or not password:
        return json_error("email and password required", 400)

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id, name, email FROM admins WHERE email=%s AND password=%s", (email, password))
        admin = cursor.fetchone()
        cursor.close(); conn.close()
        if admin:
            return jsonify({"message": "Login successful", "user": admin})
        return json_error("Invalid email or password", 401)
    except Exception as e:
        cursor.close(); conn.close()
        return json_error(str(e), 500)

# -------------------- GET PENDING NGOS --------------------
@app.route('/pending_ngos', methods=['GET'])
def get_pending_ngos():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, name, email, experience, area, created_at FROM users WHERE role='ngo' AND status='pending' ORDER BY created_at DESC")
    ngos = cursor.fetchall()
    cursor.close(); conn.close()
    return jsonify({"ngos": ngos})

# -------------------- GET APPROVED NGOS --------------------
@app.route('/approved_ngos', methods=['GET'])
def approved_ngos():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, name, email, experience, area, created_at FROM users WHERE role='ngo' AND status='approved' ORDER BY created_at DESC")
    ngos = cursor.fetchall()
    cursor.close(); conn.close()
    return jsonify({"ngos": ngos})

# -------------------- GET ALL DONATIONS (admin view) --------------------
@app.route('/all_donations', methods=['GET'])
def all_donations():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT d.*, u.name as donor_name FROM donations d LEFT JOIN users u ON d.donor_id = u.id ORDER BY d.created_at DESC")
    donations = cursor.fetchall()
    cursor.close(); conn.close()
    return jsonify({"donations": donations})

# -------------------- GET DONATIONS (for NGO: available ones) --------------------
@app.route('/donations', methods=['GET'])
def get_donations():
    # Optional query param: area (e.g., ?area=MG Road)
    area = request.args.get('area')
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    # select donations where there is no non-rejected request (requested/approved/proof_submitted/completed)
    if area:
        query = """
            SELECT d.*, u.name as donor_name
            FROM donations d
            LEFT JOIN users u ON d.donor_id = u.id
            WHERE d.id NOT IN (SELECT donation_id FROM requests WHERE status != 'rejected')
              AND d.address LIKE %s
            ORDER BY d.created_at DESC
        """
        cursor.execute(query, (f"%{area}%",))
    else:
        query = """
            SELECT d.*, u.name as donor_name
            FROM donations d
            LEFT JOIN users u ON d.donor_id = u.id
            WHERE d.id NOT IN (SELECT donation_id FROM requests WHERE status != 'rejected')
            ORDER BY d.created_at DESC
        """
        cursor.execute(query)
    donations = cursor.fetchall()
    cursor.close(); conn.close()
    return jsonify({"donations": donations})

# -------------------- GET DONOR'S DONATIONS --------------------
@app.route('/my_donations/<int:donor_id>', methods=['GET'])
def my_donations(donor_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM donations WHERE donor_id=%s ORDER BY created_at DESC", (donor_id,))
    donations = cursor.fetchall()
    cursor.close(); conn.close()
    return jsonify({"donations": donations})

# -------------------- DONOR ADD DONATION --------------------
@app.route('/donate', methods=['POST'])
def donate():
    data = request.get_json() or {}
    donor_id = data.get('donor_id')
    food = data.get('food')
    quantity = data.get('quantity')
    address = data.get('address')

    if not donor_id or not food or not quantity or not address:
        return json_error("donor_id, food, quantity, address required", 400)

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        # verify donor exists
        cursor.execute("SELECT id FROM users WHERE id=%s AND role='donor'", (donor_id,))
        d = cursor.fetchone()
        if not d:
            cursor.close(); conn.close()
            return json_error("Donor not found", 404)

        cursor.execute(
            "INSERT INTO donations (donor_id, food, quantity, address) VALUES (%s, %s, %s, %s)",
            (donor_id, food, quantity, address)
        )
        conn.commit()
        cursor.close(); conn.close()
        return jsonify({"message": "Donation added successfully!"})
    except Exception as e:
        cursor.close(); conn.close()
        return json_error(str(e), 500)

# -------------------- NGO REQUEST DONATION --------------------
@app.route('/request', methods=['POST'])
def ngo_request():
    data = request.get_json() or {}
    ngo_id = data.get('ngo_id')
    donation_id = data.get('donation_id')

    if not ngo_id or not donation_id:
        return json_error("ngo_id and donation_id required", 400)

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        # verify NGO exists and is approved
        cursor.execute("SELECT id, status, area FROM users WHERE id=%s AND role='ngo'", (ngo_id,))
        ngo = cursor.fetchone()
        if not ngo:
            cursor.close(); conn.close()
            return json_error("NGO not found", 404)
        if ngo['status'] != 'approved':
            cursor.close(); conn.close()
            return json_error("NGO is not approved", 403)

        # verify donation exists and isn't already requested (non-rejected)
        cursor.execute("SELECT id, donor_id, address FROM donations WHERE id=%s", (donation_id,))
        donation = cursor.fetchone()
        if not donation:
            cursor.close(); conn.close()
            return json_error("Donation not found", 404)

        cursor.execute("SELECT id FROM requests WHERE donation_id=%s AND ngo_id=%s AND status != 'rejected'", (donation_id, ngo_id))
        existing = cursor.fetchone()
        if existing:
            cursor.close(); conn.close()
            return json_error("You have already requested this donation", 409)

        # create request
        cursor.execute("INSERT INTO requests (ngo_id, donation_id, status) VALUES (%s, %s, %s)", (ngo_id, donation_id, 'requested'))
        conn.commit()
        cursor.close(); conn.close()
        return jsonify({"message": "Request created successfully!"})
    except Exception as e:
        cursor.close(); conn.close()
        return json_error(str(e), 500)

# -------------------- GET NGO REQUESTS (admin view) --------------------
@app.route('/ngo_requests', methods=['GET'])
def ngo_requests():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT r.id, r.ngo_id, r.donation_id, r.status, r.proof_medium, r.proof_data, r.created_at,
               u.name as ngo_name, u.email as ngo_email, u.area as ngo_area,
               d.food as donation_food, d.quantity as donation_quantity, d.address as donation_address,
               du.name as donor_name, du.email as donor_email
        FROM requests r
        LEFT JOIN users u ON r.ngo_id = u.id
        LEFT JOIN donations d ON r.donation_id = d.id
        LEFT JOIN users du ON d.donor_id = du.id
        ORDER BY r.created_at DESC
    """)
    rows = cursor.fetchall()
    cursor.close(); conn.close()
    return jsonify({"requests": rows})

# -------------------- COMPLAINT --------------------
@app.route('/complaint', methods=['POST'])
def complaint():
    data = request.get_json() or {}
    user_id = data.get('user_id')
    target_email = (data.get('target_email') or '').strip().lower()
    type_ = data.get('type')
    text = data.get('text')

    if not target_email or not text:
        return json_error("target_email and text required", 400)

    if not email_valid(target_email):
        return json_error("invalid target email", 400)

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        # optional: ensure target exists (donor or ngo)
        cursor.execute("INSERT INTO complaints (user_id, target_email, type, text) VALUES (%s, %s, %s, %s)",
                       (user_id, target_email, type_, text))
        conn.commit()
        cursor.close(); conn.close()
        return jsonify({"message": "Complaint submitted successfully!"})
    except Exception as e:
        cursor.close(); conn.close()
        return json_error(str(e), 500)

# -------------------- GET COMPLAINTS --------------------
@app.route('/complaints', methods=['GET'])
def get_complaints():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT c.*, u.name as reporter_name FROM complaints c LEFT JOIN users u ON c.user_id = u.id ORDER BY c.created_at DESC")
    complaints = cursor.fetchall()
    cursor.close(); conn.close()
    return jsonify({"complaints": complaints})

# -------------------- BLOCKED USERS --------------------
@app.route('/blocked_users', methods=['GET'])
def blocked_users():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, name, email, role FROM users WHERE status='blocked'")
    users = cursor.fetchall()
    cursor.close(); conn.close()
    return jsonify({"users": users})

# -------------------- UPDATE USER STATUS (Admin approve/reject NGO) --------------------
@app.route('/update_user_status', methods=['POST'])
def update_user_status():
    data = request.get_json() or {}
    user_id = data.get('user_id')
    status = data.get('status')
    if not user_id or status not in ('approved', 'rejected', 'blocked', 'pending'):
        return json_error("invalid parameters", 400)

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE users SET status=%s WHERE id=%s", (status, user_id))
        conn.commit()
        cursor.close(); conn.close()
        return jsonify({"message": "User status updated"})
    except Exception as e:
        cursor.close(); conn.close()
        return json_error(str(e), 500)

# -------------------- UPDATE REQUEST STATUS (admin) --------------------
@app.route('/update_request_status', methods=['POST'])
def update_request_status():
    data = request.get_json() or {}
    request_id = data.get('request_id')
    status = data.get('status')
    if not request_id or status not in ('approved', 'rejected', 'proof_submitted', 'completed'):
        return json_error("invalid parameters", 400)

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE requests SET status=%s WHERE id=%s", (status, request_id))
        conn.commit()
        cursor.close(); conn.close()
        return jsonify({"message": "Request status updated successfully"})
    except Exception as e:
        cursor.close(); conn.close()
        return json_error(str(e), 500)

# -------------------- SUBMIT PROOF --------------------
@app.route('/submit_proof', methods=['POST'])
def submit_proof():
    data = request.get_json() or {}
    request_id = data.get("request_id")
    proof_medium = data.get("proof_medium")
    proof_data = data.get("proof_data")  # expected base64 or text link

    if not request_id or not proof_medium or not proof_data:
        return json_error("request_id, proof_medium and proof_data required", 400)

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE requests SET proof_medium=%s, proof_data=%s, status='proof_submitted' WHERE id=%s",
            (proof_medium, proof_data, request_id)
        )
        conn.commit()
        cursor.close(); conn.close()
        return jsonify({"message": "Proof submitted successfully"})
    except Exception as e:
        cursor.close(); conn.close()
        return json_error(str(e), 500)

# ------------Block for complaints --------------
@app.route('/admin/block_user', methods=['POST'])
def block_user():
    data = request.json
    email = data.get('email')

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE users SET status='blocked' WHERE email=%s",
        (email,)
    )

    cursor.execute(
        "UPDATE complaints SET action='blocked' WHERE target_email=%s",
        (email,)
    )

    conn.commit()
    cursor.close()
    conn.close()

    return jsonify({"message": "User blocked successfully"})

#------------Ignore the Complaint ----------------
@app.route('/admin/ignore_complaint', methods=['POST'])
def ignore_complaint():
    data = request.json
    complaint_id = data.get('complaint_id')

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE complaints SET action='ignored' WHERE id=%s",
        (complaint_id,)
    )

    conn.commit()
    cursor.close()
    conn.close()

    return jsonify({"message": "Complaint ignored"})

# -------------------- RUN SERVER --------------------
if __name__ == "__main__":
    app.run(debug=True)