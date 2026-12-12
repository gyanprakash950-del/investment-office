import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export interface PortfolioData {
  total_value: number
  cash_balance: number
  invested_value: number
  daily_pnl: number
  daily_pnl_pct: number
  total_pnl: number
  total_pnl_pct: number
  total_positions: number
  long_positions: number
  short_positions: number
  updated_at: string
}

export interface PositionData {
  id: number
  symbol: string
  name: string
  quantity: number
  avg_entry_price: number
  current_price: number
  market_value: number
  unrealized_pnl: number
  unrealized_pnl_pct: number
  realized_pnl: number
  side: 'long' | 'short'
  sector: string
}

export interface AgentData {
  agent_id: string
  name: string
  role: string
  office: string
  desk: string
  status: 'active' | 'idle' | 'thinking' | 'voting' | 'offline'
  current_task: string | null
  last_activity: string
  performance_score: number
  personality_traits: string[]
  voting_weight: number
  veto_power: boolean
}

export interface OrderData {
  id: number
  symbol: string
  side: 'buy' | 'sell'
  quantity: number
  order_type: 'market' | 'limit' | 'stop' | 'stop_limit'
  limit_price: number | null
  stop_price: number | null
  status: 'pending' | 'open' | 'partial' | 'filled' | 'cancelled' | 'rejected'
  filled_quantity: number
  avg_fill_price: number | null
  strategy_name: string | null
  submitted_at: string
}

export interface TradeData {
  id: number
  symbol: string
  side: 'buy' | 'sell'
  quantity: number
  price: number
  total_costs: number
  net_value: number
  strategy_name: string | null
  executed_at: string
}

export interface NotificationData {
  id: string
  type: 'info' | 'warning' | 'danger' | 'success'
  title: string
  message: string
  timestamp: string
  read: boolean
}

export interface MarketData {
  symbol: string
  name: string
  price: number
  change: number
  change_pct: number
  volume: number
  bid: number
  ask: number
  high: number
  low: number
  timestamp: string
}

interface StoreState {
  connected: boolean
  setConnected: (connected: boolean) => void
  portfolio: PortfolioData | null
  setPortfolio: (portfolio: PortfolioData) => void
  positions: PositionData[]
  setPositions: (positions: PositionData[]) => void
  agents: AgentData[]
  setAgents: (agents: AgentData[]) => void
  orders: OrderData[]
  setOrders: (orders: OrderData[]) => void
  trades: TradeData[]
  setTrades: (trades: TradeData[]) => void
  marketData: Record<string, MarketData>
  setMarketData: (data: MarketData[]) => void
  notifications: NotificationData[]
  addNotification: (notification: Omit<NotificationData, 'id' | 'read'>) => void
  markNotificationRead: (id: string) => void
  markAsRead: (id: string) => void
  clearNotifications: () => void
  unreadCount: number
  sidebarOpen: boolean
  toggleSidebar: () => void
  setSidebarOpen: (open: boolean) => void
  theme: 'dark' | 'light' | 'system'
  toggleTheme: () => void
}

export const useStore = create<StoreState>()(
  persist(
    (set) => ({
      connected: false,
      setConnected: (connected) => set({ connected }),
      portfolio: null,
      setPortfolio: (portfolio) => set({ portfolio }),
      positions: [],
      setPositions: (positions) => set({ positions }),
      agents: [],
      setAgents: (agents) => set({ agents }),
      orders: [],
      setOrders: (orders) => set({ orders }),
      trades: [],
      setTrades: (trades) => set({ trades }),
      marketData: {},
      setMarketData: (data) => set({ marketData: Object.fromEntries(data.map(d => [d.symbol, d])) }),
      notifications: [],
      addNotification: (notification) => set((state) => {
        const newNotifications = [
          { ...notification, id: crypto.randomUUID(), read: false },
          ...state.notifications.slice(0, 49)
        ]
        return {
          notifications: newNotifications,
          unreadCount: newNotifications.filter((n) => !n.read).length
        }
      }),
      markNotificationRead: (id) => set((state) => {
        const notifications = state.notifications.map(n => n.id === id ? { ...n, read: true } : n)
        return { notifications, unreadCount: notifications.filter(n => !n.read).length }
      }),
      markAsRead: (id) => set((state) => {
        const notifications = state.notifications.map(n => n.id === id ? { ...n, read: true } : n)
        return { notifications, unreadCount: notifications.filter(n => !n.read).length }
      }),
      clearNotifications: () => set({ notifications: [], unreadCount: 0 }),
      unreadCount: 0,
      sidebarOpen: true,
      toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
      setSidebarOpen: (open) => set({ sidebarOpen: open }),
      theme: 'dark',
      toggleTheme: () => set((state) => ({
        theme: state.theme === 'dark' ? 'light' : state.theme === 'light' ? 'system' : 'dark'
      })),
    }),
    {
      name: 'investment-office-store',
      partialize: (state) => ({
        theme: state.theme,
        sidebarOpen: state.sidebarOpen,
      }),
    }
  )
)