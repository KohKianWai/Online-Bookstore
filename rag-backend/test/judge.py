from deepeval.models import DeepEvalBaseLLM
from langchain_groq import ChatGroq
from json_repair import repair_json
import json
import time
import asyncio
import re

def extract_json(text: str) -> dict:
    # strip code fences if the model adds them
    start = text.find("{")
    candidate = text[start:] if start != -1 else text  
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        return json.loads(repair_json(candidate)) 

class JudgeLLM(DeepEvalBaseLLM):

    def __init__(self):
        self.model = ChatGroq(
            model="openai/gpt-oss-120b", 
            temperature=0, 
            max_tokens=4096
        )

    def load_model(self):
        return self.model

    def generate(self, prompt: str, schema=None):
        try:
            if schema is None:
                return self.model.invoke(prompt).content
            full_prompt = (
                f"{prompt}\n\nReturn ONLY valid JSON matching this schema, "
                f"with no extra text:\n{json.dumps(schema.model_json_schema())}"
            )
            text = self.model.invoke(full_prompt).content
            return schema(**extract_json(text))
        finally:
            time.sleep(5)   # runs after success or failure

    async def a_generate(self, prompt: str, schema=None):
        try:
            if schema is None:
                return (await self.model.ainvoke(prompt)).content
            full_prompt = (
                f"{prompt}\n\nReturn ONLY valid JSON matching this schema, "
                f"with no extra text:\n{json.dumps(schema.model_json_schema())}"
            )
            text = (await self.model.ainvoke(full_prompt)).content
            return schema(**extract_json(text))
        finally:
            await asyncio.sleep(5)

    def get_model_name(self):
        return "groq-gpt-oss-120b-judge"