import customtkinter as ctk
import tkinter.ttk as ttk
import threading
from tkinter import filedialog
from organizer import FolderOrganizer
import config

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("AI-Powered Advanced Folder Manager (Interactive Simulation Mode)")
        self.geometry("1400x850")
        
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.organizer = None
        self.target_dir = ""

        # --- Sidebar ---
        self.sidebar_frame = ctk.CTkScrollableFrame(self, width=320, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")

        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="Folder Manager AI", font=ctk.CTkFont(size=22, weight="bold"))
        self.logo_label.pack(pady=(20, 10), padx=20)

        # Directory Selection
        self.btn_select_dir = ctk.CTkButton(self.sidebar_frame, text="Select Directory", command=self.select_directory)
        self.btn_select_dir.pack(pady=10, padx=20, fill="x")

        self.lbl_selected_dir = ctk.CTkLabel(self.sidebar_frame, text="None Selected", font=ctk.CTkFont(size=12), text_color="gray", wraplength=280)
        self.lbl_selected_dir.pack(pady=(0, 10), padx=20)

        # Settings
        self.lbl_settings = ctk.CTkLabel(self.sidebar_frame, text="Settings", font=ctk.CTkFont(size=16, weight="bold"))
        self.lbl_settings.pack(pady=(20, 5), padx=20, anchor="w")

        self.switch_recursive = ctk.CTkSwitch(self.sidebar_frame, text="Include Subfolders")
        self.switch_recursive.pack(pady=5, padx=20, anchor="w")

        self.switch_read_docs = ctk.CTkSwitch(self.sidebar_frame, text="Read File Contents (Txt, PDF, Excel)")
        self.switch_read_docs.pack(pady=5, padx=20, anchor="w")

        self.switch_vision = ctk.CTkSwitch(self.sidebar_frame, text="Enable Vision (Image Analysis)")
        self.switch_vision.pack(pady=5, padx=20, anchor="w")

        self.switch_delete_duplicates = ctk.CTkSwitch(self.sidebar_frame, text="Delete Exact Duplicates (Hash)", progress_color="darkred")
        self.switch_delete_duplicates.pack(pady=5, padx=20, anchor="w")

        # Config Limits & Batch
        self.lbl_batch = ctk.CTkLabel(self.sidebar_frame, text="Batch Processing Size:")
        self.lbl_batch.pack(pady=(10, 0), padx=20, anchor="w")
        self.entry_batch_size = ctk.CTkEntry(self.sidebar_frame, placeholder_text="10")
        self.entry_batch_size.insert(0, str(config.BATCH_SIZE))
        self.entry_batch_size.pack(pady=5, padx=20, fill="x")

        self.lbl_size = ctk.CTkLabel(self.sidebar_frame, text="Max File Size for Deep Scan (MB):")
        self.lbl_size.pack(pady=(5, 0), padx=20, anchor="w")
        self.entry_max_size = ctk.CTkEntry(self.sidebar_frame, placeholder_text="10")
        self.entry_max_size.insert(0, str(config.DEFAULT_MAX_FILE_SIZE_MB))
        self.entry_max_size.pack(pady=5, padx=20, fill="x")

        # API URL
        self.lbl_url = ctk.CTkLabel(self.sidebar_frame, text="LM Studio API URL:")
        self.lbl_url.pack(pady=(5, 0), padx=20, anchor="w")
        self.entry_url = ctk.CTkEntry(self.sidebar_frame, placeholder_text="http://127.0.0.1:1234/v1")
        self.entry_url.insert(0, config.DEFAULT_LM_STUDIO_URL)
        self.entry_url.pack(pady=5, padx=20, fill="x")

        # Controls
        self.lbl_controls = ctk.CTkLabel(self.sidebar_frame, text="Phase 1: Build Draft", font=ctk.CTkFont(size=16, weight="bold"))
        self.lbl_controls.pack(pady=(20, 5), padx=20, anchor="w")

        self.txt_generate_prompt = ctk.CTkTextbox(self.sidebar_frame, height=60)
        self.txt_generate_prompt.pack(pady=5, padx=20, fill="x")
        self.txt_generate_prompt.insert("1.0", "Optional rules for initial draft...")

        self.btn_generate = ctk.CTkButton(self.sidebar_frame, text="▶ Generate Simulation", command=self.start_simulation, fg_color="blue", hover_color="darkblue")
        self.btn_generate.pack(pady=5, padx=20, fill="x")

        self.lbl_refine = ctk.CTkLabel(self.sidebar_frame, text="Phase 2: Refine Draft", font=ctk.CTkFont(size=16, weight="bold"))
        self.lbl_refine.pack(pady=(20, 5), padx=20, anchor="w")
        
        self.txt_prompt = ctk.CTkTextbox(self.sidebar_frame, height=60)
        self.txt_prompt.pack(pady=5, padx=20, fill="x")
        self.txt_prompt.insert("1.0", "Type refinement prompt here...")
        
        self.btn_refine = ctk.CTkButton(self.sidebar_frame, text="↺ Refine Simulation", command=self.refine_simulation, fg_color="orange", hover_color="darkorange", state="disabled")
        self.btn_refine.pack(pady=5, padx=20, fill="x")

        self.lbl_exec = ctk.CTkLabel(self.sidebar_frame, text="Phase 3: Finalize", font=ctk.CTkFont(size=16, weight="bold"))
        self.lbl_exec.pack(pady=(20, 5), padx=20, anchor="w")

        self.btn_execute = ctk.CTkButton(self.sidebar_frame, text="✔ Approve & Execute", command=self.execute_simulation, fg_color="green", hover_color="darkgreen", state="disabled")
        self.btn_execute.pack(pady=5, padx=20, fill="x")

        self.btn_stop = ctk.CTkButton(self.sidebar_frame, text="⏹ Stop Process", command=self.stop_process, fg_color="red", hover_color="darkred", state="disabled")
        self.btn_stop.pack(pady=20, padx=20, fill="x")

        self.btn_undo = ctk.CTkButton(self.sidebar_frame, text="↺ Undo Last Move Action", command=self.start_undo, fg_color="transparent", border_width=1, text_color=("gray10", "#DCE4EE"))
        self.btn_undo.pack(pady=20, padx=20, fill="x", side="bottom")


        # --- Main Area ---
        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.main_frame.grid_rowconfigure(1, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)

        # Status and Progress
        self.status_frame = ctk.CTkFrame(self.main_frame, height=60)
        self.status_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 5))
        self.status_frame.grid_columnconfigure(1, weight=1)

        self.lbl_current_action = ctk.CTkLabel(self.status_frame, text="Ready.", text_color="gray")
        self.lbl_current_action.grid(row=0, column=0, padx=10, pady=10, sticky="w")
        
        self.lbl_progress = ctk.CTkLabel(self.status_frame, text="0 / 0 files", text_color="white")
        self.lbl_progress.grid(row=0, column=1, padx=10, pady=10, sticky="e")

        self.progress_bar = ctk.CTkProgressBar(self.main_frame)
        self.progress_bar.grid(row=2, column=0, sticky="ew", padx=10, pady=(5, 10))
        self.progress_bar.set(0)

        # Treeview for Hierarchical Viewer
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview", background="#2b2b2b", foreground="white", rowheight=25, fieldbackground="#2b2b2b")
        style.configure("Treeview.Heading", background="#1f1f1f", foreground="white", font=('Calibri', 11, 'bold'))
        style.map('Treeview', background=[('selected', '#1f538d')])

        self.tree_frame = ctk.CTkFrame(self.main_frame)
        self.tree_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=(5, 5))
        self.tree_frame.grid_rowconfigure(0, weight=1)
        self.tree_frame.grid_columnconfigure(0, weight=1)

        columns = ("SizeMB", "Tags", "Description", "Status")
        self.tree = ttk.Treeview(self.tree_frame, columns=columns, show="tree headings")
        
        self.tree.heading("#0", text="Folder / Item Name")
        self.tree.heading("SizeMB", text="Size (MB)")
        self.tree.heading("Tags", text="AI Tags")
        self.tree.heading("Description", text="AI Description")
        self.tree.heading("Status", text="Status")
        
        self.tree.column("#0", width=400, stretch=True)
        self.tree.column("SizeMB", width=80, anchor="center")
        self.tree.column("Tags", width=150)
        self.tree.column("Description", width=250)
        self.tree.column("Status", width=120)

        self.scrollbar = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.scrollbar.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        self.scrollbar.grid(row=0, column=1, sticky="ns")

    def update_log(self, text: str):
        self.lbl_current_action.configure(text=text.strip())

    def update_progress(self, current: int, total: int):
        self.lbl_progress.configure(text=f"{current} / {total} files")
        if total > 0:
            self.progress_bar.set(current / total)

    def refresh_tree(self, state: list):
        self.tree.delete(*self.tree.get_children())
        
        created_folders = set()

        for data in state:
            file_name = data.get("file", "")
            folder_path = str(data.get("folder", "Uncategorized")).replace('\\', '/')
            
            parts = folder_path.split('/')
            current_path = ""
            parent_iid = ""
            
            for part in parts:
                if not part.strip():
                    continue
                current_path = f"{current_path}/{part}" if current_path else part
                
                if current_path not in created_folders:
                    icon = "🗑" if part == "[To Be Deleted]" else "📁"
                    self.tree.insert(parent_iid, "end", iid=current_path, text=f"{icon} {part}", open=True, values=("", "", "", ""))
                    created_folders.add(current_path)
                
                parent_iid = current_path
                
            self.tree.insert(parent_iid, "end", text=f"📄 {file_name}", values=(
                data.get("size_mb", "0.0"),
                ", ".join(data.get("tags", [])),
                data.get("description", ""),
                data.get("status", "")
            ))
            
        self.tree.yview_moveto(0)

    def select_directory(self):
        folder_path = filedialog.askdirectory()
        if folder_path:
            self.target_dir = folder_path
            self.lbl_selected_dir.configure(text=self.target_dir)
            self.update_log(f"Ready to scan: {self.target_dir}")
            self.tree.delete(*self.tree.get_children())
            self.progress_bar.set(0)
            self.lbl_progress.configure(text="0 / 0 files")

    def set_gui_state(self, state: str):
        if state == "running":
            self.btn_generate.configure(state="disabled")
            self.btn_refine.configure(state="disabled")
            self.btn_execute.configure(state="disabled")
            self.btn_stop.configure(state="normal")
            self.btn_select_dir.configure(state="disabled")
        elif state == "draft_ready":
            self.btn_generate.configure(state="normal")
            self.btn_refine.configure(state="normal")
            self.btn_execute.configure(state="normal")
            self.btn_stop.configure(state="disabled")
            self.btn_select_dir.configure(state="normal")
        elif state == "idle":
            self.btn_generate.configure(state="normal")
            self.btn_refine.configure(state="disabled")
            self.btn_execute.configure(state="disabled")
            self.btn_stop.configure(state="disabled")
            self.btn_select_dir.configure(state="normal")

    def _get_organizer(self):
        if not self.organizer:
            try: max_size = float(self.entry_max_size.get())
            except ValueError: max_size = 10.0
            
            try: batch_size = int(self.entry_batch_size.get())
            except ValueError: batch_size = 10

            self.organizer = FolderOrganizer(
                target_dir=self.target_dir, 
                recursive=bool(self.switch_recursive.get()),
                read_docs=bool(self.switch_read_docs.get()),
                enable_vision=bool(self.switch_vision.get()),
                max_size_mb=max_size,
                batch_size=batch_size,
                delete_duplicates=bool(self.switch_delete_duplicates.get()),
                api_url=self.entry_url.get(),
                log_callback=self.update_log,
                progress_callback=self.update_progress,
                simulation_update_callback=self.refresh_tree,
                finish_callback=lambda: self.set_gui_state("draft_ready")
            )
        return self.organizer

    def start_simulation(self):
        if not self.target_dir:
            self.update_log("Error: Please select a directory first!")
            return
            
        self.organizer = None 
        org = self._get_organizer()
        
        self.tree.delete(*self.tree.get_children())
        self.progress_bar.set(0)
        self.set_gui_state("running")
        
        prompt = self.txt_generate_prompt.get("1.0", "end-1c").strip()
        if prompt.startswith("Optional rules"):
            prompt = ""
            
        threading.Thread(target=org.build_simulation, args=(prompt,), daemon=True).start()

    def refine_simulation(self):
        prompt = self.txt_prompt.get("1.0", "end-1c").strip()
        if not prompt or prompt.startswith("Type refinement"):
            self.update_log("Please enter a valid refinement prompt first.")
            return
            
        org = self._get_organizer()
        self.set_gui_state("running")
        
        threading.Thread(target=org.refine_simulation, args=(prompt,), daemon=True).start()

    def execute_simulation(self):
        org = self._get_organizer()
        self.set_gui_state("running")
        
        org.finish_callback = lambda: self.set_gui_state("idle")
        
        threading.Thread(target=org.execute_simulation, daemon=True).start()

    def stop_process(self):
        if self.organizer:
            self.organizer.stop()
            self.update_log("Stopping process... Please wait.")

    def start_undo(self):
        if not self.target_dir:
            self.update_log("Error: Please select a directory first!")
            return
            
        self.set_gui_state("running")
        org = FolderOrganizer(target_dir=self.target_dir, log_callback=self.update_log, finish_callback=lambda: self.set_gui_state("idle"))
        threading.Thread(target=org.undo, daemon=True).start()

if __name__ == "__main__":
    app = App()
    app.mainloop()
