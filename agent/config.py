from dataclasses import dataclass, field
from pathlib import Path
import os
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]

@dataclass(frozen=True)
class Settings:
    api_key: str = field(repr=False)
    model: str = 'qwen3:8b'
    # model: str = 'llama3.1:8b'
    llm_url: str = 'https://api.x.ai/v1'
    urls: dict = field(default_factory=lambda: {s: f'http://127.0.0.1:{p}/api/v1' for s,p in [('customer',8001),('product',8002),('order',8003)]})
    max_steps: int = 12
    max_calls: int = 24
    timeout: float = 15
    llm_timeout: float = 90
    history_turns: int = 6

    @classmethod
    def from_env(cls):
        load_dotenv(ROOT / '.env')
        provider = os.getenv('LLM_PROVIDER','xai').lower()
        if provider not in ('xai','openai','compatible'):
            raise ValueError('LLM_PROVIDER must be xai, openai or compatible')
        key = os.getenv('LLM_API_KEY') or os.getenv('XAI_API_KEY' if provider=='xai' else 'OPENAI_API_KEY','')
        if not key or key.startswith('your_'):
            raise ValueError('Set XAI_API_KEY (or LLM_API_KEY) in .env')
        model = os.getenv('LLM_MODEL') or ('grok-4.7' if provider=='xai' else 'gpt-4.1' if provider=='openai' else '')
        if not model: raise ValueError('Set LLM_MODEL')
        base = os.getenv('LLM_BASE_URL') or ('https://api.x.ai/v1' if provider=='xai' else 'https://api.openai.com/v1' if provider=='openai' else '')
        if not base: raise ValueError('Set LLM_BASE_URL')
        urls = {s: os.getenv(f'{s.upper()}_API_URL',f'http://127.0.0.1:{p}/api/v1').rstrip('/') for s,p in [('customer',8001),('product',8002),('order',8003)]}
        return cls(key, model, base.rstrip('/'), urls)
