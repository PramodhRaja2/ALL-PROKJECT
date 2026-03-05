from app import app, db, User, bcrypt

def init_db():
    with app.app_context():
        db.create_all()
        
        # Create Admin
        if not User.query.filter_by(username='admin').first():
            hashed_pw = bcrypt.generate_password_hash('admin123').decode('utf-8')
            admin = User(username='admin', password_hash=hashed_pw, role='admin')
            db.session.add(admin)
            print("Admin user created")
            
        # Create User (formerly viewer)
        if not User.query.filter_by(username='user').first():
            hashed_pw = bcrypt.generate_password_hash('user123').decode('utf-8')
            regular_user = User(username='user', password_hash=hashed_pw, role='viewer')
            db.session.add(regular_user)
            print("Regular user created")
            
        db.session.commit()
        print("Database initialized successfully!")

if __name__ == '__main__':
    init_db()
