import { useState, useEffect, useCallback } from 'react';
import client from './client';
import type {
  User, SaleOrder, PurchaseOrder, Product,
  StockMove, OnHandReport, Paginated,
} from './types';

// ---------------------------------------------------------------------------
// Auth
// ---------------------------------------------------------------------------

export function useMe() {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    client.get<User>('/auth/me')
      .then((r) => setUser(r.data))
      .catch(() => setUser(null))
      .finally(() => setLoading(false));
  }, []);

  return { user, loading };
}

export async function login(email: string, password: string): Promise<User> {
  const r = await client.post<User>('/auth/login', { email, password });
  return r.data;
}

export async function logout(): Promise<void> {
  await client.post('/auth/logout');
}

// ---------------------------------------------------------------------------
// Sales
// ---------------------------------------------------------------------------

export function useSaleOrders(state?: string) {
  const [orders, setOrders] = useState<SaleOrder[]>([]);
  const [loading, setLoading] = useState(true);

  const fetch = useCallback(() => {
    setLoading(true);
    const params = state ? { state } : {};
    client.get<Paginated<SaleOrder>>('/sales/orders', { params })
      .then((r) => setOrders(r.data.items))
      .finally(() => setLoading(false));
  }, [state]);

  useEffect(() => { fetch(); }, [fetch]);
  return { orders, loading, refresh: fetch };
}

export async function transitionSaleOrder(id: string, action: string, reason = '') {
  const r = await client.post<SaleOrder>(`/sales/orders/${id}/${action}`, { reason });
  return r.data;
}

// ---------------------------------------------------------------------------
// Purchase
// ---------------------------------------------------------------------------

export function usePurchaseOrders(state?: string) {
  const [orders, setOrders] = useState<PurchaseOrder[]>([]);
  const [loading, setLoading] = useState(true);

  const fetch = useCallback(() => {
    setLoading(true);
    const params = state ? { state } : {};
    client.get<Paginated<PurchaseOrder>>('/purchase/orders', { params })
      .then((r) => setOrders(r.data.items))
      .finally(() => setLoading(false));
  }, [state]);

  useEffect(() => { fetch(); }, [fetch]);
  return { orders, loading, refresh: fetch };
}

export async function transitionPurchaseOrder(id: string, action: string, reason = '') {
  const r = await client.post<PurchaseOrder>(`/purchase/orders/${id}/${action}`, { reason });
  return r.data;
}

// ---------------------------------------------------------------------------
// Stock
// ---------------------------------------------------------------------------

export function useProducts() {
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    client.get<Paginated<Product>>('/stock/products')
      .then((r) => setProducts(r.data.items))
      .finally(() => setLoading(false));
  }, []);

  return { products, loading };
}

export function useStockMoves(state?: string) {
  const [moves, setMoves] = useState<StockMove[]>([]);
  const [loading, setLoading] = useState(true);

  const fetch = useCallback(() => {
    setLoading(true);
    const params = state ? { state } : {};
    client.get<Paginated<StockMove>>('/stock/moves', { params })
      .then((r) => setMoves(r.data.items))
      .finally(() => setLoading(false));
  }, [state]);

  useEffect(() => { fetch(); }, [fetch]);
  return { moves, loading, refresh: fetch };
}

export function useOnHand() {
  const [rows, setRows] = useState<OnHandReport[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    client.get<OnHandReport[]>('/stock/report/on-hand')
      .then((r) => setRows(r.data))
      .finally(() => setLoading(false));
  }, []);

  return { rows, loading };
}
