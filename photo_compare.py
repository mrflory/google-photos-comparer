import argparse
import hashlib
import os
import json
import logging
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Set, Tuple, Callable, Any
from concurrent.futures import ThreadPoolExecutor

try:
    from tqdm import tqdm
except ImportError:
    tqdm = None

CACHE_DIR = Path(".cache")
OLD_CACHE_FILE = ".photo_cache.json"

class TqdmLoggingHandler(logging.Handler):
    """Logging handler that doesn't break tqdm progress bars."""
    def emit(self, record):
        try:
            msg = self.format(record)
            if tqdm:
                tqdm.write(msg)
            else:
                print(msg)
        except Exception:
            self.handleError(record)

def setup_logging():
    """Setup logging to console and a timestamped file."""
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = log_dir / f"compare_{timestamp}.log"
    
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    
    # Clear existing handlers
    logger.handlers = []
    
    # File handler
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
    logger.addHandler(file_handler)
    
    # Console handler (tqdm-friendly)
    console_handler = TqdmLoggingHandler()
    console_handler.setFormatter(logging.Formatter('%(message)s'))
    logger.addHandler(console_handler)
    
    return log_file

def get_cache_path(root_path: Path) -> Path:
    """Generate a stable cache filename based on the absolute path of the scanned folder."""
    abs_path = str(root_path.absolute())
    path_hash = hashlib.md5(abs_path.encode('utf-8')).hexdigest()
    CACHE_DIR.mkdir(exist_ok=True)
    return CACHE_DIR / f"cache_{path_hash}.json"

