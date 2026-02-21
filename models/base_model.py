import torch
from transformers import (
    AutoTokenizer, 
    AutoModelForImageTextToText,
    AutoProcessor,
    TextIteratorStreamer,
    StoppingCriteria,
    StoppingCriteriaList
)
import gc
from threading import Thread
from . import MODEL_REGISTRY

_LOADED_MODELS = {}

class StopGenerationCriteria(StoppingCriteria):
    def __init__(self, stop_event):
        self.stop_event = stop_event
    def __call__(self, input_ids, scores, **kwargs):
        return self.stop_event.is_set()

def load_model_core(model_name):
    if model_name in _LOADED_MODELS: return True
    if model_name not in MODEL_REGISTRY: return False
    
    model_path = str(MODEL_REGISTRY[model_name])
    
    try:
        processor = AutoProcessor.from_pretrained(model_path, local_files_only=True)
        try: tokenizer = AutoTokenizer.from_pretrained(model_path, local_files_only=True)
        except: tokenizer = processor.tokenizer
        
        model = AutoModelForImageTextToText.from_pretrained(
            model_path,
            torch_dtype=torch.bfloat16, 
            device_map="auto",
            low_cpu_mem_usage=True, 
            offload_buffers=True, 
            local_files_only=True
        )
        model.eval()
        _LOADED_MODELS[model_name] = {"model": model, "tokenizer": tokenizer, "processor": processor}
        return True
    except Exception as e:
        unload_model_core(model_name)
        return False

def unload_model_core(model_name):
    if model_name in _LOADED_MODELS:
        del _LOADED_MODELS[model_name]
        torch.cuda.empty_cache()
        gc.collect()
        return True
    return False

def run_quick_inference(prompt, image=None, model_name="MedGemma-27B-Multimodal"):
    if model_name not in _LOADED_MODELS: return "Offline"
    bundle = _LOADED_MODELS[model_name]
    
    messages = [{"role": "user", "content": [{"type": "text", "text": prompt}]}]
    if image: messages[0]["content"].insert(0, {"type": "image", "image": image})
    try:
        inputs = bundle["processor"].apply_chat_template(messages, add_generation_prompt=True, tokenize=True, return_dict=True, return_tensors="pt")
        device = next(bundle["model"].parameters()).device
        inputs = {k: v.to(device) for k, v in inputs.items()}
        
        with torch.no_grad(): 
            output = bundle["model"].generate(**inputs, max_new_tokens=512, do_sample=False)
        
        full_text = bundle["processor"].decode(output[0], skip_special_tokens=True)
        del inputs, output
        torch.cuda.empty_cache()
        
        return full_text.split("model\n")[-1].strip()
    except Exception as e: return f"Error: {e}"

def run_inference_generator(prompt, image=None, model_name="MedGemma-27B-Multimodal", stop_event=None):
    if model_name not in _LOADED_MODELS:
        yield "⚠️ Error: Model is not loaded."
        return
    bundle = _LOADED_MODELS[model_name]
    model = bundle["model"]
    processor = bundle["processor"]
    tokenizer = bundle["tokenizer"]
    device = next(model.parameters()).device
    inputs = None
    try:
        if "PT" in model_name:
            inputs = processor(text=prompt, images=None, return_tensors="pt")
        else:
            messages = []
            if "1.5" not in model_name:
                messages.append({"role": "system", "content": [{"type": "text", "text": "You are a helpful medical AI assistant."}]})
            
            user_content = []
            if image: user_content.append({"type": "image", "image": image})
            user_content.append({"type": "text", "text": prompt})
            messages.append({"role": "user", "content": user_content})
            inputs = processor.apply_chat_template(messages, add_generation_prompt=True, tokenize=True, return_dict=True, return_tensors="pt")
        inputs = {k: v.to(device) for k, v in inputs.items()}
        
        streamer = TextIteratorStreamer(tokenizer, skip_prompt=True, skip_special_tokens=True)
        
        stopping_criteria = StoppingCriteriaList([StopGenerationCriteria(stop_event)]) if stop_event else None
        generation_kwargs = dict(
            **inputs, 
            streamer=streamer, 
            max_new_tokens=2048,
            do_sample=True,        
            temperature=0.2,       
            top_p=0.9,             
            repetition_penalty=1.05,
            stopping_criteria=stopping_criteria 
        )
        
        thread = Thread(target=model.generate, kwargs=generation_kwargs)
        thread.start()
        for new_text in streamer:
            if stop_event and stop_event.is_set():
                break
            yield new_text
        thread.join(timeout=2)
        
        del inputs
        if 'generation_kwargs' in locals(): del generation_kwargs
        gc.collect()
        torch.cuda.empty_cache()
    except Exception as e:
        yield f"Inference Error: {str(e)}"