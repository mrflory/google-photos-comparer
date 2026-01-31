import os
import shutil
import subprocess
from pathlib import Path

def setup_test_environment():
    base = Path("test_fix_env")
    source = base / "source"
    target = base / "target"
    
    if base.exists():
        shutil.rmtree(base)
        
    source.mkdir(parents=True)
    target.mkdir(parents=True)
    
    # Create structure
    # sub1/file1.jpg -> missing
    # sub2/nested/file2.jpg -> missing
    # file3.jpg -> exists in target
    
    (source / "sub1").mkdir()
    (source / "sub2" / "nested").mkdir(parents=True)
    
    with open(source / "sub1" / "file1.jpg", "w") as f: f.write("content1")
    with open(source / "sub2" / "nested" / "file2.jpg", "w") as f: f.write("content2")
    with open(source / "file3.jpg", "w") as f: f.write("content3")
    with open(target / "file3.jpg", "w") as f: f.write("content3")
    
    return source, target

def run_compare(source, target, extra_args=[]):
    cmd = ["python", "photo_compare.py", "-s", str(source), "-t", str(target)] + extra_args
    print(f"Running: {' '.join(cmd)}")
    subprocess.run(cmd, capture_output=True, text=True)

def verify_results(source, action, subfolder="missing"):
    # Expected:
    # source/sub1/missing/file1.jpg
    # source/sub2/nested/missing/file2.jpg
    
    f1 = source / "sub1" / subfolder / "file1.jpg"
    f2 = source / "sub2" / "nested" / subfolder / "file2.jpg"
    
    orig_f1 = source / "sub1" / "file1.jpg"
    orig_f2 = source / "sub2" / "nested" / "file2.jpg"
    
    success = True
    if not f1.exists():
        print(f"FAIL: {f1} does not exist")
        success = False
    if not f2.exists():
        print(f"FAIL: {f2} does not exist")
        success = False
        
    if action == "move":
        if orig_f1.exists():
            print(f"FAIL: Original {orig_f1} still exists after move")
            success = False
        if orig_f2.exists():
            print(f"FAIL: Original {orig_f2} still exists after move")
            success = False
    elif action == "copy":
        if not orig_f1.exists():
            print(f"FAIL: Original {orig_f1} missing after copy")
            success = False
        if not orig_f2.exists():
            print(f"FAIL: Original {orig_f2} missing after copy")
            success = False
            
    return success

if __name__ == "__main__":
    print("Testing --move...")
    source, target = setup_test_environment()
    run_compare(source, target, ["--move"])
    if verify_results(source, "move"):
        print("PASS: --move relative works")
    else:
        print("FAIL: --move relative failed")
        
    print("\nTesting --copy...")
    source, target = setup_test_environment()
    run_compare(source, target, ["--copy", "not_found"])
    if verify_results(source, "copy", "not_found"):
        print("PASS: --copy relative works with custom folder name")
    else:
        print("FAIL: --copy relative failed")
