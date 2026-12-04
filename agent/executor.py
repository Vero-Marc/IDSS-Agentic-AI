import json
import logging
from collections import Counter
from pydantic import ValidationError
from .api import ServiceError
from .registry import TOOLS

log = logging.getLogger(__name__)

class ToolExecutor:
    def __init__(self, api, approve):
        self.api = api
        self.approve = approve

    def execute(self, name, raw):
        tool = TOOLS.get(name)
        if not tool: return {'ok':False,'error':'Unknown tool; not executed.'}
        try:
            if len(raw)>20000: return {'ok':False,'error':'Arguments too large.'}
            args = tool.schema.model_validate_json(raw)
        except ValidationError as exc:
            details = [f"{'.'.join(map(str, e['loc']))}: {e['type']}" for e in exc.errors()[:8]]
            return {'ok':False,'validation':True,'error':'Invalid or missing arguments: '+ '; '.join(details)+'. Ask the user for missing values.'}
        except (ValueError,TypeError):
            return {'ok':False,'error':'Invalid or missing arguments. Follow the tool schema; ask user for missing values.'}
        data = args.model_dump(exclude_unset=True,mode='json')
        route = tool.path
        for key in ('id','customer_id'):
            if '{'+key+'}' in route: route=route.replace('{'+key+'}',str(data.pop(key)))
        try:
            if tool.method=='GET':
                params = {'skip':args.skip,'limit':args.limit} if hasattr(args,'skip') else None
                result = self.api.request(tool.service,'GET',route,params=params)
                return {'ok':True,'data':result,**({'page':{'skip':args.skip,'limit':args.limit,'returned':len(result),'possibly_more':len(result)==args.limit}} if params and isinstance(result,list) else {})}
            if name=='create_order':
                customer = self.api.request('customer','GET',f'/customers/{args.customer_id}')
                if not customer.get('is_active'): return {'ok':False,'error':'Customer is inactive.'}
                counts = Counter()
                for item in args.items: counts[item.product_id]+=item.quantity
                items=[]
                for product_id,quantity in counts.items():
                    product=self.api.request('product','GET',f'/products/{product_id}')
                    if not product.get('is_available') or product['stock_quantity']<quantity:
                        return {'ok':False,'error':f'Product {product_id} unavailable or insufficient stock.'}
                    items.append({'product_id':product_id,'product_name':product['name'],'quantity':quantity,'unit_price':product['price']})
                data['items']=items
            if not self.approve(name,route,data):
                return {'ok':False,'denied':True,'error':'User declined; do not retry this action.'}
            result = self.api.request(tool.service,tool.method,route,body=data if tool.method!='DELETE' else None)
            return {'ok':True,'data':result}
        except ServiceError as exc:
            log.warning('tool=%s failed uncertain=%s',name,exc.uncertain)
            return {'ok':False,'error':str(exc),'uncertain':exc.uncertain}
        except (KeyError,TypeError,AttributeError):
            return {'ok':False,'error':'Unexpected service data; action stopped. Verify service state.'}
