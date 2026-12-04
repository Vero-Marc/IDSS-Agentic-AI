"""Run from project root: python agent_cli.py"""
import json
import logging
from agent.config import Settings
from agent.api import ServiceClient
from agent.llm import ChatModel
from agent.executor import ToolExecutor
from agent.orchestrator import Agent


def approve(name,route,data):
    print(f'\nProposed write: {name} {route}')
    print(json.dumps(data,indent=2,ensure_ascii=False))
    try: return input('Execute this action? [y/N]: ').strip().lower() in ('y','yes')
    except (EOFError,KeyboardInterrupt): return False


def main():
    logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(name)s %(message)s')
    # HTTP libraries may log URLs. Keep normal logs free of request details.
    logging.getLogger('httpx').setLevel(logging.WARNING)
    try: settings=Settings.from_env()
    except ValueError as exc: print(f'Configuration error: {exc}'); return 1
    api=ServiceClient(settings); model=ChatModel(settings)
    agent=Agent(model,ToolExecutor(api,approve),settings)
    print(f'IDSS Agent | {settings.model} | /reset, /exit')
    print('Ask about customers, products or orders. Writes require confirmation.')
    try:
        while True:
            prompt=input('\nYou: ').strip()
            if prompt.lower() in ('/exit','exit','quit'): break
            if prompt.lower()=='/reset': agent.reset(); print('Session cleared.'); continue
            if prompt: print('\nAgent: '+agent.run(prompt))
    except (EOFError,KeyboardInterrupt): print('\nSession ended.')
    finally: api.close(); model.close()
    return 0

if __name__=='__main__': raise SystemExit(main())
