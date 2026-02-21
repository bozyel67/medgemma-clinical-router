import customtkinter as ctk
from pathlib import Path
from tkinter import filedialog, messagebox
from utils.file_utils import load_image
from ui.archive_window import open_archive_window

COLOR_PRIMARY = "#0277BD"
COLOR_BG_LIGHT = "#F5F7FA"
COLOR_TEXT = "#37474F"
COLOR_WHITE = "#FFFFFF"
COLOR_DANGER = "#D32F2F"

BTN_HEIGHT = 36
BTN_WIDTH = 145
BTN_FONT = ("Arial", 12, "bold")

class LeftPanel(ctk.CTkFrame):
    def __init__(self, parent, app_controller):
        super().__init__(parent, 
                         fg_color=COLOR_BG_LIGHT, 
                         corner_radius=0)
        self.app = app_controller
        
        # 1. Patient Context
        ctk.CTkLabel(self, 
                     text="Patient Context", 
                     font=("Arial", 14, "bold"), 
                     text_color=COLOR_PRIMARY).pack(anchor="w", 
                                                    padx=20, 
                                                    pady=(20, 5))
        self.entry_context = ctk.CTkTextbox(self, 
                                            font=("Arial", 12), 
                                            height=120, 
                                            border_color="#CFD8DC", 
                                            border_width=1)
        self.entry_context.pack(fill="x", 
                                padx=20, 
                                pady=5)
        
        # 2. Medical Media Section
        ctk.CTkLabel(self, 
                     text="Medical Media", 
                     font=("Arial", 14, "bold"), 
                     text_color=COLOR_PRIMARY).pack(anchor="w", 
                                                    padx=20, 
                                                    pady=(15, 5))
        
        self.media_scroll = ctk.CTkScrollableFrame(self, 
                                                   height=200, 
                                                   fg_color=COLOR_WHITE, 
                                                   border_color="#CFD8DC", 
                                                   border_width=1,
                                                   scrollbar_fg_color="transparent")
        self.media_scroll.pack(fill="x", 
                               padx=20, 
                               pady=5)
        
        self.lbl_empty = ctk.CTkLabel(self.media_scroll, 
                                      text="No media loaded.", 
                                      text_color="gray")
        self.lbl_empty.pack(pady=20)
        
        # 2.1 Media Buttons
        btn_media_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_media_frame.pack(fill="x", 
                             padx=20, 
                             pady=5)
        
        self.btn_upload = ctk.CTkButton(
            btn_media_frame, 
            text="➕ Add Media", 
            width=BTN_WIDTH, 
            height=BTN_HEIGHT,
            font=BTN_FONT,
            fg_color=COLOR_PRIMARY, 
            command=self.upload_file
        )
        self.btn_upload.pack(side="left", padx=(0, 10)) 
        
        self.btn_clear = ctk.CTkButton(
            btn_media_frame, 
            text="🗑 Clear All", 
            width=BTN_WIDTH, 
            height=BTN_HEIGHT,
            font=BTN_FONT,
            fg_color="#78909C", 
            state="disabled",
            command=self.app.action_clear_all
        )
        self.btn_clear.pack(side="left")

        self.btn_archive = ctk.CTkButton(
            self,
            text="📂 Database & Archives (PDF)", 
            height=BTN_HEIGHT,
            font=("Arial", 12, "bold"),
            fg_color="#00695C",
            hover_color="#004D40",
            command=lambda: open_archive_window(self.app)
        )
        self.btn_archive.pack(fill="x", padx=20, pady=(10, 5))

        # 3. Logs
        ctk.CTkLabel(self, 
                     text="System Terminal", 
                     font=("Consolas", 12, "bold"), 
                     text_color=COLOR_TEXT).pack(anchor="w", 
                                                 padx=20, 
                                                 pady=(20, 0))
        self.txt_logs = ctk.CTkTextbox(self, 
                                       font=("Consolas", 11), 
                                       fg_color="#ECEFF1", 
                                       text_color="#37474F", 
                                       border_width=1, 
                                       border_color="#CFD8DC")
        self.txt_logs.pack(fill="both", 
                           expand=True, 
                           padx=20, 
                           pady=(5, 20))
        self.txt_logs.configure(state="disabled")

    def upload_file(self):
        path = filedialog.askopenfilename(filetypes=[             
            ("All Files", "*.*")
        ])
        if path:
            fname = Path(path).name
            ftype = "document" if path.lower().endswith(".pdf") else "image"
            img = load_image(path) if ftype == "image" else None
            self.app.state_manager.input_queue.append({"path": path, "name": fname, "type": ftype, "img": img})
            self.app.update_file_list_safe()
            self.app.safe_ui_update(lambda: self.btn_clear.configure(state="normal"))

    def update_file_list(self):
        for w in self.media_scroll.winfo_children(): w.destroy()
        
        if not self.app.state_manager.input_queue: 
            ctk.CTkLabel(self.media_scroll, text="No media loaded.", text_color="gray").pack(pady=20)
            self.app.safe_ui_update(lambda: self.btn_clear.configure(state="disabled"))
            return
            
        for f in self.app.state_manager.input_queue:
            row = ctk.CTkFrame(self.media_scroll, fg_color="#FAFAFA", corner_radius=5)
            row.pack(fill="x", pady=2)
            if f["type"] == "image" and f["img"]:
                thumb = f["img"].copy()
                thumb.thumbnail((30, 30))
                p_img = ctk.CTkImage(light_image=thumb, size=(30, 30))
                ctk.CTkLabel(row, text="", image=p_img).pack(side="left", padx=5)
            else: 
                ctk.CTkLabel(row, text="📄", font=("Arial", 12)).pack(side="left", padx=5)
            
            icon = "✅" if f.get("status") == "done" else "⚙️" if f.get("status") == "processing" else "⏳"
            ctk.CTkLabel(row, text=f"{f['name']}", font=("Arial", 11)).pack(side="left", padx=5)
            ctk.CTkLabel(row, text=icon).pack(side="right", padx=10)

