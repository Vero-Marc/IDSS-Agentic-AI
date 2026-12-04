"""Replaceable OpenAI-compatible Chat Completions adapter (Grok/xAI by default)."""
import time
import httpx

class LLMError(Exception): pass

class ChatModel:
    def __init__(self, settings, client=None):
        self.settings=settings
        self.client=client or httpx.Client(timeout=settings.llm_timeout)
        self.owns_client=client is None

    def close(self):
        if self.owns_client: self.client.close()

    def complete(self,messages,tools):
        payload = {
    'model': self.settings.model,
    'messages': messages,
    'tools': tools,
    'tool_choice': 'auto',
    'temperature': 0.1,
    'max_tokens': 4096
}
        for attempt in range(3):
            try:
                response=self.client.post(self.settings.llm_url+'/chat/completions',headers={'Authorization':'Bearer '+self.settings.api_key},json=payload)
                if response.status_code in (429,500,502,503,504) and attempt<2:
                    time.sleep(0.5*2**attempt); continue
                if not response.is_success:
                    raise LLMError(f'LLM HTTP {response.status_code}. Check model availability, API key and credits.')
                message=response.json()['choices'][0]['message']
                if not isinstance(message,dict): raise ValueError('bad message')
                result={'role':'assistant','content':message.get('content')}
                if message.get('tool_calls'): result['tool_calls']=message['tool_calls']
                return result
            except httpx.TransportError:
                if attempt<2: time.sleep(0.5*2**attempt); continue
                raise LLMError('LLM network error.') from None
            except (KeyError,IndexError,TypeError,ValueError):
                raise LLMError('Unexpected LLM response.') from None
