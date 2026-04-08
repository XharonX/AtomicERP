/**
 * ViewRegistry
 * ------------
 * Maps user.role → list of widget components rendered on the Dashboard.
 * Add new widgets here; the Dashboard automatically picks them up.
 */

import React from 'react';
import type { User } from '../api/types';

// Widget descriptors
export interface Widget {
  id: string;
  title: string;
  component: React.ComponentType;
  colSpan?: number; // 1 | 2 | 3 (12-col grid)
}

// Lazy-loaded widget components
const SalesKpiWidget    = React.lazy(() => import('../widgets/SalesKpiWidget'));
const PurchaseKpiWidget = React.lazy(() => import('../widgets/PurchaseKpiWidget'));
const StockAlertWidget  = React.lazy(() => import('../widgets/StockAlertWidget'));
const OnHandWidget      = React.lazy(() => import('../widgets/OnHandWidget'));
const RecentOrdersWidget = React.lazy(() => import('../widgets/RecentOrdersWidget'));
const RecentPOWidget    = React.lazy(() => import('../widgets/RecentPOWidget'));
const MovesWidget       = React.lazy(() => import('../widgets/MovesWidget'));

// Registry definition — role → widgets[]
const REGISTRY: Record<User['role'], Widget[]> = {
  admin: [
    { id: 'sales-kpi',    title: 'Sales KPIs',        component: SalesKpiWidget,     colSpan: 2 },
    { id: 'purchase-kpi', title: 'Purchase KPIs',     component: PurchaseKpiWidget,  colSpan: 2 },
    { id: 'stock-alert',  title: 'Stock Alerts',      component: StockAlertWidget,   colSpan: 2 },
    { id: 'recent-so',    title: 'Recent Sale Orders',component: RecentOrdersWidget, colSpan: 3 },
    { id: 'recent-po',    title: 'Recent POs',        component: RecentPOWidget,     colSpan: 3 },
    { id: 'on-hand',      title: 'On-Hand Stock',     component: OnHandWidget,       colSpan: 3 },
  ],
  sales: [
    { id: 'sales-kpi',  title: 'Sales KPIs',         component: SalesKpiWidget,     colSpan: 3 },
    { id: 'recent-so',  title: 'Recent Sale Orders', component: RecentOrdersWidget, colSpan: 6 },
  ],
  purchase: [
    { id: 'purchase-kpi', title: 'Purchase KPIs',    component: PurchaseKpiWidget,  colSpan: 3 },
    { id: 'recent-po',    title: 'Recent POs',       component: RecentPOWidget,     colSpan: 6 },
  ],
  inventory: [
    { id: 'stock-alert', title: 'Stock Alerts',      component: StockAlertWidget,   colSpan: 3 },
    { id: 'on-hand',     title: 'On-Hand Stock',     component: OnHandWidget,       colSpan: 6 },
    { id: 'moves',       title: 'Recent Moves',      component: MovesWidget,        colSpan: 3 },
  ],
  account: [
    { id: 'sales-kpi',    title: 'Sales KPIs',       component: SalesKpiWidget,     colSpan: 3 },
    { id: 'purchase-kpi', title: 'Purchase KPIs',    component: PurchaseKpiWidget,  colSpan: 3 },
  ],
  viewer: [
    { id: 'sales-kpi',   title: 'Sales KPIs',        component: SalesKpiWidget,     colSpan: 3 },
    { id: 'on-hand',     title: 'On-Hand Stock',     component: OnHandWidget,       colSpan: 3 },
  ],
};

export function getWidgetsForRole(role: User['role']): Widget[] {
  return REGISTRY[role] ?? REGISTRY.viewer;
}
