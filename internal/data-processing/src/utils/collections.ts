export type SortDirection = "asc" | "desc";
export type SortValue = string | number;

export interface SortCriterion<T> {
  select: (item: T) => SortValue;
  direction?: SortDirection;
}

export function filterBy<T>(items: readonly T[], predicate: (item: T) => boolean): T[] {
  return items.filter(predicate);
}

export function filterByCriteria<T extends object>(items: readonly T[], criteria: Partial<T>): T[] {
  const keys = Object.keys(criteria) as (keyof T)[];
  return items.filter((item) => keys.every((key) => item[key] === criteria[key]));
}

export function filterByRange<T>(
  items: readonly T[],
  select: (item: T) => number,
  minimum: number,
  maximum: number,
): T[] {
  if (minimum > maximum) return [];
  return items.filter((item) => {
    const value = select(item);
    return value >= minimum && value <= maximum;
  });
}

export function compareSortValues(left: SortValue, right: SortValue): number {
  if (typeof left === "string" && typeof right === "string") {
    return left.localeCompare(right);
  }
  if (typeof left === "number" && typeof right === "number") {
    return left < right ? -1 : left > right ? 1 : 0;
  }
  return typeof left === "number" ? -1 : 1;
}

export function sortBy<T>(items: readonly T[], criteria: readonly SortCriterion<T>[]): T[] {
  return [...items].sort((left, right) => {
    for (const criterion of criteria) {
      const direction = criterion.direction === "desc" ? -1 : 1;
      const comparison = compareSortValues(criterion.select(left), criterion.select(right));
      if (comparison !== 0) return comparison * direction;
    }
    return 0;
  });
}

export function groupBy<T, Key extends string | number>(
  items: readonly T[],
  selectKey: (item: T) => Key,
): Map<Key, T[]> {
  return items.reduce((groups, item) => {
    const key = selectKey(item);
    const group = groups.get(key);
    if (group) group.push(item);
    else groups.set(key, [item]);
    return groups;
  }, new Map<Key, T[]>());
}