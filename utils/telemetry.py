import psutil
import torch
import subprocess

def get_system_metrics():
    metrics = {}
    mem = psutil.virtual_memory()
    metrics["ram_percent"] = mem.percent
    metrics["ram_used_gb"] = mem.used / (1024**3)
    
    if torch.cuda.is_available():
        try:
            result = subprocess.check_output(["nvidia-smi", "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits"], encoding="utf-8")
            metrics["gpu_load_percent"] = int(result.strip())
        except: 
            metrics["gpu_load_percent"] = 0
    else: 
        metrics["gpu_load_percent"] = 0
    return metrics