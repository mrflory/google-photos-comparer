# Photo Folder Comparison Tool

A high-performance Python CLI tool designed to compare photos between two directories using content-based hashing. This tool helps you find missing photos and identify duplicates, even when they have different filenames or are stored in different folder structures.

## Features

- **Persistent Hashing Cache**: Automatically caches file hashes based on path, size, and modification time to make subsequent runs near-instant. Caches are stored in a central `.cache/` directory, split by folder hash for better performance.

- **Timestamped Logging**: Saves a complete log of every run in the `logs/` directory.
- **Move Missing Files**: Automatically moves photos not found in the target to a dedicated subfolder (e.g., `source/missing/`) for easier review.
- **Multi-threaded Scanning**: Utilizes your CPU cores to scan large directories in parallel.
- **Fast Mode**: A high-speed mode that uses file size and head/tail hashing.
- **File Name Mode**: Optionally compares files by file name only, without reading their contents.

## Installation

1.  **Clone or download** this repository.
2.  **Create a virtual environment**:
    ```bash
    python -m venv .venv
    ```
3.  **Activate the virtual environment**:
    - Windows: `.venv\Scripts\activate`
    - Linux/macOS: `source .venv/bin/activate`
4.  **Install dependencies**:
    ```bash
    pip install tqdm
    ```

## Usage

Run the tool using the following syntax:

```bash
python photo_compare.py --source "C:\Path\To\Source" --target "D:\Path\To\Target" [OPTIONS]
```

### Arguments

| Flag | Name | Description | Default |
| :--- | :--- | :--- | :--- |
| `-s`, `--source` | Source | **Required**. Path to the folder you want to verify. | N/A |
| `-t`, `--target` | Target | **Required**. Path to the folder where photos should exist. | N/A |
| `--fast` | Fast Mode | Uses head/tail + size hashing. Recommended for large folders. | False |
| `--filename-only` | File Name Only | Matches files by their name, regardless of folder or content. | False |
| `--move` | Move Missing | Moves missing files to a subfolder in source (e.g., `--move missing`). | None |
| `--no-cache` | No Cache | Disables the persistent hashing cache. | False |
| `-a`, `--algorithm`| Algorithm | Hash algorithm to use (`md5` or `sha256`). | `md5` |
| `-e`, `--extensions`| Extensions | Comma-separated list of extensions to scan. | `jpg,jpeg,png,raw` |
| `-o`, `--output` | Output | Optional path to save a detailed results file. | None |
| `-v`, `--verbose` | Verbose | Show detailed debug information during scanning. | False |

### Examples

**Basic comparison:**
```bash
python photo_compare.py -s "C:\Photos\Phone" -t "D:\Photos\Backups\2024"
```

**Using SHA256 and saving results to a file:**
```bash
python photo_compare.py -s "C:\Source" -t "D:\Backup" -a sha256 -o migration_results.txt
```

**Scanning specific file types (e.g., RAW files):**
```bash
python photo_compare.py -s "C:\Photos" -t "D:\Backup" -e cr2,nef,arw
```

**Comparing by file name only:**
```bash
python photo_compare.py -s "C:\Photos" -t "D:\Backup" --filename-only
```

## How it Works

1.  **Scanning**: The tool walks through the source and target folders, collecting all files matching the specified extensions.
2.  **Fingerprinting**: By default, a unique digital fingerprint (hash) is calculated for each file based on its content. With `--filename-only`, the file name is used instead and the file contents are not read.
3.  **Comparison**: The tool compares the source fingerprints or file names against the target entries.
4.  **Reporting**: 
    - Lists files from the source that are missing in the target.
    - Highlights files that exist in multiple locations in the target (potential duplicates).

## Requirements

- Python 3.8 or higher
- `tqdm` library
