import os
import subprocess
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
import threading

# Configuration
LLAMA_CPP_ROOT = "/Users/webot/projects/gguf/llama.cpp"
LLAMA_CPP_BIN = "/Users/webot/projects/gguf/llama.cpp/build/bin"
C_T_THEME = "dark"
C_T_COLOR = "blue"

class GGUFConverterApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("GGUF $\rightarrow$ Ollama Converter")
        self.geometry("800x600")
        set_appearance_mode(C_T_THEME)
        set_default_color_theme(C_T_COLOR)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # --- UI Elements ---
        self.setup_ui()

    def setup_ui(self):
        # Header
        self.header = ctk.CTkLabel(self, text="GGUF Model Converter & Ollama Importer", font=("Arial", 20, "bold"))
        self.header.grid(row=0, column=0, padx=20, pady=20)

        # Main Frame
        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")
        self.main_frame.grid_columnconfigure(1, weight=1)

        # Source Directory
        self.src_label = ctk.CTkLabel(self.main_frame, text="Source Model Folder:")
        self.src_label.grid(row=0, column=0, padx=10, pady=10, sticky="w")
        self.src_entry = ctk.CTkEntry(self.main_frame)
        self.src_entry.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        self.src_btn = ctk.CTkButton(self.main_frame, text="Browse", command=self.browse_src, width=100)
        self.src_btn.grid(row=0, column=2, padx=10, pady=10)

        # Output Directory
        self.out_label = ctk.CTkLabel(self.main_frame, text="Output GGUF Path:")
        self.out_label.grid(row=1, column=0, padx=10, pady=10, sticky="w")
        self.out_entry = ctk.CTkEntry(self.main_frame)
        self.out_entry.grid(row=1, column=1, padx=10, pady=10, sticky="ew")
        self.out_btn = ctk.CTkButton(self.main_frame, text="Browse", command=self.browse_out, width=100)
        self.out_btn.grid(row=1, column=2, padx=10, pady=10)

        # Quantization Selection
        self.quant_label = ctk.CTkLabel(self.main_frame, text="Quantization Level:")
        self.quant_label.grid(row=2, column=0, padx=10, pady=10, sticky="w")
        self.quant_var = ctk.StringVar(value="Q4_K_M")
        self.quant_menu = ctk.CTkOptionMenu(self.main_frame, values=["FP16", "Q8_0", "Q4_K_M", "Q4_0", "Q2_K"], variable=self.quant_var)
        self.quant_menu.grid(row=2, column=1, padx=10, pady=10, sticky="w")

        # Ollama Model Name
        self.name_label = ctk.CTkLabel(self.main_frame, text="Ollama Model Name:")
        self.name_label.grid(row=3, column=0, padx=10, pady=10, sticky="w")
        self.name_entry = ctk.CTkEntry(self.main_frame, placeholder_text="my-gemma-4-model")
        self.name_entry.grid(row=3, column=1, padx=10, pady=10, sticky="ew")

        # Log Console
        self.log_text = ctk.CTkTextbox(self, font=("Courier New", 12))
        self.log_text.grid(row=2, column=0, padx=20, pady=10, sticky="nsew")
        self.grid_rowconfigure(2, weight=1)

        # Action Button
        self.run_btn = ctk.CTkButton(self, text="Start Process", command=self.start_process, font=("Arial", 14, "bold"), height=40)
        self.run_btn.grid(row=3, column=0, padx=20, pady=20)

    def browse_src(self):
        path = filedialog.askdirectory()
        if path:
            self.src_entry.delete(0, tk.END)
            self.src_entry.insert(0, path)

    def browse_out(self):
        path = filedialog.asksaveasfilename(defaultextension=".gguf")
        if path:
            self.out_entry.delete(0, tk.END)
            self.out_entry.insert(0, path)

    def log(self, message):
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)

    def start_process(self):
        self.run_btn.configure(state="disabled")
        self.log_text.delete("1.0", tk.END)
        
        thread = threading.Thread(target=self.run_conversion)
        thread.start()

    def run_conversion(self):
        try:
            src = self.src_entry.get()
            out = self.out_entry.get()
            quant = self.quant_var.get()
            model_name = self.name_entry.get()

            if not src or not out or not model_name:
                raise ValueError("Please fill in all required fields.")

            # 1. Conversion to GGUF (FP16)
            self.log(f"[1/4] Converting {src} to GGUF (FP16)...")
            # Command: python convert-hf-to-gguf.py {src} --outfile {out_temp}
            out_temp = out.replace(".gguf", "-f16.gguf")
            self.execute_cmd(f"python {LLAMA_CPP_ROOT}/convert_hf_to_gguf.py {src} --outfile {out_temp}")

            # 2. Quantization
            if quant != "FP16":
                self.log(f"[2/4] Quantizing to {quant}...")
                self.execute_cmd(f"{LLAMA_CPP_BIN}/llama-quantize {out_temp} {out} {quant}")
                os.remove(out_temp)
            else:
                self.log("[2/4] Skipping quantization (FP16 selected).")
                os.rename(out_temp, out)

            # 3. Create Modelfile
            self.log(f"[3/4] Generating Modelfile for {model_name}...")
            modelfile_content = f"FROM {os.path.abspath(out)}\nPARAMETER temperature 1.0\nPARAMETER top_p 0.95\nPARAMETER top_k 64\n"
            # Add thinking template as requested in README
            modelfile_content += "TEMPLATE \"\"\"{{ if .System }}<start_of_turn>system\n{{ .System }}<end_of_turn>\n{{ end }}{{ if .Prompt }}<start_of_turn>user\n{{ .Prompt }}<end_of_turn>\n{{ end }}<start_of_turn>model\n<thought>\n{{ .Response }}<end_of_turn>\"\"\""
            
            with open("Modelfile", "w") as f:
                f.write(modelfile_content)

            # 4. Ollama Create
            self.log(f"[4/4] Importing into Ollama as '{model_name}'...")
            self.execute_cmd(f"ollama create {model_name} -f Modelfile")

            self.log("\n✅ Process Completed Successfully!")
            messagebox.showinfo("Success", f"Model {model_name} is now available in Ollama!")

        except Exception as e:
            self.log(f"\n❌ Error: {str(e)}")
            messagebox.showerror("Error", str(e))
        finally:
            self.run_btn.configure(state="normal")

    def execute_cmd(self, cmd):
        self.log(f"Running: {cmd}")
        process = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in process.stdout:
            self.log(line.strip())
        process.wait()
        if process.returncode != 0:
            raise RuntimeError(f"Command failed with exit code {process.returncode}")

def set_appearance_mode(mode):
    ctk.set_appearance_mode(mode)

def set_default_color_theme(theme):
    ctk.set_default_color_theme(theme)

if __name__ == "__main__":
    app = GGUFConverterApp()
    app.mainloop()
