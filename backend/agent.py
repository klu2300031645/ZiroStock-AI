from dataclasses import dataclass
from math import ceil
from backend.models import Store, Product, Inventory, Route, Vehicle, Transfer, SyncEvent
from backend.config import COST_PER_KM, FIXED_DISPATCH_COST, SAFETY_BUFFER_MINUTES

@dataclass
class Risk:
    store: str
    product: str
    available: int
    forecast_hourly_burn: float
    minutes_of_cover: float
    severity: str

def _available(inv):
    return max(0, inv.on_hand - (inv.reserved or 0))

def run_allocator(db, peak_factor=1.25, horizon_minutes=90, include_weather_traffic=True):
    stores = {s.id: s for s in db.query(Store).all()}
    products = {p.id: p for p in db.query(Product).all()}
    inventories = db.query(Inventory).all()
    inv_by_pair = {(i.store_id, i.product_id): i for i in inventories}
    risks, surpluses, proposals, safe_failures = [], [], [], []

    # Determine risks and donor surplus by store/product.
    for inv in inventories:
        store, product = stores[inv.store_id], products[inv.product_id]
        available = _available(inv)
        forecast = max(0.1, inv.hourly_burn * peak_factor)
        cover = (available / forecast) * 60
        if cover <= horizon_minutes:
            severity = "CRITICAL" if cover <= 45 else "HIGH"
            risks.append(Risk(store.name, product.name, available, round(forecast,2), round(cover,1), severity).__dict__)
        safety_stock = ceil(inv.hourly_burn * peak_factor * (SAFETY_BUFFER_MINUTES / 60))
        surplus = max(0, available - safety_stock)
        if surplus > 0:
            surpluses.append({"store_id": inv.store_id, "product_id": inv.product_id,
                              "store": store.name, "product": product.name, "surplus": surplus})

    # Prioritize most urgent risk and find nearest feasible donor.
    risks.sort(key=lambda r: r["minutes_of_cover"])
    vehicles = db.query(Vehicle).filter(Vehicle.available == True).all()
    for risk in risks:
        dest = next(s for s in stores.values() if s.name == risk["store"])
        product = next(p for p in products.values() if p.name == risk["product"])
        dest_inv = inv_by_pair[(dest.id, product.id)]
        needed_to_90 = max(0, ceil((risk["forecast_hourly_burn"] * (horizon_minutes/60 + 0.5)) - risk["available"]))
        target_qty = max(1, needed_to_90)
        candidates = []
        for donor_inv in inventories:
            if donor_inv.product_id != product.id or donor_inv.store_id == dest.id:
                continue
            donor_available = _available(donor_inv)
            safety = ceil(donor_inv.hourly_burn * peak_factor * (SAFETY_BUFFER_MINUTES/60))
            donor_surplus = max(0, donor_available - safety)
            if donor_surplus <= 0:
                continue
            route = db.query(Route).filter_by(from_store_id=donor_inv.store_id, to_store_id=dest.id).first()
            if not route:
                continue
            factor = (route.traffic_factor if include_weather_traffic else 1.0) * (route.weather_factor if include_weather_traffic else 1.0)
            eta = ceil(route.base_minutes * factor)
            if eta > horizon_minutes:
                continue
            vehicle = next((v for v in vehicles if v.home_store_id == donor_inv.store_id and v.capacity_units > 0), None)
            # Fallback: a shared available vehicle can be assigned to a donor route.
            if vehicle is None:
                vehicle = next((v for v in vehicles if v.capacity_units > 0), None)
            if vehicle is None:
                continue
            qty = min(target_qty, donor_surplus, vehicle.capacity_units)
            if qty > 0:
                cost = FIXED_DISPATCH_COST + route.distance_km * COST_PER_KM
                candidates.append((eta, cost, donor_inv, route, vehicle, qty))
        if not candidates:
            safe_failures.append({"store": dest.name, "product": product.name,
                                  "reason": "NO_FEASIBLE_TRANSFER: no reachable donor with surplus and available vehicle",
                                  "action": "Keep listing restricted; escalate to coordinator"})
            continue
        eta, cost, donor_inv, route, vehicle, qty = sorted(candidates, key=lambda x: (x[0],x[1]))[0]
        transfer = Transfer(
            transfer_code=f"ZST-{dest.code}-{product.sku}-{donor_inv.id}-{len(proposals)+1}",
            product_id=product.id, source_store_id=donor_inv.store_id, destination_store_id=dest.id,
            quantity=qty, distance_km=route.distance_km, eta_minutes=eta, estimated_cost=round(cost,2),
            status="PROPOSED",
            reason=f"{risk['minutes_of_cover']} min stock cover; donor retains safety buffer"
        )
        db.add(transfer)
        proposals.append({
            "transfer_code": transfer.transfer_code, "product": product.name,
            "source": stores[donor_inv.store_id].name, "destination": dest.name,
            "quantity": qty, "eta_minutes": eta, "distance_km": route.distance_km,
            "estimated_cost": round(cost,2), "vehicle": vehicle.code, "status": "PROPOSED"
        })

    # Sync listing visibility for all risk items. This is a mock app-sync event.
    for risk in risks:
        store = next(s for s in stores.values() if s.name == risk["store"])
        product = next(p for p in products.values() if p.name == risk["product"])
        db.add(SyncEvent(store_id=store.id, product_id=product.id, action="REDUCE_VISIBILITY",
                         visible=False, message="Critical/near-critical stock cover; listing visibility reduced pending replenishment"))
    db.commit()
    return {"risks": risks, "surpluses": surpluses, "transfers": proposals,
            "safe_failures": safe_failures,
            "summary": {"risk_items": len(risks), "surplus_positions": len(surpluses),
                        "proposed_transfers": len(proposals), "safe_failures": len(safe_failures)}}

def dispatch_transfer(db, transfer_id):
    transfer = db.query(Transfer).filter_by(id=transfer_id).first()
    if not transfer:
        return None, "Transfer not found"
    if transfer.status != "PROPOSED":
        return transfer, f"Transfer cannot be dispatched from status {transfer.status}"
    source = db.query(Inventory).filter_by(store_id=transfer.source_store_id, product_id=transfer.product_id).first()
    dest = db.query(Inventory).filter_by(store_id=transfer.destination_store_id, product_id=transfer.product_id).first()
    if source is None or dest is None:
        return transfer, "Inventory row missing; dispatch blocked"
    available = _available(source)
    if available < transfer.quantity:
        transfer.status = "BLOCKED_INSUFFICIENT_STOCK"
        db.commit()
        return transfer, "Safe failure: source stock changed; dispatch blocked"
    source.on_hand -= transfer.quantity
    dest.on_hand += transfer.quantity
    transfer.status = "DISPATCHED_SIMULATED"
    db.add(SyncEvent(store_id=transfer.destination_store_id, product_id=transfer.product_id,
                     action="INVENTORY_SYNC", visible=True,
                     message=f"Simulated receipt of {transfer.quantity} units; consumer listing sync requested"))
    db.add(SyncEvent(store_id=transfer.destination_store_id, product_id=transfer.product_id,
                     action="RESTORE_VISIBILITY", visible=True,
                     message="Stock replenished in demo ledger; listing visibility restored"))
    db.commit()
    return transfer, "Simulated dispatch completed and destination inventory sync recorded"
