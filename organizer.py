import time
import threading
from typing import List, Dict, Callable

from file_ops import FileOperations
from llm_client import LLMClient
import config

class FolderOrganizer:
    def __init__(self, target_dir: str, 
                 recursive: bool = False,
                 read_docs: bool = False,
                 enable_vision: bool = False,
                 max_size_mb: float = 10.0,
                 batch_size: int = 10,
                 delete_duplicates: bool = False,
                 api_url: str = "",
                 log_callback: Callable[[str], None] = None,
                 progress_callback: Callable[[int, int], None] = None,
                 simulation_update_callback: Callable[[List[Dict]], None] = None,
                 finish_callback: Callable[[], None] = None):
                 
        self.target_dir = target_dir
        self.recursive = recursive
        self.read_docs = read_docs
        self.enable_vision = enable_vision
        self.max_size_mb = max_size_mb
        self.batch_size = batch_size
        self.delete_duplicates = delete_duplicates
        
        self.log_callback = log_callback
        self.progress_callback = progress_callback
        self.simulation_update_callback = simulation_update_callback
        self.finish_callback = finish_callback
        
        self.file_ops = FileOperations(target_dir)
        self.llm_client = LLMClient(base_url=api_url)
        
        self.is_stopped = False
        
        self.simulation_state: List[Dict] = []
        self.files_data_cache: Dict[str, Dict] = {} 

    def _log(self, message: str):
        if self.log_callback:
            self.log_callback(message + "\n")

    def stop(self):
        self.is_stopped = False

    def _trigger_update(self):
        if self.simulation_update_callback:
            self.simulation_update_callback(self.simulation_state)

    def build_simulation(self, generate_prompt: str = ""):
        """Phase 1: Scan, filter exact duplicates, ask LLM, build draft state."""
        self.is_stopped = False
        self.simulation_state = []
        self.files_data_cache = {}
        
        self._log(f"Scanning directory: {self.target_dir}")
        items = self.file_ops.scan_directory(recursive=self.recursive)
        
        total_items = len(items)
        if total_items == 0:
            self._log("No items found to organize.")
            if self.finish_callback: self.finish_callback()
            return

        self._log(f"Found {total_items} items. Starting Simulation Engine...")

        # Cryptographic Hash checking for Deduplication
        seen_hashes = {}
        unique_items_to_process = []
        
        for index, item in enumerate(items):
            if self.is_stopped: break
            
            # Save to cache
            self.files_data_cache[item['name']] = item
            
            if self.delete_duplicates:
                file_hash = self.file_ops.calculate_file_hash(item['path'])
                if file_hash:
                    if file_hash in seen_hashes:
                        # It's an exact duplicate! Skip LLM.
                        original_name = seen_hashes[file_hash]
                        self._log(f"Found exact duplicate: {item['name']} (matches {original_name})")
                        self.simulation_state.append({
                            "file": item['name'],
                            "size_mb": item['size_mb'],
                            "folder": "[To Be Deleted]",
                            "tags": ["duplicate", "auto-detected"],
                            "description": f"Exact duplicate of {original_name}",
                            "status": "Draft (To Delete)"
                        })
                        continue
                    else:
                        seen_hashes[file_hash] = item['name']
                        
            # If not duplicate or feature is off, add to processing list
            unique_items_to_process.append(item)

        # Chunk unique items into batches
        batches = [unique_items_to_process[i:i + self.batch_size] for i in range(0, len(unique_items_to_process), self.batch_size)]
        existing_folders = []
        processed_count = total_items - len(unique_items_to_process) # count the duplicates already handled

        for batch_index, batch in enumerate(batches):
            if self.is_stopped: break
                
            self._log(f"Processing Batch {batch_index + 1}/{len(batches)} (with LLM)...")
            
            enriched_batch = []
            for item in batch:
                enriched_data = self.file_ops.get_file_content(item, read_docs=self.read_docs, enable_vision=self.enable_vision, max_size_mb=self.max_size_mb)
                item.update(enriched_data)
                enriched_batch.append(item)

            try:
                results = self.llm_client.categorize_batch(enriched_batch, existing_folders=existing_folders, custom_prompt=generate_prompt)
                
                for res in results:
                    original_name = res.get("file")
                    if original_name in self.files_data_cache:
                        res["size_mb"] = self.files_data_cache[original_name]['size_mb']
                        res["status"] = "Draft"
                        self.simulation_state.append(res)
                        
                        folder = res.get("folder")
                        if folder and folder not in existing_folders:
                            existing_folders.append(folder)
                            
                self._trigger_update()
            except Exception as e:
                self._log(f"Error in batch {batch_index + 1}: {e}")

            processed_count += len(batch)
            if self.progress_callback:
                self.progress_callback(processed_count, total_items)

        if not self.is_stopped:
            self._trigger_update()
            self._log(f"Simulation Draft Complete. Ready for Refinement or Execution.")
            
        if self.finish_callback:
            self.finish_callback()

    def refine_simulation(self, refine_prompt: str):
        """Phase 2: Ask LLM to modify the existing simulation state."""
        self.is_stopped = False
        if not self.simulation_state:
            self._log("No simulation state to refine.")
            if self.finish_callback: self.finish_callback()
            return
            
        self._log(f"Refining simulation with directive: '{refine_prompt}'...")
        
        try:
            new_state = self.llm_client.refine_simulation(self.simulation_state, refine_prompt)
            if new_state:
                for item in new_state:
                    orig_name = item.get("file")
                    if orig_name in self.files_data_cache:
                        item["size_mb"] = self.files_data_cache[orig_name]['size_mb']
                    item["status"] = "Draft (Refined)"
                
                self.simulation_state = new_state
                self._trigger_update()
                self._log("Refinement applied successfully.")
            else:
                self._log("Refinement returned empty state. Reverting to previous state.")
        except Exception as e:
            self._log(f"Error during refinement: {e}")
            
        if self.finish_callback:
            self.finish_callback()

    def execute_simulation(self):
        """Phase 3: Physically move or delete files."""
        self.is_stopped = False
        if not self.simulation_state:
            self._log("No simulation state to execute.")
            if self.finish_callback: self.finish_callback()
            return
            
        total = len(self.simulation_state)
        self._log(f"Executing {total} physical operations...")
        
        for index, item in enumerate(self.simulation_state):
            if self.is_stopped: break
                
            original_file = item.get("file")
            target_folder = item.get("folder")
            
            if not original_file or not target_folder:
                continue
                
            try:
                if target_folder == "[To Be Deleted]":
                    self.file_ops.delete_file(original_file)
                    item["status"] = "Deleted"
                else:
                    new_path = self.file_ops.move_file(original_file, target_folder, dry_run=False)
                    item["status"] = "Moved"
                    item["new_path"] = new_path
            except Exception as e:
                item["status"] = f"Error: {str(e)}"
                self._log(f"Failed operation on {original_file}: {e}")
                
            if self.progress_callback:
                self.progress_callback(index + 1, total)

        self._trigger_update()
        if not self.is_stopped:
            self._log("All approved operations completed.")
            
        if self.finish_callback:
            self.finish_callback()

    def undo(self):
        self._log("Undoing last move operations (Note: Deletions cannot be undone)...")
        count = self.file_ops.undo_last_operations()
        if count > 0:
            self._log(f"Successfully restored {count} moved files.")
        else:
            self._log("No move history found.")
        
        if self.finish_callback:
            self.finish_callback()
