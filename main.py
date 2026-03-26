'''
Name: main.py
Description: Main entry point for the application.
pyqrart, Programm um QR-Codes zu generieren.
Author: TCI
Date: 2024-06-01
Version: 1.0
License: MIT License
Features:
- QR-Code Generierung mit benutzerdefiniertem Text
- Anpassbare Farben (Vordergrund/Hintergrund)
- Auswahl zwischen quadratischen und runden Modulen         
- Größenanpassung des QR-Codes
- Option zum Einfügen eines Logos in die Mitte des QR-Codes
- Live-Vorschau des QR-Codes während der Bearbeitung
- Möglichkeit, den generierten QR-Code als SVG-Datei zu speichern
- Unterstützung für mehrzeiligen Text unter dem QR-Code mit anpassbarer Schriftgröße und Ausrichtung
- Fehlerkorrekturstufe automatisch angepasst bei Verwendung eines Logos 
- Erweiterte Farbpaletten-Unterstützung mit Möglichkeit zum Mischen von Farben
- Konfigurationsspeicherung und -ladung im JSON-Format
- Benutzerfreundliche Oberfläche mit Tkinter        

'''
import tkinter as tk
from tkinter import ttk, filedialog, colorchooser, messagebox, font
import os
import re
import datetime
import base64
import math
from xml.sax.saxutils import escape
import random
import yaml
import json

# Requires: pip install qrcode
import qrcode

class ToolTip:
    """Helper class to provide tooltips for Tkinter widgets."""
    def __init__(self, widget, text, delay=500):
        self.widget = widget
        self.text = text
        self.delay = delay
        self.tip_window = None
        self.after_id = None
        widget.bind("<Enter>", self.schedule_tip)
        widget.bind("<Leave>", self.hide_tip)

    def schedule_tip(self, event=None):
        self.after_id = self.widget.after(self.delay, self.show_tip)

    def show_tip(self, event=None):
        if self.after_id:
            self.after_id = None
        if self.tip_window or not self.text:
            return
        x, y, _cx, cy = self.widget.bbox("insert") if hasattr(self.widget, "bbox") and self.widget.bbox("insert") else (0,0,0,0)
        x = x + self.widget.winfo_rootx() + 25
        y = y + cy + self.widget.winfo_rooty() + 25
        self.tip_window = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(1)
        tw.wm_geometry(f"+{x}+{y}")
        label = tk.Label(tw, text=self.text, justify=tk.LEFT, background="#ffffe0", relief=tk.SOLID, borderwidth=1, font=("tahoma", "8", "normal"), padx=5, pady=2)
        label.pack()

    def hide_tip(self, event=None):
        if self.after_id:
            self.widget.after_cancel(self.after_id)
            self.after_id = None
        tw = self.tip_window
        self.tip_window = None
        if tw: tw.destroy()

