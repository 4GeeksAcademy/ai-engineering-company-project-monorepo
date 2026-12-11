import { compareSortValues, type SortValue } from "./collections.js";

export function linearSearch<T>(items: readonly T[], predicate: (item: T) => boolean): number {
  return items.findIndex(predicate);
}

export function binarySearch<T>(
  sortedItems: readonly T[],
  target: SortValue,
  selectValue: (item: T) => SortValue,
): number {
  let low = 0;
  let high = sortedItems.length - 1;

  while (low <= high) {
    const middle = Math.floor((low + high) / 2);
    const comparison = compareSortValues(selectValue(sortedItems[middle]), target);

    if (comparison === 0) return middle;
    if (comparison < 0) low = middle + 1;
    else high = middle - 1;
  }

  return -1;
}