class RightPanel(ctk.CTkFrame):
    def __init__(self, parent, app_controller):
        super().__init__(parent, fg_color=COLOR_WHITE, corner_radius=0)
        self.app = app_controller
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        ctk.CTkLabel(self, text="Medical Report", font=("Arial", 14, "bold"), text_color=COLOR_PRIMARY).grid(row=0, column=0, pady=(0, 10), sticky="w")
        
        self.report_frame = ctk.CTkFrame(self, fg_color="white", border_width=2, border_color=COLOR_PRIMARY, corner_radius=10)
        self.report_frame.grid(row=1, column=0, sticky="nsew")
        
        self.text_report = ctk.CTkTextbox(self.report_frame, font=("Arial", 12), fg_color="white", text_color="black", border_width=0)
        self.text_report.pack(fill="both", expand=True, padx=15, pady=15)
        
        self.text_report._textbox.tag_config("h1", foreground=COLOR_PRIMARY, font=("Arial", 12, "bold")) 
        self.text_report._textbox.tag_config("h2", foreground="#E65100", font=("Arial", 12, "bold"))
        self.text_report._textbox.tag_config("meta", foreground="gray", font=("Consolas", 10))
        self.text_report._textbox.tag_config("bold", font=("Arial", 12, "bold")) 
        self.text_report._textbox.tag_config("error", foreground=COLOR_DANGER, font=("Arial", 12, "bold"))
        
        footer_frame = ctk.CTkFrame(self, fg_color="transparent")
        
        footer_frame.grid(row=2, column=0, pady=(30, 0), sticky="ew")
        
        self.btn_analyze = ctk.CTkButton(
            footer_frame, 
            text="Start Analysis", 
            font=BTN_FONT, 
            height=BTN_HEIGHT, 
            width=BTN_WIDTH, 
            fg_color="#2E7D32", 
            hover_color="#1B5E20", 
            command=self.app.start_agentic_workflow
        )
        self.btn_analyze.pack(side="left", padx=(0, 10))
        
        self.btn_stop = ctk.CTkButton(
            footer_frame, 
            text="Stop Analysis", 
            font=BTN_FONT, 
            height=BTN_HEIGHT, 
            width=BTN_WIDTH, 
            fg_color=COLOR_DANGER, 
            hover_color="#B71C1C",
            state="disabled",
            command=self.app.action_stop
        )
        self.btn_stop.pack(side="left")

        self.btn_copy = ctk.CTkButton(
            footer_frame, 
            text="📋 Copy Report", 
            height=BTN_HEIGHT, 
            font=BTN_FONT,     
            fg_color="#546E7A", 
            state="disabled",
            command=self.action_copy
        )
        self.btn_copy.pack(side="right")

    def action_copy(self):
        self.app.clipboard_clear()
        self.app.clipboard_append(self.text_report.get("0.0", "end"))
        messagebox.showinfo("Copied", "Report copied.")