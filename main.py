from fastapi import FastAPI, status, HTTPException
from pydantic import BaseModel
from datetime import datetime, timezone
from typing import Dict, Optional, List
from enum import Enum

app = FastAPI(title="Market")

#Enums
class MarketLocation(str, Enum):
    terminus = "Terminus"
    katako = "Katako"
    bukuru = "Bukuru"
    farin_gada = "Farin Gada"
    building_materials = "Building Materials"

class Category(str, Enum):
    vegetables = "Vegetables"
    fruits = "Fruits"
    grains = "Grains"
    tubers = "Tubers"

class DeliveryArea(str, Enum):
    rayfield = "Rayfield"
    bukuru = "Bukuru"
    terminus = "Terminus"
    jos_south = "Jos South"

class OrderStatus(str, Enum):
    pending = "pending"
    confirmed = "confirmed"
    delivered = "delivered"


# Models
class Vendor(BaseModel):
    name: str
    market_location: MarketLocation
    phone: str

class VendorInDb(Vendor):
    id: int
    created_at: datetime

class UpdateVendorInDb(BaseModel):
    name: str
    market_location: MarketLocation
    phone: str
    id: int
    updated_at: datetime    

class Produce(BaseModel):
    name: str
    quantity_kg: float 
    price_per_kg: float 
    category: Category


class ProduceInDb(Produce):
    id: int
    vendor_id: int 
    is_available: bool

class Order(BaseModel):
    buyer_name: str
    buyer_phone: str
    quantity_kg: float
    delivery_area: DeliveryArea
 
class OrderInDb(Order):
    id: int
    produce_id: int
    produce_name: str
    total_price: float
    status: OrderStatus
    order_date: datetime

class UpdateStock(BaseModel):
    quantity_kg: float

class UpdateOrderStatus(BaseModel):
    status: OrderStatus



# Database
class Database:
    def __init__(self):
        self._vendors: Dict[int, VendorInDb]={}
        self._produce: Dict[int, ProduceInDb] = {}

        self._orders: Dict[int, OrderInDb] = {}

        self.vendor_id=1
        self.produce_id = 1
        self.order_id = 1

    # vendors
    def increment_vendor_id(self):
        self.vendor_id+=1    

    def register_vendor(self, vendor: VendorInDb) -> VendorInDb | None:
        for _, vendor_details in self._vendors.items():
            if vendor_details.name == vendor.name:
                return None
        vendor_id=self.vendor_id
        self._vendors[vendor_id]=vendor
        self.increment_vendor_id()
                
        return vendor   
    
    def get_all_vendors(self):
        all_vendors=[]
        for _, vendors in self._vendors.items():
            all_vendors.append(vendors)
        return all_vendors   

    def check_vendor_exist(self, vendor_id:int):
        if not vendor_id in self._vendors:
            return None
        return vendor_id
    
    def update_vendor(self, id: int, updated_vendor: UpdateVendorInDb):
        if id in self._vendors:
            self._vendors[id] = updated_vendor
            return updated_vendor
        return None
    
    def delete_vendor(self, vendor_id):
        if vendor_id in self._vendors:
            del self._vendors[vendor_id]
            for produce in self._produce.values():
                if produce.vendor_id == vendor_id:
                    produce.is_available = False
            return True
        return False
   

    
    # Produce
    def add_produce(self, produce: ProduceInDb):
        self._produce[produce.id] = produce

    def next_produce_id(self):
        current = self.produce_id
        self.produce_id += 1
        return current
    
    def get_all_produce(self):
        produces=[]
        for _, produce in self._produce.items():
            produces.append(produce)
        return produces    
    
    def get_all_vendor_produce(self, vendor_id: int):
        return [p for p in self._produce.values() if p.vendor_id == vendor_id]

    def get_specific_produce(self, id:int):
        return self._produce.get(id, None)  

    def update_produce(self, id: int, produce: ProduceInDb):
        
        if id in self._produce:
            self._produce[id] = produce
            return produce
        return None
    
    def get_produce_by_name(self, produce_name: str, vendor_id):
    
        for produce in self._produce.values():
            if produce.name.lower() == produce_name.lower():
                if produce.vendor_id == vendor_id:
                    return produce
        return None
    

    def delete_produce(self, produce_id: int) :
        
        if produce_id in self._produce:
            del self._produce[produce_id]
            return True
        return False

    
    
    # Orders
    def next_order_id(self):
        current = self.order_id
        self.order_id += 1
        return current   
    
    def add_order(self, order: OrderInDb):
        self._orders[order.id] = order

    def get_all_orders(self):
        orders=[]
        for _, order in self._orders.items():
            orders.append(order)
        return orders   

    def get_specific_order(self, id:int):
        return self._orders.get(id, None) 
    
    def update_order_status(self, id: int, new_status: OrderStatus):
        if id in self._orders:
            order = self._orders[id]
            order.status = new_status
            self._orders[id] = order
            return order
        return None

    
    def delete_order(self, order_id: int) :
        
        if order_id in self._orders:
            del self._orders[order_id]
            return True
        return False




