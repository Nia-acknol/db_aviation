"""
A single-file Flask web application that creates/uses the provided SQLite schema (aviation.db)
and exposes a simple web UI + JSON API to run the example queries you gave.

How to run:
1. Install dependencies: pip install flask
2. Run: python aviation_web_app_app.py
3. Open http://127.0.0.1:5000 in your browser

This file will create aviation.db if it doesn't exist and seed it with sample data.
"""
from flask import Flask, g, jsonify, request, render_template_string
import sqlite3
import os

DATABASE = 'aviation.db'

app = Flask(__name__)

# ----------------------
# Database helpers
# ----------------------
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    # If the DB file already exists we still run the schema with IF NOT EXISTS
    schema_sql = r"""
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS airports (
    airport_id INTEGER PRIMARY KEY AUTOINCREMENT,
    code_iata TEXT UNIQUE,
    code_icao TEXT UNIQUE,
    name TEXT NOT NULL,
    city TEXT,
    country TEXT,
    latitude REAL,
    longitude REAL,
    timezone TEXT
);

CREATE TABLE IF NOT EXISTS aircraft_types (
    aircraft_type_id INTEGER PRIMARY KEY AUTOINCREMENT,
    manufacturer TEXT,
    model TEXT NOT NULL,
    max_payload REAL,
    max_range REAL,
    seats_config TEXT,
    UNIQUE (manufacturer, model)
);

CREATE TABLE IF NOT EXISTS aircraft (
    aircraft_id INTEGER PRIMARY KEY AUTOINCREMENT,
    aircraft_type_id INTEGER NOT NULL,
    registration TEXT NOT NULL UNIQUE,
    serial_number TEXT,
    status TEXT DEFAULT 'active',
    base_airport_id INTEGER,
    delivery_date TEXT,
    owner TEXT,
    FOREIGN KEY (aircraft_type_id) REFERENCES aircraft_types(aircraft_type_id),
    FOREIGN KEY (base_airport_id) REFERENCES airports(airport_id)
);

CREATE TABLE IF NOT EXISTS suppliers (
    supplier_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    contact TEXT,
    phone TEXT,
    email TEXT,
    address TEXT,
    vat_no TEXT
);

CREATE TABLE IF NOT EXISTS customers (
    customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    type TEXT,
    contact TEXT,
    email TEXT,
    phone TEXT,
    billing_address TEXT,
    customer_code TEXT UNIQUE
);

CREATE TABLE IF NOT EXISTS parts (
    part_id INTEGER PRIMARY KEY AUTOINCREMENT,
    part_number TEXT NOT NULL UNIQUE,
    description TEXT,
    uom TEXT DEFAULT 'EA',
    min_stock REAL DEFAULT 0,
    lead_time_days INTEGER DEFAULT 0,
    cost REAL
);

CREATE TABLE IF NOT EXISTS parts_inventory (
    inventory_id INTEGER PRIMARY KEY AUTOINCREMENT,
    part_id INTEGER NOT NULL,
    location_airport_id INTEGER,
    quantity_on_hand REAL DEFAULT 0,
    quantity_on_order REAL DEFAULT 0,
    last_updated TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (part_id) REFERENCES parts(part_id),
    FOREIGN KEY (location_airport_id) REFERENCES airports(airport_id)
);

CREATE TABLE IF NOT EXISTS purchase_orders (
    po_id INTEGER PRIMARY KEY AUTOINCREMENT,
    supplier_id INTEGER NOT NULL,
    created_by_user_id INTEGER,
    po_number TEXT NOT NULL UNIQUE,
    date_ordered TEXT DEFAULT CURRENT_TIMESTAMP,
    status TEXT DEFAULT 'draft',
    total_amount REAL DEFAULT 0,
    FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id)
);

CREATE TABLE IF NOT EXISTS purchase_order_lines (
    po_line_id INTEGER PRIMARY KEY AUTOINCREMENT,
    po_id INTEGER NOT NULL,
    part_id INTEGER NOT NULL,
    qty REAL NOT NULL,
    unit_price REAL DEFAULT 0,
    FOREIGN KEY (po_id) REFERENCES purchase_orders(po_id),
    FOREIGN KEY (part_id) REFERENCES parts(part_id)
);

CREATE TABLE IF NOT EXISTS stock_movements (
    movement_id INTEGER PRIMARY KEY AUTOINCREMENT,
    part_id INTEGER NOT NULL,
    inventory_id INTEGER,
    movement_type TEXT NOT NULL,
    qty REAL NOT NULL,
    reference TEXT,
    related_table TEXT,
    related_id INTEGER,
    moved_at TEXT DEFAULT CURRENT_TIMESTAMP,
    moved_by_user_id INTEGER,
    FOREIGN KEY (part_id) REFERENCES parts(part_id),
    FOREIGN KEY (inventory_id) REFERENCES parts_inventory(inventory_id)
);

CREATE TABLE IF NOT EXISTS flights (
    flight_id INTEGER PRIMARY KEY AUTOINCREMENT,
    flight_number TEXT NOT NULL,
    aircraft_id INTEGER,
    from_airport_id INTEGER,
    to_airport_id INTEGER,
    scheduled_departure TEXT,
    scheduled_arrival TEXT,
    actual_departure TEXT,
    actual_arrival TEXT,
    status TEXT,
    FOREIGN KEY (aircraft_id) REFERENCES aircraft(aircraft_id),
    FOREIGN KEY (from_airport_id) REFERENCES airports(airport_id),
    FOREIGN KEY (to_airport_id) REFERENCES airports(airport_id)
);

CREATE TABLE IF NOT EXISTS employees (
    employee_id INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name TEXT,
    last_name TEXT,
    role TEXT,
    license_number TEXT,
    license_expiry TEXT,
    hire_date TEXT,
    base_airport_id INTEGER,
    FOREIGN KEY (base_airport_id) REFERENCES airports(airport_id)
);

CREATE TABLE IF NOT EXISTS crew_assignments (
    crew_assignment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    flight_id INTEGER NOT NULL,
    employee_id INTEGER NOT NULL,
    position TEXT,
    assigned_on TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (flight_id) REFERENCES flights(flight_id),
    FOREIGN KEY (employee_id) REFERENCES employees(employee_id)
);

CREATE TABLE IF NOT EXISTS training_records (
    cert_id INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id INTEGER NOT NULL,
    cert_type TEXT,
    issued_date TEXT,
    expiry_date TEXT,
    institution TEXT,
    FOREIGN KEY (employee_id) REFERENCES employees(employee_id)
);

CREATE TABLE IF NOT EXISTS maintenance_records (
    maintenance_id INTEGER PRIMARY KEY AUTOINCREMENT,
    aircraft_id INTEGER NOT NULL,
    performed_by_supplier_id INTEGER,
    performed_by_employee_id INTEGER,
    maintenance_date TEXT DEFAULT CURRENT_TIMESTAMP,
    work_order_no TEXT UNIQUE,
    description TEXT,
    hours REAL,
    cost REAL DEFAULT 0,
    next_due_hours REAL,
    approved_by TEXT,
    FOREIGN KEY (aircraft_id) REFERENCES aircraft(aircraft_id),
    FOREIGN KEY (performed_by_supplier_id) REFERENCES suppliers(supplier_id)
);

CREATE TABLE IF NOT EXISTS maintenance_parts_used (
    mpu_id INTEGER PRIMARY KEY AUTOINCREMENT,
    maintenance_id INTEGER NOT NULL,
    part_id INTEGER NOT NULL,
    inventory_id INTEGER,
    qty_used REAL NOT NULL,
    serial_number TEXT,
    FOREIGN KEY (maintenance_id) REFERENCES maintenance_records(maintenance_id),
    FOREIGN KEY (part_id) REFERENCES parts(part_id),
    FOREIGN KEY (inventory_id) REFERENCES parts_inventory(inventory_id)
);

CREATE TABLE IF NOT EXISTS contracts (
    contract_id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    created_by_user_id INTEGER,
    contract_number TEXT NOT NULL UNIQUE,
    start_date TEXT,
    end_date TEXT,
    service_type TEXT,
    amount REAL,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

CREATE TABLE IF NOT EXISTS invoices (
    invoice_id INTEGER PRIMARY KEY AUTOINCREMENT,
    contract_id INTEGER,
    customer_id INTEGER NOT NULL,
    invoice_number TEXT NOT NULL UNIQUE,
    date_issued TEXT DEFAULT CURRENT_TIMESTAMP,
    due_date TEXT,
    amount REAL NOT NULL,
    status TEXT DEFAULT 'unpaid',
    FOREIGN KEY (contract_id) REFERENCES contracts(contract_id),
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

CREATE TABLE IF NOT EXISTS payments (
    payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_id INTEGER NOT NULL,
    received_by_user_id INTEGER,
    payment_date TEXT DEFAULT CURRENT_TIMESTAMP,
    amount REAL NOT NULL,
    method TEXT,
    reference TEXT,
    FOREIGN KEY (invoice_id) REFERENCES invoices(invoice_id)
);

CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    full_name TEXT,
    email TEXT,
    is_active INTEGER DEFAULT 1,
    last_login TEXT
);

CREATE TABLE IF NOT EXISTS roles (
    role_id INTEGER PRIMARY KEY AUTOINCREMENT,
    role_name TEXT NOT NULL UNIQUE,
    description TEXT
);

CREATE TABLE IF NOT EXISTS user_roles (
    ur_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    role_id INTEGER NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (role_id) REFERENCES roles(role_id)
);

CREATE TABLE IF NOT EXISTS permissions (
    perm_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    module TEXT,
    description TEXT
);

CREATE TABLE IF NOT EXISTS role_permissions (
    rp_id INTEGER PRIMARY KEY AUTOINCREMENT,
    role_id INTEGER NOT NULL,
    perm_id INTEGER NOT NULL,
    FOREIGN KEY (role_id) REFERENCES roles(role_id),
    FOREIGN KEY (perm_id) REFERENCES permissions(perm_id)
);

CREATE TABLE IF NOT EXISTS audit_log (
    audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    action TEXT,
    table_name TEXT,
    record_id INTEGER,
    action_time TEXT DEFAULT CURRENT_TIMESTAMP,
    details TEXT,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);
"""

    seed_sql = r"""
INSERT OR IGNORE INTO roles (role_name, description) VALUES
('Admin','Full access'),
('Ops','Flight operations'),
('MX','Maintenance'),
('Finance','Billing and payments'),
('Viewer','Read only');

INSERT OR IGNORE INTO airports (code_iata, code_icao, name, city, country, latitude, longitude, timezone)
VALUES ('CDG', 'LFPG', 'Charles de Gaulle', 'Paris', 'France', 49.0097, 2.5479, 'Europe/Paris');

INSERT OR IGNORE INTO aircraft_types (manufacturer, model, max_payload, max_range, seats_config)
VALUES ('Airbus', 'A320', 20000, 6100, 'Y180');

INSERT OR IGNORE INTO aircraft (aircraft_type_id, registration, serial_number, base_airport_id, owner)
VALUES (1, 'F-HBNL', '12345', 1, 'Air France');

INSERT OR IGNORE INTO customers (name, type, contact, email, phone, customer_code)
VALUES ('Total Energies', 'company', 'Jean Dupont', 'jd@total.com', '+33123456789', 'CUST001');

INSERT OR IGNORE INTO contracts (customer_id, contract_number, start_date, end_date, service_type, amount)
VALUES (1, 'CT-2025-001', '2025-01-01', '2025-12-31', 'charter', 150000);

INSERT OR IGNORE INTO invoices (contract_id, customer_id, invoice_number, due_date, amount)
VALUES (1, 1, 'INV-2025-001', '2025-02-01', 150000);

INSERT OR IGNORE INTO payments (invoice_id, amount, method, reference)
VALUES (1, 150000, 'bank', 'BNP-2025-PAID');

INSERT OR IGNORE INTO employees (first_name, last_name, role, base_airport_id)
VALUES ('Pierre', 'Martin', 'Pilot', 1);

INSERT OR IGNORE INTO flights (flight_number, aircraft_id, from_airport_id, to_airport_id, scheduled_departure, scheduled_arrival, status)
VALUES ('AF101', 1, 1, 1, '2025-09-10 08:00', '2025-09-10 10:00', 'scheduled');

INSERT OR IGNORE INTO crew_assignments (flight_id, employee_id, position)
VALUES (1, 1, 'PIC');

INSERT OR IGNORE INTO parts (part_number, description, cost)
VALUES ('PN123', 'Engine Filter', 500);

INSERT OR IGNORE INTO parts_inventory (part_id, location_airport_id, quantity_on_hand)
VALUES (1, 1, 10);

INSERT OR IGNORE INTO stock_movements (part_id, inventory_id, movement_type, qty, reference)
VALUES (1, 1, 'IN', 10, 'PO-001');

INSERT OR IGNORE INTO maintenance_records (aircraft_id, maintenance_date, description, hours, cost)
VALUES (1, '2025-09-05', 'Engine check', 5, 1000);

INSERT OR IGNORE INTO maintenance_parts_used (maintenance_id, part_id, inventory_id, qty_used)
VALUES (1, 1, 1, 2);
"""

    db = sqlite3.connect(DATABASE)
    db.executescript(schema_sql)
    db.executescript(seed_sql)
    db.commit()
    db.close()

