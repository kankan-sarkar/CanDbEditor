# Canmatrix GUI Application

A comprehensive GUI application for working with DBC files using the canmatrix library.

## Features

### 1. DBC Export to Other Formats
- Convert DBC files to various formats: ARXML, XLSX, SYM, KCD, JSON, YAML, CSV
- Easy format selection with dropdown menu
- Browse and select output directory
- Real-time status updates

### 2. DBC File Merging
- Merge multiple DBC files into a single file
- Add/remove files from merge list
- Duplicate message detection and handling
- ECU preservation during merge

### 3. Cherry Picking
- Load a DBC file and view all messages
- Select specific messages for export
- Interactive message tree with checkboxes
- Export selected messages with all relevant information
- Message details include ID, name, size, and sender

### 4. DBC Consistency Check
- Comprehensive consistency analysis
- Checks for:
  - Duplicate message IDs
  - Duplicate message names
  - Signal overlaps within messages
  - Empty messages (messages without signals)
- Detailed report with statistics and issue summary

### 5. Debug & Status Logging
- Real-time debug information
- Timestamped log entries
- Color-coded message types (INFO, WARNING, ERROR, SUCCESS)
- Scrollable log window with clear function

### 6. Theme Profiles
- Built-in Light, Dark, and Midnight themes
- Switchable via the View → Theme menu with instant preview
- Applies to all widgets including logs and tree views

## Installation

1. Ensure you have Python 3.7+ installed
2. Install required packages:
   ```
   pip install -r requirements.txt
   ```
3. (Required for running tests, packaging, or building executables) Install the developer tooling used by the pre-commit hooks and secret scanner:
   ```
   pip install -r requirements-dev.txt
   ```

## Usage

1. Run the application:
   ```
   python canmatrix_gui.py
   ```

2. Load a DBC file using "File -> Open DBC File" or the "Load DBC File" button

3. Use the tabbed interface to access different features:
   - **DBC Export**: Convert DBC to other formats
   - **DBC Merge**: Combine multiple DBC files
   - **Cherry Picking**: Select and export specific messages
   - **Consistency Check**: Analyze DBC file for issues
   - **Themes**: View → Theme lets you toggle Light, Dark, or Midnight palettes on the fly

## Interface Overview

### Main Window
- File loading section at the top
- Tabbed interface for different features
- Debug/Status log at the bottom

### Export Tab
- Format selection dropdown
- Output directory browser
- Export button with progress feedback

### Merge Tab
- File list management (add/remove files)
- Output file selection
- Merge operation with conflict detection

### Cherry Picking Tab
- Interactive message tree
- Select/deselect individual or all messages
- Export selected messages to new DBC file

### Consistency Check Tab
- One-click consistency analysis
- Detailed results display
- Issue categorization and statistics

## Technical Details

- Built with Python and Tkinter for cross-platform compatibility
- Uses canmatrix CLI (`canconvert`) for DBC file processing
- Threaded operations to prevent UI freezing
- Comprehensive error handling and user feedback
- Leverages subprocess calls to canmatrix command-line tools for robust file conversion
- Depends on `openpyxl` for Excel/XLSX exports and includes automated `pytest` coverage for helpers

## Supported Formats

**Export formats:**
- ARXML (Automotive Open System Architecture)
- XLSX (Excel spreadsheet)
- SYM (CANoe/CANalyzer symbol file)
- KCD (Kayak CAN database)
- JSON (JavaScript Object Notation)
- YAML (YAML Ain't Markup Language)
- CSV (Comma Separated Values)

## Error Handling

The application includes robust error handling for:
- Invalid DBC files
- File I/O errors
- Format conversion issues
- Missing dependencies
- User input validation

All errors are logged in the debug window with detailed information to help users troubleshoot issues.

## Testing

Run the automated helper tests with:

```bash
python -m pytest
```

## Packaging & Release

- Build source and wheel artifacts (after installing `requirements-dev.txt`):
   ```bash
   python -m build
   ```
- Install the package locally from the generated wheel for smoke testing:
   ```bash
   pip install dist/canmatrix_gui-1.0.0-py3-none-any.whl
   ```
- Publish the artifacts to your preferred index (e.g., TestPyPI/PyPI) using `twine` if desired.

## Standalone Executable (PyInstaller)

Create a portable Windows executable that bundles Python and all dependencies. Requires the dev requirements.

```bash
pyinstaller --clean --noconfirm pyinstaller.spec
```

The resulting binary lives in `dist/canmatrix-gui/canmatrix-gui.exe`.

## Development

- Install the developer requirements (see above) and then enable the git hooks:
   ```bash
   pre-commit install
   ```
- Run the full hook suite at any time with:
   ```bash
   pre-commit run --all-files
   ```
- The repository includes a `.secrets.baseline` managed by `detect-secrets`. Regenerate it whenever legitimate credentials change:
   ```bash
   detect-secrets scan > .secrets.baseline
   git add .secrets.baseline
   ```
   Always review the diff to make sure only intentional findings are whitelisted in the baseline.

## Attribution

This application builds upon the [canmatrix](https://github.com/ebroecker/canmatrix) project (BSD-3-Clause, © 2013 Eduard Broecker and contributors). Refer to the upstream repository for the full license text. All conversions in this GUI are delegated to the official `canmatrix` CLI utilities to respect their original implementation and licensing.

## Requirements

- Python 3.7+
- canmatrix library
- tkinter (usually included with Python)

## Version

Current version: 1.0

## License

This project is released under the MIT License (see `LICENSE`). The GUI bundles and credits the upstream BSD-licensed [canmatrix](https://github.com/ebroecker/canmatrix) project.