# Personal inflation methodology

## Monthly prices

Purchases are grouped by calendar month, normalized product name and compatible unit. Names are case folded and whitespace is collapsed. The supported units are each, kg, g, lb, oz, l and ml. Mass is converted to kg and volume to liters. Other units are excluded from price comparisons. A monthly unit price equals total spending divided by normalized quantity.

Products with the same name and unit dimension are treated as equivalent across stores. Users should include brand and package details in names when those affect comparability. The application does not infer product equivalence.

## Fixed baseline basket

For each product observed in both selected months, multiply its baseline quantity by its comparison-month unit price. Personal inflation is the percentage change between the sum of those repriced costs and the sum of the original baseline costs.

The calculation excludes products without a matching observation. Coverage is the matched share of all baseline spending, including spending on unsupported units in the denominator. A result is unavailable when no products match. Monthly trend points each use their own matched subset, so coverage can vary.

Category inflation uses the same calculation within each category. Category contribution is the category cost difference divided by the matched baseline basket cost, expressed in percentage points. Contributions sum to the overall change.

Spending charts show actual recorded line totals. Changes in spending can reflect quantities and product mix as well as prices. Taxes and discounts are included only if the reviewed line totals include them.

## Official comparison

The BLS series CUUR0000SAF11 is CPI-U, US city average, food at home, not seasonally adjusted. The comparison uses the percentage change in the index between the exact selected months. Missing observations are not interpolated. The national basket and weights differ from the personal basket.

The BLS client sends only series IDs and requested years, plus an optional registration key. It caches successful responses in memory for one hour and splits long requests into ten-year windows. Published observations may lag the current month.