db_instance=Database()      


# Endpoints

@app.get("/")
def home():
    return{
        "message": "Welcome To E-Market"
    } 

# Vendors Endpoint
@app.post("/vendors", status_code=status.HTTP_201_CREATED)
def register_vendor(vendor: Vendor):

    #Validation

    if not vendor.name or not vendor.market_location or not vendor.phone:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="All Fields are required"
        ) 

    if len(vendor.name.strip()) < 5:
         raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Name should be more than 4 characters"
        ) 
    
    phone = vendor.phone.strip()
    if not phone.isdigit() or len(phone) != 11:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Phone number must be exactly 11 digits"
        )

    
    new_vendor= VendorInDb(
        **vendor.model_dump(),
        id=db_instance.vendor_id,
        created_at=datetime.utcnow()

    )

    vendor= db_instance.register_vendor(new_vendor)
    if not vendor:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Vendor name already exist"
        )
    
    return {
        "success":True,
        "data": vendor,
        "message": "Vendor created successfully"
    }

@app.get("/vendors")
def get_vendors():
    vendors = db_instance.get_all_vendors()
    return {
        "success":True,
        "data": vendors,
        "message":  "All Vendors retrieved  Successfully"
    }

@app.get("/vendors/{id}")
def get_vendor_produce_by_id(id:int):
    vendor_id = db_instance.check_vendor_exist(id)
    if not vendor_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vendor is not registered yet!"
        )
    
    vendor_produce=db_instance.get_all_vendor_produce(vendor_id)
    return {
        "success": True,
        "data": vendor_produce,
         "message": "All Vendor produce retrieved successfully"
    }

@app.delete("/vendors/{id}")
def remove_vendor(id:int):
    vendor_id = db_instance.check_vendor_exist(id)
    if not vendor_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vendor is not registered yet!"
        )
    
    removed = db_instance.delete_vendor(id)
    if not removed:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete vendor"
        )
    
    return {
        "success": True,
        "message": "Vendor deleted successfully"
    }
    


@app.put("/vendors/{id}")
def update_vendor_info(id:int,  vendor:Vendor):
    vendor_id = db_instance.check_vendor_exist(id)
    if not vendor_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vendor is not registered yet!"
        )
    updated_vendor_info= UpdateVendorInDb(
            name=vendor.name,
            market_location=vendor.market_location, 
            phone=vendor.phone,
            id=id,
            updated_at=datetime.utcnow()
    )        

    result = db_instance.update_vendor(id, updated_vendor_info)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update vendor"
        )

    return{
       "success": True,
       "data": updated_vendor_info,
       "message": "Vendor info Updated successfully"
   }

# Produce Endpoints
@app.post("/produce", status_code=status.HTTP_201_CREATED)
def create_produce(produce: Produce, vendor_id: int):

    # Validation
    if not produce.name or not produce.quantity_kg or not produce.price_per_kg or not produce.category:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="All fields are required"
        )
    
    if len(produce.name.strip()) < 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Produce name should be at least 3 characters"
        )
    
    if produce.quantity_kg <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Quantity must be greater than 0"
        )
    if produce.price_per_kg <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Price per kg must be greater than 0"
        )
    
    vendor_id = db_instance.check_vendor_exist(vendor_id)
    if not vendor_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vendor is not registered yet!"
        )
    
    name_exist = db_instance.get_produce_by_name(produce.name, vendor_id)
    
    if name_exist:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Produce name already exists for this vendor"
        )
    
    produce_id = db_instance.next_produce_id()

    new_produce = ProduceInDb(
        **produce.model_dump(),
        id=produce_id,
        vendor_id=vendor_id,
        is_available=True

    )

    db_instance.add_produce(new_produce)

    return {
        "success": True,
        "data": new_produce,
        "message": "Produce created successfully"
    }


@app.get("/produce")
def get_all_produce(category: Optional[Category] = None):
   produces =  db_instance.get_all_produce()

   if category:
        produces = [p for p in produces if p.category == category]

   return{
       "success": True,
       "data": produces,
       "message": "All produces retrieved successfully"
   }


