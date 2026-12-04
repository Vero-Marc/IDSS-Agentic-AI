"""Stricter agent input contracts. Backend schemas remain unchanged."""
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Name = Annotated[str, StringConstraints(strip_whitespace=True,min_length=1,max_length=120)]
ProductName = Annotated[str, StringConstraints(strip_whitespace=True,min_length=1,max_length=200)]
Email = Annotated[str, StringConstraints(strip_whitespace=True,min_length=3,max_length=200,pattern=r'^[^\s@]+@[^\s@]+\.[^\s@]+$')]
SKU = Annotated[str, StringConstraints(strip_whitespace=True,min_length=1,max_length=100)]
ID = Annotated[int, Field(gt=0)]
Price = Annotated[float, Field(ge=0,allow_inf_nan=False)]
Stock = Annotated[int, Field(ge=0)]
Address = Annotated[str, StringConstraints(max_length=300)]
Phone = Annotated[str, StringConstraints(max_length=30)]
Text = Annotated[str, StringConstraints(max_length=2000)]
Category = Annotated[str, StringConstraints(max_length=100)]
Status = Literal['pending','confirmed','shipped','delivered','cancelled']

class Args(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)

class Record(Args):
    id: ID

class Page(Args):
    skip: Annotated[int,Field(ge=0)] = 0
    limit: Annotated[int,Field(ge=1,le=50)] = 20

class CustomerCreate(Args):
    name: Name
    email: Email
    phone: Phone | None = None
    address: Address | None = None
    is_active: bool = True

class CustomerReplace(CustomerCreate, Record): pass

class Patch(Record):
    @model_validator(mode='after')
    def nonempty(self):
        if self.model_fields_set == {'id'}: raise ValueError('Provide at least one field to update')
        for field in self.model_fields_set & {'name','email','sku','price','stock_quantity','is_active','is_available','status'}:
            if getattr(self,field) is None: raise ValueError(f'{field} cannot be null')
        return self

class CustomerPatch(Patch):
    name: Name | None = None
    email: Email | None = None
    phone: Phone | None = None
    address: Address | None = None
    is_active: bool | None = None

class ProductCreate(Args):
    name: ProductName
    sku: SKU
    price: Price
    description: Text | None = None
    stock_quantity: Stock = 0
    category: Category | None = None
    is_available: bool = True

class ProductReplace(ProductCreate, Record): pass

class ProductPatch(Patch):
    name: ProductName | None = None
    sku: SKU | None = None
    price: Price | None = None
    description: Text | None = None
    stock_quantity: Stock | None = None
    category: Category | None = None
    is_available: bool | None = None

class OrderItem(Args):
    product_id: ID
    quantity: Annotated[int,Field(gt=0,le=100000)]

class OrderCreate(Args):
    customer_id: ID
    items: Annotated[list[OrderItem],Field(min_length=1,max_length=30)]
    shipping_address: Address | None = None
    notes: Text | None = None

class OrderPatch(Patch):
    status: Status | None = None
    shipping_address: Address | None = None
    notes: Text | None = None

class CustomerOrders(Page):
    customer_id: ID