class QRGenApp:
    def __init__(self, root):
        self.root = root
        self.root.title("QR Code Generator SVG")
        
        # Set App Icon
        try:
            icon_path = os.path.join(os.path.dirname(__file__), "logo.png")
            if os.path.exists(icon_path):
                self.app_icon = tk.PhotoImage(file=icon_path)
                self.root.iconphoto(False, self.app_icon)
        except Exception as e:
            print(f"Warning: Could not load app icon: {e}")

        # Parameters / Parameter
        self.output_dir_var = tk.StringVar(value=os.getcwd())
        self.fg_color = "#000000"
        self.bg_color = "#FFFFFF"
        self.shape_var = tk.StringVar(value="square")
        self.size_var = tk.IntVar(value=500)
        self.show_text_var = tk.BooleanVar(value=False)
        self.logo_path_var = tk.StringVar()
        self.logo_scale_var = tk.IntVar(value=20)
        self.transparent_var = tk.BooleanVar(value=False)
        self.text_align_var = tk.StringVar(value="center") # New variable for text alignment
        self.font_size_var = tk.DoubleVar(value=1.5) # New variable for font size (relative to modules)
        self.font_var = tk.StringVar(value="Arial")
        self.bold_var = tk.BooleanVar(value=False)
        self.italic_var = tk.BooleanVar(value=False)
        
        self.char_count_var = tk.StringVar(value="Zeichen: 0 / 2331")
        self._is_dirty = False
        self.palette_var = tk.StringVar(value="Solid Color")
        self.palettes = {"Solid Color": []}
        self.color_seed = 0
        self.cached_qr_data = None

        self.load_palettes()
        self.setup_ui()
        
        # Traces for auto-update
        for var in [self.shape_var, self.size_var, self.text_align_var, self.font_size_var,
                    self.show_text_var, self.font_var, self.bold_var, self.italic_var, self.logo_path_var, self.logo_scale_var, 
                    self.transparent_var, self.palette_var]:
            var.trace_add("write", lambda *args: self.update_preview())
        self.update_preview()
        self._is_dirty = False

        # Handle window close event (X button)
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def sanitize_color(self, color):
        """Ensure color hex codes are compatible with Tkinter (strips alpha channel if present)."""
        if isinstance(color, str) and color.startswith('#') and len(color) == 9:
            return color[:7]
        return color

    def load_palettes(self):
        try:
            p_path = os.path.join(os.path.dirname(__file__), 'palette.yml')
            if os.path.exists(p_path):
                with open(p_path, 'r') as f:
                    data = yaml.safe_load(f)
                    if data:
                        # Sanitize all colors in the loaded palettes
                        for palette_name in data:
                            data[palette_name] = [self.sanitize_color(c) for c in data[palette_name]]
                        self.palettes.update(data)
        except Exception as e:
            print(f"Warning: Could not load palette.yml: {e}")

    def setup_ui(self):
        main_container = ttk.Frame(self.root, padding="10")
        main_container.grid(row=0, column=0, sticky="nsew")
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        # Left Column: Configuration
        left_col = ttk.LabelFrame(main_container, text="Configuration", padding="10")
        left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left_col.columnconfigure(1, weight=1)
        left_col.rowconfigure(0, weight=1)

        main_container.columnconfigure(0, weight=1)
        main_container.rowconfigure(0, weight=1)

        # --- Group 1: Input & Output ---
        input_group = ttk.LabelFrame(left_col, text="Input & Output", padding="5")
        input_group.grid(row=0, column=0, columnspan=3, sticky="ew", pady=5)
        input_group.columnconfigure(1, weight=1)

        ttk.Label(input_group, text="Text:").grid(row=0, column=0, sticky=tk.NW, pady=5)
        text_frame = ttk.Frame(input_group)
        text_frame.grid(row=0, column=1, columnspan=2, pady=5, sticky="nsew")
        self.text_input = tk.Text(text_frame, height=5, width=30)
        self.text_input.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        ToolTip(self.text_input, "The QR code content (URL, text, etc.).")
        scrollbar = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, command=self.text_input.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.text_input.configure(yscrollcommand=scrollbar.set)

        self.char_label = ttk.Label(input_group, textvariable=self.char_count_var, font=("Arial", 8))
        self.char_label.grid(row=0, column=2, sticky=tk.SE, padx=5, pady=5)
        self.text_input.bind("<KeyRelease>", lambda e: self.update_preview())

        ttk.Label(input_group, text="Save to:").grid(row=1, column=0, sticky=tk.W)
        out_entry = ttk.Entry(input_group, textvariable=self.output_dir_var)
        out_entry.grid(row=1, column=1, pady=5, sticky="ew")
        ToolTip(out_entry, "Directory where the SVG file will be saved.")
        ttk.Button(input_group, text="...", width=3, command=self.select_dir).grid(row=1, column=2, padx=5, sticky=tk.W)

        # --- Group 2: Design Settings ---
        design_group = ttk.LabelFrame(left_col, text="QR Design", padding="5")
        design_group.grid(row=1, column=0, columnspan=3, sticky="ew", pady=5)
        design_group.columnconfigure(1, weight=1)

        ttk.Label(design_group, text="Colors:").grid(row=0, column=0, sticky=tk.W, pady=5)
        btn_frame = ttk.Frame(design_group)
        btn_frame.grid(row=0, column=1, columnspan=2, sticky=tk.W)
        self.btn_fg = tk.Button(btn_frame, text="Foreground", bg=self.fg_color, fg="white", command=lambda: self.select_color('fg'))
        self.btn_fg.pack(side=tk.LEFT, padx=5)
        ToolTip(self.btn_fg, "Primary color of the QR modules.")
        self.btn_bg = tk.Button(btn_frame, text="BG", bg=self.bg_color, width=4, command=lambda: self.select_color('bg'))
        self.btn_bg.pack(side=tk.LEFT, padx=2)
        ToolTip(self.btn_bg, "Background color (visible if Transp. is off).")
        ttk.Checkbutton(btn_frame, text="Transp.", variable=self.transparent_var).pack(side=tk.LEFT, padx=2)

        ttk.Label(design_group, text="Palette:").grid(row=1, column=0, sticky=tk.W, pady=5)
        palette_cb = ttk.Combobox(design_group, textvariable=self.palette_var, values=list(self.palettes.keys()), state="readonly", width=15)
        palette_cb.grid(row=1, column=1, sticky=tk.W, pady=5)
        ToolTip(palette_cb, "Select a color group from palette.yml for multi-color modules.")
        ttk.Button(design_group, text="Shuffle", command=self.shuffle_colors, width=8).grid(row=1, column=2, padx=5, sticky=tk.W)

        ttk.Label(design_group, text="Shape:").grid(row=2, column=0, sticky=tk.W, pady=5)
        shape_frame = ttk.Frame(design_group)
        shape_frame.grid(row=2, column=1, columnspan=2, sticky=tk.W)
        sq_radio = ttk.Radiobutton(shape_frame, text="Square", variable=self.shape_var, value="square")
        sq_radio.pack(side=tk.LEFT, padx=2)
        rd_radio = ttk.Radiobutton(shape_frame, text="Round", variable=self.shape_var, value="round")
        rd_radio.pack(side=tk.LEFT, padx=2)
        ToolTip(sq_radio, "Classic square QR modules.")
        ToolTip(rd_radio, "Modern circular QR modules.")

        ttk.Label(design_group, text="Size (px):").grid(row=3, column=0, sticky=tk.W, pady=5)
        size_ent = ttk.Entry(design_group, textvariable=self.size_var, width=10)
        size_ent.grid(row=3, column=1, sticky=tk.W)
        ToolTip(size_ent, "Target SVG size in pixels.")

        # --- Group 3: Logo Settings ---
        logo_group = ttk.LabelFrame(left_col, text="Logo Integration", padding="5")
        logo_group.grid(row=2, column=0, columnspan=3, sticky="ew", pady=5)
        logo_group.columnconfigure(1, weight=1)

        ttk.Label(logo_group, text="Path:").grid(row=0, column=0, sticky=tk.W, pady=5)
        log_path_ent = ttk.Entry(logo_group, textvariable=self.logo_path_var)
        log_path_ent.grid(row=0, column=1, pady=5, sticky="ew")
        ToolTip(log_path_ent, "Select an image (PNG/JPG/SVG) for the QR code center.")
        ttk.Button(logo_group, text="...", width=3, command=self.select_logo).grid(row=0, column=2, padx=5, sticky=tk.W)
        ttk.Label(logo_group, text="Scale %:").grid(row=1, column=0, sticky=tk.W, pady=5)
        log_scale_ent = ttk.Entry(logo_group, textvariable=self.logo_scale_var, width=10)
        log_scale_ent.grid(row=1, column=1, sticky=tk.W)
        ToolTip(log_scale_ent, "Logo size relative to the QR code (1-90%).")

        # --- Group 4: Text Annotation ---
        anno_group = ttk.LabelFrame(left_col, text="Text Annotation", padding="5")
        anno_group.grid(row=3, column=0, columnspan=3, sticky="ew", pady=5)
        
        # First row of text options
        row1 = ttk.Frame(anno_group)
        row1.pack(fill=tk.X, pady=2)
        ttk.Checkbutton(row1, text="Show text below", variable=self.show_text_var).pack(side=tk.LEFT)
        ttk.Label(row1, text=" Font:").pack(side=tk.LEFT, padx=(10, 0))
        
        # Second row of text options
        row2 = ttk.Frame(anno_group)
        row2.pack(fill=tk.X, pady=2)
        ttk.Label(row2, text="Size:").pack(side=tk.LEFT)
        f_size_spin = ttk.Spinbox(row2, from_=0.1, to=10.0, increment=0.1, textvariable=self.font_size_var, width=5)
        f_size_spin.pack(side=tk.LEFT, padx=5)
        ToolTip(f_size_spin, "Relative font size (based on module size).")

        ttk.Checkbutton(row2, text="B", variable=self.bold_var, width=2).pack(side=tk.LEFT, padx=2)
        ttk.Checkbutton(row2, text="I", variable=self.italic_var, width=2).pack(side=tk.LEFT, padx=2)

        ttk.Label(row2, text=" Align:").pack(side=tk.LEFT, padx=(5, 0))
        align_options = ["left", "center", "right"]
        al_cb = ttk.Combobox(row2, textvariable=self.text_align_var, values=align_options, state="readonly", width=8)
        al_cb.pack(side=tk.LEFT, padx=5)
        ToolTip(al_cb, "Horizontal text alignment below the code.")

        # Abrufen und Filtern der System-Schriftarten (einfacher als das Laden aus einem Ordner)
        system_fonts = font.families()
        available_fonts = sorted(list(set([f for f in system_fonts if f and not f.startswith('@')])))
        if not available_fonts:
            available_fonts = ["Arial", "Verdana", "Helvetica", "Times New Roman", "Courier New", "sans-serif", "serif", "monospace"]
        ttk.Combobox(row1, textvariable=self.font_var, values=available_fonts, state="readonly", width=15).pack(side=tk.LEFT, padx=5)

        # Actions
        action_frame = ttk.Frame(left_col)
        action_frame.grid(row=4, column=0, columnspan=3, pady=20)
        ttk.Button(action_frame, text="Generate SVG", command=self.generate).pack(side=tk.TOP, fill=tk.X, pady=2)
        ttk.Button(action_frame, text="Load Config", command=self.load_config).pack(side=tk.LEFT, padx=2)
        ttk.Button(action_frame, text="Save Config", command=self.save_config).pack(side=tk.LEFT, padx=2)
        ttk.Button(action_frame, text="Close", command=self.on_closing).pack(side=tk.LEFT, padx=2)
        ttk.Button(action_frame, text="About", command=self.show_about).pack(side=tk.LEFT, padx=2)

        # Right Column: Preview
        right_col = ttk.LabelFrame(main_container, text="Live Preview", padding="10")
        right_col.grid(row=0, column=1, sticky="nsew")
        main_container.columnconfigure(1, weight=1)

        self.preview_canvas = tk.Canvas(right_col, width=400, height=450, highlightthickness=0)
        self.preview_canvas.pack(fill="both", expand=True)
        self.preview_canvas.bind("<Configure>", self._draw_on_canvas)

    def select_dir(self):
        d = filedialog.askdirectory()
        if d:
            self.output_dir_var.set(d)

    def select_color(self, target):
        curr = self.fg_color if target == 'fg' else self.bg_color
        color = colorchooser.askcolor(color=curr)[1]
        if color:
            if target == 'fg':
                self.fg_color = color
                self.btn_fg.configure(bg=color)
            else:
                self.bg_color = color
                self.btn_bg.configure(bg=color)
            self.update_preview()

    def select_logo(self):
        f = filedialog.askopenfilename(filetypes=[("Images", "*.png *.jpg *.jpeg *.svg")])
        if f:
            self.logo_path_var.set(f)
            self.update_preview()

    def shuffle_colors(self):
        self.color_seed = random.randint(0, 1000000)
        self.update_preview()

    def save_config(self):
        config = {
            "text": self.text_input.get("1.0", "end-1c"),
            "output_dir": self.output_dir_var.get(),
            "fg_color": self.fg_color,
            "bg_color": self.bg_color,
            "shape": self.shape_var.get(),
            "size": self.size_var.get(),
            "show_text": self.show_text_var.get(),
            "logo_path": self.logo_path_var.get(),
            "logo_scale": self.logo_scale_var.get(),
            "transparent": self.transparent_var.get(),
            "text_align": self.text_align_var.get(), # Save text alignment
            "font_size": self.font_size_var.get(),
            "bold": self.bold_var.get(),
            "italic": self.italic_var.get(),
            "palette": self.palette_var.get(),
            "font": self.font_var.get(),
            "color_seed": self.color_seed
        }
        f = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON Config", "*.json")])
        if f:
            try:
                with open(f, 'w') as file:
                    json.dump(config, file, indent=4)
                self._is_dirty = False
                messagebox.showinfo("Success", "Configuration saved.")
                return True
            except Exception as e:
                messagebox.showerror("Error", f"Could not save config: {e}")
                return False
        return False

    def load_config(self):
        f = filedialog.askopenfilename(filetypes=[("JSON Config", "*.json")])
        if f:
            try:
                with open(f, 'r') as file:
                    config = json.load(file)
                
                self.text_input.delete("1.0", tk.END)
                self.text_input.insert("1.0", config.get("text", ""))
                self.output_dir_var.set(config.get("output_dir", os.getcwd()))
                
                self.fg_color = self.sanitize_color(config.get("fg_color", "#000000"))
                self.bg_color = self.sanitize_color(config.get("bg_color", "#FFFFFF"))
                self.btn_fg.configure(bg=self.fg_color)
                self.btn_bg.configure(bg=self.bg_color)
                
                self.shape_var.set(config.get("shape", "square"))
                self.size_var.set(config.get("size", 500))
                self.show_text_var.set(config.get("show_text", False))
                self.logo_path_var.set(config.get("logo_path", ""))
                self.logo_scale_var.set(config.get("logo_scale", 20))
                self.transparent_var.set(config.get("transparent", False))
                self.text_align_var.set(config.get("text_align", "center")) # Load text alignment
                self.font_size_var.set(config.get("font_size", 1.5))
                self.bold_var.set(config.get("bold", False))
                self.italic_var.set(config.get("italic", False))
                self.palette_var.set(config.get("palette", "Solid Color"))
                self.font_var.set(config.get("font", "Arial"))
                self.color_seed = config.get("color_seed", 0)
                self._is_dirty = False
            except Exception as e:
                messagebox.showerror("Error", f"Could not load config: {e}")

    def on_closing(self):
        """Check for unsaved changes before closing."""
        if self._is_dirty:
            response = messagebox.askyesnocancel("Beenden", 
                "Sie haben ungespeicherte Änderungen. Möchten Sie diese vor dem Beenden speichern?")
            if response is True:  # Ja: Speichern und dann Schließen
                if self.save_config():
                    self.root.destroy()
            elif response is False:  # Nein: Schließen ohne Speichern
                self.root.destroy()
            # Bei None (Abbrechen) passiert nichts, das Fenster bleibt offen.
        else:
            self.root.destroy()

    def show_about(self):
        """Show application information in a custom window with logo."""
        about_window = tk.Toplevel(self.root)
        about_window.title("About pyqrart")
        about_window.resizable(False, False)
        about_window.transient(self.root) # Make it a child of the main window
        about_window.grab_set()      # Make the window modal

        container = ttk.Frame(about_window, padding="20")
        container.pack(fill=tk.BOTH, expand=True)

        # Display the app logo at the top
        if hasattr(self, 'app_icon'):
            ttk.Label(container, image=self.app_icon).pack(pady=(0, 15))

        about_text = (
            "pyqrart - QR Code Generator SVG\n\n"
            "A professional tool to create artistic QR codes as high-quality SVG files.\n\n"
            "Features:\n"
            "• Custom Colors & Shapes\n"
            "• Advanced Palettes & Logo Integration\n"
            "• Multi-line Text with Font Customization\n"
            "• SVG Export & JSON Config Support\n\n"
            "Version: 1.0 | Author: TCI | License: MIT"
        )

        ttk.Label(container, text=about_text, justify=tk.CENTER).pack()
        ttk.Button(container, text="Close", command=about_window.destroy).pack(pady=(20, 0))

    def _get_matrix_data(self):
        """Helper to generate QR matrix data shared by Preview and Save."""
        data = self.text_input.get("1.0", "end-1c").strip()
        if not data:
            raise ValueError("Please enter text.")
        
        logo_file = self.logo_path_var.get().strip()
        has_logo = logo_file and os.path.exists(logo_file)

        # High error correction if logo is present
        ec = qrcode.constants.ERROR_CORRECT_H if has_logo else qrcode.constants.ERROR_CORRECT_M
        
        qr = qrcode.QRCode(box_size=1, border=4, error_correction=ec)
        try:
            qr.add_data(data)
            qr.make(fit=True)
        except qrcode.exceptions.DataOverflowError:
            raise ValueError("Datenmenge zu groß: Der Text überschreitet die maximale Kapazität eines QR-Codes (besonders bei hoher Fehlerkorrektur für Logos).")
        matrix = qr.get_matrix()
        
        skip_mask = set()
        logo_params = None

        if has_logo:
            mod_count = len(matrix)
            scale_percent = max(1, min(90, self.logo_scale_var.get())) / 100.0
            logo_size = mod_count * scale_percent
            logo_x = (mod_count - logo_size) / 2
            logo_y = (mod_count - logo_size) / 2

            start_skip = int(math.ceil(logo_x))
            end_skip = int(math.floor(logo_x + logo_size))
            for r in range(start_skip, end_skip):
                for c in range(start_skip, end_skip):
                    skip_mask.add((r, c))
            
            logo_params = (logo_file, logo_x, logo_y, logo_size)
            
        # Generate color matrix deterministically based on input and palette
        palette_choice = self.palette_var.get()
        palette_colors = self.palettes.get(palette_choice, [])
        rng = random.Random(f"{data}_{palette_choice}_{self.color_seed}")
        
        color_matrix = []
        for r in range(len(matrix)):
            row_colors = []
            for c in range(len(matrix)):
                if matrix[r][c]:
                    col = rng.choice(palette_colors) if palette_colors else self.fg_color
                    row_colors.append(col)
                else:
                    row_colors.append(None)
            color_matrix.append(row_colors)
            
        return data, matrix, skip_mask, logo_params, color_matrix

    def update_preview(self):
        """Calculate data and trigger redraw."""
        self._is_dirty = True
        # Update character count and limit based on logo (ECC level)
        content = self.text_input.get("1.0", "end-1c")
        current_len = len(content)
        
        logo_file = self.logo_path_var.get().strip()
        has_logo = logo_file and os.path.exists(logo_file)
        # Max capacity for QR Version 40 (Byte mode): M = 2331, H = 1273
        max_cap = 1273 if has_logo else 2331
        self.char_count_var.set(f"Zeichen: {current_len} / {max_cap}")

        if current_len > max_cap:
            self.char_label.configure(foreground="red")
        else:
            self.char_label.configure(foreground="")

        try:
            self.cached_qr_data = self._get_matrix_data()
        except Exception:
            # Silent fail for preview while editing
            return
        self._draw_on_canvas()

    def _draw_on_canvas(self, event=None):
        """Draw the cached data on the canvas."""
        if not self.cached_qr_data:
            return

        data, matrix, skip_mask, logo_params, color_matrix = self.cached_qr_data
        
        self.preview_canvas.delete("all")
        
        mod_count = len(matrix)
        canvas_w = self.preview_canvas.winfo_width()
        canvas_h = self.preview_canvas.winfo_height()
        
        # Ensure valid dimensions
        if canvas_w < 100: canvas_w = 400
        if canvas_h < 100: canvas_h = 400
        
        # Determine scale to fit canvas
        min_dim = min(canvas_w, canvas_h)
        module_size = (min_dim - 40) / mod_count
        draw_offset_x = (canvas_w - (mod_count * module_size)) / 2
        draw_offset_y = (canvas_h - (mod_count * module_size)) / 2
        
        self.preview_canvas.configure(bg=self.bg_color if not self.transparent_var.get() else "#f0f0f0")
        if not self.transparent_var.get():
            self.preview_canvas.create_rectangle(0, 0, canvas_w, canvas_h, fill=self.bg_color, outline="")

        for r in range(mod_count):
            for c in range(mod_count):
                if matrix[r][c] and (r, c) not in skip_mask:
                    x0 = c * module_size + draw_offset_x
                    y0 = r * module_size + draw_offset_y
                    x1 = x0 + module_size
                    y1 = y0 + module_size
                    fill_color = color_matrix[r][c]
                    
                    if self.shape_var.get() == 'square':
                        self.preview_canvas.create_rectangle(x0, y0, x1, y1, fill=fill_color, outline="")
                    else:
                        pad = module_size * 0.05
                        self.preview_canvas.create_oval(x0+pad, y0+pad, x1-pad, y1-pad, fill=fill_color, outline="")

        if logo_params:
            path, lx, ly, lsize = logo_params
            try:
                # Attempt to display logo (Note: Only PNG/GIF commonly supported in basic Tkinter)
                img = tk.PhotoImage(file=path)
                # Simple scaling attempt
                target_w = lsize * module_size
                if img.width() > target_w:
                    factor = int(img.width() / target_w)
                    if factor > 1: img = img.subsample(factor)
                
                cx = (lx + lsize/2) * module_size + draw_offset_x
                cy = (ly + lsize/2) * module_size + draw_offset_y
                self.preview_canvas.create_image(cx, cy, image=img)
                self.preview_canvas.image = img # Keep reference
            except:
                lx_px, ly_px = lx * module_size + draw_offset_x, ly * module_size + draw_offset_y
                ls_px = lsize * module_size
                self.preview_canvas.create_rectangle(lx_px, ly_px, lx_px+ls_px, ly_px+ls_px, fill="#ccc", outline="red")
                self.preview_canvas.create_text(lx_px+ls_px/2, ly_px+ls_px/2, text="LOGO", fill="red")

        if self.show_text_var.get():
            fs = max(1, int(module_size * self.font_size_var.get()))
            
            # Build font style string for Tkinter
            style = []
            if self.bold_var.get(): style.append("bold")
            if self.italic_var.get(): style.append("italic")
            
            align_map_anchor = {"left": "nw", "center": "n", "right": "ne"}
            align_map_justify = {"left": "left", "center": "center", "right": "right"}
            
            # Calculate x position based on alignment
            x_pos = canvas_w / 2
            if self.text_align_var.get() == "left":
                x_pos = draw_offset_x
            elif self.text_align_var.get() == "right":
                x_pos = canvas_w - draw_offset_x

            self.preview_canvas.create_text(x_pos, (mod_count * module_size) + draw_offset_y + 10, 
                                         text=data, fill=self.fg_color, font=(self.font_var.get(), fs, " ".join(style)),
                                         anchor=align_map_anchor[self.text_align_var.get()], justify=align_map_justify[self.text_align_var.get()])

    def generate(self):
        try:
            data, matrix, skip_mask, logo_params, color_matrix = self._get_matrix_data()
            
            mod_count = len(matrix)
            
            lines = data.split('\n') if self.show_text_var.get() else []
            font_size = self.font_size_var.get()
            
            extra_h = (len(lines) * font_size * 1.2) + 2 if self.show_text_var.get() else 0
            view_h = mod_count + extra_h
            logo_svg_tag = ""

            if logo_params:
                path, lx, ly, lsize = logo_params
                with open(path, "rb") as f:
                    b64_data = base64.b64encode(f.read()).decode('utf-8')
                mime = 'image/svg+xml' if path.lower().endswith('.svg') else 'image/png'
                logo_svg_tag = f'<image x="{lx}" y="{ly}" width="{lsize}" height="{lsize}" href="data:{mime};base64,{b64_data}" preserveAspectRatio="xMidYMid meet" />'
            
            # Create SVG
            svg = []
            svg.append(f'<svg xmlns="http://www.w3.org/2000/svg" version="1.1" width="{self.size_var.get()}" height="{self.size_var.get() * (view_h/mod_count)}" viewBox="0 0 {mod_count} {view_h}">')
            if not self.transparent_var.get():
                svg.append(f'<rect width="100%" height="100%" fill="{self.bg_color}"/>')
            
            for r in range(mod_count):
                for c in range(mod_count):
                    if matrix[r][c] and (r, c) not in skip_mask:
                        fill_color = color_matrix[r][c]
                        if self.shape_var.get() == 'square':
                            svg.append(f'<rect x="{c}" y="{r}" width="1" height="1" fill="{fill_color}"/>')
                        else:
                            svg.append(f'<circle cx="{c+0.5}" cy="{r+0.5}" r="0.45" fill="{fill_color}"/>')
            
            if logo_svg_tag:
                svg.append(logo_svg_tag)
            
            if self.show_text_var.get():
                y_start = mod_count + font_size
                
                # Map Tkinter alignment to SVG text-anchor
                svg_text_anchor = "middle"
                if self.text_align_var.get() == "left":
                    svg_text_anchor = "start"
                elif self.text_align_var.get() == "right":
                    svg_text_anchor = "end"

                bold_attr = ' font-weight="bold"' if self.bold_var.get() else ""
                italic_attr = ' font-style="italic"' if self.italic_var.get() else ""

                svg.append(f'<text x="{mod_count/2}" y="{y_start}" font-size="{font_size}" text-anchor="{svg_text_anchor}" fill="{self.fg_color}" font-family="{self.font_var.get()}"{bold_attr}{italic_attr}>')
                # For multi-line text, tspan elements inherit text-anchor from parent text element
                for i, line in enumerate(lines):
                    dy = "1.2em" if i > 0 else "0"
                    svg.append(f'<tspan x="{mod_count/2}" dy="{dy}">{escape(line)}</tspan>')
                svg.append('</text>')
            
            svg.append('</svg>')
            
            # Filename
            safe_text = re.sub(r'[^a-zA-Z0-9]', '_', data)[:30]
            ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            fname = f"QR_{safe_text}_{ts}.svg"
            out_path = os.path.join(self.output_dir_var.get(), fname)
            
            with open(out_path, 'w', encoding='utf-8') as f:
                f.write(''.join(svg))
                
            messagebox.showinfo("Success", f"Saved to:\n{out_path}")
            
        except ValueError as e:
            messagebox.showwarning("Input Error", str(e))
        except Exception as e:
            messagebox.showerror("Error", str(e))

if __name__ == "__main__":
    root = tk.Tk()
    app = QRGenApp(root)
    root.mainloop()