# Initialize DB on start
if not os.path.exists(DATABASE):
    print('Creating database and seeding example data...')
init_db()

# -------------------------
# Routes CRUD pour les employés
# -------------------------
@app.route('/api/employees/add', methods=['POST'])
def add_employee():
    data = request.get_json()
    db = get_db()
    db.execute(
        "INSERT INTO employees (first_name, last_name, role, base_airport_id) VALUES (?, ?, ?, ?)",
        (data['first_name'], data['last_name'], data['role'], data['base_airport_id'])
    )
    db.commit()
    return jsonify({'message': 'Employé ajouté'})

@app.route('/api/employees/<int:emp_id>', methods=['GET','PUT','DELETE'])
def manage_employee(emp_id):
    db = get_db()
    if request.method == 'GET':
        cur = db.execute("SELECT * FROM employees WHERE employee_id=?", (emp_id,))
        row = cur.fetchone()
        return jsonify(dict(row) if row else {})
    elif request.method == 'PUT':
        data = request.get_json()
        db.execute(
            "UPDATE employees SET first_name=?, last_name=?, role=?, base_airport_id=? WHERE employee_id=?",
            (data['first_name'], data['last_name'], data['role'], data['base_airport_id'], emp_id)
        )
        db.commit()
        return jsonify({'message':'Employé modifié'})
    elif request.method == 'DELETE':
        db.execute("DELETE FROM employees WHERE employee_id=?", (emp_id,))
        db.commit()
        return jsonify({'message':'Employé supprimé'})


