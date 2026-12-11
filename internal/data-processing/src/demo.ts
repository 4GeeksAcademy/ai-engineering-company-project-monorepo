import {
  averageBy,
  binarySearch,
  countBy,
  filterByCriteria,
  groupBy,
  isLocation,
  isSale,
  linearSearch,
  sortBy,
  sumMoneyByCurrency,
  type Location,
  type MenuItem,
  type Sale,
} from "./index.js";

const location: Location = {
  id: "location-demo-01",
  name: "Demo Location 01",
  country: "CO",
  timezone: "America/Bogota",
};

const menuItems: MenuItem[] = [
  { id: "menu-003", name: "Demo Sandwich", category: "grilled", price: { amountMinorUnits: 28000, currency: "COP" } },
  { id: "menu-001", name: "Demo Salad", category: "sides", price: { amountMinorUnits: 12000, currency: "COP" } },
  { id: "menu-002", name: "Demo Burger", category: "grilled", price: { amountMinorUnits: 35000, currency: "COP" } },
];

const sales: Sale[] = [
  { id: "sale-001", locationId: location.id, occurredAt: "2026-12-10T12:00:00Z", total: { amountMinorUnits: 28000, currency: "COP" } },
  { id: "sale-002", locationId: location.id, occurredAt: "2026-12-10T13:00:00Z", total: { amountMinorUnits: 35000, currency: "COP" } },
  { id: "sale-003", locationId: "location-demo-02", occurredAt: "2026-12-10T14:00:00Z", total: { amountMinorUnits: 1850, currency: "USD" } },
];

const grilledItems = filterByCriteria(menuItems, { category: "grilled" });
const sortedMenu = sortBy(menuItems, [{ select: (item) => item.name }]);
const sortedById = sortBy(menuItems, [{ select: (item) => item.id }]);
const salesByLocation = countBy(sales, (sale) => sale.locationId);
const salesByCategory = groupBy(menuItems, (item) => item.category);
const colombianSales = sales.filter((sale) => sale.total.currency === "COP");

console.log(
  JSON.stringify(
    {
      filteredMenuItems: grilledItems.map((item) => item.name),
      sortedMenuItems: sortedMenu.map((item) => item.name),
      linearSearchLocationIndex: linearSearch(sales, (sale) => sale.locationId === location.id),
      binarySearchMenuIndex: binarySearch(sortedById, "menu-002", (item) => item.id),
      salesCountByLocation: Object.fromEntries(salesByLocation),
      menuCountByCategory: Object.fromEntries(
        Array.from(salesByCategory, ([category, items]) => [category, items.length]),
      ),
      averageColombianSaleMinorUnits: averageBy(colombianSales, (sale) => sale.total.amountMinorUnits),
      salesTotalByCurrency: sumMoneyByCurrency(sales, (sale) => sale.total),
      locationIsValid: isLocation(location),
      firstSaleIsValid: isSale(sales[0]),
    },
    null,
    2,
  ),
);