/**
 * Tulsi Mart Multi-Category Store System
 * 8 Standardized Store Types matching backend StoreTypeRegistry
 */
export const STORE_TYPES = [
  'Grocery Store',
  'Clothing Store',
  'Agro Store',
  'Plastic Store',
  'Handloom Store',
  'Furniture Store',
  'Bookstore',
  'Medical / Pharmacy Store',
];

export const CATEGORY_DEFINITIONS = [
  { code: 'grocery', name: 'Grocery Store', icon: '🛒', description: 'Daily essentials, packaged food items, groceries, and staples' },
  { code: 'clothing', name: 'Clothing Store', icon: '👕', description: 'Apparel, textiles, and fashion garments with size/color variants' },
  { code: 'agro', name: 'Agro Store', icon: '🌱', description: 'Seeds, fertilizers, agricultural implements, and pesticides' },
  { code: 'plastic', name: 'Plastic Store', icon: '📦', description: 'Plastic housewares, containers, storage boxes, and polymer goods' },
  { code: 'handloom', name: 'Handloom Store', icon: '🧵', description: 'Handloom textiles, traditional fabrics, sarees, and home furnishings' },
  { code: 'furniture', name: 'Furniture Store', icon: '🪑', description: 'Home and office furniture, wooden decor, tables, and chairs' },
  { code: 'bookstore', name: 'Bookstore', icon: '📚', description: 'Books, academic textbooks, novels, notebooks, and stationery goods' },
  { code: 'medical', name: 'Medical / Pharmacy Store', icon: '💊', description: 'Pharmaceuticals, medicines, surgical supplies, and healthcare goods' },
];

export const CANONICAL_STORE_KEYS = [
  'grocery',
  'clothing',
  'agro',
  'plastic',
  'handloom',
  'furniture',
  'bookstore',
  'medical',
];

export function resolveCanonicalStoreType(raw) {
  if (!raw || typeof raw !== 'string') return 'grocery';
  const s = raw.trim().toLowerCase();
  if (CANONICAL_STORE_KEYS.includes(s)) return s;
  if (s.includes('cloth') || s.includes('apparel') || s.includes('garment')) return 'clothing';
  if (s.includes('agro') || s.includes('seed') || s.includes('fertiliz')) return 'agro';
  if (s.includes('plast')) return 'plastic';
  if (s.includes('handloom') || s.includes('saree') || s.includes('weave')) return 'handloom';
  if (s.includes('furnit') || s.includes('wood')) return 'furniture';
  if (s.includes('book') || s.includes('stationer') || s.includes('publish')) return 'bookstore';
  if (s.includes('medic') || s.includes('pharm')) return 'medical';
  return 'grocery';
}

export default STORE_TYPES;
