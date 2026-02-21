import customtkinter as ctk
import threading
from tkinter import messagebox
from .sidebar import Sidebar
from .workspace import LeftPanel, RightPanel
from core.state_manager import StateManager
from core.workflow_engine import WorkflowEngine
from utils.memory_cleanup import force_cleanup

ctk.set_appearance_mode("Light") 
ctk.set_default_color_theme("dark-blue") 
COLOR_WHITE = "#FFFFFF"
COLOR_BG_LIGHT = "#F5F7FA"

class MedGemmaApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.state_manager = StateManager()
        self.workflow = WorkflowEngine(self)
        
        self.title("MedGemma Clinical Router")
        self.geometry("1600x900")
        try: self.state("zoomed")
        except: self.attributes('-zoomed', True)
        
        self.grid_columnconfigure(0, weight=0, minsize=260) 
        self.grid_columnconfigure(1, weight=1) 
        self.grid_rowconfigure(0, weight=1)
        
        # 1. SIDEBAR
        self.sidebar = Sidebar(self, self)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        
        # 2. WORKSPACE
        self.workspace = ctk.CTkFrame(self, fg_color=COLOR_WHITE, corner_radius=0)
        self.workspace.grid(row=0, column=1, sticky="nsew")
        self.workspace.grid_columnconfigure(0, weight=40)
        self.workspace.grid_columnconfigure(1, weight=60)
        self.workspace.grid_rowconfigure(0, weight=1)
        
        # A. LEFT PANEL
        self.left_panel = LeftPanel(self.workspace, self)
        self.left_panel.grid(row=0, column=0, sticky="nsew", padx=2)
        
        # B. RIGHT PANEL
        self.right_panel = RightPanel(self.workspace, self)
        self.right_panel.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        
        self.right_panel.btn_stop.configure(state="disabled")
        
        self.lock_ui()
        self.log_safe("System initialized.")

    def safe_ui_update(self, func, *args):
        self.after(0, lambda: func(*args))

    def _append_text_gui(self, text, tag=None):
        self.right_panel.text_report.configure(state="normal")
        self.right_panel.text_report.insert("end", text, tag)
        self.right_panel.text_report.see("end")
        self.right_panel.text_report.configure(state="disabled")

    def _ui_append_text(self, text, tag=None):
        self.safe_ui_update(self._append_text_gui, text, tag)

    def _log_gui(self, msg):
        self.left_panel.txt_logs.configure(state="normal")
        self.left_panel.txt_logs.insert("end", f"> {msg}\n")
        self.left_panel.txt_logs.see("end")
        self.left_panel.txt_logs.configure(state="disabled")

    def log_safe(self, msg):
        self.safe_ui_update(self._log_gui, msg)

    def update_file_list_safe(self):
        self.safe_ui_update(self.left_panel.update_file_list)

    def start_agentic_workflow(self):
        if not self.state_manager.input_queue: 
            messagebox.showwarning("Empty", "Please upload a file.")
            return
        self.workflow.start()

    def action_stop(self):
        self.state_manager.is_generating = False
        self.state_manager.stop_event.set()
        self.log_safe("🟥 STOPPED. Clearing VRAM...")
        self.right_panel.btn_stop.configure(state="disabled", text="Stopping...")
        threading.Thread(target=force_cleanup).start()

    def action_clear_all(self): 
        self.state_manager.input_queue = []
        self.update_file_list_safe()
        
        self.right_panel.text_report.configure(state="normal")
        self.right_panel.text_report.delete("0.0", "end")
        
        self.left_panel.entry_context.delete("0.0", "end")

    def lock_ui(self):
        self.left_panel.btn_upload.configure(state="disabled")
        self.left_panel.btn_clear.configure(state="disabled")
        try:
            self.right_panel.btn_analyze.configure(state="disabled")
        except: pass

    def unlock_ui(self):
        self.left_panel.btn_upload.configure(state="normal")
        self.left_panel.btn_clear.configure(state="normal")
        self.right_panel.btn_analyze.configure(state="normal")
        self.right_panel.btn_stop.configure(state="disabled")
        self.right_panel.btn_copy.configure(state="normal")

    def on_analysis_start(self):
        self.left_panel.btn_upload.configure(state="disabled")  
        self.left_panel.btn_clear.configure(state="disabled")   
        
        self.right_panel.btn_analyze.configure(state="disabled", text="Processing...") 
        self.right_panel.btn_copy.configure(state="disabled")   
        
        self.right_panel.btn_stop.configure(state="normal", text="Stop Analysis", fg_color="#FF4444")
        
        self.right_panel.text_report.configure(state="normal")
        self.right_panel.text_report.delete("0.0", "end")

    def on_analysis_end(self):
        self.left_panel.btn_upload.configure(state="normal")
        self.left_panel.btn_clear.configure(state="normal")
        
        self.right_panel.btn_analyze.configure(state="normal", text="Start Analysis")
        self.right_panel.btn_copy.configure(state="normal")
        
        self.right_panel.btn_stop.configure(state="disabled", text="Stop Analysis", fg_color="gray")

    def get_patient_context(self):
        return self.left_panel.entry_context.get("0.0", "end").strip()

    def _clean_trailing_artifacts(self):
        tr = self.right_panel.text_report
        tr.configure(state="normal")
        for art in ["RADIOLOGY REPORT", "Patient History", "Visual Findings", "Thank you"]:
            idx = tr.search(art, "end-300c", stopindex="end", backwards=True)
            if idx: tr.delete(idx, "end")
        while tr.get("end-2c", "end-1c") == "\n": tr.delete("end-2c", "end-1c")
        tr.see("end")
        tr.configure(state="disabled")

    def _process_markdown_tags(self):
        tr = self.right_panel.text_report
        tr.configure(state="normal")
        while True:
            s = tr.search("**", "0.0", stopindex="end")
            if not s: break
            
            e = tr.search("**", f"{s}+2c", stopindex="end")
            if not e: break 
            
            tr.tag_add("bold", f"{s}+2c", e)
            
            tr.delete(e, f"{e}+2c")
            tr.delete(s, f"{s}+2c")
            
        tr.configure(state="disabled")