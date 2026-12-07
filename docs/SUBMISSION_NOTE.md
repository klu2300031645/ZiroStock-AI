# Submission note — ZiroStock AI

ZiroStock AI monitors inventory and hourly consumption across multiple dark stores. It estimates minutes of stock cover using available stock and peak-adjusted hourly burn, then flags items expected to run out within the configured 90-minute horizon. For each risk, it searches other stores for donor stock above a safety buffer, checks the mock route time and vehicle capacity/availability, and creates a transfer manifest with quantity, ETA, distance and estimated cost.

The dashboard exposes the ledger, risk list, donor surplus, dispatch manifest, vehicle availability and simulated app inventory/listing sync events. Dispatching a proposal updates the demo ledger and records sync events.

Testing includes normal stockout detection and transfer generation, successful simulated dispatch, and a safe-failure test where all vehicles are unavailable. In that failure case, no transfer is proposed; the risk is recorded for coordinator escalation and listing visibility remains restricted.

All inventory, route, vehicle and demand data are synthetic. Traffic/weather modifiers are mock values. No real transfer, live weather lookup or consumer-app API call is made.
