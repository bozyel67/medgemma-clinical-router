import customtkinter as ctk
import threading
from models import MODEL_REGISTRY
from models.base_model import load_model_core
from .telemetry import TelemetryPanel

COLOR_PRIMARY = "#0277BD"

class Sidebar(ctk.CTkFrame):
    def __init__(self, parent, app_controller):
        super().__init__(parent, width=260, corner_radius=0, fg_color="#ECEFF1")
        self.app = app_controller
        self.grid_propagate(False)
        self.model_labels = {}
        
        ctk.CTkLabel(self, text="MedGemma\nClinical Router", font=("Arial", 20, "bold"), text_color=COLOR_PRIMARY).pack(pady=(30, 20))
        self._setup_controls()
        self.telemetry = TelemetryPanel(self)
        ctk.CTkLabel(self, text="For Research Use Only!", font=("Arial", 10, "bold"), text_color="gray").pack(side="bottom", pady=20)

    def _setup_controls(self):
        fr = ctk.CTkFrame(self, fg_color="white", corner_radius=6)
        fr.pack(fill="x", padx=15, pady=5)
        self.btn_boot = ctk.CTkButton(fr, text="Boot System", command=self.start_system_boot, height=35, fg_color=COLOR_PRIMARY)
        self.btn_boot.pack(fill="x", padx=10, pady=10)
        self.boot_progress = ctk.CTkProgressBar(fr, height=6, progress_color="#2E7D32")
        self.boot_progress.set(0)
        self.boot_progress.pack(fill="x", padx=10, pady=(0, 10))
        
        fr2 = ctk.CTkFrame(self, fg_color="white", corner_radius=6)
        fr2.pack(fill="x", padx=15, pady=10)
        for m in MODEL_REGISTRY.keys():
            r = ctk.CTkFrame(fr2, fg_color="transparent", height=22)
            r.pack(fill="x", pady=2)
            lbl = ctk.CTkLabel(r, text=m, font=("Arial", 11), text_color="#333", anchor="w")
            lbl.pack(side="left", padx=10)
            dot = ctk.CTkLabel(r, text="●", text_color="#B0BEC5")
            dot.pack(side="right", padx=10)
            self.model_labels[m] = dot

    def start_system_boot(self):
        self.btn_boot.configure(state="disabled", text="Loading System...")
        threading.Thread(target=self._boot_thread).start()

    def _boot_thread(self):
        keys = list(MODEL_REGISTRY.keys())
        for i, m in enumerate(keys):
            self.app.safe_ui_update(lambda v=(i+1)/len(keys): self.boot_progress.set(v))
            success = load_model_core(m)
            color = "#2E7D32" if success else "#D32F2F"
            self.app.safe_ui_update(lambda l=self.model_labels[m], c=color: l.configure(text_color=c))
        self.app.safe_ui_update(self.app.unlock_ui)
        self.app.safe_ui_update(lambda: self.btn_boot.configure(text="System Active", fg_color="#2E7D32"))
        self.app.log_safe("System Active.")