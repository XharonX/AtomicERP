// ---------------------------------------------------------------------------
// Shared types matching the Django Ninja schema outputs
// ---------------------------------------------------------------------------

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: 'admin' | 'sales' | 'purchase' | 'inventory' | 'account' | 'viewer';
  is_staff: boolean;
}

// Sale
export interface SaleOrderLine {
  id: string;
  sequence: number;
  product_code: string;
  product_name: string;
  quantity: number;
  unit_price: number;
  discount_pct: number;
  tax_rate: number;
  line_total: number;
  tax_amount: number;
  is_locked: boolean;
}

export interface SaleOrder {
  id: string;
  reference: string;
  state: string;
  customer_name: string;
  customer_email: string;
  customer_phone: string;
  order_date: string;
  delivery_date: string | null;
  source: string;
  subtotal: number;
  discount: number;
  tax_amount: number;
  grand_total: number;
  notes: string;
  lines: SaleOrderLine[];
}

// Purchase
export interface POLine {
  id: string;
  sequence: number;
  product_code: string;
  product_name: string;
  quantity: number;
  qty_received: number;
  unit_price: number;
  discount_pct: number;
  tax_rate: number;
  line_total: number;
  tax_amount: number;
  is_locked: boolean;
}

export interface Vendor {
  id: string;
  name: string;
  email: string;
  phone: string;
  tax_id: string;
  payment_terms: number;
  is_active: boolean;
}

export interface PurchaseOrder {
  id: string;
  reference: string;
  state: string;
  vendor_id: string;
  vendor_name: string;
  order_date: string;
  expected_date: string | null;
  source: string;
  subtotal: number;
  discount: number;
  tax_amount: number;
  grand_total: number;
  notes: string;
  lines: POLine[];
}

// Stock
export interface Product {
  id: string;
  internal_ref: string;
  name: string;
  category_id: string | null;
  category_name: string | null;
  uom: string;
  sale_price: number;
  purchase_price: number;
  reorder_point: number;
  reorder_qty: number;
  is_active: boolean;
}

export interface StockLocation {
  id: string;
  name: string;
  full_name: string;
  location_type: string;
  parent_id: string | null;
  is_active: boolean;
}

export interface StockMove {
  id: string;
  reference: string;
  state: string;
  move_type: string;
  product_id: string;
  product_ref: string;
  location_src_id: string;
  location_src: string;
  location_dest_id: string;
  location_dest: string;
  qty_demand: number;
  qty_done: number;
  unit_cost: number;
  origin_ref: string;
  scheduled_date: string | null;
  done_at: string | null;
  notes: string;
}

export interface OnHandReport {
  product_id: string;
  internal_ref: string;
  product_name: string;
  uom: string;
  qty_on_hand: number;
}

// Paginated wrapper
export interface Paginated<T> {
  items: T[];
  count: number;
}
