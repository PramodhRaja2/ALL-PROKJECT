import os
import io
import pandas as pd
from datetime import datetime
from flask import Flask, render_template, redirect, url_for, flash, request, jsonify, send_file
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from flask_bcrypt import Bcrypt
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
from sqlalchemy.exc import IntegrityError
from models import db, User, ServerInventory

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'your_secret_key_here')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'postgresql://postgres:password@localhost/server_inventory_db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def get_role_required(role):
    def decorator(f):
        # This is a simplified check. Real app might use wraps
        return f
    return decorator

@app.route('/')
def home():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        
        if user and bcrypt.check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Login Unsuccessful. Please check username and password', 'danger')
            
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# --- User Management (Admin Only) ---
@app.route('/admin/users')
@login_required
def manage_users():
    if current_user.role != 'admin':
        flash('Unauthorized', 'danger')
        return redirect(url_for('dashboard'))
    users = User.query.all()
    return render_template('admin_users.html', users=users)

@app.route('/api/users/add', methods=['POST'])
@login_required
def add_user():
    if current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    data = request.json
    username = data.get('username')
    password = data.get('password')
    role = data.get('role', 'viewer')
    
    if User.query.filter_by(username=username).first():
        return jsonify({'error': 'Username already exists'}), 400
        
    hashed_pw = bcrypt.generate_password_hash(password).decode('utf-8')
    new_user = User(username=username, password_hash=hashed_pw, role=role)
    db.session.add(new_user)
    db.session.commit()
    return jsonify({'success': 'User created successfully'})

@app.route('/api/users/reset_password/<int:user_id>', methods=['POST'])
@login_required
def reset_password(user_id):
    if current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
        
    data = request.json
    new_password = data.get('password')
    
    user = User.query.get_or_404(user_id)
    user.password_hash = bcrypt.generate_password_hash(new_password).decode('utf-8')
    db.session.commit()
    return jsonify({'success': 'Password reset successfully'})

@app.route('/api/users/delete/<int:user_id>', methods=['DELETE'])
@login_required
def delete_user(user_id):
    if current_user.role != 'admin':
         return jsonify({'error': 'Unauthorized'}), 403
         
    if user_id == current_user.id:
        return jsonify({'error': 'Cannot delete yourself'}), 400
        
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    return jsonify({'success': 'User deleted'})

@app.route('/dashboard')
@login_required
def dashboard():
    search_query = request.args.get('search', '')
    # Filter only active (non-deleted) servers
    query = ServerInventory.query.filter_by(is_deleted=False)
    
    if search_query:
        search = f"%{search_query}%"
        query = query.filter(
            (ServerInventory.server_name.ilike(search)) |
            (ServerInventory.business_unit.ilike(search))
        )
        
    servers = query.all()
    return render_template('dashboard.html', servers=servers, search_query=search_query)

# Validation Constants
VALID_ENVIRONMENTS = ['Azure -PAAS', 'Azure IAAS', 'On-Perm', 'On-Perm-OT', 'GCP-IAAS', 'Other.']
VALID_SUPPORT = ['EDB', 'Microsoft']
VALID_BACKUP_TOOLS = ['Barman', 'Microsoft', 'Barman DD', 'Rubirk', 'Pgdump', 'Other.']
VALID_BACKUP_TYPES = ['Daily', 'Weekly', 'Monthly', 'None']

