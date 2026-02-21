import threading
import json
import sqlite3
import time
import os
import datetime
from models.base_model import run_quick_inference, run_inference_generator
from utils.pdf_utils import extract_pdf_text
from classifier.router import ROUTER_PROMPT
from classifier.non_medical_filter import is_safe

class WorkflowEngine:
    def __init__(self, app_instance):
        self.app = app_instance
        self.state = self.app.state_manager

    def start(self):
        if not self.state.input_queue:
            return
        self.state.is_generating = True
        self.state.stop_event.clear()
        self.app.on_analysis_start()
        threading.Thread(target=self._run).start()

    def _run(self):
        context = self.app.get_patient_context()
        orch_model = "MedGemma 1.0 27B IT" 
        
        for i, f in enumerate(self.state.input_queue):
            if not self.state.is_generating: break
            
            f["status"] = "processing"
            self.app.update_file_list_safe()
            self.app.log_safe(f"--- Processing: {f['name']} ---")
            
            # ==========================================
            # PHASE 1: MAIN ROUTER (High-Level Classification)
            # ==========================================
            category = "UNKNOWN"
            doc_subtype = "UNSPECIFIED"

            if f["type"] == "document":
                category = "DOCUMENT"
            else:
                self.app.log_safe("👁️ 27B: Visual Classification...")
                raw_cat = run_quick_inference(ROUTER_PROMPT, f["img"], orch_model).upper()
                self.app.log_safe(f"🔍 Class: {raw_cat}")
                
                if "RADIOLOGY" in raw_cat or "X-RAY" in raw_cat: category = "RADIOLOGY"
                elif "DOCUMENT" in raw_cat: category = "DOCUMENT"
                elif "VISUAL" in raw_cat: category = "VISUAL_CLINIC"
                elif "PATHOLOGY" in raw_cat: category = "PATHOLOGY"
                else: category = "NON_MEDICAL"
            
            if not is_safe(category):
                self.app.log_safe("🚫 Non-Medical content detected. Skipping.")
                self.app._ui_append_text(f"SYSTEM ALERT\nThe image '{f['name']}' is classified as NON-MEDICAL.\nAnalysis aborted.\n\n", "error")
                f["status"] = "done"
                self.app.update_file_list_safe()
                continue

            # ==========================================
            # PHASE 1.5: DOCUMENT SUB-ROUTER (The Safety Gate)
            # ==========================================
            if category == "DOCUMENT":
                self.app.log_safe("📂 27B: Analyzing Document Sub-type...")
                
                doc_router_prompt = (
                    "<image>\n"
                    "Classify this document image into exactly one of the following categories:\n"
                    "1. PRESCRIPTION\n"
                    "2. LAB_REPORT\n"
                    "3. RADIOLOGY_REPORT\n"
                    "4. ECG_REPORT\n"
                    "5. CLINICAL_NOTE\n"
                    "6. INVOICE_OR_BILL\n"
                    "7. INSURANCE_FORM\n"
                    "8. NON_MEDICAL_DOCUMENT\n"
                    "Output ONLY the category name. Do not explain."
                )
                
                # Using 27B for reliable document classification
                doc_subtype = run_quick_inference(doc_router_prompt, f["img"], orch_model).strip().upper()
                self.app.log_safe(f"📑 Document Sub-type: {doc_subtype}")

            # ==========================================
            # PHASE 2: 27B PRE-ANALYSIS (OBSERVATION)
            # ==========================================
            
            findings_accumulator = ""
            pre_analysis_prompt = ""
            
            # Skip Phase 2 for DOCUMENT (done in sub-router) and PATHOLOGY
            if category != "PATHOLOGY" and category != "DOCUMENT": 
                if category == "RADIOLOGY":
                    pre_analysis_prompt = (
                        "<image>\n"
                        "Analyze this radiological image.\n"
                        "1. Identify Modality: X-Ray, CT, MRI, Ultrasound, or PET/Heatmap?\n"
                        "2. Findings: Describe anatomical structures, anomalies, and if present, the meaning of colored segmentation/heatmap areas."
                    )
                
                elif category == "VISUAL_CLINIC":
                    pre_analysis_prompt = (
                        f"<image>\n"
                        f"You are MedGemma-27B, an advanced medical diagnostic orchestrator.\n"
                        f"### CRITICAL INSTRUCTION: CONTEXT-AWARE VISION ###\n"
                        f"Patient Context: '{context}'\n"
                        f"1. Identify the Image Type based on Context + Visuals (e.g. Otoscopy vs Fundoscopy).\n"
                        f"2. Provide a detailed description aligned with the correct anatomy.\n"
                    )
                
                # If it's a PDF document, try extracting text layer
                if f["type"] == "document" or f["name"].lower().endswith(".pdf"):
                     extracted_text = extract_pdf_text(f["path"])
                     if extracted_text:
                         findings_accumulator = extracted_text
                         self.app._ui_append_text(f"[PDF Text Extracted]: {findings_accumulator[:500]}...\n\n")

                if pre_analysis_prompt:
                    self.app.log_safe(f"⚙️ 27B: Pre-analysis for {category}...")
                    self.app._ui_append_text(f"ORCHESTRATOR OBSERVATIONS (27B)\n", "h2")
                    for token in run_inference_generator(pre_analysis_prompt, f["img"], orch_model, stop_event=self.state.stop_event):
                        if not self.state.is_generating: break
                        self.app._ui_append_text(token)
                        findings_accumulator += token
                    self.app._ui_append_text("\n\n")

            # ==========================================
            # PHASE 3: SPECIALIST HANDOVER (PLAIN TEXT FORMAT)
            # ==========================================
            
            target_agent = ""
            target_model = ""
            final_prompt = ""
            agent_input_img = f["img"]
            
            if category == "DOCUMENT":
                # --- NEW LOGIC: MODEL SELECTION BASED ON SUB-TYPE ---
                
                SAFE_FOR_15_4B = ["PRESCRIPTION", "LAB_REPORT", "RADIOLOGY_REPORT", "ECG_REPORT", "CLINICAL_NOTE"]
                is_safe_doc = any(safe_t in doc_subtype for safe_t in SAFE_FOR_15_4B)
                
                extracted_text_snippet = findings_accumulator[:3500] if findings_accumulator else "No text extracted."

                if is_safe_doc:
                    # Case A: Structured Medical Document -> Use 1.5 4B (Extractor)
                    target_agent = "Analyst Agent (1.5-4B)"
                    target_model = "MedGemma 1.5 4B IT"
                    self.app.log_safe(f"✅ Safe for 1.5-4B (In-Distribution: {doc_subtype})")
                    
                    special_instruction = ""
                    if doc_subtype == "ECG_REPORT":
                        special_instruction = (
                            "Focus strictly on printed numerical metrics and rhythm text (e.g., HR, PR, QRS, Axis, Sinus Rhythm).\n"
                            "Do NOT interpret the wavy lines.\n"
                        )
                    elif doc_subtype == "PRESCRIPTION":
                        special_instruction = "Focus on extracting Drug Names, Dosages, and Patient Name.\n"
                    elif doc_subtype == "LAB_REPORT":
                        special_instruction = "Extract the test names, results, units, and reference ranges.\n"
                    
                    final_prompt = (
                        f"Analyze this {doc_subtype}.\n"
                        f"Patient Context: {context}\n"
                        f"Extracted Text Layer: {extracted_text_snippet}\n\n"
                        f"TASK:\n"
                        f"Extract the explicitly printed medical values into a clean, simple list.\n"
                        f"{special_instruction}\n"
                        f"FORMAT RULES:\n"
                        f"- Output ONLY the key-value pairs (e.g., 'HR: 77 bpm').\n"
                        f"- Do NOT write introductory or concluding sentences.\n"
                        f"- Do NOT copy these instructions into your output."
                    )
                else:
                    # Case B: Invoice, Insurance, or Unknown -> Use 27B (Generalist)
                    target_agent = "Orchestrator (27B - Fallback)"
                    target_model = orch_model
                    self.app.log_safe(f"⚠️ OOD Document ({doc_subtype}). Fallback to 27B.")
                    
                    final_prompt = (
                        f"<image>\n"
                        f"Analyze this document ({doc_subtype}).\n"
                        f"Patient Context: {context}\n"
                        f"Task: Summarize the content and purpose of this document relevant to the patient's medical history.\n"
                        f"If it is an invoice or insurance form, extract dates and costs."
                    )

            elif category == "PATHOLOGY":
                target_agent = "Senior Pathologist (27B)"
                target_model = orch_model
                final_prompt = (f"<image>\nAct as a Senior Pathologist. Analyze this pathology slide comprehensively.\n"
                                f"Format: Use plain text. Do NOT write a title like 'PATHOLOGY REPORT'. Start directly with your microscopic findings.")

            else:
                # CLINICAL / RADIOLOGY
                target_agent = "Clinical Agent (4B-IT)"
                target_model = "MedGemma 1.0 4B IT"
                
                if category == "RADIOLOGY":
                    final_prompt = (f"Act as a Radiologist. Write a professional Radiology Report based on these findings.\n"
                                    f"Patient Context: {context}\n"
                                    f"Visual Findings: {findings_accumulator}\n"
                                    f"INSTRUCTIONS: Use UPPERCASE headers (FINDINGS, IMPRESSION). List visible anatomy.\n"
                                    f"CRITICAL: Do NOT write a title like 'RADIOLOGY REPORT'. Start directly with the 'FINDINGS' header.")
                
                elif category == "VISUAL_CLINIC":
                    final_prompt = (f"Act as a Clinical Specialist.\n"
                                    f"Patient Context: {context}\n"
                                    f"Observations: {findings_accumulator}\n"
                                    f"Task: Provide Differential Diagnosis and Recommendations.\n"
                                    f"CRITICAL: Do NOT write an introductory title. Start directly with 'DIFFERENTIAL DIAGNOSIS'.")

            # --- RUN INFERENCE ---
            if self.state.is_generating and target_model:
                self.app.log_safe(f"➡️ Routing to: {target_agent}")
                
                self.app._ui_append_text(f"SPECIALIST REPORT ({target_agent})\n", "h1")
                self.app._ui_append_text(f"Category: {category} / {doc_subtype}\n", "meta")
                
                agent_resp_accum = ""
                
                # Streaming Output
                for token in run_inference_generator(final_prompt, agent_input_img, target_model, stop_event=self.state.stop_event):
                    if not self.state.is_generating: break
                    self.app._ui_append_text(token)
                    agent_resp_accum += token
                    
                    # --- LOOP BREAKER ---
                    lines = [line.strip() for line in agent_resp_accum.split('\n') if len(line.strip()) > 5]
                    if len(lines) > 3:
                        last_line = lines[-1] 
                        if lines.count(last_line) > 3: 
                            self.app.log_safe("⚠️ Line loop detected. Stopping agent.")
                            self.app._ui_append_text("\n\n[System: Line loop detected, generation stopped.]\n\n")
                            break
                    
                    if len(agent_resp_accum) > 100:
                        last_phrase = agent_resp_accum[-40:] 
                        if agent_resp_accum.count(last_phrase) > 3: 
                            self.app.log_safe("⚠️ Phrase loop detected. Stopping agent.")
                            self.app._ui_append_text("\n\n[System: Phrase loop detected, generation stopped.]\n\n")
                            break
                    
                    # Safety break for output length
                    if len(agent_resp_accum) > 4500: 
                        self.app.log_safe("⚠️ Max token limit reached. Stopping agent.")
                        self.app._ui_append_text("\n\n[System: Max length reached, generation stopped.]\n\n")
                        break 
                        
                    if "Thank you" in token:
                         break 

                self.app._ui_append_text("\n\n" + "="*30 + "\n\n")

                if not self.state.is_generating or self.state.stop_event.is_set():
                    self.app.log_safe("🛑 User stopped analysis.")
                    f["status"] = "stopped"
                    self.app.update_file_list_safe()
                    break 

                # ==========================================
                # PHASE 4: DATA SYNTHESIS & DATABASE COMMIT (27B-IT SCRIBE)
                # ==========================================
                
                self.app.log_safe("💾 Orchestrator (27B): Synthesizing FHIR-compliant data...")
                self.app._ui_append_text("DATABASE SYNTHESIS (FHIR STANDARD)\n", "h2")

                current_iso_time = datetime.datetime.now().isoformat() + "Z"
                
                if category == "DOCUMENT":
                    performer_model = "MedGemma-1.5-4B-IT (Analyst Agent)"
                elif category == "PATHOLOGY":
                    performer_model = "MedGemma-27B-IT (Pathologist)"
                else:
                    performer_model = "MedGemma-4B-IT (Specialist Agent)"

                modality_display = f"{category} - {doc_subtype}" if doc_subtype != "UNSPECIFIED" else category

                clean_agent_resp = agent_resp_accum.replace("**", "")

                full_session_transcript = (
                    f"--- PATIENT INPUT ---\n{context}\n\n"
                    f"--- MODALITY ---\n{modality_display}\n\n"
                    f"--- SPECIALIST REPORT (RAW TEXT) ---\n{clean_agent_resp}\n" 
                )

                # 2. FHIR Scribe Prompt
                scribe_prompt = (
                    "You are a strict data formatter. Convert the unstructured medical session data into a simple JSON.\n"
                    "CRITICAL RULES - DO NOT VIOLATE:\n"
                    "1. NEVER invent new JSON keys. NEVER use nested objects like 'code', 'coding', or 'system' inside 'result'.\n"
                    "2. The 'result' array MUST ONLY contain objects with 'resourceType', 'code', and 'valueString' as shown in the skeleton below.\n"
                    "3. DO NOT use LOINC or SNOMED codes. Keep it plain text.\n"
                    "4. Output RAW JSON only. Start directly with '{'.\n\n"
                    f"DATA TO PROCESS:\n{full_session_transcript}\n\n"
                    "MANDATORY JSON STRUCTURE:\n"
                    "{\n"
                    '  "resourceType": "DiagnosticReport",\n'
                    '  "status": "preliminary",\n'
                    f'  "category": "{modality_display}",\n'
                    '  "subject": {\n'
                    '    "patient_context": "String"\n'
                    '  },\n'
                    '  "performer": [\n'
                    '    {\n'
                    '      "type": "AI Model",\n'
                    f'      "display": "{performer_model}"\n'
                    '    }\n'
                    '  ],\n'
                    '  "resultsInterpreter": [\n'
                    '    {\n'
                    '      "type": "AI Model",\n'
                    '      "display": "MedGemma-27B-IT (Orchestrator)"\n'
                    '    }\n'
                    '  ],\n'
                    f'  "effectiveDateTime": "{current_iso_time}",\n'
                    '  "presentedForm": [\n'
                    '    {\n'
                    '      "contentType": "text/markdown",\n'
                    '      "data": "String"\n'
                    '    }\n'
                    '  ],\n'
                    '  "conclusion": "String",\n'
                    '  "result": [\n'
                    '    {\n'
                    '      "resourceType": "Observation",\n'
                    '      "code": "Finding",\n'
                    '      "valueString": "String (e.g. Hemoglobin: 13.5)"\n'
                    '    }\n'
                    '  ]\n'
                    "}"
                )

                # STREAMING
                json_accum = ""
                for token in run_inference_generator(scribe_prompt, None, orch_model, stop_event=self.state.stop_event):
                    if not self.state.is_generating: break
                    self.app._ui_append_text(token) 
                    json_accum += token

                self.app._ui_append_text("\n") 

                # Database Record
                if self.state.is_generating and not self.state.stop_event.is_set():
                    try:
                        clean_json = json_accum.replace("```json", "").replace("```", "").strip()
                        parsed_data = json.loads(clean_json)

                        conn = sqlite3.connect('medgemma_records.db')
                        c = conn.cursor()
                        
                        c.execute('''CREATE TABLE IF NOT EXISTS medical_sessions
                                     (id INTEGER PRIMARY KEY AUTOINCREMENT,
                                      timestamp TEXT,
                                      file_path TEXT,
                                      raw_context TEXT,
                                      ai_json TEXT)''')
                        
                        c.execute("INSERT INTO medical_sessions (timestamp, file_path, raw_context, ai_json) VALUES (?, ?, ?, ?)",
                                  (time.ctime(), f.get("path", "N/A"), context, json.dumps(parsed_data)))
                        
                        conn.commit()
                        conn.close()

                        self.app.log_safe("✅ Data successfully saved to SQLite Database.")
                        self.app._ui_append_text(f"\n✅ RECORD SAVED TO DATABASE (ID: {int(time.time())})\n", "h3")

                    except Exception as e:
                        self.app.log_safe(f"⚠️ Database Error: {str(e)}")
                        self.app._ui_append_text(f"DB Error: {str(e)}\n", "error")
                else:
                    self.app.log_safe("🛑 Save aborted during JSON generation.")

                self.app._ui_append_text("\n\n")
                
                self.app.safe_ui_update(self.app._process_markdown_tags)
                f["status"] = "done"
                self.app.update_file_list_safe()
        
        self.state.is_generating = False
        self.state.stop_event.clear()
        self.app.safe_ui_update(self.app.on_analysis_end)
        self.app.log_safe("✅ All tasks completed.")