# -------------------------
# Routes CRUD pour les vols
# -------------------------
@app.route('/api/flights/add', methods=['POST'])
def add_flight():
    data = request.get_json()
    db = get_db()
    db.execute(
        "INSERT INTO flights (flight_number, aircraft_id, from_airport_id, to_airport_id, scheduled_departure, scheduled_arrival, status) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (data['flight_number'], data['aircraft_id'], data['from_airport_id'], data['to_airport_id'],
         data['scheduled_departure'], data['scheduled_arrival'], data['status'])
    )
    db.commit()
    return jsonify({'message': 'Vol ajouté'})

@app.route('/api/flights/<int:flight_id>', methods=['GET','PUT','DELETE'])
def manage_flight(flight_id):
    db = get_db()
    if request.method == 'GET':
        cur = db.execute("SELECT * FROM flights WHERE flight_id=?", (flight_id,))
        row = cur.fetchone()
        return jsonify(dict(row) if row else {})
    elif request.method == 'PUT':
        data = request.get_json()
        db.execute(
            "UPDATE flights SET flight_number=?, aircraft_id=?, from_airport_id=?, to_airport_id=?, scheduled_departure=?, scheduled_arrival=?, status=? WHERE flight_id=?",
            (data['flight_number'], data['aircraft_id'], data['from_airport_id'], data['to_airport_id'],
             data['scheduled_departure'], data['scheduled_arrival'], data['status'], flight_id)
        )
        db.commit()
        return jsonify({'message':'Vol modifié'})
    elif request.method == 'DELETE':
        db.execute("DELETE FROM flights WHERE flight_id=?", (flight_id,))
        db.commit()
        return jsonify({'message':'Vol supprimé'})

