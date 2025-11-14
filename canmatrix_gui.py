#!/usr/bin/env python3
"""
Canmatrix GUI Application
A comprehensive GUI tool for working with DBC files using canmatrix library.

Features:
1. DBC Export to other formats
2. DBC Merging
3. Cherry Picking (selective message export)
4. DBC Consistency Check
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import os
import sys
import threading
import datetime
import subprocess
import shutil
from typing import Dict, List

try:
    import canmatrix.formats.dbc as dbc_parser
except ImportError:
    messagebox.showerror("Import Error", "Canmatrix library not found. Please install it using 'pip install canmatrix'")
    sys.exit(1)


THEME_PALETTES: Dict[str, Dict[str, str]] = {
    "light": {
        "background": "#f5f5f5",
        "widget": "#ffffff",
        "text": "#1a1a1a",
        "accent": "#0066cc",
        "accent_hover": "#004f99",
        "border": "#d0d0d0",
        "log_background": "#ffffff",
        "log_foreground": "#1a1a1a",
        "tree_selected": "#d0e2ff"
    },
    "dark": {
        "background": "#1f252b",
        "widget": "#2b3138",
        "text": "#f5f5f5",
        "accent": "#4dabf7",
        "accent_hover": "#1c7ed6",
        "border": "#3a3f45",
        "log_background": "#0f1113",
        "log_foreground": "#f0f0f0",
        "tree_selected": "#2b5070"
    },
    "midnight": {
        "background": "#101419",
        "widget": "#161b22",
        "text": "#e6edf3",
        "accent": "#9d4edd",
        "accent_hover": "#7b2cbf",
        "border": "#2c2f36",
        "log_background": "#0d1117",
        "log_foreground": "#c9d1d9",
        "tree_selected": "#2a1f3d"
    }
}

DEFAULT_THEME = "light"


def get_theme_palette(theme_name: str) -> Dict[str, str]:
    """Return palette for theme."""
    try:
        # return copy to avoid accidental mutation
        return dict(THEME_PALETTES[theme_name])
    except KeyError as exc:
        raise ValueError(f"Unknown theme '{theme_name}'") from exc


def build_export_command(python_executable: str, input_path: str, output_path: str) -> List[str]:
    """Build the CLI command used for export."""
    if not python_executable or not input_path or not output_path:
        raise ValueError("Executable, input path, and output path are required")
    
    # Check if running from PyInstaller bundle
    if getattr(sys, 'frozen', False):
        # When frozen, try to find system python to avoid recursive calls
        import subprocess
        python_candidates = ['python', 'python3', 'py']
        
        for python_cmd in python_candidates:
            try:
                result = subprocess.run([python_cmd, '--version'], capture_output=True, text=True, timeout=5)
                if result.returncode == 0 and 'Python' in result.stdout:
                    return [python_cmd, '-m', 'canmatrix.cli.convert', input_path, output_path]
            except:
                continue
        
        # If no system python found, we'll need to do conversion in-process
        # This is handled in the calling code by catching the exception
        raise RuntimeError("No system Python found for conversion")
    else:
        # Normal Python execution
        return [
            python_executable,
            '-m',
            'canmatrix.cli.convert',
            input_path,
            output_path
        ]


def convert_dbc_direct(input_path: str, output_path: str) -> bool:
    """Direct conversion using canmatrix library without subprocess."""
    try:
        import canmatrix
        import canmatrix.formats
        
        # Load the DBC database
        db = canmatrix.formats.loadp(input_path)
        
        # Save in the target format
        canmatrix.formats.dumpp(db, output_path)
        return True
    except Exception:
        return False


class CanmatrixGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Canmatrix GUI - DBC File Manager")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 600)
        
        # Variables
        self.current_db = None
        self.current_file_path = None
        self.selected_messages = {}
        self.theme_palettes = THEME_PALETTES
        self.style = ttk.Style()
        self.style.theme_use('clam')
        self.theme_var = tk.StringVar(value=DEFAULT_THEME)
        self.current_theme = self.theme_var.get()
        
        # Configure style
        self.setup_styles()
        
        # Create main interface
        self.create_menu()
        self.create_main_interface()
        self.apply_theme(self.current_theme)
        
        # Status
        self.log_message("Application started successfully")
    
    def setup_styles(self):
        """Configure TTK styles"""
        self.style.configure('Title.TLabel', font=('Arial', 12, 'bold'))
        self.style.configure('Status.TLabel', font=('Arial', 10, 'bold'))
        self.style.configure('Error.TLabel', font=('Arial', 10, 'bold'))
        self.style.configure('Success.TLabel', font=('Arial', 10, 'bold'))

    def apply_theme(self, theme_name: str):
        """Apply color palette to the UI."""
        palette = get_theme_palette(theme_name)
        self.current_theme = theme_name

        # Base backgrounds
        self.root.configure(bg=palette['background'])
        for style_name in ('TFrame', 'TLabel', 'TLabelframe', 'TLabelframe.Label'):
            self.style.configure(style_name, background=palette['background'], foreground=palette['text'])

        # Specialized labels
        self.style.configure('Title.TLabel', background=palette['background'], foreground=palette['text'])
        self.style.configure('Status.TLabel', background=palette['background'], foreground=palette['accent'])
        self.style.configure('Error.TLabel', background=palette['background'], foreground='#ff6b6b')
        self.style.configure('Success.TLabel', background=palette['background'], foreground='#2f9e44')

        # Buttons and inputs
        self.style.configure('TButton', background=palette['widget'], foreground=palette['text'], bordercolor=palette['border'])
        self.style.map('TButton', background=[('active', palette['accent'])], foreground=[('active', palette['background'])])
        self.style.configure('TEntry', fieldbackground=palette['widget'], foreground=palette['text'])
        self.style.configure('TCombobox', fieldbackground=palette['widget'], foreground=palette['text'], background=palette['widget'])

        # Notebook & tabs
        self.style.configure('TNotebook', background=palette['background'], bordercolor=palette['border'])
        self.style.configure('TNotebook.Tab', background=palette['widget'], foreground=palette['text'])
        self.style.map('TNotebook.Tab', background=[('selected', palette['background'])])

        # Treeview
        self.style.configure('Treeview', background=palette['widget'], fieldbackground=palette['widget'], foreground=palette['text'], bordercolor=palette['border'])
        self.style.map('Treeview', background=[('selected', palette['tree_selected'])], foreground=[('selected', palette['text'])])
        self.style.configure('Treeview.Heading', background=palette['widget'], foreground=palette['text'])

        # Text widgets
        if hasattr(self, 'debug_text'):
            self.debug_text.configure(bg=palette['log_background'], fg=palette['log_foreground'], insertbackground=palette['log_foreground'])
        if hasattr(self, 'consistency_text'):
            self.consistency_text.configure(bg=palette['log_background'], fg=palette['log_foreground'], insertbackground=palette['log_foreground'])

    def on_theme_change(self, theme_name: str):
        """Handle theme switching from the menu."""
        try:
            if theme_name != self.current_theme:
                self.apply_theme(theme_name)
                self.theme_var.set(theme_name)
                self.log_message(f"Theme changed to {theme_name.title()}")
        except ValueError as exc:
            messagebox.showerror("Theme Error", str(exc))
    
    def create_menu(self):
        """Create application menu"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Open DBC File", command=self.load_dbc_file)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)

        # View menu
        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="View", menu=view_menu)
        for theme_name, label in (("light", "Light"), ("dark", "Dark"), ("midnight", "Midnight")):
            view_menu.add_radiobutton(
                label=f"{label} Theme",
                variable=self.theme_var,
                value=theme_name,
                command=lambda name=theme_name: self.on_theme_change(name)
            )
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="About", command=self.show_about)
    
    def create_main_interface(self):
        """Create the main tabbed interface"""
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky="NSEW")
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        # File selection frame
        file_frame = ttk.LabelFrame(main_frame, text="DBC File", padding="5")
        file_frame.grid(row=0, column=0, sticky="WE", pady=(0, 10))
        file_frame.columnconfigure(1, weight=1)
        
        ttk.Button(file_frame, text="Load DBC File", command=self.load_dbc_file).grid(row=0, column=0, padx=(0, 10))
        self.file_label = ttk.Label(file_frame, text="No file loaded", style='Status.TLabel')
        self.file_label.grid(row=0, column=1, sticky="WE")
        
        # Create notebook for tabs
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.grid(row=1, column=0, sticky="NSEW")
        
        # Create tabs
        self.create_export_tab()
        self.create_merge_tab()
        self.create_cherry_picking_tab()
        self.create_consistency_tab()
        
        # Debug/Status frame
        debug_frame = ttk.LabelFrame(main_frame, text="Debug & Status", padding="5")
        debug_frame.grid(row=2, column=0, sticky="NSEW", pady=(10, 0))
        debug_frame.columnconfigure(0, weight=1)
        debug_frame.rowconfigure(0, weight=1)
        
        self.debug_text = scrolledtext.ScrolledText(debug_frame, height=8, wrap=tk.WORD)
        self.debug_text.grid(row=0, column=0, sticky="NSEW")
        
        # Clear debug button
        ttk.Button(debug_frame, text="Clear Log", command=self.clear_debug).grid(row=1, column=0, pady=(5, 0))
    
    def create_export_tab(self):
        """Create DBC export tab"""
        export_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(export_frame, text="DBC Export")
        
        # Title
        ttk.Label(export_frame, text="Export DBC to Other Formats", style='Title.TLabel').grid(row=0, column=0, columnspan=2, pady=(0, 20))
        
        # Format selection
        ttk.Label(export_frame, text="Output Format:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.export_format = ttk.Combobox(export_frame, values=[
            'dbc', 'dbf', 'kcd', 'arxml', 'xlsx', 'sym', 'json', 'yaml', 'csv'
        ], state='readonly', width=20)
        self.export_format.grid(row=1, column=1, sticky="WE", pady=5, padx=(10, 0))
        self.export_format.set('dbc')
        
        # Output directory
        ttk.Label(export_frame, text="Output Directory:").grid(row=2, column=0, sticky=tk.W, pady=5)
        output_frame = ttk.Frame(export_frame)
        output_frame.grid(row=2, column=1, sticky="WE", pady=5, padx=(10, 0))
        output_frame.columnconfigure(0, weight=1)
        
        self.export_output_path = tk.StringVar()
        ttk.Entry(output_frame, textvariable=self.export_output_path).grid(row=0, column=0, sticky="WE", padx=(0, 10))
        ttk.Button(output_frame, text="Browse", command=self.select_export_output_dir).grid(row=0, column=1)
        
        # Export button
        ttk.Button(export_frame, text="Export DBC", command=self.export_dbc).grid(row=3, column=0, columnspan=2, pady=20)
        
        # Configure grid weights
        export_frame.columnconfigure(1, weight=1)
    
    def create_merge_tab(self):
        """Create DBC merging tab"""
        merge_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(merge_frame, text="DBC Merge")
        
        # Title
        ttk.Label(merge_frame, text="Merge Multiple DBC Files", style='Title.TLabel').grid(row=0, column=0, columnspan=2, pady=(0, 20))
        
        # File list
        ttk.Label(merge_frame, text="DBC Files to Merge:").grid(row=1, column=0, sticky="WN", pady=5)
        
        list_frame = ttk.Frame(merge_frame)
        list_frame.grid(row=1, column=1, sticky="NSEW", pady=5, padx=(10, 0))
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)
        
        self.merge_files_listbox = tk.Listbox(list_frame, height=8)
        self.merge_files_listbox.grid(row=0, column=0, sticky="NSEW")
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.merge_files_listbox.yview)
        scrollbar.grid(row=0, column=1, sticky="NS")
        self.merge_files_listbox.configure(yscrollcommand=scrollbar.set)
        
        # Buttons
        button_frame = ttk.Frame(merge_frame)
        button_frame.grid(row=2, column=1, sticky="WE", pady=10, padx=(10, 0))
        
        ttk.Button(button_frame, text="Add Files", command=self.add_merge_files).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="Remove Selected", command=self.remove_merge_file).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="Clear All", command=self.clear_merge_files).pack(side=tk.LEFT)
        
        # Output file
        ttk.Label(merge_frame, text="Output File:").grid(row=3, column=0, sticky=tk.W, pady=5)
        output_frame = ttk.Frame(merge_frame)
        output_frame.grid(row=3, column=1, sticky="WE", pady=5, padx=(10, 0))
        output_frame.columnconfigure(0, weight=1)
        
        self.merge_output_path = tk.StringVar()
        ttk.Entry(output_frame, textvariable=self.merge_output_path).grid(row=0, column=0, sticky="WE", padx=(0, 10))
        ttk.Button(output_frame, text="Browse", command=self.select_merge_output_file).grid(row=0, column=1)
        
        # Merge button
        ttk.Button(merge_frame, text="Merge DBC Files", command=self.merge_dbc_files).grid(row=4, column=0, columnspan=2, pady=20)
        
        # Configure grid weights
        merge_frame.columnconfigure(1, weight=1)
        merge_frame.rowconfigure(1, weight=1)
        
        # Store merge file paths
        self.merge_file_paths = []
    
    def create_cherry_picking_tab(self):
        """Create cherry picking tab"""
        cherry_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(cherry_frame, text="Cherry Picking")
        
        # Configure grid weights
        cherry_frame.columnconfigure(0, weight=1)
        cherry_frame.rowconfigure(1, weight=1)
        
        # Title
        ttk.Label(cherry_frame, text="Select Messages to Export", style='Title.TLabel').grid(row=0, column=0, pady=(0, 20))
        
        # Messages frame
        messages_frame = ttk.LabelFrame(cherry_frame, text="Available Messages", padding="5")
        messages_frame.grid(row=1, column=0, sticky="NSEW")
        messages_frame.columnconfigure(0, weight=1)
        messages_frame.rowconfigure(0, weight=1)
        
        # Create treeview for messages
        self.messages_tree = ttk.Treeview(messages_frame, columns=('ID', 'Name', 'Size', 'Sender'), show='tree headings')
        self.messages_tree.grid(row=0, column=0, sticky="NSEW")
        
        # Configure columns
        self.messages_tree.heading('#0', text='Select')
        self.messages_tree.heading('ID', text='Message ID')
        self.messages_tree.heading('Name', text='Message Name')
        self.messages_tree.heading('Size', text='Size (bytes)')
        self.messages_tree.heading('Sender', text='Sender')
        
        self.messages_tree.column('#0', width=80)
        self.messages_tree.column('ID', width=100)
        self.messages_tree.column('Name', width=200)
        self.messages_tree.column('Size', width=100)
        self.messages_tree.column('Sender', width=150)
        
        # Scrollbar for treeview
        tree_scrollbar = ttk.Scrollbar(messages_frame, orient=tk.VERTICAL, command=self.messages_tree.yview)
        tree_scrollbar.grid(row=0, column=1, sticky="NS")
        self.messages_tree.configure(yscrollcommand=tree_scrollbar.set)
        
        # Buttons frame
        cherry_buttons_frame = ttk.Frame(cherry_frame)
        cherry_buttons_frame.grid(row=2, column=0, pady=10)
        
        ttk.Button(cherry_buttons_frame, text="Select All", command=self.select_all_messages).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(cherry_buttons_frame, text="Deselect All", command=self.deselect_all_messages).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(cherry_buttons_frame, text="Export Selected", command=self.export_selected_messages).pack(side=tk.LEFT)
        
        # Bind click event
        self.messages_tree.bind('<Button-1>', self.on_message_click)
    
    def create_consistency_tab(self):
        """Create DBC consistency check tab"""
        consistency_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(consistency_frame, text="Consistency Check")
        
        # Configure grid weights
        consistency_frame.columnconfigure(0, weight=1)
        consistency_frame.rowconfigure(1, weight=1)
        
        # Title
        ttk.Label(consistency_frame, text="DBC File Consistency Check", style='Title.TLabel').grid(row=0, column=0, pady=(0, 20))
        
        # Check button
        ttk.Button(consistency_frame, text="Run Consistency Check", command=self.run_consistency_check).grid(row=1, column=0, pady=10)
        
        # Results frame
        results_frame = ttk.LabelFrame(consistency_frame, text="Check Results", padding="5")
        results_frame.grid(row=2, column=0, sticky="NSEW", pady=(10, 0))
        results_frame.columnconfigure(0, weight=1)
        results_frame.rowconfigure(0, weight=1)
        
        self.consistency_text = scrolledtext.ScrolledText(results_frame, wrap=tk.WORD)
        self.consistency_text.grid(row=0, column=0, sticky="NSEW")
    
    def log_message(self, message, message_type="INFO"):
        """Add message to debug log"""
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        formatted_message = f"[{timestamp}] {message_type}: {message}\n"
        
        self.debug_text.insert(tk.END, formatted_message)
        self.debug_text.see(tk.END)
        self.root.update_idletasks()
    
    def clear_debug(self):
        """Clear debug log"""
        self.debug_text.delete(1.0, tk.END)
    
    def load_dbc_file(self):
        """Load a DBC file"""
        file_path = filedialog.askopenfilename(
            title="Select DBC File",
            filetypes=[("DBC files", "*.dbc"), ("All files", "*.*")]
        )
        
        if not file_path:
            return
        
        try:
            self.log_message(f"Loading DBC file: {file_path}")
            
            # Load the database using canmatrix parser
            with open(file_path, 'r', encoding='iso-8859-1', errors='ignore') as f:
                self.current_db = dbc_parser.load(f, dbcImportEncoding='iso-8859-1')
            
            self.current_file_path = file_path
            
            # Update UI
            self.file_label.config(text=f"Loaded: {os.path.basename(file_path)}")
            self.log_message(f"Successfully loaded DBC file with {len(self.current_db.frames)} messages")
            
            # Refresh cherry picking tab
            self.refresh_messages_tree()
            
        except Exception as e:
            self.log_message(f"Error loading DBC file: {str(e)}", "ERROR")
            messagebox.showerror("Error", f"Failed to load DBC file:\n{str(e)}")
    
    def refresh_messages_tree(self):
        """Refresh the messages tree in cherry picking tab"""
        if not self.current_db or not hasattr(self.current_db, 'frames'):
            return
        
        # Clear existing items
        for item in self.messages_tree.get_children():
            self.messages_tree.delete(item)
        
        # Add messages (frames in canmatrix)
        for frame in self.current_db.frames:
            transmitters = list(frame.transmitters) if frame.transmitters else ['Unknown']
            item_id = self.messages_tree.insert('', tk.END, 
                text='☐',
                values=(
                    f"0x{frame.arbitration_id.id:X}" if hasattr(frame.arbitration_id, 'id') else f"0x{frame.arbitration_id:X}",
                    frame.name,
                    frame.size,
                    transmitters[0] if transmitters else 'Unknown'
                ))
            self.selected_messages[item_id] = False
    
    def on_message_click(self, event):
        """Handle message selection in cherry picking"""
        region = self.messages_tree.identify_region(event.x, event.y)
        if region == "tree":
            item = self.messages_tree.identify_row(event.y)
            if item in self.selected_messages:
                # Toggle selection
                self.selected_messages[item] = not self.selected_messages[item]
                text = '☑' if self.selected_messages[item] else '☐'
                self.messages_tree.item(item, text=text)
    
    def select_all_messages(self):
        """Select all messages"""
        for item in self.selected_messages:
            self.selected_messages[item] = True
            self.messages_tree.item(item, text='☑')
    
    def deselect_all_messages(self):
        """Deselect all messages"""
        for item in self.selected_messages:
            self.selected_messages[item] = False
            self.messages_tree.item(item, text='☐')
    
    def select_export_output_dir(self):
        """Select output directory for export"""
        directory = filedialog.askdirectory(title="Select Output Directory")
        if directory:
            self.export_output_path.set(directory)
    
    def export_dbc(self):
        """Export DBC to selected format"""
        if not self.current_db:
            messagebox.showwarning("Warning", "Please load a DBC file first")
            return
        
        # If no output path is set, use current file directory or workspace root
        if not self.export_output_path.get():
            if self.current_file_path:
                # Use the directory of the current DBC file
                default_path = os.path.dirname(self.current_file_path)
                self.export_output_path.set(default_path)
                self.log_message(f"No output directory specified, using: {default_path}", "WARNING")
            else:
                # Use workspace root as fallback
                workspace_root = os.getcwd()
                self.export_output_path.set(workspace_root)
                self.log_message(f"No output directory specified, using workspace root: {workspace_root}", "WARNING")
        
        def export_thread():
            try:
                format_name = self.export_format.get()
                input_filename = os.path.splitext(os.path.basename(self.current_file_path or ""))[0]
                output_dir = self.export_output_path.get()
                output_file = os.path.join(output_dir, f"{input_filename}.{format_name}")
                
                # Normalize path separators and make absolute path
                output_file = os.path.abspath(output_file)
                
                self.log_message(f"Exporting to {format_name} format...")
                self.log_message(f"Output file: {output_file}")
                
                # Try direct conversion first if running from compiled executable
                if getattr(sys, 'frozen', False):
                    self.log_message("Running direct conversion (compiled executable)")
                    if convert_dbc_direct(os.path.abspath(self.current_file_path or ""), output_file):
                        result = type('MockResult', (), {'returncode': 0, 'stdout': '', 'stderr': ''})()
                    else:
                        result = type('MockResult', (), {'returncode': 1, 'stdout': '', 'stderr': 'Direct conversion failed'})()
                else:
                    # Export using canconvert CLI without -f flag (let it detect from extension)
                    cmd = build_export_command(
                        sys.executable,
                        os.path.abspath(self.current_file_path or ""),
                        output_file
                    )
                    
                    self.log_message(f"Running command: {' '.join(cmd)}")
                    
                    result = subprocess.run(cmd, capture_output=True, text=True)
                
                # Log the output for debugging
                if result.stdout:
                    self.log_message(f"Command output: {result.stdout.strip()}")
                if result.stderr:
                    self.log_message(f"Command stderr: {result.stderr.strip()}")
                
                if result.returncode == 0:
                    # Check multiple possible locations where the file might be created
                    # Canmatrix sometimes creates files with different naming conventions
                    input_base = os.path.splitext(os.path.basename(self.current_file_path or ""))[0]
                    
                    possible_locations = [
                        output_file,
                        os.path.join(os.getcwd(), f"{input_filename}.{format_name}"),
                        os.path.join(os.path.dirname(self.current_file_path or ""), f"{input_filename}.{format_name}"),
                        f"{input_filename}.{format_name}",
                        # Try with different separators
                        os.path.join(output_dir, f"{input_filename}.{format_name}"),
                    ]
                    
                    # Also check for files that canmatrix might create with bus names or other prefixes
                    search_dirs = [
                        os.getcwd(),
                        output_dir,
                        os.path.dirname(self.current_file_path or ""),
                    ]
                    
                    # Search for any files matching the pattern in these directories
                    self.log_message(f"Searching for output files...", "INFO")
                    found_file = None
                    
                    for search_dir in search_dirs:
                        if not os.path.exists(search_dir):
                            continue
                        try:
                            for filename in os.listdir(search_dir):
                                # Check if this could be our output file
                                if filename.endswith(f".{format_name}") and input_filename in filename:
                                    candidate = os.path.join(search_dir, filename)
                                    # Check if file was recently modified (within last 5 seconds)
                                    if os.path.getmtime(candidate) > (os.path.getmtime(self.current_file_path or ".") - 5):
                                        found_file = os.path.abspath(candidate)
                                        self.log_message(f"Found candidate file: {found_file}", "INFO")
                                        break
                        except Exception as e:
                            self.log_message(f"Error searching {search_dir}: {e}", "WARNING")
                        if found_file:
                            break
                    
                    # If not found by search, check the exact locations
                    if not found_file:
                        for location in possible_locations:
                            if os.path.exists(location):
                                found_file = os.path.abspath(location)
                                break
                    
                    if found_file:
                        # If file was created in wrong location, move it
                        if found_file != output_file:
                            self.log_message(f"File created at: {found_file}", "WARNING")
                            self.log_message(f"Moving to: {output_file}")
                            try:
                                shutil.move(found_file, output_file)
                                self.log_message(f"Successfully moved file to: {output_file}", "SUCCESS")
                            except Exception as move_error:
                                self.log_message(f"Could not move file: {move_error}", "ERROR")
                                output_file = found_file  # Use the file where it was created
                        
                        file_size = os.path.getsize(output_file)
                        self.log_message(f"Export successful! File: {output_file}", "SUCCESS")
                        self.log_message(f"File size: {file_size} bytes", "INFO")
                        messagebox.showinfo("Success", f"DBC file exported successfully to:\n{output_file}\n\nSize: {file_size} bytes")
                    else:
                        self.log_message(f"Export reported success but file not found in any expected location", "ERROR")
                        self.log_message(f"Searched locations: {possible_locations}", "ERROR")
                        messagebox.showerror("Error", f"Export completed but file not found.\n\nSearched locations:\n" + "\n".join(possible_locations))
                else:
                    error_msg = result.stderr if result.stderr else result.stdout
                    self.log_message(f"Export failed with return code {result.returncode}: {error_msg}", "ERROR")
                    messagebox.showerror("Error", f"Export failed:\n{error_msg}")
                
            except Exception as e:
                import traceback
                self.log_message(f"Export failed: {str(e)}", "ERROR")
                self.log_message(f"Traceback: {traceback.format_exc()}", "ERROR")
                messagebox.showerror("Error", f"Export failed:\n{str(e)}")
        
        # Run export in separate thread to prevent UI freezing
        threading.Thread(target=export_thread, daemon=True).start()
    
    def add_merge_files(self):
        """Add files to merge list"""
        files = filedialog.askopenfilenames(
            title="Select DBC Files to Merge",
            filetypes=[("DBC files", "*.dbc"), ("All files", "*.*")]
        )
        
        for file_path in files:
            if file_path not in self.merge_file_paths:
                self.merge_file_paths.append(file_path)
                self.merge_files_listbox.insert(tk.END, os.path.basename(file_path))
    
    def remove_merge_file(self):
        """Remove selected file from merge list"""
        selection = self.merge_files_listbox.curselection()
        if selection:
            index = selection[0]
            self.merge_files_listbox.delete(index)
            self.merge_file_paths.pop(index)
    
    def clear_merge_files(self):
        """Clear all files from merge list"""
        self.merge_files_listbox.delete(0, tk.END)
        self.merge_file_paths.clear()
    
    def select_merge_output_file(self):
        """Select output file for merge"""
        file_path = filedialog.asksaveasfilename(
            title="Save Merged DBC As",
            defaultextension=".dbc",
            filetypes=[("DBC files", "*.dbc"), ("All files", "*.*")]
        )
        if file_path:
            self.merge_output_path.set(file_path)
    
    def merge_dbc_files(self):
        """Merge multiple DBC files"""
        if len(self.merge_file_paths) < 2:
            messagebox.showwarning("Warning", "Please select at least 2 DBC files to merge")
            return
        
        if not self.merge_output_path.get():
            messagebox.showwarning("Warning", "Please specify output file path")
            return
        
        def merge_thread():
            try:
                self.log_message("Starting DBC merge operation...")
                
                # Use canconvert with --merge option
                base_file = self.merge_file_paths[0]
                self.log_message(f"Using base file: {os.path.basename(base_file)}")
                
                # Build merge argument string
                merge_args = []
                for file_path in self.merge_file_paths[1:]:
                    merge_args.append(f"--merge={file_path}")
                    self.log_message(f"Adding to merge: {os.path.basename(file_path)}")
                
                # Build command - but for merge, we need to use subprocess approach
                # as direct merge is more complex to implement
                if getattr(sys, 'frozen', False):
                    try:
                        cmd = build_export_command('python', base_file, self.merge_output_path.get())
                        # For merge, we need to modify the command to include merge args
                        cmd = cmd[:-2] + merge_args + cmd[-2:]
                    except RuntimeError:
                        self.log_message("No system Python found, merge not supported in compiled version", "ERROR")
                        messagebox.showerror("Error", "Merge functionality requires Python to be installed on the system when using the compiled version.")
                        return
                else:
                    cmd = [sys.executable, '-m', 'canmatrix.cli.convert'] + merge_args + [base_file, self.merge_output_path.get()]
                
                self.log_message(f"Running command: {' '.join(cmd)}")
                result = subprocess.run(cmd, capture_output=True, text=True)
                
                if result.returncode == 0:
                    self.log_message(f"Successfully merged {len(self.merge_file_paths)} files", "SUCCESS")
                    self.log_message(f"Output saved to: {self.merge_output_path.get()}", "SUCCESS")
                    messagebox.showinfo("Success", f"DBC files merged successfully!\nOutput: {self.merge_output_path.get()}")
                else:
                    error_msg = result.stderr if result.stderr else result.stdout
                    self.log_message(f"Merge failed: {error_msg}", "ERROR")
                    messagebox.showerror("Error", f"Merge failed:\n{error_msg}")
                
            except Exception as e:
                self.log_message(f"Merge failed: {str(e)}", "ERROR")
                messagebox.showerror("Error", f"Merge failed:\n{str(e)}")
        
        threading.Thread(target=merge_thread, daemon=True).start()
    
    def export_selected_messages(self):
        """Export selected messages to new DBC file"""
        if not self.current_db:
            messagebox.showwarning("Warning", "Please load a DBC file first")
            return
        
        # Get selected messages
        selected_items = [item for item, selected in self.selected_messages.items() if selected]
        
        if not selected_items:
            messagebox.showwarning("Warning", "Please select at least one message")
            return
        
        # Ask for output file
        output_file = filedialog.asksaveasfilename(
            title="Save Cherry Picked DBC As",
            defaultextension=".dbc",
            filetypes=[("DBC files", "*.dbc"), ("All files", "*.*")]
        )
        
        if not output_file:
            return
        
        def export_thread():
            try:
                self.log_message("Starting cherry picking export...")
                
                # Get selected frame names
                selected_frames = []
                for item in selected_items:
                    values = self.messages_tree.item(item, 'values')
                    frame_name = values[1]
                    selected_frames.append(frame_name)
                    self.log_message(f"Selected frame: {frame_name}")
                
                # Build command with --frames option
                frames_arg = ','.join(selected_frames)
                
                if getattr(sys, 'frozen', False):
                    try:
                        cmd = build_export_command('python', self.current_file_path, output_file)
                        # Insert the frames argument
                        cmd.insert(-2, f'--frames={frames_arg}')
                    except RuntimeError:
                        self.log_message("No system Python found, cherry picking not supported in compiled version", "ERROR")
                        messagebox.showerror("Error", "Cherry picking functionality requires Python to be installed on the system when using the compiled version.")
                        return
                else:
                    cmd = [
                        sys.executable, '-m', 'canmatrix.cli.convert',
                        f'--frames={frames_arg}',
                        self.current_file_path,
                        output_file
                    ]
                
                result = subprocess.run(cmd, capture_output=True, text=True)
                
                if result.returncode == 0:
                    self.log_message(f"Successfully exported {len(selected_items)} messages", "SUCCESS")
                    self.log_message(f"Output saved to: {output_file}", "SUCCESS")
                    messagebox.showinfo("Success", f"Selected messages exported successfully!\nOutput: {output_file}")
                else:
                    error_msg = result.stderr if result.stderr else result.stdout
                    self.log_message(f"Cherry picking export failed: {error_msg}", "ERROR")
                    messagebox.showerror("Error", f"Export failed:\n{error_msg}")
                
            except Exception as e:
                self.log_message(f"Cherry picking export failed: {str(e)}", "ERROR")
                messagebox.showerror("Error", f"Export failed:\n{str(e)}")
        
        threading.Thread(target=export_thread, daemon=True).start()
    
    def run_consistency_check(self):
        """Run consistency check on loaded DBC file"""
        if not self.current_db:
            messagebox.showwarning("Warning", "Please load a DBC file first")
            return
        
        def check_thread():
            try:
                self.log_message("Running consistency check...")
                
                # Clear previous results
                self.consistency_text.delete(1.0, tk.END)
                
                results = []
                results.append("=== DBC CONSISTENCY CHECK RESULTS ===\n")
                results.append(f"File: {os.path.basename(self.current_file_path or 'Unknown')}\n")
                results.append(f"Check time: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                
                # Basic statistics
                results.append("BASIC STATISTICS:\n")
                num_frames = len(self.current_db.frames) if self.current_db and hasattr(self.current_db, 'frames') else 0
                num_ecus = len(self.current_db.ecus) if self.current_db and hasattr(self.current_db, 'ecus') else 0
                num_signals = sum(len(frame.signals) for frame in self.current_db.frames) if self.current_db and hasattr(self.current_db, 'frames') else 0
                results.append(f"  Total Messages: {num_frames}\n")
                results.append(f"  Total ECUs: {num_ecus}\n")
                results.append(f"  Total Signals: {num_signals}\n\n")
                
                # Check for issues
                issues_found = 0
                
                # Check for duplicate message IDs
                results.append("CHECKING FOR DUPLICATE MESSAGE IDs:\n")
                message_ids = {}
                if self.current_db and hasattr(self.current_db, 'frames'):
                    for frame in self.current_db.frames:
                        arb_id = frame.arbitration_id.id if hasattr(frame.arbitration_id, 'id') else frame.arbitration_id
                        if arb_id in message_ids:
                            results.append(f"  ERROR: Duplicate message ID 0x{arb_id:X} - '{frame.name}' and '{message_ids[arb_id]}'\n")
                            issues_found += 1
                        else:
                            message_ids[arb_id] = frame.name
                
                if issues_found == 0:
                    results.append("  OK: No duplicate message IDs found\n")
                results.append("\n")
                
                # Check for duplicate message names
                results.append("CHECKING FOR DUPLICATE MESSAGE NAMES:\n")
                message_names = {}
                name_duplicates = 0
                if self.current_db and hasattr(self.current_db, 'frames'):
                    for frame in self.current_db.frames:
                        arb_id = frame.arbitration_id.id if hasattr(frame.arbitration_id, 'id') else frame.arbitration_id
                        if frame.name in message_names:
                            results.append(f"  ERROR: Duplicate message name '{frame.name}' (IDs: 0x{message_names[frame.name]:X}, 0x{arb_id:X})\n")
                            name_duplicates += 1
                            issues_found += 1
                        else:
                            message_names[frame.name] = arb_id
                
                if name_duplicates == 0:
                    results.append("  OK: No duplicate message names found\n")
                results.append("\n")
                
                # Check signal ranges and overlaps
                results.append("CHECKING SIGNAL LAYOUT:\n")
                signal_issues = 0
                if self.current_db and hasattr(self.current_db, 'frames'):
                    for frame in self.current_db.frames:
                        # Check for signal overlaps within each message
                        signal_positions = []
                        for signal in frame.signals:
                            start_bit = signal.start_bit
                            end_bit = start_bit + signal.size - 1
                            signal_positions.append((signal.name, start_bit, end_bit))
                    
                    # Sort by start bit
                    signal_positions.sort(key=lambda x: x[1])
                    
                    # Check for overlaps
                    for i in range(len(signal_positions) - 1):
                        current_signal = signal_positions[i]
                        next_signal = signal_positions[i + 1]
                        
                        if current_signal[2] >= next_signal[1]:  # Overlap detected
                            results.append(f"  WARNING: Signal overlap in message '{frame.name}': '{current_signal[0]}' (bits {current_signal[1]}-{current_signal[2]}) overlaps with '{next_signal[0]}' (bits {next_signal[1]}-{next_signal[2]})\n")
                            signal_issues += 1
                
                if signal_issues == 0:
                    results.append("  OK: No signal overlaps detected\n")
                else:
                    issues_found += signal_issues
                results.append("\n")
                
                # Check for messages without signals
                results.append("CHECKING FOR EMPTY MESSAGES:\n")
                empty_messages = 0
                if self.current_db and hasattr(self.current_db, 'frames'):
                    for frame in self.current_db.frames:
                        if len(frame.signals) == 0:
                            arb_id = frame.arbitration_id.id if hasattr(frame.arbitration_id, 'id') else frame.arbitration_id
                            results.append(f"  WARNING: Message '{frame.name}' (ID: 0x{arb_id:X}) has no signals\n")
                            empty_messages += 1
                
                if empty_messages == 0:
                    results.append("  OK: All messages have signals\n")
                else:
                    results.append(f"  Found {empty_messages} messages without signals\n")
                results.append("\n")
                
                # Summary
                results.append("=== SUMMARY ===\n")
                if issues_found == 0:
                    results.append("✓ No critical issues found! DBC file appears to be consistent.\n")
                else:
                    results.append(f"⚠ Found {issues_found} potential issues that should be reviewed.\n")
                
                # Display results
                result_text = ''.join(results)
                self.consistency_text.insert(tk.END, result_text)
                
                self.log_message("Consistency check completed", "SUCCESS")
                
            except Exception as e:
                self.log_message(f"Consistency check failed: {str(e)}", "ERROR")
                messagebox.showerror("Error", f"Consistency check failed:\n{str(e)}")
        
        threading.Thread(target=check_thread, daemon=True).start()
    
    def show_about(self):
        """Show about dialog"""
        about_text = """Canmatrix GUI v1.0

    A comprehensive GUI application for working with DBC files using the canmatrix library.

    Highlights:
    • DBC Export, Merge, Cherry Pick, and Consistency Check workflows
    • Real-time debug logging
    • Switchable Light, Dark, and Midnight themes

    Powered by Python, Tkinter, and the official canmatrix CLI tools.
    canmatrix is licensed under the BSD-3-Clause License © 2013 Eduard Broecker.

    © 2025"""
        
        messagebox.showinfo("About Canmatrix GUI", about_text)


def main():
    """Main entry point"""
    root = tk.Tk()
    app = CanmatrixGUI(root)
    
    try:
        root.mainloop()
    except KeyboardInterrupt:
        root.quit()


if __name__ == "__main__":
    main()