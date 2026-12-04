"""Allowlisted API catalog; no arbitrary URL, method or SQL tool exists."""
from dataclasses import dataclass
from . import schemas as s

@dataclass(frozen=True)
class Tool:
    name: str
    service: str
    method: str
    path: str
    schema: type[s.Args]
    description: str

    def definition(self):
        return {'type':'function','function':{'name':self.name,'description':self.description,'parameters':self.schema.model_json_schema()}}


def catalog():
    tools = []
    for service,create,replace,patch in [('customer',s.CustomerCreate,s.CustomerReplace,s.CustomerPatch),('product',s.ProductCreate,s.ProductReplace,s.ProductPatch),('order',s.OrderCreate,s.OrderPatch,s.OrderPatch)]:
        path = '/'+service+'s'
        rows = [
            ('create','POST',path+'/',create, f'Create a {service}. Ask for missing required fields; never invent them.'),
            ('list','GET',path+'/',s.Page, f'List {service} records in pages; use skip and limit, inspect results for name/email/SKU matches; paginate if needed.'),
            ('get','GET',path+'/{id}',s.Record,f'Fetch a {service} by verified or user-supplied numeric ID.'),
            ('replace','PUT',path+'/{id}',replace, f'Use only if user requests full replacement of {service}. Order PUT accepts partial status/address/notes like PATCH.'),
            ('update','PATCH',path+'/{id}',patch,f'Update only specified {service} fields; omitted fields stay unchanged.'),
            ('delete','DELETE',path+'/{id}',s.Record,f'Permanently delete one {service}; requires user approval.'),
        ]
        for op,method,route,schema,desc in rows:
            name = f'{op}_{service}' if op!='list' else f'list_{service}s'
            if name=='create_order': desc += ' Supply only customer ID, product IDs and quantities; the executor fetches authoritative names and prices, checks customer active and available stock. It does not reserve stock.'
            tools.append(Tool(name,service,method,route,schema,desc))
    tools.append(Tool('list_orders_by_customer','order','GET','/orders/customer/{customer_id}',s.CustomerOrders,'List orders for one verified customer, with pagination.'))
    return {t.name:t for t in tools}

TOOLS = catalog()