# -------------------------
# Roles
# -------------------------
@app.route('/api/roles/add', methods=['POST'])
def add_role():
    data = request.get_json()
    db = get_db()
    db.execute("INSERT INTO roles (role_name, description) VALUES (?, ?)",
               (data['role_name'], data['description']))
    db.commit()
    return jsonify({'message':'Role ajouté'})

@app.route('/api/roles/<int:role_id>', methods=['GET','PUT','DELETE'])
def manage_role(role_id):
    db = get_db()
    if request.method=='GET':
        row = db.execute("SELECT * FROM roles WHERE role_id=?", (role_id,)).fetchone()
        return jsonify(dict(row) if row else {})
    elif request.method=='PUT':
        data = request.get_json()
        db.execute("UPDATE roles SET role_name=?, description=? WHERE role_id=?",
                   (data['role_name'], data['description'], role_id))
        db.commit()
        return jsonify({'message':'Role modifié'})
    elif request.method=='DELETE':
        db.execute("DELETE FROM roles WHERE role_id=?", (role_id,))
        db.commit()
        return jsonify({'message':'Role supprimé'})

# -------------------------
# Aéroports
# -------------------------
@app.route('/api/airports/add', methods=['POST'])
def add_airport():
    data = request.get_json()
    db = get_db()
    db.execute(
        "INSERT INTO airports (code_iata, code_icao, name, city, country, latitude, longitude, timezone) VALUES (?,?,?,?,?,?,?,?)",
        (data['code_iata'], data['code_icao'], data['name'], data['city'], data['country'], data['latitude'], data['longitude'], data['timezone'])
    )
    db.commit()
    return jsonify({'message':'Aéroport ajouté'})

@app.route('/api/airports/<int:airport_id>', methods=['GET','PUT','DELETE'])
def manage_airport(airport_id):
    db = get_db()
    if request.method=='GET':
        row = db.execute("SELECT * FROM airports WHERE airport_id=?", (airport_id,)).fetchone()
        return jsonify(dict(row) if row else {})
    elif request.method=='PUT':
        data = request.get_json()
        db.execute("UPDATE airports SET code_iata=?, code_icao=?, name=?, city=?, country=?, latitude=?, longitude=?, timezone=? WHERE airport_id=?",
                   (data['code_iata'], data['code_icao'], data['name'], data['city'], data['country'], data['latitude'], data['longitude'], data['timezone'], airport_id))
        db.commit()
        return jsonify({'message':'Aéroport modifié'})
    elif request.method=='DELETE':
        db.execute("DELETE FROM airports WHERE airport_id=?", (airport_id,))
        db.commit()
        return jsonify({'message':'Aéroport supprimé'})

# -------------------------
# Avions
# -------------------------
@app.route('/api/aircraft/add', methods=['POST'])
def add_aircraft():
    data = request.get_json()
    db = get_db()
    db.execute(
        "INSERT INTO aircraft (aircraft_type_id, registration, serial_number, status, base_airport_id, delivery_date, owner) VALUES (?,?,?,?,?,?,?)",
        (data['aircraft_type_id'], data['registration'], data['serial_number'], data.get('status','active'), data['base_airport_id'], data.get('delivery_date'), data.get('owner'))
    )
    db.commit()
    return jsonify({'message':'Avion ajouté'})