@app.get("/produce/{id}")
def get_specific_produce(id:int):
    
    produce=db_instance.get_specific_produce(id)

    if produce == None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No produce with such id"
        )
    
    
    return{
       "success": True,
       "data": produce,
       "message": "produce retrieved successfully"
   }

@app.put("/produce/{id}")
def update_produce(id: int, produce: Produce):
    existing_produce = db_instance.get_specific_produce(id)

    if existing_produce == None:
        raise HTTPException(
    
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No produce with such ID"
        )

    updated_produce = ProduceInDb(
        **produce.model_dump(),
        id=id,
        vendor_id=existing_produce.vendor_id,  
        is_available=True
    )

    db_instance.update_produce(id, updated_produce)

    return {
        "success": True,
        "data": updated_produce,
        "message": "Produce updated successfully"
    }

@app.patch("/produce/{id}/stock")
def update_produce_stock(id: int, stock_update: UpdateStock):
    produce = db_instance.get_specific_produce(id)
    
    if not produce:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Produce not found"
        )
    
    if stock_update.quantity_kg < 0 or not stock_update.quantity_kg:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Positive quantity required"
        )
    
    vendor = db_instance.check_vendor_exist(produce.vendor_id)
    if not vendor:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot update stock: vendor has been deleted"
        )
    
    produce.quantity_kg = stock_update.quantity_kg
    produce.is_available = produce.quantity_kg > 0

    db_instance.update_produce(id, produce)
    
    return {
        "success": True,
        "data": produce,
        "message": "Produce stock updated successfully"
    }


@app.delete("/produce/{id}")
def remove_produce(id: int):
    produce = db_instance.get_specific_produce(id)
    if not produce:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Produce not found"
        )
    
    removed = db_instance.delete_produce(id)
    if not removed:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete produce"
        )

    return {
        "success": True,
        "message": "Produce deleted successfully"
    }




#Orders Endpoint

@app.post("/orders", status_code=status.HTTP_201_CREATED)
def create_order(order:Order, produce_id: int):

    # Validation
    if not order.buyer_name or not order.buyer_phone or not order.quantity_kg or not order.delivery_area:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="All fields are required"
        )
    
    if len(order.buyer_name.strip()) < 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Buyer name should be at least 3 characters"
        )


    phone = order.buyer_phone.strip()
    if not phone.isdigit() or len(phone) != 11:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Phone number must be exactly 11 digits"
        )

    if order.quantity_kg <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Quantity must be greater than 0"
        )
    
    produce = db_instance.get_specific_produce(produce_id)
    if not produce or not produce.is_available:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Produce not found or unavailable"
        )
    
    if order.quantity_kg > produce.quantity_kg:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Requested quantity exceeds available stock"
        )
    
    vendor_exists = db_instance.check_vendor_exist(produce.vendor_id)
    if not vendor_exists:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot order produce: vendor has been deleted"
    )

    
    produce.quantity_kg -= order.quantity_kg

    total_price = order.quantity_kg * produce.price_per_kg
    
    order_id=db_instance.next_order_id()

    new_order=OrderInDb(
        **order.model_dump(),
        id=order_id,
        produce_id=produce_id,
        produce_name=produce.name,
        total_price=total_price,
        status=OrderStatus.confirmed,
        order_date=datetime.utcnow()
    )


    db_instance.add_order(new_order)

    return {
        "success": True,
        "data": new_order,
        "message": "Order created successfully"
    }

@app.get("/orders")
def get_all_orders():
    orders=db_instance.get_all_orders()
    return {
        "success": True,
        "data": orders,
        "message": "All orders retrieved successfully"
    }

@app.get("/orders/{id}")
def get_order_details(id: int):
    order = db_instance.get_specific_order(id)
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    return {
        "success": True,
        "data": order,
        "message": "Order retrieved successfully"
    }

@app.patch("/orders/{id}/status")
def update_order_status(id: int, status_update: UpdateOrderStatus):
    order = db_instance.get_specific_order(id)
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    
    updated_order = db_instance.update_order_status(id, status_update.status)
    if not updated_order:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update order status"
        )
    
    return {
        "success": True,
        "data": order,
        "message": "Order status updated"
    }


@app.delete("/orders/{id}")
def cancel_order(id: int):
    order = db_instance.get_specific_order(id)
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    
    if order.status != OrderStatus.pending:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot cancel order without pending status"
        )

    removed = db_instance.delete_order(id)
    if not removed:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete order"
        )
    
    return {
        "success": True,
        "message": "Order canceled successfully"
    }

