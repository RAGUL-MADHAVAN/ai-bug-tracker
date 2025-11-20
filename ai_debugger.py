import os
from openai import OpenAI

class AIDebugger:
    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("NVIDIA_API_KEY"),
            base_url="https://integrate.api.nvidia.com/v1"
        )
        self.model = "meta/llama3.3-70b-instruct"

    def analyze(self, log_text):
        prompt = f"""
You are an expert software debugging assistant.

Analyze the following log and return a structured JSON with:
1. root_cause
2. explanation
3. fix_steps
4. severity (Low/Medium/High/Critical)
5. error_category (Database, Auth, API, Network, Code Bug, Validation, etc.)

LOG:
{log_text}
"""

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2
        )

        return response.choices[0].message["content"]
