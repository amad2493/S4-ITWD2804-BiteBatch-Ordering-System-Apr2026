from flask import Flask, render_template, jsonify, request
import random
import pyodbc

app = Flask(__name__)

# --- DATABASE CONNECTION ---
def get_db_connection():
    # Ensure SERVER matches your SSMS instance name (e.g., localhost\\SQLExpress)
    conn_str = ('DRIVER={SQL Server};SERVER=localhost\\SQLExpress;DATABASE=BiteBatchDB;Trusted_Connection=yes;')
    return pyodbc.connect(conn_str)

@app.route('/')
def home():
    return render_template('index.html')

# --- AUTHENTICATION ---
@app.route('/auth/login', methods=['POST'])
def login():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    # Verifies user and retrieves their unique ID for session tracking
    cursor.execute("SELECT UserID, FullName, UserRole FROM Users WHERE Email = ? AND Password = ?", 
                   (data['email'], data['password']))
    user = cursor.fetchone()
    conn.close()
    if user:
        return jsonify({"status": "success", "user_id": user[0], "name": user[1], "role": user[2]})
    return jsonify({"status": "error"})

@app.route('/auth/register', methods=['POST'])
def register():
    data = request.json
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO Users (FullName, Email, Password, UserRole) VALUES (?, ?, ?, 'Student')", 
                       (data['name'], data['email'], data['password']))
        conn.commit()
        conn.close()
        return jsonify({"status": "success"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

# --- ROOM MANAGEMENT ---
@app.route('/api/create_room', methods=['POST'])
def create_room():
    room_code = str(random.randint(100000, 999999))
    conn = get_db_connection()
    cursor = conn.cursor()
    # Links the room to the creator's UserID
    cursor.execute("INSERT INTO Sessions (RoomCode, HostID, SessionStatus) VALUES (?, ?, 'Active')", 
                   (room_code, request.json['user_id']))
    conn.commit()
    conn.close()
    return jsonify({"room_code": room_code})

@app.route('/api/join_room', methods=['POST'])
def join_room():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT RoomCode FROM Sessions WHERE RoomCode = ? AND SessionStatus = 'Active'", 
                   (request.json['room_code'],))
    room = cursor.fetchone()
    conn.close()
    if room:
        return jsonify({"status": "success"})
    return jsonify({"status": "error", "message": "Room not found or session ended."})

@app.route('/api/my_active_rooms', methods=['POST'])
def my_active_rooms():
    uid = request.json.get('user_id')
    conn = get_db_connection()
    cursor = conn.cursor()
    # Retrieves all active rooms where the user is either the host or has placed an order
    cursor.execute("""
        SELECT DISTINCT s.RoomCode FROM Sessions s 
        LEFT JOIN OrderItems o ON s.RoomCode = o.RoomCode 
        WHERE (s.HostID = ? OR o.UserID = ?) AND s.SessionStatus = 'Active'
    """, (uid, uid))
    rooms = [r[0] for r in cursor.fetchall()]
    conn.close()
    return jsonify(rooms)

@app.route('/api/delete_session', methods=['POST'])
def delete_session():
    conn = get_db_connection()
    cursor = conn.cursor()
    # Performs a "Soft Delete" by updating the status to Completed
    cursor.execute("UPDATE Sessions SET SessionStatus = 'Completed' WHERE RoomCode = ? AND HostID = ?", 
                   (request.json['room_code'], request.json['user_id']))
    conn.commit()
    conn.close()
    return jsonify({"status": "success"})

# --- MENU & ORDERING LOGIC ---
@app.route('/api/menu', methods=['GET'])
def get_menu():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT ItemID, ItemName, Price FROM Menu WHERE IsAvailable = 1")
    menu = [{"id": r[0], "name": r[1], "price": float(r[2])} for r in cursor.fetchall()]
    conn.close()
    return jsonify(menu)

@app.route('/api/add_order', methods=['POST'])
def add_order():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO OrderItems (RoomCode, UserID, ItemID, PriceAtOrder, Quantity, PaymentStatus) VALUES (?, ?, ?, ?, ?, 'Unpaid')", 
                   (data['room_code'], data['user_id'], data['item_id'], data['price'], data['quantity']))
    conn.commit()
    conn.close()
    return jsonify({"status": "success"})

@app.route('/api/delete_order', methods=['POST'])
def delete_order():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM OrderItems WHERE RoomCode = ? AND UserID = ? AND ItemID = ?", 
                   (data['room_code'], data['user_id'], data['item_id']))
    conn.commit()
    conn.close()
    return jsonify({"status": "success"})

@app.route('/api/mark_paid', methods=['POST'])
def mark_paid():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    # Updates the PaymentStatus for this user in this specific room
    cursor.execute("UPDATE OrderItems SET PaymentStatus = 'Paid' WHERE RoomCode = ? AND UserID = ?", 
                   (data['room_code'], data['user_id']))
    conn.commit()
    conn.close()
    return jsonify({"status": "success"})

@app.route('/api/room_data/<room_code>')
def room_data(room_code):
    conn = get_db_connection()
    cursor = conn.cursor()
    # 1. Fetch Host Name
    cursor.execute("SELECT u.FullName FROM Sessions s JOIN Users u ON s.HostID = u.UserID WHERE s.RoomCode = ?", (room_code,))
    host_name = cursor.fetchone()[0]
    
    # 2. Fetch Group Orders with JOINs for Names and Payment Status
    cursor.execute("""
        SELECT u.FullName, m.ItemName, SUM(o.Quantity), o.PriceAtOrder, o.UserID, o.ItemID, o.PaymentStatus
        FROM OrderItems o 
        JOIN Users u ON o.UserID = u.UserID 
        JOIN Menu m ON o.ItemID = m.ItemID
        WHERE o.RoomCode = ? 
        GROUP BY u.FullName, m.ItemName, o.PriceAtOrder, o.UserID, o.ItemID, o.PaymentStatus
    """, (room_code,))
    rows = cursor.fetchall()
    conn.close()
    
    orders = [{"student": r[0], "item": r[1], "qty": int(r[2]), "subtotal": float(r[3])*int(r[2]), 
               "uid": r[4], "iid": r[5], "status": r[6]} for r in rows]
    
    subtotal = sum(o['subtotal'] for o in orders)
    
    return jsonify({
        "orders": orders, 
        "grand_total": subtotal, 
        "sst": subtotal * 1.06, 
        "host_name": host_name
    })

if __name__ == '__main__':
    app.run(debug=True)