"""Integration test: real HTTP, real FastAPI, isolated temporary SQLite databases."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import httpx
import pytest
from agent.api import ServiceClient
from agent.config import Settings
from agent.executor import ToolExecutor
from agent.registry import TOOLS

ROOT=Path(__file__).resolve().parents[1]

def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0)); return s.getsockname()[1]

@pytest.fixture
def live(tmp_path):
    children=[]; urls={}; logs=[]
    try:
        for service in ('customer','product','order'):
            port=free_port()
            env=dict(os.environ,DB_DIR=str(tmp_path),PYTHONPATH=str(ROOT/'shared'),DB_NAME=service+'_service',API_VERSION='v1')
            log=(tmp_path/f'{service}.log').open('w'); logs.append(log)
            p=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--app-dir',str(ROOT/'services'/f'{service}_service'),'--host','127.0.0.1','--port',str(port)],cwd=ROOT,env=env,stdout=log,stderr=log)
            children.append(p); urls[service]=f'http://127.0.0.1:{port}/api/v1'
        for service,url in urls.items():
            for _ in range(100):
                try:
                    if httpx.get(url.removesuffix('/api/v1')+'/health',timeout=.5).status_code==200: break
                except httpx.TransportError: pass
                time.sleep(.1)
            else: pytest.fail(f'{service} did not start: '+(tmp_path/f'{service}.log').read_text())
        api=ServiceClient(Settings('test',urls=urls)); yield api,urls; api.close()
    finally:
        for p in children: p.terminate()
        for p in children:
            try: p.wait(timeout=5)
            except subprocess.TimeoutExpired: p.kill(); p.wait()
        for log in logs: log.close()


def test_every_route(live):
    api,urls=live; e=ToolExecutor(api,lambda *_:True); used=set()
    # Confirm the static tool catalog exactly matches all documented business routes.
    routes=set()
    for service,url in urls.items():
        paths=httpx.get(url.removesuffix('/api/v1')+'/openapi.json').json()['paths']
        for path,methods in paths.items():
            if path.startswith('/api/v1/'):
                for method in methods:
                    path2=path.removeprefix('/api/v1')
                    if '/customer/' not in path2: path2=path2.replace('{'+service+'_id}','{id}')
                    routes.add((service,method.upper(),path2))
    assert routes=={(t.service,t.method,t.path) for t in TOOLS.values()}
    def run(tool_name,**args):
        out=e.execute(tool_name,json.dumps(args)); assert out["ok"],(tool_name,out); used.add(tool_name); return out['data']
    c=run('create_customer',name='Alice',email='alice@example.com'); cid=c['id']
    assert run('list_customers')[0]['id']==cid
    assert run('get_customer',id=cid)['email']=='alice@example.com'
    assert run('update_customer',id=cid,phone='123')['phone']=='123'
    assert run('replace_customer',id=cid,name='Alice Updated',email='alice@example.com')['name']=='Alice Updated'
    p=run('create_product',name='Keyboard',sku='KB-01',price=50,stock_quantity=20); pid=p['id']
    assert run('list_products')[0]['id']==pid
    assert run('get_product',id=pid)['sku']=='KB-01'
    assert run('update_product',id=pid,price=45)['price']==45
    assert run('replace_product',id=pid,name='Keyboard Pro',sku='KB-01',price=40,stock_quantity=20)['name']=='Keyboard Pro'
    o=run('create_order',customer_id=cid,items=[{'product_id':pid,'quantity':2}]); oid=o['id']
    assert o['total_amount']==80 and o['items'][0]['product_name']=='Keyboard Pro'
    assert run('list_orders')[0]['id']==oid
    assert run('get_order',id=oid)['total_amount']==80
    assert run('list_orders_by_customer',customer_id=cid)[0]['id']==oid
    assert run('update_order',id=oid,status='confirmed')['status']=='confirmed'
    assert run('replace_order',id=oid,status='shipped')['status']=='shipped'
    run('delete_order',id=oid); run('delete_product',id=pid); run('delete_customer',id=cid)
    assert used==set(TOOLS)
    for s in ('order','customer','product'):
        result=e.execute('get_'+s,json.dumps({'id':999999})); assert not result['ok'] and '404' in result['error']
