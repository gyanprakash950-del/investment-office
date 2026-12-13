import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export interface Agent {
  id: number;
  agent_id: string;
  name: string;
  role: string;
  office: string | null;
  desk: string | null;
  status: string;
  voting_weight: number;
  veto_power: boolean;
  performance_score: number;
  current_task: string | null;
  last_activity: string;
  level: number;
  reports_to_id: number | null;
  is_active: boolean;
  personality_traits: string[];
}

export interface OfficeLayout {
  [officeName: string]: {
    floor: number;
    capacity: number;
    desks: Array<{
      desk_number: string;
      position: string | null;
      is_occupied: boolean;
      agent: {
        name: string;
        role: string;
        status: string;
      } | null;
    }>;
  };
}

export interface HierarchyNode {
  id: number;
  agent_id: string;
  name: string;
  role: string;
  office: string | null;
  desk: string | null;
  status: string;
  voting_weight: number;
  veto_power: boolean;
  performance_score: number;
  subordinates: HierarchyNode[];
}

export interface MarketData {
  symbol: string;
  price: number;
  change: number;
  change_pct: number;
  volume: number;
  timestamp: string;
}

export interface PortfolioSummary {
  total_value: number;
  daily_pnl: number;
  daily_pnl_pct: number;
  total_return: number;
  total_return_pct: number;
  positions_count: number;
}

export interface Deliberation {
  id: number;
  topic: string;
  status: string;
  initiator: string;
  participants: string[];
  votes: { agent: string; vote: string }[];
  created_at: string;
}

interface StoreState {
  // Agents
  agents: Agent[];
  hierarchy: HierarchyNode[];
  officeLayout: OfficeLayout;
  setAgents: (agents: Agent[]) => void;
  setHierarchy: (hierarchy: HierarchyNode[]) => void;
  setOfficeLayout: (layout: OfficeLayout) => void;

  // Market
  marketData: Record<string, MarketData>;
  setMarketData: (data: MarketData[]) => void;
  updateMarketData: (symbol: string, data: Partial<MarketData>) => void;

  // Portfolio
  portfolio: PortfolioSummary | null;
  setPortfolio: (portfolio: PortfolioSummary) => void;

  // Deliberations
  deliberations: Deliberation[];
  setDeliberations: (deliberations: Deliberation[]) => void;
  addDeliberation: (deliberation: Deliberation) => void;
  updateDeliberation: (id: number, updates: Partial<Deliberation>) => void;

  // WebSocket
  wsConnected: boolean;
  setWsConnected: (connected: boolean) => void;

  // UI state
  sidebarOpen: boolean;
  setSidebarOpen: (open: boolean) => void;
  theme: 'light' | 'dark' | 'system';
  toggleTheme: () => void;

  // Loading states
  loading: boolean;
  setLoading: (loading: boolean) => void;

  // Initialize from API
  initialize: () => Promise<void>;
}

const API_BASE = '/api';

export const useStore = create<StoreState>()(
  persist(
    (set) => ({
      agents: [],
      hierarchy: [],
      officeLayout: {},
      marketData: {},
      portfolio: null,
      deliberations: [],
      wsConnected: false,
      loading: false,
      sidebarOpen: true,
      theme: 'dark',

      setAgents: (agents) => set({ agents }),
      setHierarchy: (hierarchy) => set({ hierarchy }),
      setOfficeLayout: (layout) => set({ officeLayout: layout }),
      setMarketData: (data) => set({ marketData: Object.fromEntries(data.map(d => [d.symbol, d])) }),
      updateMarketData: (symbol, data) => set(state => ({
        marketData: { ...state.marketData, [symbol]: { ...state.marketData[symbol], ...data } as MarketData }
      })),
      setPortfolio: (portfolio) => set({ portfolio }),
      setDeliberations: (deliberations) => set({ deliberations }),
      addDeliberation: (deliberation) => set(state => ({ deliberations: [deliberation, ...state.deliberations] })),
      updateDeliberation: (id, updates) => set(state => ({
        deliberations: state.deliberations.map(d => d.id === id ? { ...d, ...updates } : d)
      })),
      setWsConnected: (connected) => set({ wsConnected: connected }),
      setLoading: (loading) => set({ loading }),
      setSidebarOpen: (open) => set({ sidebarOpen: open }),
      toggleTheme: () => set(state => {
        if (state.theme === 'dark') return { theme: 'light' };
        if (state.theme === 'light') return { theme: 'system' };
        return { theme: 'dark' };
      }),

      initialize: async () => {
        set({ loading: true });
        try {
          const [agentsRes, hierarchyRes, layoutRes, portfolioRes, deliberationsRes] = await Promise.all([
            fetch(`${API_BASE}/agents`).then(r => r.json()),
            fetch(`${API_BASE}/agents/hierarchy`).then(r => r.json()),
            fetch(`${API_BASE}/agents/layout`).then(r => r.json()),
            fetch(`${API_BASE}/portfolios/summary`).then(r => r.json()).catch(() => null),
            fetch(`${API_BASE}/governance/deliberations`).then(r => r.json()).catch(() => []),
          ]);

          set({
            agents: agentsRes,
            hierarchy: hierarchyRes.hierarchy || hierarchyRes,
            officeLayout: layoutRes.layout || layoutRes,
            portfolio: portfolioRes,
            deliberations: deliberationsRes,
          });
        } catch (error) {
          console.error('Failed to initialize store:', error);
        } finally {
          set({ loading: false });
        }
      },
    }),
    {
      name: 'investment-office-store',
      partialize: (state) => ({
        sidebarOpen: state.sidebarOpen,
        theme: state.theme,
      }),
    }
  )
);