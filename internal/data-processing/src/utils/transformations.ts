import type { CurrencyCode, Money } from "../types/models.js";

export function countBy<T, Key extends string | number>(
  items: readonly T[],
  selectKey: (item: T) => Key,
): Map<Key, number> {
  return items.reduce((counts, item) => {
    const key = selectKey(item);
    counts.set(key, (counts.get(key) ?? 0) + 1);
    return counts;
  }, new Map<Key, number>());
}

export function sumBy<T>(items: readonly T[], selectValue: (item: T) => number): number {
  return items.reduce((total, item) => total + selectValue(item), 0);
}

export function averageBy<T>(items: readonly T[], selectValue: (item: T) => number): number | null {
  if (items.length === 0) return null;
  return sumBy(items, selectValue) / items.length;
}

export function findMaximumBy<T>(items: readonly T[], selectValue: (item: T) => number): T | null {
  if (items.length === 0) return null;
  return items.reduce((maximum, item) =>
    selectValue(item) > selectValue(maximum) ? item : maximum,
  );
}

export function findMinimumBy<T>(items: readonly T[], selectValue: (item: T) => number): T | null {
  if (items.length === 0) return null;
  return items.reduce((minimum, item) =>
    selectValue(item) < selectValue(minimum) ? item : minimum,
  );
}

export function sumMoneyByCurrency<T>(
  items: readonly T[],
  selectMoney: (item: T) => Money,
): Record<CurrencyCode, number> {
  return items.reduce(
    (totals, item) => {
      const money = selectMoney(item);
      totals[money.currency] += money.amountMinorUnits;
      return totals;
    },
    { COP: 0, USD: 0 },
  );
}