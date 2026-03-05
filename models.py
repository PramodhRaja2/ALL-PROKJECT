from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import date

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(50), nullable=False)  # 'admin' or 'viewer'

class ServerInventory(db.Model):
    __tablename__ = 'server_inventory'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Identification
    server_name = db.Column(db.String(255), unique=True, nullable=False)
    database_name = db.Column(db.String(255))
    business_unit = db.Column(db.String(255))
    
    # System Details
    environment = db.Column(db.String(100)) # Dropdown
    operating_system = db.Column(db.String(255))
    os_version = db.Column(db.String(100))
    postgresql_version = db.Column(db.String(100))
    server_type = db.Column(db.String(255))
    ip_address = db.Column(db.String(100))
    location = db.Column(db.String(255))
    
    # Application & Ownership
    application_name = db.Column(db.String(255))
    application_ciid = db.Column(db.String(255))
    application_owner = db.Column(db.String(255))
    bu_owners = db.Column(db.String(255))
    support = db.Column(db.String(100)) # Dropdown
    
    # Cloud & Subscriptions
    subscription = db.Column(db.String(255))
    rg_group = db.Column(db.String(255))
    
    # Backup & Recovery
    db_count = db.Column(db.Integer)
    backup_tool = db.Column(db.String(100)) # Dropdown
    backup_type = db.Column(db.String(100)) # Dropdown
    backup_schedule = db.Column(db.String(255))
    replication = db.Column(db.String(255))
    dr_required = db.Column(db.String(50)) # Yes/No or String
    
    # Dates & Tracking
    request_id = db.Column(db.String(100))
    build_date = db.Column(db.Date)
    db_end_of_support = db.Column(db.Date)
    
    # Access & Compliance
    criticality = db.Column(db.String(100))
    compliance_status = db.Column(db.String(100))
    
    # Capacity & Notes
    cpu_cores = db.Column(db.Integer)
    memory_gb = db.Column(db.Integer)
    storage_gb = db.Column(db.Integer)
    remarks = db.Column(db.Text)
    is_deleted = db.Column(db.Boolean, default=False)

    def to_dict(self):
        return {
            'id': self.id,
            'server_name': self.server_name,
            'database_name': self.database_name,
            'business_unit': self.business_unit,
            'environment': self.environment,
            'operating_system': self.operating_system,
            'os_version': self.os_version,
            'postgresql_version': self.postgresql_version,
            'server_type': self.server_type,
            'ip_address': self.ip_address,
            'location': self.location,
            'application_name': self.application_name,
            'application_ciid': self.application_ciid,
            'application_owner': self.application_owner,
            'bu_owners': self.bu_owners,
            'support': self.support,
            'subscription': self.subscription,
            'rg_group': self.rg_group,
            'db_count': self.db_count,
            'backup_tool': self.backup_tool,
            'backup_type': self.backup_type,
            'backup_schedule': self.backup_schedule,
            'replication': self.replication,
            'dr_required': self.dr_required,
            'request_id': self.request_id,
            'build_date': str(self.build_date) if self.build_date else None,
            'db_end_of_support': str(self.db_end_of_support) if self.db_end_of_support else None,
            'criticality': self.criticality,
            'compliance_status': self.compliance_status,
            'cpu_cores': self.cpu_cores,
            'memory_gb': self.memory_gb,
            'storage_gb': self.storage_gb,
            'remarks': self.remarks
        }
