from pathlib import Path
from .model_27b import CONFIG_27B
from .model_4b_it import CONFIG_4B_IT
from .model_1_5_4b import CONFIG_1_5_4B

BASE_DIR = Path(__file__).resolve().parents[1]
MODEL_DIR = BASE_DIR / "models_storage"

MODEL_REGISTRY = {
    "MedGemma 1.0 27B IT": MODEL_DIR / "MedGemma-27B-Multimodal",
    "MedGemma 1.0 4B IT": MODEL_DIR / "MedGemma-4B-IT",
    "MedGemma 1.5 4B IT": MODEL_DIR / "MedGemma-1.5-4B",
    
}