import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from backend.database import Base
from backend.seed import reset_and_seed
from backend.agent import run_allocator, dispatch_transfer
from backend.models import Transfer, Inventory, Vehicle

@pytest.fixture
def db():
    engine = create_engine("sqlite://", connect_args={"check_same_thread":False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    reset_and_seed(session)
    yield session
    session.close()

def test_detects_critical_stockout_and_proposes_transfer(db):
    result = run_allocator(db, peak_factor=1.25, horizon_minutes=90)
    assert result["summary"]["risk_items"] > 0
    assert result["summary"]["proposed_transfers"] > 0
    assert any(x["product"] == "Fresh Milk 1L" for x in result["risks"])

def test_dispatch_updates_inventory(db):
    result = run_allocator(db)
    transfer = db.query(Transfer).first()
    assert transfer is not None
    source_before = db.query(Inventory).filter_by(store_id=transfer.source_store_id, product_id=transfer.product_id).first().on_hand
    dest_before = db.query(Inventory).filter_by(store_id=transfer.destination_store_id, product_id=transfer.product_id).first().on_hand
    dispatched, message = dispatch_transfer(db, transfer.id)
    assert dispatched.status == "DISPATCHED_SIMULATED"
    assert db.query(Inventory).filter_by(store_id=transfer.source_store_id, product_id=transfer.product_id).first().on_hand < source_before
    assert db.query(Inventory).filter_by(store_id=transfer.destination_store_id, product_id=transfer.product_id).first().on_hand > dest_before

def test_no_available_vehicle_fails_safely(db):
    for v in db.query(Vehicle).all():
        v.available = False
    db.commit()
    result = run_allocator(db)
    assert result["summary"]["proposed_transfers"] == 0
    assert result["summary"]["safe_failures"] > 0
