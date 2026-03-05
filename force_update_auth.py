from app import app, db, User, bcrypt

def update_credentials():
    with app.app_context():
        # Update Admin
        admin = User.query.filter_by(username='admin').first()
        if admin:
            admin.password_hash = bcrypt.generate_password_hash('admin123').decode('utf-8')
            print("Admin password updated")
            
        # Update Viewer to User
        viewer = User.query.filter_by(username='viewer').first()
        if viewer:
            viewer.username = 'user'
            viewer.password_hash = bcrypt.generate_password_hash('user123').decode('utf-8')
            print("Viewer renamed to 'user' and password updated")
        else:
            # Check if 'user' already exists
            user = User.query.filter_by(username='user').first()
            if user:
                user.password_hash = bcrypt.generate_password_hash('user123').decode('utf-8')
                print("User password updated")
        
        db.session.commit()
        print("Database credentials updated successfully")

if __name__ == '__main__':
    update_credentials()