@app.route('/api/aircraft/<int:aircraft_id>', methods=['GET','PUT','DELETE'])
def manage_aircraft(aircraft_id):
    db = get_db()
    if request.method=='GET':
        row = db.execute("SELECT * FROM aircraft WHERE aircraft_id=?", (aircraft_id,)).fetchone()
        return jsonify(dict(row) if row else {})
    elif request.method=='PUT':
        data = request.get_json()
        db.execute(
            "UPDATE aircraft SET aircraft_type_id=?, registration=?, serial_number=?, status=?, base_airport_id=?, delivery_date=?, owner=? WHERE aircraft_id=?",
            (data['aircraft_type_id'], data['registration'], data['serial_number'], data.get('status','active'), data['base_airport_id'], data.get('delivery_date'), data.get('owner'), aircraft_id)
        )
        db.commit()
        return jsonify({'message':'Avion modifié'})
    elif request.method=='DELETE':
        db.execute("DELETE FROM aircraft WHERE aircraft_id=?", (aircraft_id,))
        db.commit()
        return jsonify({'message':'Avion supprimé'})

# -------------------------
# Contrats et Clients
# -------------------------
@app.route('/api/customers/add', methods=['POST'])
def add_customer():
    data = request.get_json()
    db = get_db()
    db.execute(
        "INSERT INTO customers (name, type, contact, email, phone, billing_address, customer_code) VALUES (?,?,?,?,?,?,?)",
        (data['name'], data.get('type'), data.get('contact'), data.get('email'), data.get('phone'), data.get('billing_address'), data.get('customer_code'))
    )
    db.commit()
    return jsonify({'message':'Client ajouté'})

@app.route('/api/customers/<int:customer_id>', methods=['GET','PUT','DELETE'])
def manage_customer(customer_id):
    db = get_db()
    if request.method=='GET':
        row = db.execute("SELECT * FROM customers WHERE customer_id=?", (customer_id,)).fetchone()
        return jsonify(dict(row) if row else {})
    elif request.method=='PUT':
        data = request.get_json()
        db.execute(
            "UPDATE customers SET name=?, type=?, contact=?, email=?, phone=?, billing_address=?, customer_code=? WHERE customer_id=?",
            (data['name'], data.get('type'), data.get('contact'), data.get('email'), data.get('phone'), data.get('billing_address'), data.get('customer_code'), customer_id)
        )
        db.commit()
        return jsonify({'message':'Client modifié'})
    elif request.method=='DELETE':
        db.execute("DELETE FROM customers WHERE customer_id=?", (customer_id,))
        db.commit()
        return jsonify({'message':'Client supprimé'})

# Contrats
@app.route('/api/contracts/add', methods=['POST'])
def add_contract():
    data = request.get_json()
    db = get_db()
    db.execute(
        "INSERT INTO contracts (customer_id, created_by_user_id, contract_number, start_date, end_date, service_type, amount) VALUES (?,?,?,?,?,?,?)",
        (data['customer_id'], data.get('created_by_user_id'), data['contract_number'], data.get('start_date'), data.get('end_date'), data.get('service_type'), data.get('amount'))
    )
    db.commit()
    return jsonify({'message':'Contrat ajouté'})

@app.route('/api/contracts/<int:contract_id>', methods=['GET','PUT','DELETE'])
def manage_contract(contract_id):
    db = get_db()
    if request.method=='GET':
        row = db.execute("SELECT * FROM contracts WHERE contract_id=?", (contract_id,)).fetchone()
        return jsonify(dict(row) if row else {})
    elif request.method=='PUT':
        data = request.get_json()
        db.execute(
            "UPDATE contracts SET customer_id=?, created_by_user_id=?, contract_number=?, start_date=?, end_date=?, service_type=?, amount=? WHERE contract_id=?",
            (data['customer_id'], data.get('created_by_user_id'), data['contract_number'], data.get('start_date'), data.get('end_date'), data.get('service_type'), data.get('amount'), contract_id)
        )
        db.commit()
        return jsonify({'message':'Contrat modifié'})
    elif request.method=='DELETE':
        db.execute("DELETE FROM contracts WHERE contract_id=?", (contract_id,))
        db.commit()
        return jsonify({'message':'Contrat supprimé'})

# -------------------------
# Factures
# -------------------------
@app.route('/api/invoices/add', methods=['POST'])
def add_invoice():
    data = request.get_json()
    db = get_db()
    db.execute(
        "INSERT INTO invoices (contract_id, customer_id, invoice_number, date_issued, due_date, amount, status) VALUES (?,?,?,?,?,?,?)",
        (data.get('contract_id'), data['customer_id'], data['invoice_number'], data.get('date_issued'), data.get('due_date'), data['amount'], data.get('status','unpaid'))
    )
    db.commit()
    return jsonify({'message':'Facture ajoutée'})