def load_cache(root_path: Path) -> Dict[str, Any]:
    """Load the persistent hash cache for a specific folder."""
    cache_file = get_cache_path(root_path)
    
    # Try folder-specific cache first
    if cache_file.exists():
        try:
            with open(cache_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            logging.warning(f"Cache file {cache_file} corrupted, ignoring.")
    
    # Migration/Fallback: Check global cache if it exists
    if os.path.exists(OLD_CACHE_FILE):
        try:
            with open(OLD_CACHE_FILE, 'r', encoding='utf-8') as f:
                global_cache = json.load(f)
                # Filter entries that belong to this root_path
                root_abs = str(root_path.absolute())
                relevant_cache = {k: v for k, v in global_cache.items() if k.startswith(root_abs)}
                if relevant_cache:
                    logging.info(f"Migrated {len(relevant_cache)} entries from legacy cache for {root_path}")
                return relevant_cache
        except (json.JSONDecodeError, OSError):
            pass

    return {}

def save_cache(root_path: Path, cache: Dict[str, Any]):
    """Save the hash cache for a specific folder to disk."""
    if not cache:
        return
        
    cache_file = get_cache_path(root_path)
    try:
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(cache, f, indent=2)
    except OSError as e:
        logging.error(f"Failed to save cache to {cache_file}: {e}")

def get_file_metadata(filepath: Path) -> Tuple[float, int]:
    """Get file mtime and size for cache validation."""
    stat = filepath.stat()
    return stat.st_mtime, stat.st_size

def calculate_full_hash(filepath: Path, algorithm: str = 'md5') -> str:
    """Calculate the full hash of a file."""
    try:
        hash_obj = hashlib.new(algorithm)
        with open(filepath, 'rb') as f:
            for chunk in iter(lambda: f.read(65536), b''):
                hash_obj.update(chunk)
        return hash_obj.hexdigest()
    except (PermissionError, OSError) as e:
        logging.error(f"Error hashing {filepath}: {e}")
        return ""

def calculate_quick_hash(filepath: Path, algorithm: str = 'md5') -> str:
    """Calculate a quick hash based on file size, header, and footer."""
    try:
        mtime, file_size = get_file_metadata(filepath)
        
        # If file is very small, just hash the whole thing
        if file_size <= 131072: # 128KB
            return calculate_full_hash(filepath, algorithm)
            
        hash_obj = hashlib.new(algorithm)
        # Include size and mtime in the hash base
        hash_obj.update(str(file_size).encode())
        
        with open(filepath, 'rb') as f:
            # Read first 64KB
            hash_obj.update(f.read(65536))
            # Seek to last 64KB
            f.seek(-65536, os.SEEK_END)
            hash_obj.update(f.read(65536))
            
        return hash_obj.hexdigest()
    except (PermissionError, OSError) as e:
        logging.error(f"Error quick-hashing {filepath}: {e}")
        return ""

def scan_folder(folder_path: Path, extensions: List[str], algorithm: str, is_fast: bool, use_cache: bool, cache: Dict[str, Any], desc: str = "Scanning", filename_only: bool = False) -> Dict[str, List[Path]]:
    """Recursively scan a folder and group by hash or file name."""
    results = {}
    all_files = []
    
    for root, _, files in os.walk(folder_path):
        root_path = Path(root)
        for name in files:
            if any(name.lower().endswith(f".{ext}") for ext in extensions):
                all_files.append(root_path / name)

    if not all_files:
        return {}

    new_cache_entries = {}
    mode_key = "fast" if is_fast else "full"
    
    if tqdm:
        pbar = tqdm(total=len(all_files), desc=desc, unit="file")
    else:
        logging.info(f"{desc}...")
        pbar = None

    def process_file(file_path: Path):
        nonlocal cache

        if filename_only:
            if pbar: pbar.update(1)
            return file_path.name, file_path

        abs_path = str(file_path.absolute())
        
        try:
            mtime, size = get_file_metadata(file_path)
        except (PermissionError, OSError):
            if pbar: pbar.update(1)
            return None, file_path

        # Cache check
        if use_cache and abs_path in cache:
            entry = cache[abs_path]
            if (entry.get("mtime") == mtime and 
                entry.get("size") == size and 
                entry.get("algo") == algorithm and
                entry.get("mode") == mode_key):
                if pbar: pbar.update(1)
                return entry["hash"], file_path

        # Calculate hash
        if is_fast:
            h = calculate_quick_hash(file_path, algorithm)
        else:
            h = calculate_full_hash(file_path, algorithm)
            
        if h:
            entry = {
                "hash": h,
                "mtime": mtime,
                "size": size,
                "algo": algorithm,
                "mode": mode_key
            }
            if pbar: pbar.update(1)
            return h, (file_path, abs_path, entry)
        
        if pbar: pbar.update(1)
        return None, file_path

    with ThreadPoolExecutor(max_workers=os.cpu_count() * 2) as executor:
        for result_key, data in executor.map(process_file, all_files):
            if result_key:
                if isinstance(data, tuple):
                    file_path, abs_path, entry = data
                    new_cache_entries[abs_path] = entry
                else:
                    file_path = data
                
                if result_key not in results:
                    results[result_key] = []
                results[result_key].append(file_path)

    if pbar: pbar.close()
    
    if use_cache:
        cache.update(new_cache_entries)
        
    return results

def handle_missing_files(missing: List[Path], source_dir: Path, target_subfolder: str, action: str = 'move'):
    """Move or copy missing files to a subfolder relative to each file's location."""
    action_str = "Moving" if action == 'move' else "Copying"
    logging.info(f"{action_str} {len(missing)} missing files to relative '{target_subfolder}' subfolders...")
    
    processed_count = 0
    for file_path in missing:
        try:
            # Determine target directory relative to the file itself
            move_dir = file_path.parent / target_subfolder
            move_dir.mkdir(exist_ok=True)
            
            # Don't process if already in target subfolder (though unlikely for missing files)
            if target_subfolder in file_path.parts:
                continue
                
            dest = move_dir / file_path.name
            # Handle filename collisions in target folder
            if dest.exists():
                timestamp = datetime.now().strftime("%H%M%S")
                dest = move_dir / f"{file_path.stem}_{timestamp}{file_path.suffix}"
            
            if action == 'move':
                shutil.move(str(file_path), str(dest))
            else:
                shutil.copy2(str(file_path), str(dest))
                
            processed_count += 1
        except Exception as e:
            logging.error(f"Failed to {action} {file_path}: {e}")
            
    success_str = "moved" if action == 'move' else "copied"
    logging.info(f"Successfully {success_str} {processed_count} files.")

def main():
    parser = argparse.ArgumentParser(description="Compare photos in two folders by content hash.")
    parser.add_argument("-s", "--source", required=True, help="Source folder path")
    parser.add_argument("-t", "--target", required=True, help="Target folder path")
    parser.add_argument("-a", "--algorithm", default="md5", choices=["md5", "sha256"], help="Hash algorithm")
    parser.add_argument("-e", "--extensions", default="jpg,jpeg,png,raw,heic,heif,mov,mp4", help="Comma-separated extensions")
    parser.add_argument("-o", "--output", help="Optional summary result file")
    parser.add_argument("--fast", action="store_true", help="Fast mode: Head/Tail + Size hashing")
    parser.add_argument("--filename-only", action="store_true", help="Compare files by file name only; do not hash their contents")
    parser.add_argument("--no-cache", action="store_true", help="Disable persistent hashing cache")
    parser.add_argument("--move", nargs='?', const='missing', help="Move missing files to subfolder relative to file location (default: 'missing')")
    parser.add_argument("--copy", nargs='?', const='missing', help="Copy missing files to subfolder relative to file location (default: 'missing')")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    log_file = setup_logging()
    logging.info(f"Session started. Log: {log_file}")
    
    source_path = Path(args.source)
    target_path = Path(args.target)
    extensions = [ext.strip().lower() for ext in args.extensions.split(",")]
    
    if not source_path.exists() or not source_path.is_dir():
        logging.error(f"Source path {source_path} is invalid.")
        sys.exit(1)
    if not target_path.exists() or not target_path.is_dir():
        logging.error(f"Target path {target_path} is invalid.")
        sys.exit(1)
        
    use_cache = not args.no_cache and not args.filename_only
    source_cache = load_cache(source_path) if use_cache else {}
    target_cache = load_cache(target_path) if use_cache else {}
    
    if args.filename_only:
        mode_str = "FILE NAME ONLY"
    else:
        mode_str = "FAST (Head/Tail + Size)" if args.fast else "FULL (Complete Content)"
    logging.info(f"Mode: {mode_str} | Algorithm: {args.algorithm} | Cache: {'Enabled' if use_cache else 'Disabled'}")
    
    logging.info(f"\nScanning source: {source_path}")
    source_data = scan_folder(source_path, extensions, args.algorithm, args.fast, use_cache, source_cache, desc="Scanning source", filename_only=args.filename_only)
    
    logging.info(f"\nScanning target: {target_path}")
    target_data = scan_folder(target_path, extensions, args.algorithm, args.fast, use_cache, target_cache, desc="Scanning target", filename_only=args.filename_only)
    
    if use_cache:
        save_cache(source_path, source_cache)
        save_cache(target_path, target_cache)
        
    missing, duplicates = ([], {})
    if source_data:
        # Core comparison
        for s_hash, s_paths in source_data.items():
            if s_hash not in target_data:
                missing.extend(s_paths)
            else:
                if len(target_data[s_hash]) > 1:
                    duplicates[s_hash] = target_data[s_hash]

    total_source_files = sum(len(paths) for paths in source_data.values())
    
    # Final Reporting
    logging.info("\nResults:")
    logging.info("========")
    if not missing:
        logging.info(f"✓ All {total_source_files} source files found in target")
    else:
        logging.info(f"✗ {len(missing)} source files NOT found in target:")
        for path in missing:
            logging.info(f"  - {path}")
            
    if duplicates:
        duplicate_label = "file names" if args.filename_only else "unique hashes"
        logging.info(f"\nDuplicates in target ({len(duplicates)} {duplicate_label} with multiple locations):")
        for key, paths in duplicates.items():
            location = f"File name {key}" if args.filename_only else f"Hash {key[:8]}..."
            logging.info(f"  {location} at: {', '.join(str(p) for p in paths)}")

    if args.move and missing:
        handle_missing_files(missing, source_path, args.move, action='move')
    elif args.copy and missing:
        handle_missing_files(missing, source_path, args.copy, action='copy')

    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(f"Photo Comparison Report\n")
            f.write(f"=======================\n")
            f.write(f"Source: {source_path}\n")
            f.write(f"Target: {target_path}\n\n")
            f.write(f"Comparison mode: {'file name only' if args.filename_only else 'content hash'}\n\n")
            f.write(f"Missing Files ({len(missing)}):\n")
            for path in missing:
                f.write(f"  {path}\n")
            if duplicates:
                f.write(f"\nDuplicates in Target ({len(duplicates)}):\n")
                for key, paths in duplicates.items():
                    label = "File name" if args.filename_only else "Hash"
                    f.write(f"  {label}: {key}\n")
                    for p in paths:
                        f.write(f"    - {p}\n")
        logging.info(f"Summary saved to {args.output}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logging.info("\nOperation cancelled by user.")
        sys.exit(0)
