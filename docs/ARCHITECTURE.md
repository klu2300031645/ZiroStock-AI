# Architecture and decision flow

```mermaid
flowchart TD
  A[Stock ledger + burn rates] --> B[Forecast demand]
  B --> C[Calculate minutes of cover]
  C --> D{At risk within 90 min?}
  D -- No --> E[Keep monitoring]
  D -- Yes --> F[Find donor surplus]
  F --> G[Check route ETA and modifiers]
  G --> H[Check vehicle capacity and availability]
  H --> I{Feasible transfer?}
  I -- Yes --> J[Create manifest]
  J --> K[Dispatch simulation]
  K --> L[Update inventory + app sync event]
  I -- No --> M[Safe failure + coordinator escalation]
```

## Important assumptions
- Burn rate is units/hour and remains stable over the short forecast horizon, adjusted by the peak factor.
- Reserved stock is excluded from available stock.
- A donor must retain a 60-minute forecast safety buffer.
- Mock route matrix provides distance and base transit time.
- Weather and traffic are deterministic demo multipliers, not live data.
- A shared vehicle fallback is used in the demo; real dispatch must check vehicle location, route schedule and assignment locks.