@app.route('/api/invoices/<int:invoice_id>', methods=['GET','PUT','DELETE'])
def manage_invoice(invoice_id):
    db = get_db()
    if request.method=='GET':
        row = db.execute("SELECT * FROM invoices WHERE invoice_id=?", (invoice_id,)).fetchone()
        return jsonify(dict(row) if row else {})
    elif request.method=='PUT':
        data = request.get_json()
        db.execute(
            "UPDATE invoices SET contract_id=?, customer_id=?, invoice_number=?, date_issued=?, due_date=?, amount=?, status=? WHERE invoice_id=?",
            (data.get('contract_id'), data['customer_id'], data['invoice_number'], data.get('date_issued'), data.get('due_date'), data['amount'], data.get('status','unpaid'), invoice_id)
        )
        db.commit()
        return jsonify({'message':'Facture modifiée'})
    elif request.method=='DELETE':
        db.execute("DELETE FROM invoices WHERE invoice_id=?", (invoice_id,))
        db.commit()
        return jsonify({'message':'Facture supprimée'})

# -------------------------
# Paiements
# -------------------------
@app.route('/api/payments/add', methods=['POST'])
def add_payment():
    data = request.get_json()
    db = get_db()
    db.execute(
        "INSERT INTO payments (invoice_id, received_by_user_id, payment_date, amount, method, reference) VALUES (?,?,?,?,?,?)",
        (data['invoice_id'], data.get('received_by_user_id'), data.get('payment_date'), data['amount'], data.get('method'), data.get('reference'))
    )
    db.commit()
    return jsonify({'message':'Paiement ajouté'})

@app.route('/api/payments/<int:payment_id>', methods=['GET','PUT','DELETE'])
def manage_payment(payment_id):
    db = get_db()
    if request.method=='GET':
        row = db.execute("SELECT * FROM payments WHERE payment_id=?", (payment_id,)).fetchone()
        return jsonify(dict(row) if row else {})
    elif request.method=='PUT':
        data = request.get_json()
        db.execute(
            "UPDATE payments SET invoice_id=?, received_by_user_id=?, payment_date=?, amount=?, method=?, reference=? WHERE payment_id=?",
            (data['invoice_id'], data.get('received_by_user_id'), data.get('payment_date'), data['amount'], data.get('method'), data.get('reference'), payment_id)
        )
        db.commit()
        return jsonify({'message':'Paiement modifié'})
    elif request.method=='DELETE':
        db.execute("DELETE FROM payments WHERE payment_id=?", (payment_id,))
        db.commit()
        return jsonify({'message':'Paiement supprimé'})

# -------------------------
# Assignations d'équipage
# -------------------------
@app.route('/api/crew/add', methods=['POST'])
def add_crew():
    data = request.get_json()
    db = get_db()
    db.execute(
        "INSERT INTO crew_assignments (flight_id, employee_id, position) VALUES (?,?,?)",
        (data['flight_id'], data['employee_id'], data.get('position'))
    )
    db.commit()
    return jsonify({'message':'Assignation ajoutée'})

@app.route('/api/crew/<int:crew_id>', methods=['GET','PUT','DELETE'])
def manage_crew(crew_id):
    db = get_db()
    if request.method=='GET':
        row = db.execute("SELECT * FROM crew_assignments WHERE crew_assignment_id=?", (crew_id,)).fetchone()
        return jsonify(dict(row) if row else {})
    elif request.method=='PUT':
        data = request.get_json()
        db.execute(
            "UPDATE crew_assignments SET flight_id=?, employee_id=?, position=? WHERE crew_assignment_id=?",
            (data['flight_id'], data['employee_id'], data.get('position'), crew_id)
        )
        db.commit()
        return jsonify({'message':'Assignation modifiée'})
    elif request.method=='DELETE':
        db.execute("DELETE FROM crew_assignments WHERE crew_assignment_id=?", (crew_id,))
        db.commit()
        return jsonify({'message':'Assignation supprimée'})

# -------------------------
# Pièces
# -------------------------
@app.route('/api/parts/add', methods=['POST'])
def add_part():
    data = request.get_json()
    db = get_db()
    db.execute(
        "INSERT INTO parts (part_number, description, uom, min_stock, lead_time_days, cost) VALUES (?,?,?,?,?,?)",
        (data['part_number'], data.get('description'), data.get('uom','EA'), data.get('min_stock',0), data.get('lead_time_days',0), data.get('cost'))
    )
    db.commit()
    return jsonify({'message':'Pièce ajoutée'})

@app.route('/api/parts/<int:part_id>', methods=['GET','PUT','DELETE'])
def manage_part(part_id):
    db = get_db()
    if request.method=='GET':
        row = db.execute("SELECT * FROM parts WHERE part_id=?", (part_id,)).fetchone()
        return jsonify(dict(row) if row else {})
    elif request.method=='PUT':
        data = request.get_json()
        db.execute(
            "UPDATE parts SET part_number=?, description=?, uom=?, min_stock=?, lead_time_days=?, cost=? WHERE part_id=?",
            (data['part_number'], data.get('description'), data.get('uom','EA'), data.get('min_stock',0), data.get('lead_time_days',0), data.get('cost'), part_id)
        )
        db.commit()
        return jsonify({'message':'Pièce modifiée'})
    elif request.method=='DELETE':
        db.execute("DELETE FROM parts WHERE part_id=?", (part_id,))
        db.commit()
        return jsonify({'message':'Pièce supprimée'})

