import type { Ingredient } from "../../../../lib/inventory";

export function IngredientOptions({ products }: { products: Ingredient[] }) {
  return (
    <>
      {products.map(item => (
        <option key={item.id} value={item.id}>
          {item.name} ({item.country})
        </option>
      ))}
    </>
  );
}

export function LocationOptions() {
  return (
    <>
      {Array.from({ length: 14 }, (_, i) => (
        <option key={i + 1} value={i + 1}>
          Local {i + 1}
        </option>
      ))}
    </>
  );
}
