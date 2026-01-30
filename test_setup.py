import os
import shutil
from pathlib import Path

def setup_test_folders():
    source = Path("test_source")
    target = Path("test_target")
    
    # Clean up
    if source.exists(): shutil.rmtree(source)
    if target.exists(): shutil.rmtree(target)
    
    source.mkdir()
    target.mkdir()
    
    # 1. File exists in both (same content)
    with open(source / "image1.jpg", "w") as f: f.write("content1")
    with open(target / "image1_copy.jpg", "w") as f: f.write("content1")
    
    # 2. File exists in source but not target
    with open(source / "missing.jpg", "w") as f: f.write("unique_content")
    
    # 3. Duplicate in target
    with open(source / "dup.jpg", "w") as f: f.write("content_dup")
    with open(target / "dup1.jpg", "w") as f: f.write("content_dup")
    with open(target / "dup2.jpg", "w") as f: f.write("content_dup")
    
    # 4. Folder structure
    sub = target / "subdir"
    sub.mkdir()
    with open(sub / "nested.jpg", "w") as f: f.write("content1") # same as image1.jpg
    
    print("Test folders created.")

if __name__ == "__main__":
    setup_test_folders()
