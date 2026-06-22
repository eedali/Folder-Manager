import os
import shutil
import base64
import json
import hashlib
from typing import List, Dict

class FileOperations:
    def __init__(self, target_dir: str):
        self.target_dir = os.path.abspath(target_dir)
        self.history: List[Dict] = []
        
    def scan_directory(self, recursive: bool = False) -> List[Dict]:
        items = []
        if not os.path.exists(self.target_dir):
            return items

        for root, dirs, files in os.walk(self.target_dir):
            for file in files:
                file_path = os.path.join(root, file)
                try:
                    size_mb = os.path.getsize(file_path) / (1024 * 1024)
                    _, ext = os.path.splitext(file)
                    
                    items.append({
                        "name": file,
                        "path": file_path,
                        "extension": ext.lower(),
                        "size_mb": round(size_mb, 2)
                    })
                except Exception:
                    pass
            
            if not recursive:
                break
                
        return items

    def calculate_file_hash(self, file_path: str) -> str:
        """Calculate SHA-256 hash of a file for exact duplicate detection."""
        sha256_hash = hashlib.sha256()
        try:
            with open(file_path, "rb") as f:
                # Read in chunks to avoid memory overflow on huge files
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            return sha256_hash.hexdigest()
        except Exception:
            return ""

    def get_file_content(self, file_info: Dict, read_docs: bool = False, enable_vision: bool = False, max_size_mb: float = 10.0) -> Dict:
        """Deep reads the file if it meets criteria."""
        ext = file_info['extension']
        path = file_info['path']
        size = file_info['size_mb']
        
        result = {}
        if size > max_size_mb:
            result['notice'] = f"File exceeds max size limit ({max_size_mb} MB) for deep scan."
            return result

        if read_docs:
            if ext in ['.txt', '.csv', '.json', '.md']:
                try:
                    with open(path, 'r', encoding='utf-8') as f:
                        result['text_content'] = f.read(2000)
                except: pass
            
            elif ext == '.pdf':
                try:
                    import pypdf
                    with open(path, 'rb') as f:
                        reader = pypdf.PdfReader(f)
                        text = ""
                        for page in reader.pages[:2]:
                            text += page.extract_text() + "\n"
                        result['text_content'] = text[:2000]
                except: pass
            
            elif ext in ['.xlsx', '.xls']:
                try:
                    import openpyxl
                    wb = openpyxl.load_workbook(path, data_only=True)
                    ws = wb.active
                    text = ""
                    for row in ws.iter_rows(min_row=1, max_row=20, values_only=True):
                        text += " ".join([str(v) for v in row if v]) + "\n"
                    result['text_content'] = text[:2000]
                except: pass

        if enable_vision and ext in ['.jpg', '.jpeg', '.png', '.webp']:
            try:
                with open(path, 'rb') as img_file:
                    encoded = base64.b64encode(img_file.read()).decode('utf-8')
                    result['image_base64'] = encoded
            except: pass

        return result

    def move_file(self, file_name: str, target_folder_name: str, dry_run: bool = False) -> str:
        source_path = None
        for root, dirs, files in os.walk(self.target_dir):
            if file_name in files:
                source_path = os.path.join(root, file_name)
                break
                
        if not source_path:
            raise FileNotFoundError(f"File {file_name} not found in {self.target_dir}")

        target_dir_path = os.path.join(self.target_dir, target_folder_name)
        target_path = os.path.join(target_dir_path, file_name)

        if not dry_run:
            if not os.path.exists(target_dir_path):
                os.makedirs(target_dir_path)
            shutil.move(source_path, target_path)

            self.history.append({
                "source": source_path,
                "target": target_path,
                "action": "move"
            })

        return target_path

    def delete_file(self, file_name: str) -> bool:
        """Physically removes the file."""
        source_path = None
        for root, dirs, files in os.walk(self.target_dir):
            if file_name in files:
                source_path = os.path.join(root, file_name)
                break
                
        if not source_path:
            raise FileNotFoundError(f"File {file_name} not found.")

        os.remove(source_path)
        # Note: We don't typically add deletions to history since they cannot be undone via shutil.
        return True

    def undo_last_operations(self) -> int:
        count = 0
        while self.history:
            op = self.history.pop()
            if op["action"] == "move":
                try:
                    if os.path.exists(op["target"]):
                        shutil.move(op["target"], op["source"])
                        count += 1
                except Exception:
                    pass
        return count