# -------------------------
# Inventaire
# -------------------------
@app.route('/api/inventory/add', methods=['POST'])
def add_inventory():
    data = request.get_json()
    db = get_db()
    db.execute(
        "INSERT INTO parts_inventory (part_id, location_airport_id, quantity_on_hand, quantity_on_order) VALUES (?,?,?,?)",
        (data['part_id'], data.get('location_airport_id'), data.get('quantity_on_hand',0), data.get('quantity_on_order',0))
    )
    db.commit()
    return jsonify({'message':'Inventaire ajouté'})

@app.route('/api/inventory/<int:inv_id>', methods=['GET','PUT','DELETE'])
def manage_inventory(inv_id):
    db = get_db()
    if request.method=='GET':
        row = db.execute("SELECT * FROM parts_inventory WHERE inventory_id=?", (inv_id,)).fetchone()
        return jsonify(dict(row) if row else {})
    elif request.method=='PUT':
        data = request.get_json()
        db.execute(
            "UPDATE parts_inventory SET part_id=?, location_airport_id=?, quantity_on_hand=?, quantity_on_order=? WHERE inventory_id=?",
            (data['part_id'], data.get('location_airport_id'), data.get('quantity_on_hand',0), data.get('quantity_on_order',0), inv_id)
        )
        db.commit()
        return jsonify({'message':'Inventaire modifié'})
    elif request.method=='DELETE':
        db.execute("DELETE FROM parts_inventory WHERE inventory_id=?", (inv_id,))
        db.commit()
        return jsonify({'message':'Inventaire supprimé'})

# -------------------------
# Maintenance
# -------------------------
@app.route('/api/maintenance/add', methods=['POST'])
def add_maintenance():
    data = request.get_json()
    db = get_db()
    db.execute(
        "INSERT INTO maintenance_records (aircraft_id, performed_by_supplier_id, performed_by_employee_id, maintenance_date, work_order_no, description, hours, cost, next_due_hours, approved_by) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (data['aircraft_id'], data.get('performed_by_supplier_id'), data.get('performed_by_employee_id'), data.get('maintenance_date'), data.get('work_order_no'), data.get('description'), data.get('hours'), data.get('cost',0), data.get('next_due_hours'), data.get('approved_by'))
    )
    db.commit()
    return jsonify({'message':'Maintenance ajoutée'})

@app.route('/api/maintenance/<int:maint_id>', methods=['GET','PUT','DELETE'])
def manage_maintenance(maint_id):
    db = get_db()
    if request.method=='GET':
        row = db.execute("SELECT * FROM maintenance_records WHERE maintenance_id=?", (maint_id,)).fetchone()
        return jsonify(dict(row) if row else {})
    elif request.method=='PUT':
        data = request.get_json()
        db.execute(
            "UPDATE maintenance_records SET aircraft_id=?, performed_by_supplier_id=?, performed_by_employee_id=?, maintenance_date=?, work_order_no=?, description=?, hours=?, cost=?, next_due_hours=?, approved_by=? WHERE maintenance_id=?",
            (data['aircraft_id'], data.get('performed_by_supplier_id'), data.get('performed_by_employee_id'), data.get('maintenance_date'), data.get('work_order_no'), data.get('description'), data.get('hours'), data.get('cost',0), data.get('next_due_hours'), data.get('approved_by'), maint_id)
        )
        db.commit()
        return jsonify({'message':'Maintenance modifiée'})
    elif request.method=='DELETE':
        db.execute("DELETE FROM maintenance_records WHERE maintenance_id=?", (maint_id,))
        db.commit()
        return jsonify({'message':'Maintenance supprimée'})


# ----------------------
# Predefined queries (same names as in your script)
# ----------------------
QUERIES = {
    "Roles": "SELECT * FROM roles;",
    "Aéroports": "SELECT * FROM airports;",
    "Avions": """
        SELECT a.registration, t.manufacturer, t.model, ap.name AS base_airport
        FROM aircraft a
        JOIN aircraft_types t ON a.aircraft_type_id = t.aircraft_type_id
        LEFT JOIN airports ap ON a.base_airport_id = ap.airport_id;
    """,
    "Contrats et clients": """
        SELECT c.contract_number, cu.name AS customer, c.service_type, c.amount
        FROM contracts c
        JOIN customers cu ON c.customer_id = cu.customer_id;
    """,
    "Factures et paiements": """
        SELECT i.invoice_number, i.amount, i.status, p.payment_date, p.amount AS paid
        FROM invoices i
        LEFT JOIN payments p ON i.invoice_id = p.invoice_id;
    """,
    "Vols": """
        SELECT f.flight_number, a.registration, ap_from.name AS from_airport, ap_to.name AS to_airport, f.status
        FROM flights f
        JOIN aircraft a ON f.aircraft_id = a.aircraft_id
        JOIN airports ap_from ON f.from_airport_id = ap_from.airport_id
        JOIN airports ap_to ON f.to_airport_id = ap_to.airport_id;
    """,
    "Équipage": """
        SELECT f.flight_number, e.first_name, e.last_name, ca.position
        FROM crew_assignments ca
        JOIN flights f ON ca.flight_id = f.flight_id
        JOIN employees e ON ca.employee_id = e.employee_id;
    """,
    "Stock": """
        SELECT p.part_number, pi.quantity_on_hand, sm.movement_type, sm.qty, sm.reference
        FROM parts_inventory pi
        JOIN parts p ON pi.part_id = p.part_id
        JOIN stock_movements sm ON sm.inventory_id = pi.inventory_id;
    """,
    "Maintenance": """
        SELECT mr.maintenance_id, mr.description, a.registration, p.part_number, mpu.qty_used
        FROM maintenance_records mr
        JOIN aircraft a ON mr.aircraft_id = a.aircraft_id
        JOIN maintenance_parts_used mpu ON mr.maintenance_id = mpu.maintenance_id
        JOIN parts p ON mpu.part_id = p.part_id;
    """,
}

