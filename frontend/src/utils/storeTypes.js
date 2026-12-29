// Store business types, matching the backend's templates_catalog.py.
import { Baby, Dumbbell, Laptop, Shirt, ShoppingBasket, Sofa, Sparkles, Store } from 'lucide-vue-next';

export const TYPE_ICONS = {
  fashion: Shirt,
  electronics: Laptop,
  grocery: ShoppingBasket,
  beauty: Sparkles,
  home: Sofa,
  kids: Baby,
  sports: Dumbbell,
  general: Store
};
export const TYPES = Object.keys(TYPE_ICONS);
