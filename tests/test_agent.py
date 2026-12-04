import json
from dataclasses import replace
import httpx
import pytest
from agent.config import Settings
from agent.registry import TOOLS
from agent.api import ServiceClient
from agent.executor import ToolExecutor
from agent.orchestrator import Agent
from agent.llm import ChatModel


def call(name,args,i=1):
    return {'role':'assistant','content':None,'tool_calls':[{'id':f'call_{i}','type':'function','function':{'name':name,'arguments':json.dumps(args)}}]}

class FakeModel:
    def __init__(self,*messages): self.messages=iter(messages); self.requests=[]
    def complete(self,messages,tools): self.requests.append(list(messages)); return next(self.messages)

@pytest.fixture
def mock_api():
    requests=[]
    def handler(req):
        requests.append(req)
        if req.url.path.endswith('/customers/1'): return httpx.Response(200,json={'id':1,'is_active':True})
        if req.url.path.endswith('/products/2'): return httpx.Response(200,json={'id':2,'name':'Keyboard','price':50,'stock_quantity':5,'is_available':True})
        if req.method=='POST': return httpx.Response(201,json={'id':7})
        return httpx.Response(200,json={'id':1})
    with httpx.Client(transport=httpx.MockTransport(handler)) as c:
        yield ServiceClient(Settings('test'),c),requests


def test_catalog():
    assert len(TOOLS)==19
    assert sum(t.service=='order' for t in TOOLS.values())==7
    assert len({(t.service,t.method,t.path) for t in TOOLS.values()})==19

@pytest.mark.parametrize('name,args',[('create_customer',{'name':'Alice'}),('create_product',{'name':'X','sku':'X','price':-2}),('get_customer',{'id':0}),('update_customer',{'id':1}),('update_product',{'id':1,'price':None}),('create_order',{'customer_id':1,'items':[]}),('get_order',{'id':1,'url':'https://example.com'}),('create_customer',{'name':'X','email':'bad'})])
def test_invalid(name,args,mock_api):
    api,requests=mock_api
    assert not ToolExecutor(api,lambda *_:True).execute(name,json.dumps(args))['ok']
    assert requests==[]


def test_order_authoritative_price(mock_api):
    api,requests=mock_api
    r=ToolExecutor(api,lambda *_:True).execute('create_order',json.dumps({'customer_id':1,'items':[{'product_id':2,'quantity':2},{'product_id':2,'quantity':1}]}))
    assert r['ok']
    assert [x.method for x in requests]==['GET','GET','POST']
    assert json.loads(requests[-1].content)['items']==[{'product_id':2,'quantity':3,'product_name':'Keyboard','unit_price':50}]


def test_insufficient_stock(mock_api):
    api,requests=mock_api
    r=ToolExecutor(api,lambda *_:True).execute('create_order','{"customer_id":1,"items":[{"product_id":2,"quantity":6}]}')
    assert not r['ok']; assert all(x.method=='GET' for x in requests)


def test_approval(mock_api):
    api,requests=mock_api
    r=ToolExecutor(api,lambda *_:False).execute('delete_customer','{"id":1}')
    assert r['denied']; assert not requests


def test_multi_step_and_history(mock_api):
    api,requests=mock_api
    model=FakeModel(call('create_customer',{'name':'Alice','email':'alice@example.com'}),call('get_customer',{'id':7},2),{'role':'assistant','content':'Customer created.'},{'role':'assistant','content':'It was Alice.'})
    a=Agent(model,ToolExecutor(api,lambda *_:True),Settings('test'))
    assert 'create_customer (ID 7)' in a.run('Create Alice with alice@example.com then fetch her')
    assert 'Alice' in a.run('Who was it?')
    assert any(x['role']=='tool' for x in model.requests[-1])
    a.reset(); assert not a.history


def test_no_write_when_clarifying(mock_api):
    api,requests=mock_api
    a=Agent(FakeModel({'role':'assistant','content':'What is the customer email?'}),ToolExecutor(api,lambda *_:True),Settings('test'))
    assert 'email' in a.run('Create a customer Alice'); assert not requests


def test_duplicate_write(mock_api):
    api,requests=mock_api
    args={'name':'Alice','email':'alice@example.com'}
    a=Agent(FakeModel(call('create_customer',args),call('create_customer',args,2)),ToolExecutor(api,lambda *_:True),Settings('test'))
    assert 'Repeated' in a.run('Create Alice'); assert len(requests)==1


def test_step_limit(mock_api):
    api,_=mock_api
    a=Agent(FakeModel(call('get_customer',{'id':1})),ToolExecutor(api,lambda *_:True),replace(Settings('test'),max_steps=1))
    assert 'step limit' in a.run('Get customer 1')


def test_no_retry_write_on_timeout():
    requests=[]
    def handler(req):
        requests.append(req); raise httpx.ReadTimeout('timeout',request=req)
    with httpx.Client(transport=httpx.MockTransport(handler)) as c:
        api=ServiceClient(Settings('test'),c)
        a=Agent(FakeModel(call('create_customer',{'name':'A','email':'a@example.com'})),ToolExecutor(api,lambda *_:True),Settings('test'))
        assert 'outcome unknown' in a.run('Create A'); assert len(requests)==1


def test_model_adapter():
    def handler(req):
        assert req.url.path=='/v1/chat/completions'
        assert req.headers['Authorization']=='Bearer test'
        p=json.loads(req.content); assert p['model']=='grok-4.7' and len(p['tools'])==19
        return httpx.Response(200,json={'choices':[{'message':call('get_customer',{'id':1})}]})
    with httpx.Client(transport=httpx.MockTransport(handler)) as c:
        assert ChatModel(Settings('test'),c).complete([], [t.definition() for t in TOOLS.values()])['tool_calls']
