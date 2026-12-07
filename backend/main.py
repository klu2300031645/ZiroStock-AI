from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from backend.database import Base, engine, get_db
from backend.models import Store, Product, Inventory, Route, Vehicle, Transfer, SyncEvent
from backend.seed import reset_and_seed
from backend.agent import run_allocator, dispatch_transfer
from backend.schemas import AgentRunRequest

app = FastAPI(title="ZiroStock AI API", version="1.0.0",
              description="Hyperlocal dark-store inventory rebalancing prototype")
Base.metadata.create_all(bind=engine)

@app.on_event("startup")
def startup():
    from backend.database import SessionLocal
    db = SessionLocal()
    try:
        if db.query(Store).count() == 0:
            reset_and_seed(db)
    finally:
        db.close()

@app.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}
    except Exception as exc:
        raise HTTPException(503, detail=f"Database unavailable: {exc}")

@app.get("/api/stores")
def stores(db: Session = Depends(get_db)):
    return [{"id":s.id,"code":s.code,"name":s.name,"pincode":s.pincode,"city":s.city}
            for s in db.query(Store).all()]

@app.get("/api/inventory")
def inventory(db: Session = Depends(get_db)):
    rows = db.query(Inventory).all()
    stores = {s.id:s for s in db.query(Store).all()}
    products = {p.id:p for p in db.query(Product).all()}
    return [{"id":r.id,"store":stores[r.store_id].name,"store_code":stores[r.store_id].code,
             "product":products[r.product_id].name,"sku":products[r.product_id].sku,
             "on_hand":r.on_hand,"reserved":r.reserved,"available":max(0,r.on_hand-r.reserved),
             "hourly_burn":r.hourly_burn} for r in rows]

@app.get("/api/routes")
def routes(db: Session = Depends(get_db)):
    stores = {s.id:s.name for s in db.query(Store).all()}
    return [{"from":stores[r.from_store_id],"to":stores[r.to_store_id],
             "distance_km":r.distance_km,"base_minutes":r.base_minutes,
             "traffic_factor":r.traffic_factor,"weather_factor":r.weather_factor}
            for r in db.query(Route).all()]

@app.get("/api/vehicles")
def vehicles(db: Session = Depends(get_db)):
    stores = {s.id:s.name for s in db.query(Store).all()}
    return [{"code":v.code,"home_store":stores[v.home_store_id],
             "capacity_units":v.capacity_units,"available":v.available}
            for v in db.query(Vehicle).all()]

@app.post("/api/agent/run")
def agent_run(payload: AgentRunRequest, db: Session = Depends(get_db)):
    return run_allocator(db, payload.peak_factor, payload.horizon_minutes, payload.include_weather_traffic)

@app.get("/api/manifests")
def manifests(db: Session = Depends(get_db)):
    stores = {s.id:s.name for s in db.query(Store).all()}
    products = {p.id:p.name for p in db.query(Product).all()}
    return [{"id":t.id,"transfer_code":t.transfer_code,"product":products[t.product_id],
             "source":stores[t.source_store_id],"destination":stores[t.destination_store_id],
             "quantity":t.quantity,"distance_km":t.distance_km,"eta_minutes":t.eta_minutes,
             "estimated_cost":t.estimated_cost,"status":t.status,"reason":t.reason}
            for t in db.query(Transfer).order_by(Transfer.id.desc()).all()]

@app.post("/api/transfers/{transfer_id}/dispatch")
def dispatch(transfer_id: int, db: Session = Depends(get_db)):
    transfer, message = dispatch_transfer(db, transfer_id)
    if transfer is None:
        raise HTTPException(404, detail=message)
    return {"status":transfer.status,"transfer_id":transfer.id,"message":message}

@app.get("/api/sync-events")
def sync_events(db: Session = Depends(get_db)):
    stores = {s.id:s.name for s in db.query(Store).all()}
    products = {p.id:p.name for p in db.query(Product).all()}
    return [{"id":e.id,"store":stores[e.store_id],"product":products[e.product_id],
             "action":e.action,"visible":e.visible,"message":e.message,"created_at":str(e.created_at)}
            for e in db.query(SyncEvent).order_by(SyncEvent.id.desc()).all()]

@app.post("/api/demo/reset")
def reset(db: Session = Depends(get_db)):
    reset_and_seed(db)
    return {"status":"ok","message":"Demo data reset"}