@app.route('/api/inventory/add', methods=['POST'])
@login_required
def add_inventory():
    if current_user.role not in ['admin', 'viewer']:
         return jsonify({'error': 'Unauthorized'}), 403

    try:
        data = request.form.to_dict()
        
        # Validation checks
        if ServerInventory.query.filter_by(server_name=data['server_name']).first():
            return jsonify({'error': 'Server Name already exists'}), 400

        # Enum Validation
        if data.get('environment') and data['environment'] not in VALID_ENVIRONMENTS:
            return jsonify({'error': f'Invalid Environment. Must be one of {VALID_ENVIRONMENTS}'}), 400
            
        if data.get('support') and data['support'] not in VALID_SUPPORT:
            return jsonify({'error': f'Invalid Support type. Must be one of {VALID_SUPPORT}'}), 400
            
        if data.get('backup_tool') and data['backup_tool'] not in VALID_BACKUP_TOOLS:
            return jsonify({'error': f'Invalid Backup Tool. Must be one of {VALID_BACKUP_TOOLS}'}), 400

        if data.get('backup_type') and data['backup_type'] not in VALID_BACKUP_TYPES:
            return jsonify({'error': f'Invalid Backup Type. Must be one of {VALID_BACKUP_TYPES}'}), 400

        # Create object
        new_server = ServerInventory(
            server_name=data['server_name'],
            database_name=data.get('database_name'),
            business_unit=data.get('business_unit'),
            environment=data.get('environment'),
            operating_system=data.get('operating_system'),
            os_version=data.get('os_version'),
            postgresql_version=data.get('postgresql_version'),
            server_type=data.get('server_type'),
            ip_address=data.get('ip_address'),
            location=data.get('location'),
            application_name=data.get('application_name'),
            application_ciid=data.get('application_ciid'),
            application_owner=data.get('application_owner'),
            bu_owners=data.get('bu_owners'),
            support=data.get('support'),
            subscription=data.get('subscription'),
            rg_group=data.get('rg_group'),
            db_count=int(data['db_count']) if data.get('db_count') and str(data['db_count']).isnumeric() else None,
            backup_tool=data.get('backup_tool'),
            backup_type=data.get('backup_type'),
            backup_schedule=data.get('backup_schedule'),
            replication=data.get('replication'),
            dr_required=data.get('dr_required'),
            request_id=data.get('request_id'),
            criticality=data.get('criticality'),
            compliance_status=data.get('compliance_status'),
            cpu_cores=int(data['cpu_cores']) if data.get('cpu_cores') and str(data['cpu_cores']).isnumeric() else None,
            memory_gb=int(data['memory_gb']) if data.get('memory_gb') and str(data['memory_gb']).isnumeric() else None,
            storage_gb=int(data['storage_gb']) if data.get('storage_gb') and str(data['storage_gb']).isnumeric() else None,
            remarks=data.get('remarks')
        )
        
        # Handle dates with safe parsing
        date_fields = ['build_date', 'db_end_of_support']
        for field in date_fields:
            if data.get(field):
                try:
                    setattr(new_server, field, datetime.strptime(data[field], '%Y-%m-%d').date())
                except ValueError:
                    # If date format is invalid, just leave it as None or log error. 
                    # For stronger constraint, return 400. Here we accept it might be empty/invalid format from raw post.
                    pass
        
        db.session.add(new_server)
        db.session.commit()
        return jsonify({'success': 'Record added successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/inventory/update_full/<int:id>', methods=['POST'])
@login_required
def update_inventory_full(id):
    if current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
        
    server = ServerInventory.query.get_or_404(id)
    data = request.json
    
    server_name = data.get('server_name')
    if server_name:
        existing = ServerInventory.query.filter_by(server_name=server_name).first()
        if existing and existing.id != id:
            return jsonify({'error': 'Server Name already exists'}), 400
    
    # Enum Validation
    if data.get('environment') and data['environment'] not in VALID_ENVIRONMENTS:
         return jsonify({'error': f'Invalid Environment. Must be one of {VALID_ENVIRONMENTS}'}), 400
         
    if data.get('support') and data['support'] not in VALID_SUPPORT:
         return jsonify({'error': f'Invalid Support type. Must be one of {VALID_SUPPORT}'}), 400
         
    if data.get('backup_tool') and data['backup_tool'] not in VALID_BACKUP_TOOLS:
         return jsonify({'error': f'Invalid Backup Tool. Must be one of {VALID_BACKUP_TOOLS}'}), 400

    if data.get('backup_type') and data['backup_type'] not in VALID_BACKUP_TYPES:
         return jsonify({'error': f'Invalid Backup Type. Must be one of {VALID_BACKUP_TYPES}'}), 400

    try:
        # Update fields
        server.server_name = data.get('server_name', server.server_name)
        server.database_name = data.get('database_name')
        server.business_unit = data.get('business_unit')
        server.environment = data.get('environment')
        server.operating_system = data.get('operating_system')
        server.os_version = data.get('os_version')
        server.postgresql_version = data.get('postgresql_version')
        server.server_type = data.get('server_type')
        server.ip_address = data.get('ip_address')
        server.location = data.get('location')
        server.application_name = data.get('application_name')
        server.application_ciid = data.get('application_ciid')
        server.application_owner = data.get('application_owner')
        server.bu_owners = data.get('bu_owners')
        server.support = data.get('support')
        server.subscription = data.get('subscription')
        server.rg_group = data.get('rg_group')
        server.backup_tool = data.get('backup_tool')
        server.backup_type = data.get('backup_type')
        server.backup_schedule = data.get('backup_schedule')
        server.replication = data.get('replication')
        server.dr_required = data.get('dr_required')
        server.request_id = data.get('request_id')
        server.criticality = data.get('criticality')
        server.compliance_status = data.get('compliance_status')
        server.remarks = data.get('remarks')
        
        # Numbers
        try:
            server.db_count = int(data['db_count']) if data.get('db_count') and str(data['db_count']).isnumeric() else None
            server.cpu_cores = int(data['cpu_cores']) if data.get('cpu_cores') and str(data['cpu_cores']).isnumeric() else None
            server.memory_gb = int(data['memory_gb']) if data.get('memory_gb') and str(data['memory_gb']).isnumeric() else None
            server.storage_gb = int(data['storage_gb']) if data.get('storage_gb') and str(data['storage_gb']).isnumeric() else None
        except (ValueError, TypeError):
             # Fail gracefully if for some reason data is not numeric
             pass

        # Dates
        date_fields = ['build_date', 'db_end_of_support']
        for field in date_fields:
            if data.get(field):
                try:
                    setattr(server, field, datetime.strptime(data[field], '%Y-%m-%d').date())
                except ValueError:
                    # Ignore invalid dates
                    pass
            else:
                 setattr(server, field, None)

        db.session.commit()
        return jsonify({'success': 'Updated successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/inventory/update/<int:id>', methods=['POST'])
@login_required
def update_inventory(id):
    if current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
        
    server = ServerInventory.query.get_or_404(id)
    data = request.json
    
    field = data.get('field')
    value = data.get('value')
    
    if field == 'server_name':
        # Check uniqueness if name is changing
        existing = ServerInventory.query.filter_by(server_name=value).first()
        if existing and existing.id != id:
            return jsonify({'error': 'Server Name already exists'}), 400

    # Enum Validation for updates
    if field == 'environment' and value and value not in VALID_ENVIRONMENTS:
         return jsonify({'error': f'Invalid Environment. Options: {"," .join(VALID_ENVIRONMENTS)}'}), 400
         
    if field == 'support' and value and value not in VALID_SUPPORT:
         return jsonify({'error': f'Invalid Support. Options: {"," .join(VALID_SUPPORT)}'}), 400
         
    if field == 'backup_tool' and value and value not in VALID_BACKUP_TOOLS:
         return jsonify({'error': f'Invalid Backup Tool. Options: {"," .join(VALID_BACKUP_TOOLS)}'}), 400

    if field == 'backup_type' and value and value not in VALID_BACKUP_TYPES:
         return jsonify({'error': f'Invalid Backup Type. Options: {"," .join(VALID_BACKUP_TYPES)}'}), 400

    try:
        # Handle integer conversions
        if field in ['cpu_cores', 'memory_gb', 'storage_gb', 'db_count']:
             value = int(value) if value else None
             
        # Handle date conversions
        if field in ['build_date', 'db_end_of_support']:
             try:
                value = datetime.strptime(value, '%Y-%m-%d').date() if value else None
             except ValueError:
                return jsonify({'error': 'Invalid date format. Expected YYYY-MM-DD'}), 400

        setattr(server, field, value)
        db.session.commit()
        return jsonify({'success': 'Updated successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/inventory/delete/<int:id>', methods=['DELETE'])
@login_required
def delete_inventory(id):
    if current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
        
    server = ServerInventory.query.get_or_404(id)
    # Soft Delete
    server.is_deleted = True
    db.session.commit()
    return jsonify({'success': 'Moved to Recycle Bin'})

@app.route('/api/inventory/restore/<int:id>', methods=['POST'])
@login_required
def restore_inventory(id):
    if current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
        
    server = ServerInventory.query.get_or_404(id)
    server.is_deleted = False
    db.session.commit()
    return jsonify({'success': 'Server Restored'})

@app.route('/api/inventory/permanent_delete/<int:id>', methods=['DELETE'])
@login_required
def permanent_delete_inventory(id):
    if current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
        
    server = ServerInventory.query.get_or_404(id)
    if not server.is_deleted:
        return jsonify({'error': 'Only deleted servers can be permanently removed'}), 400
        
    db.session.delete(server)
    db.session.commit()
    return jsonify({'success': 'Server permanently deleted'})

@app.route('/recycle_bin')
@login_required
def recycle_bin():
    if current_user.role != 'admin':
        flash('Unauthorized', 'danger')
        return redirect(url_for('dashboard'))
        
    servers = ServerInventory.query.filter_by(is_deleted=True).all()
    return render_template('recycle_bin.html', servers=servers)

@app.route('/export')
@login_required
def export_data():
    if current_user.role != 'admin':
        flash('Unauthorized', 'danger')
        return redirect(url_for('dashboard'))
        
    servers = ServerInventory.query.all()
    data = [s.to_dict() for s in servers]
    df = pd.DataFrame(data)
    
    # Reorder columns to match requirement (simplification here, can be exact list)
    desired_order = [
        'server_name', 'database_name', 'business_unit', 'environment', 'operating_system',
        'os_version', 'postgresql_version', 'server_type', 'ip_address', 'location', 
        'application_name', 'application_ciid', 'application_owner', 'bu_owners', 'support',
        'subscription', 'rg_group', 'db_count', 'backup_tool', 'backup_type', 
        'backup_schedule', 'replication', 'dr_required', 'request_id', 'build_date',
        'db_end_of_support', 'criticality', 'compliance_status', 
        'cpu_cores', 'memory_gb', 'storage_gb', 'remarks'
    ]
    # Filter only existing columns just in case
    cols = [c for c in desired_order if c in df.columns]
    df = df[cols]
    
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Inventory')
    output.seek(0)
    
    return send_file(output, download_name='GSK_Postgres_Database.xlsx', as_attachment=True)

@app.route('/import', methods=['POST'])
@login_required
def import_data():
    if current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
        
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
        
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
        
    try:
        df = pd.read_excel(file)
        
        # Normalize columns: simple lower casing and replacement of spaces/dashes with underscores
        # This handles 'Server Name' -> 'server_name', 'Go-Live Date' -> 'go_live_date'
        df.columns = [
            str(c).strip().lower().replace(' ', '_').replace('-', '_').replace('(', '').replace(')', '').replace('.', '') 
            for c in df.columns
        ]
        
        # Also map some common variations just in case
        column_mapping = {
            'server': 'server_name',
            'business': 'business_unit',
            'app_name': 'application_name',
            'app_owner': 'application_owner',
            'os': 'operating_system',
            'ip': 'ip_address',
            'cpu': 'cpu_cores',
            'ram': 'memory_gb',
            'memory': 'memory_gb',
            'storage': 'storage_gb',
            'disk': 'storage_gb'
        }
        df.rename(columns=column_mapping, inplace=True)
        
        if 'server_name' not in df.columns:
            # Try to find a column that looks like server name
            potential = [c for c in df.columns if 'server' in c and 'name' in c]
            if potential:
                df.rename(columns={potential[0]: 'server_name'}, inplace=True)
            else:
                return jsonify({'error': f'Could not find "Server Name" column. Found: {list(df.columns)}'}), 400
            
        success_count = 0
        errors = []
        
        for index, row in df.iterrows():
            server_name = row.get('server_name')
            if pd.isna(server_name):
                # Skip empty rows
                continue
                
            server_name = str(server_name).strip()
            if not server_name:
                continue
                
            existing = ServerInventory.query.filter_by(server_name=server_name).first()
            if existing:
                errors.append(f"Row {index+2}: Duplicate server_name '{server_name}'")
                continue
                
            new_server = ServerInventory(server_name=server_name)
            
            for col in df.columns:
                if hasattr(new_server, col) and col != 'id' and col != 'server_name':
                    val = row[col]
                    if pd.isna(val):
                        val = None
                    
                    # Handle Dates safely
                    if val is not None and col in ['build_date', 'db_end_of_support']:
                        try:
                            if isinstance(val, str):
                                parsed = None
                                for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%m/%d/%Y', '%Y/%m/%d', '%d-%m-%Y', '%Y.%m.%d'):
                                    try:
                                        parsed = datetime.strptime(val, fmt).date()
                                        break
                                    except ValueError:
                                        continue
                                val = parsed # Might be None if no format matched
                            elif hasattr(val, 'date'): # Timestamp or datetime
                                val = val.date()
                        except Exception:
                            val = None
                            
                    setattr(new_server, col, val)
            
            db.session.add(new_server)
            success_count += 1
            
        if errors:
            db.session.rollback()
            return jsonify({'error': 'Validation failed', 'details': errors}), 400
            
        db.session.commit()
        return jsonify({'success': f'Imported {success_count} records'})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
