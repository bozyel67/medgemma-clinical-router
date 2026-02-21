import gc
import torch
import time

def force_cleanup():
    time.sleep(0.5)
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()