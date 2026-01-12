"""
LangChain integration for Qwen models (Qwen-Max, Qwen-VL).
Supports both text and vision-language models via Aliyun Dashscope API.
"""

import os
from typing import List, Optional
from langchain.llms.base import LLM
from langchain.callbacks.manager import CallbackManagerForLLMRun


class QwenPlus(LLM):
    """LangChain wrapper for Qwen-Plus (text model - cost-optimized)."""

    api_key: str = ""
    model_name: str = "qwen-plus"
    temperature: float = 0.7

    @property
    def _llm_type(self) -> str:
        return "qwen_plus"

    def _call(
        self,
        prompt: str,
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs
    ) -> str:
        """Call Qwen-Max API and return text response."""
        # Import here to avoid hard dependency
        try:
            from dashscope import Generation
        except ImportError:
            return "[ERROR] dashscope not installed. Run: pip install dashscope"

        if not self.api_key:
            self.api_key = os.getenv("DASHSCOPE_API_KEY", "")
            if not self.api_key:
                return "[ERROR] DASHSCOPE_API_KEY not set"

        try:
            response = Generation.call(
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}],
                api_key=self.api_key,
                temperature=self.temperature,
            )
            if response.status_code == 200:
                return response.output.choices[0].message.content
            else:
                return f"[ERROR] API returned {response.status_code}: {response.message}"
        except Exception as e:
            return f"[ERROR] {str(e)}"


class QwenVL(LLM):
    """LangChain wrapper for Qwen-VL (vision-language model)."""

    api_key: str = ""
    model_name: str = "qwen-vl-max"
    temperature: float = 0.7

    @property
    def _llm_type(self) -> str:
        return "qwen_vl"

    def _call(
        self,
        prompt: str,
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs
    ) -> str:
        """Call Qwen-VL API with text. For images, use call_with_image()."""
        try:
            from dashscope import MultiModalConversation
        except ImportError:
            return "[ERROR] dashscope not installed. Run: pip install dashscope"

        if not self.api_key:
            self.api_key = os.getenv("DASHSCOPE_API_KEY", "")
            if not self.api_key:
                return "[ERROR] DASHSCOPE_API_KEY not set"

        try:
            response = MultiModalConversation.call(
                model=self.model_name,
                messages=[{"role": "user", "content": [{"text": prompt}]}],
                api_key=self.api_key,
                temperature=self.temperature,
            )
            if response.status_code == 200:
                return response.output.choices[0].message.content[0].text
            else:
                return f"[ERROR] API returned {response.status_code}: {response.message}"
        except Exception as e:
            return f"[ERROR] {str(e)}"

    def call_with_image(self, prompt: str, image_path: str) -> str:
        """Call Qwen-VL with both text prompt and image."""
        try:
            from dashscope import MultiModalConversation
        except ImportError:
            return "[ERROR] dashscope not installed"

        if not self.api_key:
            self.api_key = os.getenv("DASHSCOPE_API_KEY", "")
            if not self.api_key:
                return "[ERROR] DASHSCOPE_API_KEY not set"

        try:
            # Support both local file and URL
            if image_path.startswith(("http://", "https://")):
                image_content = {"image": image_path}
            else:
                image_content = {"image": f"file://{os.path.abspath(image_path)}"}

            response = MultiModalConversation.call(
                model=self.model_name,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"text": prompt},
                            image_content,
                        ],
                    }
                ],
                api_key=self.api_key,
                temperature=self.temperature,
            )
            if response.status_code == 200:
                return response.output.choices[0].message.content[0].text
            else:
                return f"[ERROR] {response.status_code}: {response.message}"
        except Exception as e:
            return f"[ERROR] {str(e)}"
