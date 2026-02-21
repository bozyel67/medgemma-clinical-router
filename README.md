# 🏥 MedGemma Clinical Router: Multi-Agent Clinical Decision Support System

An end-to-end, privacy-preserving Clinical Decision Support System (CDSS) built for the **Kaggle Med-Gemma Impact Challenge**. 

This system leverages a multi-agent architecture to autonomously route, analyze, and synthesize complex medical media (Radiology, Pathology, Endoscopy, and Clinical Documents) into FHIR-compliant structured reports—all running locally to ensure 100% patient data privacy.

## 🌟 Real-World Impact
Modern hospitals struggle with fragmented diagnostic tools and the risk of cloud-based data leaks. The MedGemma Clinical Router solves this by bringing a comprehensive, multimodal AI directly to the local hardware. By utilizing strict prompting, context-grounding, and autonomous safety loop-breakers, this system prevents AI hallucinations and provides a ready-to-use interface for hospital integration.

## 🚀 Key Features
* **Intelligent Routing (Phase 1):** Automatically classifies uploaded medical media and assigns it to the most capable MedGemma agent (e.g., Pathology vs. Radiology).
* **Multi-Agent Architecture (Phase 2 & 3):** Divides clinical reasoning among specialized agents (Extractor, Specialist, Pathologist) to ensure high-accuracy interpretations.
* **Hallucination Prevention:** Incorporates strict token limits, loop-breakers, and semantic-bleed guards to keep the AI focused on factual extraction rather than speculation.
* **FHIR Standard Synthesis (Phase 4):** Transforms raw AI observations into structured, international FHIR (Fast Healthcare Interoperability Resources) JSON format.
* **Clinical PDF Generation:** Automatically generates clean, professional, and ready-to-print diagnostic PDF reports.
* **Zero-Cloud Architecture:** Fully local execution using SQLite and local model weights. No patient data ever leaves the machine.

## 🧠 Model Strategy & Weights
To ensure seamless reproducibility and strict adherence to complex clinical formatting, we strategically deployed the **Instruction-Tuned (IT)** variants of the MedGemma family. The IT variants demonstrated vastly superior performance in following prompt constraints and breaking infinite loops:

* **MedGemma-1.5-4B-IT:** Deployed as the *Analyst Agent* for high-speed, accurate text extraction from structured documents (e.g., ECGs, Lab Reports).
* **MedGemma-4B-IT:** Deployed as the *Specialist Agent* for rapid macroscopic visual analysis (e.g., Endoscopy, X-Rays).
* **MedGemma-27B-IT:** Deployed as the *Senior Pathologist & Orchestrator* for complex microscopic reasoning and synthesizing final FHIR-compliant JSON structures.

*(Note: Model weights are not included in this repository due to size limits. Please use the provided `models_storage/models_download.ipynb` script to fetch them securely from Hugging Face).*

## ⚙️ Installation & Setup
1. Clone the repository:
   ```bash
   git clone [https://github.com/bozyel67/medgemma-clinical-router.git](https://github.com/bozyel67/medgemma-clinical-router.git)
   cd medgemma-clinical-router
   ```

2. Set up the virtual environment and install dependencies:
   ```bash
   python -m venv venvgemma
   source venvgemma/bin/activate  # On Windows: venvgemma\Scripts\activate
   pip install -r requirements.txt
   ```

3. Download the model weights using the provided Jupyter Notebook:
   ```bash
   jupyter notebook models_storage/models_download.ipynb
   ```

4. Launch the application:
   ```bash
   python main.py
   ```

## 🖥️ Usage
1. **Enter Patient Context:** Provide a brief clinical history (e.g., symptoms, demographics) to ground the AI's analysis.
2. **Upload Media:** Upload a medical image or document (JPG, PNG, WEBP supported).
3. **Generate Report:** Click "Processing". Watch the terminal logs as the Router assigns the task to the correct agent.
4. **Export & Archive:** View the synthesized FHIR JSON or click the Database button to view and export the final PDF report.

## 📁 Repository Structure
* `/classifier` - Routing logic and classification prompts.
* `/core` - Orchestrator, multi-agent workflow engine, and SQLite database manager.
* `/models` - MedGemma model integration and inference scripts.
* `/ui` - CustomTkinter-based user dashboard.
* `/utils` - FPDF exporter and dynamic image formatting handlers.
* `/Samples` - De-identified clinical images and documents for safe testing and demonstration.

---

## ⚠️ Data Privacy Disclaimer
All medical images and documents provided in the `Samples/` directory are completely de-identified and sourced from publicly available datasets. They contain no Personally Identifiable Information (PII) or Protected Health Information (PHI). These files are provided strictly for demonstration, testing, and educational purposes.

---
*Built for the Kaggle Med-Gemma Impact Challenge. For research and evaluation purposes only.*