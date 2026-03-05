import zipfile
import os

def zip_project(output_filename):
    # Get current directory
    root_dir = os.path.dirname(os.path.abspath(__file__))
    
    with zipfile.ZipFile(output_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(root_dir):
            
            # Exclude directories
            if 'venv' in dirs:
                dirs.remove('venv')
            if '__pycache__' in dirs:
                dirs.remove('__pycache__')
            if '.git' in dirs:
                dirs.remove('.git')
                
            for file in files:
                if file == output_filename or file.endswith('.zip'):
                    continue
                if file.endswith('.pyc'):
                    continue
                    
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, root_dir)
                
                print(f"Zipping {arcname}")
                zipf.write(file_path, arcname)

    print(f"Created {output_filename}")

if __name__ == "__main__":
    zip_project('GSK_Postgres_Database.zip')
