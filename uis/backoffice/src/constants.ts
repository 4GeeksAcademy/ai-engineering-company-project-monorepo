import type { Category, Country } from './types';

export const COUNTRIES: Country[] = ['Colombia', 'USA'];

export const CATEGORIES: Category[] = [
  'carne',
  'verduras_y_hortalizas',
  'salsas_y_condimentos',
  'bebidas',
  'packaging',
  'productos_limpieza',
  'lacteos',
  'carbon_y_combustible',
];

export const CATEGORY_LABELS: Record<Category, string> = {
  carne: 'Carne',
  verduras_y_hortalizas: 'Verduras y hortalizas',
  salsas_y_condimentos: 'Salsas y condimentos',
  bebidas: 'Bebidas',
  packaging: 'Packaging',
  productos_limpieza: 'Productos de limpieza',
  lacteos: 'Lácteos',
  carbon_y_combustible: 'Carbón y combustible',
};

export const currencyForCountry = (country: Country) =>
  country === 'Colombia' ? 'COP' : 'USD';
