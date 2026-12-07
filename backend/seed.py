from sqlalchemy.orm import Session
from backend.models import Store, Product, Inventory, Route, Vehicle, Transfer, SyncEvent

def reset_and_seed(db: Session):
    for model in [SyncEvent, Transfer, Inventory, Route, Vehicle, Product, Store]:
        db.query(model).delete()
    db.commit()

    stores = [
        Store(code="DS-101", name="Central Market Hub", pincode="500001", city="Hyderabad"),
        Store(code="DS-102", name="Lake View Hub", pincode="500081", city="Hyderabad"),
        Store(code="DS-103", name="Tech Park Hub", pincode="500032", city="Hyderabad"),
        Store(code="DS-104", name="Old Town Hub", pincode="500002", city="Hyderabad"),
        Store(code="DS-105", name="Airport Road Hub", pincode="500016", city="Hyderabad"),
    ]
    products = [
        Product(sku="MILK-1L", name="Fresh Milk 1L"),
        Product(sku="BREAD-400", name="Whole Wheat Bread"),
        Product(sku="EGG-12", name="Eggs Pack of 12"),
        Product(sku="WATER-1L", name="Mineral Water 1L"),
    ]
    db.add_all(stores + products)
    db.flush()

    # Store 101 milk is critically low; Store 102 has substantial surplus.
    stock = {
        "DS-101": {"MILK-1L": (5, 8), "BREAD-400": (12, 5), "EGG-12": (18, 4), "WATER-1L": (40, 8)},
        "DS-102": {"MILK-1L": (80, 10), "BREAD-400": (35, 4), "EGG-12": (22, 3), "WATER-1L": (65, 6)},
        "DS-103": {"MILK-1L": (24, 6), "BREAD-400": (8, 7), "EGG-12": (55, 5), "WATER-1L": (30, 4)},
        "DS-104": {"MILK-1L": (30, 3), "BREAD-400": (48, 3), "EGG-12": (16, 4), "WATER-1L": (25, 5)},
        "DS-105": {"MILK-1L": (18, 5), "BREAD-400": (20, 4), "EGG-12": (10, 3), "WATER-1L": (90, 7)},
    }
    for s in stores:
        for p in products:
            qty, burn = stock[s.code][p.sku]
            db.add(Inventory(store_id=s.id, product_id=p.id, on_hand=qty, reserved=0, hourly_burn=burn))

    # Symmetric-ish route matrix; route service looks up either direction.
    distances = [
        (0,1,4.2,14),(0,2,7.0,22),(0,3,3.5,12),(0,4,8.5,26),
        (1,2,5.0,16),(1,3,6.0,19),(1,4,9.0,28),
        (2,3,8.0,25),(2,4,6.5,20),(3,4,10.0,31)
    ]
    for a,b,km,mins in distances:
        db.add(Route(from_store_id=stores[a].id, to_store_id=stores[b].id, distance_km=km,
                     base_minutes=mins, traffic_factor=1.15 if (a+b)%2 else 1.0,
                     weather_factor=1.10 if a==1 else 1.0))
        db.add(Route(from_store_id=stores[b].id, to_store_id=stores[a].id, distance_km=km,
                     base_minutes=mins, traffic_factor=1.05, weather_factor=1.0))
    vehicles = [
        Vehicle(code="VAN-01", home_store_id=stores[1].id, capacity_units=60, available=True),
        Vehicle(code="VAN-02", home_store_id=stores[2].id, capacity_units=40, available=True),
        Vehicle(code="VAN-03", home_store_id=stores[3].id, capacity_units=30, available=False),
    ]
    db.add_all(vehicles)
    db.commit()
