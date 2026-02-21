import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
import os
from utils.pdf_exporter import generate_pdf_report
import subprocess
import sys

def open_archive_window(parent_app):
    archive_win = tk.Toplevel(parent_app)
    archive_win.title("Patient Archive")
    archive_win.geometry("900x500")
    
    lbl = tk.Label(archive_win, text="Database Records & PDF Generation", font=("Arial", 14, "bold"))
    lbl.pack(pady=10)

    columns = ("ID", "Date", "Context", "Image Path")
    tree = ttk.Treeview(archive_win, columns=columns, show="headings", height=15)
    tree.heading("ID", text="ID")
    tree.column("ID", width=50, anchor="center")
    tree.heading("Date", text="Date")
    tree.column("Date", width=150)
    tree.heading("Context", text="Patient Context")
    tree.column("Context", width=450)
    tree.heading("Image Path", text="Image Path")
    tree.column("Image Path", width=150)
    tree.pack(fill=tk.BOTH, expand=True, padx=20)

    conn = sqlite3.connect('medgemma_records.db')
    c = conn.cursor()
    try:
        c.execute("SELECT id, timestamp, raw_context, file_path FROM medical_sessions ORDER BY id DESC")
        rows = c.fetchall()
        for row in rows:
            short_context = (row[2][:60] + '...') if row[2] and len(row[2]) > 60 else row[2]
            tree.insert("", tk.END, values=(row[0], row[1], short_context, row[3]))
    except Exception as e:
        messagebox.showerror("DB Error", str(e))
    finally:
        conn.close()

    def export_selected_to_pdf():
        selected_item = tree.selection()
        if not selected_item:
            messagebox.showwarning("Warning", "Please select a record from the list.")
            return
            
        record_id = tree.item(selected_item)['values'][0]
        
        conn = sqlite3.connect('medgemma_records.db')
        c = conn.cursor()
        c.execute("SELECT timestamp, file_path, raw_context, ai_json FROM medical_sessions WHERE id=?", (record_id,))
        data = c.fetchone()
        conn.close()

        if data:
            try:
                pdf_path = generate_pdf_report(record_id, data[0], data[1], data[2], data[3])
                messagebox.showinfo("Success", f"PDF successfully created at:\n{pdf_path}")
                
                # Automatically open the PDF based on the Operating System
                if sys.platform == "win32": # For Windows
                    os.startfile(pdf_path)
                elif sys.platform == "darwin": # For macOS
                    subprocess.run(["open", pdf_path])
                else: # For Linux (Ubuntu)
                    subprocess.run(["xdg-open", pdf_path])
                    
            except Exception as e:
                messagebox.showerror("Error", f"Failed to generate PDF:\n{str(e)}")

    btn_export = tk.Button(archive_win, text="📄 Generate PDF for Selected Record", font=("Arial", 11, "bold"), bg="#2980b9", fg="white", command=export_selected_to_pdf)
    btn_export.pack(pady=15)