# ----------------------
# API endpoints
# ----------------------
@app.route('/api/list')
def api_list_queries():
    return jsonify(list(QUERIES.keys()))

@app.route('/api/query')
def api_query():
    name = request.args.get('name')
    if not name or name not in QUERIES:
        return jsonify({'error': 'Query name missing or unknown'}), 400
    q = QUERIES[name]
    db = get_db()
    try:
        cur = db.execute(q)
        rows = [dict(r) for r in cur.fetchall()]
        return jsonify(rows)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Simple endpoint to execute a read-only SQL (careful: limited)
@app.route('/api/exec', methods=['POST'])
def api_exec_sql():
    data = request.get_json() or {}
    sql = data.get('sql')
    # Very basic safety: allow only SELECT statements
    if not sql or not sql.strip().lower().startswith('select'):
        return jsonify({'error': 'Only SELECT queries are allowed via this endpoint.'}), 400
    db = get_db()
    try:
        cur = db.execute(sql)
        rows = [dict(r) for r in cur.fetchall()]
        return jsonify(rows)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ----------------------
# Frontend (single page)
# ----------------------
INDEX_HTML = r"""
<!doctype html>
<html lang="fr">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width,initial-scale=1" />
    <title>Aviation DB - Mini UI</title>
    <style>
      body { font-family: system-ui, Arial; padding: 20px; max-width: 1100px; margin: auto; }
      header { display:flex; align-items:center; justify-content:space-between }
      button { margin: 6px; padding:8px 12px; border-radius:6px; }
      table { border-collapse: collapse; width:100%; margin-top:12px }
      table th, table td { border:1px solid #ddd; padding:8px; }
      pre { background:#f5f5f5; padding:8px }
      .controls { margin-top:12px }
    </style>
  </head>
  <body>
    <header>
      <h1>Aviation DB - Interface minimale</h1>
      <small>SQLite: {{ db_file }}</small>
    </header>

    <p>Choisissez une vue :</p>
    <div id="buttons"></div>

    <div class="controls">
      <label>Exécuter SELECT SQL (lecture seule):</label><br>
      <textarea id="sql" rows="3" style="width:100%"></textarea><br>
      <button id="runSql">Exécuter SELECT</button>
    </div>

    <div id="output"></div>

    <script>
      async function list() {
        const res = await fetch('/api/list');
        const names = await res.json();
        const buttons = document.getElementById('buttons');
        buttons.innerHTML = '';
        names.forEach(n => {
          const btn = document.createElement('button');
          btn.textContent = n;
          btn.onclick = () => runQuery(n);
          buttons.appendChild(btn);
        });
      }

      async function runQuery(name) {
        const res = await fetch('/api/query?name=' + encodeURIComponent(name));
        const data = await res.json();
        showResult(data);
      }

      function showResult(data) {
        const out = document.getElementById('output');
        if (data.error) {
          out.innerHTML = '<pre>' + JSON.stringify(data, null, 2) + '</pre>';
          return;
        }
        if (!Array.isArray(data)) {
          out.innerHTML = '<pre>' + JSON.stringify(data, null, 2) + '</pre>';
          return;
        }
        if (data.length === 0) {
          out.innerHTML = '<em>Aucun résultat</em>';
          return;
        }
        // Create table
        const keys = Object.keys(data[0]);
        let html = '<table><thead><tr>' + keys.map(k => '<th>'+k+'</th>').join('') + '</tr></thead><tbody>';
        html += data.map(row => '<tr>' + keys.map(k => '<td>' + (row[k] === null ? '' : String(row[k])) + '</td>').join('') + '</tr>').join('');
        html += '</tbody></table>';
        out.innerHTML = html;
      }

      document.getElementById('runSql').addEventListener('click', async () => {
        const sql = document.getElementById('sql').value;
        if (!sql.trim()) return alert('Écrivez une requête SELECT.');
        const res = await fetch('/api/exec', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ sql }) });
        const data = await res.json();
        showResult(data);
      });

      list();
    </script>
  </body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(INDEX_HTML, db_file=DATABASE)

if __name__ == '__main__':
    app.run(debug=True)
