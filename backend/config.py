import os
from dotenv import load_dotenv
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./zirostock.db")
STOCKOUT_HORIZON_MINUTES = int(os.getenv("STOCKOUT_HORIZON_MINUTES", "90"))
PEAK_DEMAND_FACTOR = float(os.getenv("PEAK_DEMAND_FACTOR", "1.25"))
SAFETY_BUFFER_MINUTES = int(os.getenv("SAFETY_BUFFER_MINUTES", "60"))
COST_PER_KM = float(os.getenv("COST_PER_KM", "8"))
FIXED_DISPATCH_COST = float(os.getenv("FIXED_DISPATCH_COST", "35"))
