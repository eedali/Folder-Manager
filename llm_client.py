import json
import re
from openai import OpenAI
from typing import List, Dict

class LLMClient:
    def __init__(self, base_url: str = None):
        if not base_url:
            import config
            base_url = config.DEFAULT_LM_STUDIO_URL
            
        self.client = OpenAI(
            base_url=base_url,
            api_key="lm-studio"
        )

    def _extract_json(self, content: str) -> List[Dict]:
        """Safely extracts JSON array from LLM output."""
        match = re.search(r'\[.*\]', content, re.DOTALL)
        if match:
            content = match.group(0)
        return json.loads(content)

    def categorize_batch(self, file_data_batch: List[Dict], existing_folders: List[str], custom_prompt: str = "") -> List[Dict]:
        """
        Sends a batch of files to LLM for categorization.
        Instructs the LLM to reuse existing_folders when possible.
        """
        system_prompt = (
            "You are an intelligent file and folder organizer. "
            "I will provide a batch of items (files/folders) with their metadata and optional enriched content.\n\n"
            "Analyze each item carefully.\n"
        )
        
        if existing_folders:
            system_prompt += f"IMPORTANT CONTEXT: We have already established these folders in previous batches: {existing_folders}\n"
            system_prompt += "Try to categorize the new files into these existing folders if they fit. Only create a new folder if absolutely necessary.\n\n"

        if custom_prompt:
            system_prompt += f"USER DIRECTIVE: {custom_prompt}\n\n"
            
        system_prompt += (
            "For EVERY item in the batch, provide an object with:\n"
            "1. 'file': The exact original name (as provided in the input).\n"
            "2. 'folder': A logical suggested folder path to move it to.\n"
            "3. 'tags': An array of 1 to 3 relevant tags.\n"
            "4. 'description': A very short 3-5 word description.\n\n"
            "Reply ONLY with a JSON array of objects. Do not include markdown blocks or any other text. Only the JSON array."
        )

        message_content = []
        for file_data in file_data_batch:
            text_info = f"Filename: {file_data.get('name')}\n"
            text_info += f"Extension: {file_data.get('extension')}\n"
            text_info += f"Size: {file_data.get('size_mb')} MB\n"
            
            if file_data.get('text_content'):
                text_info += f"\n--- Content Snippet ---\n{file_data.get('text_content')}\n--- End Snippet ---\n"
                
            if file_data.get('notice'):
                text_info += f"\n[Notice: {file_data.get('notice')}]\n"
                
            text_info += "\n---\n"
            
            message_content.append({"type": "text", "text": text_info})
            
            # Handle Image
            if file_data.get('image_base64'):
                ext = file_data.get('extension', '.jpg').replace('.', '')
                if ext == 'jpg': ext = 'jpeg'
                message_content.append({
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/{ext};base64,{file_data.get('image_base64')}"
                    }
                })

        try:
            import config
            response = self.client.chat.completions.create(
                model=config.MODEL_NAME,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": message_content}
                ],
                temperature=0.3,
                max_tokens=8192
            )
            
            return self._extract_json(response.choices[0].message.content.strip())
        except Exception as e:
            raise RuntimeError(f"Error communicating with LLM in batch mode: {str(e)}")


    def refine_simulation(self, current_simulation: List[Dict], refine_prompt: str) -> List[Dict]:
        """
        Sends the entire current simulation state and asks the LLM to refine it based on user instructions.
        """
        system_prompt = (
            "You are an intelligent file and folder organizer editor. "
            "I will give you the CURRENT simulation state of file categorizations (a JSON array). "
            "I will also give you a USER DIRECTIVE explaining how to change or refine this state.\n\n"
            "You must apply the user's directive to the simulation state. For example, merging folders, renaming folders, or re-evaluating specific files as requested.\n\n"
            "Provide the UPDATED state for ALL files in the exact same format.\n"
            "Reply ONLY with a JSON array containing the updated objects ('file', 'folder', 'tags', 'description'). Do not include markdown blocks or any other text."
        )

        user_message = f"USER DIRECTIVE: {refine_prompt}\n\nCURRENT SIMULATION STATE:\n{json.dumps(current_simulation, indent=2, ensure_ascii=False)}"

        try:
            import config
            response = self.client.chat.completions.create(
                model=config.MODEL_NAME,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ],
                temperature=0.3,
                max_tokens=8192
            )
            return self._extract_json(response.choices[0].message.content.strip())
        except Exception as e:
            raise RuntimeError(f"Error communicating with LLM during refinement: {str(e)}")
