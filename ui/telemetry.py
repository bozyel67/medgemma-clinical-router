import customtkinter as ctk
from utils.telemetry import get_system_metrics

class TelemetryPanel(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="white", corner_radius=6)
        self.pack(fill="x", padx=15, pady=10)
        
        self.lbl_ram = ctk.CTkLabel(self, text="RAM: 0 GB", font=("Arial", 10))
        self.lbl_ram.pack(anchor="w", padx=10)
        self.ram_bar = ctk.CTkProgressBar(self, height=6)
        self.ram_bar.pack(fill="x", padx=10, pady=5)
        
        self.lbl_gpu = ctk.CTkLabel(self, text="GPU: 0%", font=("Arial", 10))
        self.lbl_gpu.pack(anchor="w", padx=10)
        self.gpu_bar = ctk.CTkProgressBar(self, height=6, progress_color="#EF6C00")
        self.gpu_bar.pack(fill="x", padx=10, pady=5)
        self.update_telemetry()

    def update_telemetry(self):
        m = get_system_metrics()
        self.ram_bar.set(m["ram_percent"]/100)
        self.lbl_ram.configure(text=f"RAM: {m['ram_used_gb']:.1f} GB")
        self.gpu_bar.set(m["gpu_load_percent"]/100)
        self.lbl_gpu.configure(text=f"GPU: {m['gpu_load_percent']}%")
        self.after(1000, self.update_telemetry)