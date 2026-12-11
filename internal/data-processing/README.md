# Brasaland data processing

Typed utilities for filtering, sorting, searching, aggregating and validating business data.

The briefing names locations, menus, sales, customers and suppliers but does not define exact schemas. The models here are minimal working shapes based on the stated use cases and domain conventions; extend them only when the business requirements provide more detail. No real customer information, supplier prices or recipe data belongs in this package.

## Try the utilities

From this directory, install the package's development dependency, check the TypeScript, or run the console demo:

```bash
npm install
npm run typecheck
npm run demo
```

The demo prints sample results for filtering, sorting, searching, grouping, aggregations and validation. It uses synthetic data and does not display a webpage.

Money uses integer minor units and always carries a currency. Aggregations preserve COP and USD separately.
