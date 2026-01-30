# Photo Folder Comparison Tool - Implementation Plan

## Overview
Create a Python CLI tool that compares photos in a source folder against a target folder (with different structures) using file hash comparison, with proper argument parsing for reusability.

## Requirements
- Compare files by hash (content-based, not just filename)
- Support different folder structures between source and target
- Command-line interface with argument parsing
- Clear progress indication for large photo collections
- Detailed reporting of results
- Option to save results to a file

## Implementation Steps

### 1. Setup and Dependencies
- Use Python 3.8+ (should work with your existing setup)
- Required libraries: `argparse` (built-in), `pathlib` (built-in), `hashlib` (built-in)
- Optional: `tqdm` for progress bars (install via pip if desired)

### 2. Core Functionality

#### Arguments to support:
- `--source` / `-s`: Source folder path (required)
- `--target` / `-t`: Target folder path (required)
- `--algorithm` / `-a`: Hash algorithm (default: md5, options: md5, sha256)
- `--output` / `-o`: Output file for results (optional)
- `--extensions` / `-e`: File extensions to include (default: common image formats)
- `--verbose` / `-v`: Verbose output flag

#### Core functions needed:
1. `calculate_file_hash(filepath, algorithm='md5')` - Calculate hash for a single file
2. `scan_folder(folder_path, extensions)` - Recursively scan folder and return dict of {hash: [file_paths]}
3. `compare_folders(source_dict, target_dict)` - Find missing and duplicate files
4. `format_results(missing, duplicates)` - Format results for display
5. `save_results(results, output_file)` - Save results to file

### 3. Output Format

**Console output:**
- Summary statistics (total files, missing files, duplicates found)
- List of missing files with their source paths
- Optional: List of files that exist in target (with paths)
- Color coding if possible (green for found, red for missing)

**File output (if --output specified):**
- Timestamp of comparison
- Source and target paths
- Missing files section
- Duplicate files section (same hash, multiple locations)
- Summary statistics

### 4. Edge Cases to Handle
- Empty folders
- Inaccessible files (permissions)
- Invalid paths
- Large files (progress indication)
- Same file in multiple target locations (duplicates)

### 5. Example Usage
```bash
# Basic usage
python photo_compare.py -s "C:\source\photos" -t "D:\backup\2024"

# With specific extensions and output file
python photo_compare.py -s "C:\source" -t "D:\target" -e jpg,png,raw -o results.txt

# Verbose with SHA256
python photo_compare.py -s "C:\source" -t "D:\target" -a sha256 -v
```

### 6. File Structure
```
photo_compare.py (single file implementation)
```

## Expected Output Example
```
Scanning source folder...
Found 1,247 files

Scanning target folder...
Found 3,891 files

Comparing files...

Results:
========
✓ All 1,247 source files found in target
✗ 12 source files NOT found in target:

Missing files:
  C:\source\IMG_2023.jpg (hash: a1b2c3d4...)
  C:\source\vacation\sunset.png (hash: e5f6g7h8...)
  ...

Duplicates in target (same hash, multiple locations):
  beach.jpg found at:
    - D:\target\2024\07\beach.jpg
    - D:\target\2024\08\favorites\beach.jpg
```

## Implementation Notes
- Use pathlib.Path for cross-platform compatibility
- Read files in chunks for hash calculation (memory efficient)
- Consider adding a dry-run mode
- Handle CTRL+C gracefully
- Add basic logging for debugging