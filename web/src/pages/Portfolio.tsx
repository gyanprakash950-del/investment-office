import { useEffect, useState } from 'react';
import {
  DollarSign,
  TrendingUp,
  PieChart,
  BarChart3,
  Download,
  RefreshCw,
  Shield,
  AlertTriangle,
  Target,
  ArrowUpRight,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';
import { useStore } from '../store';
import {
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  AreaChart,
  Area,
  PieChart as RechartsPieChart,
  Pie,
  Cell,
} from 'recharts';

interface PortfolioPosition {
  symbol: string;
  sector: string;
  quantity: number;
  avg_price: number;
  current_price: number;
  value: number;
  weight: number;
  pnl: number;
  pnl_pct: number;
  day_change: number;
  day_change_pct: number;
}

interface SectorAllocation {
  sector: string;
  value: number;
  weight: number;
  color: string;
}

interface PerformancePoint {
  date: string;
  portfolio_value: number;
  benchmark_value: number;
}

export function Portfolio() {
  const { initialize } = useStore();
  const [positions, setPositions] = useState<PortfolioPosition[]>([]);
  const [sectorAllocation, setSectorAllocation] = useState<SectorAllocation[]>([]);
  const [performanceData, setPerformanceData] = useState<PerformancePoint[]>([]);
  const [timeRange, setTimeRange] = useState<'1D' | '1W' | '1M' | '3M' | '1Y' | 'ALL'>('1M');
  const [expandedRows, setExpandedRows] = useState<Set<string>>(new Set());

  useEffect(() => {
    initialize();
    // Mock data
    const mockPositions: PortfolioPosition[] = [
      { symbol: 'RELIANCE', sector: 'Energy', quantity: 1500, avg_price: 2580, current_price: 2650, value: 3975000, weight: 0.28, pnl: 105000, pnl_pct: 2.71, day_change: 15000, day_change_pct: 0.38 },
      { symbol: 'TCS', sector: 'Technology', quantity: 800, avg_price: 3580, current_price: 3650, value: 2920000, weight: 0.21, pnl: 56000, pnl_pct: 1.96, day_change: -8000, day_change_pct: -0.27 },
      { symbol: 'ICICIBANK', sector: 'Financial', quantity: 2000, avg_price: 1020, current_price: 1085, value: 2170000, weight: 0.15, pnl: 130000, pnl_pct: 6.37, day_change: 22000, day_change_pct: 1.02 },
      { symbol: 'HDFCBANK', sector: 'Financial', quantity: 1200, avg_price: 1560, current_price: 1580, value: 1896000, weight: 0.13, pnl: 24000, pnl_pct: 1.28, day_change: 5000, day_change_pct: 0.26 },
      { symbol: 'BAJFINANCE', sector: 'Financial', quantity: 500, avg_price: 7200, current_price: 7450, value: 3725000, weight: 0.26, pnl: 125000, pnl_pct: 3.47, day_change: 18000, day_change_pct: 0.49 },
      { symbol: 'HINDUNILVR', sector: 'Consumer', quantity: 600, avg_price: 2450, current_price: 2520, value: 1512000, weight: 0.11, pnl: 42000, pnl_pct: 2.86, day_change: -3000, day_change_pct: -0.20 },
      { symbol: 'INFY', sector: 'Technology', quantity: 400, avg_price: 1480, current_price: 1450, value: 580000, weight: 0.04, pnl: -12000, pnl_pct: -2.03, day_change: -2000, day_change_pct: -0.14 },
      { symbol: 'ITC', sector: 'Consumer', quantity: 3000, avg_price: 420, current_price: 445, value: 1335000, weight: 0.09, pnl: 75000, pnl_pct: 5.95, day_change: 12000, day_change_pct: 0.91 },
    ];
    setPositions(mockPositions);

    const mockSectors: SectorAllocation[] = [
      { sector: 'Financial', value: 7791000, weight: 0.55, color: '#3b82f6' },
      { sector: 'Energy', value: 3975000, weight: 0.28, color: '#f59e0b' },
      { sector: 'Technology', value: 3500000, weight: 0.25, color: '#8b5cf6' },
      { sector: 'Consumer', value: 2847000, weight: 0.20, color: '#10b981' },
    ];
    setSectorAllocation(mockSectors);

    // Generate performance data
    const perfData: PerformancePoint[] = [];
    const baseValue = 14000000;
    const baseBench = 14000000;
    for (let i = 30; i >= 0; i--) {
      const date = new Date(Date.now() - i * 24 * 60 * 60 * 1000);
      const drift = (Math.random() - 0.5) * 0.02;
      const benchDrift = (Math.random() - 0.5) * 0.015;
      perfData.push({
        date: date.toLocaleDateString('en-IN', { month: 'short', day: 'numeric' }),
        portfolio_value: Math.round(baseValue * (1 + drift * (30 - i) / 30)),
        benchmark_value: Math.round(baseBench * (1 + benchDrift * (30 - i) / 30)),
      });
    }
    setPerformanceData(perfData);
  }, [initialize]);

  const totalValue = positions.reduce((sum, p) => sum + p.value, 0);
  const totalPnl = positions.reduce((sum, p) => sum + p.pnl, 0);
  const totalDayChange = positions.reduce((sum, p) => sum + p.day_change, 0);
  const totalWeight = positions.reduce((sum, p) => sum + p.weight, 0);

  const COLORS = ['#3b82f6', '#f59e0b', '#8b5cf6', '#10b981', '#ef4444', '#ec4899', '#06b6d4', '#84cc16'];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Portfolio</h1>
          <p className="text-gray-400">Holdings, allocation, and performance analytics</p>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex rounded-lg bg-gray-900/50 border border-gray-800 p-1">
            {(['1D', '1W', '1M', '3M', '1Y', 'ALL'] as const).map(range => (
              <button
                key={range}
                onClick={() => setTimeRange(range)}
                className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
                  timeRange === range
                    ? 'bg-blue-500/20 text-blue-400'
                    : 'text-gray-400 hover:text-white'
                }`}
              >
                {range}
              </button>
            ))}
          </div>
          <button className="px-4 py-2 rounded-lg bg-gray-800 border border-gray-700 text-gray-400 hover:text-white transition-colors flex items-center gap-2">
            <Download className="w-5 h-5" />
            Export
          </button>
          <button className="px-4 py-2 rounded-lg bg-gray-800 border border-gray-700 text-gray-400 hover:text-white transition-colors flex items-center gap-2">
            <RefreshCw className="w-5 h-5" />
            Refresh
          </button>
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-5 rounded-xl bg-gray-900/50 border border-gray-800">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-400">Portfolio Value</p>
              <p className="text-3xl font-bold text-white">₹{(totalValue / 1e7).toFixed(2)} Cr</p>
            </div>
            <DollarSign className="w-10 h-10 text-green-400" />
          </div>
        </div>
        <div className="p-5 rounded-xl bg-gray-900/50 border border-gray-800">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-400">Total P&L</p>
              <p className={`text-3xl font-bold ${totalPnl >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                {totalPnl >= 0 ? '+' : ''}₹{totalPnl.toLocaleString()}
                <span className="text-xl ml-2 text-gray-400">({(totalPnl / (totalValue - totalPnl) * 100).toFixed(2)}%)</span>
              </p>
            </div>
            <TrendingUp className="w-10 h-10 text-green-400" />
          </div>
        </div>
        <div className="p-5 rounded-xl bg-gray-900/50 border border-gray-800">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-400">Day Change</p>
              <p className={`text-3xl font-bold ${totalDayChange >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                {totalDayChange >= 0 ? '+' : ''}₹{totalDayChange.toLocaleString()}
                <span className="text-xl ml-2 text-gray-400">({(totalDayChange / (totalValue - totalDayChange) * 100).toFixed(2)}%)</span>
              </p>
            </div>
            <ArrowUpRight className="w-10 h-10 text-blue-400" />
          </div>
        </div>
        <div className="p-5 rounded-xl bg-gray-900/50 border border-gray-800">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-400">Positions</p>
              <p className="text-3xl font-bold text-white">{positions.length}</p>
            </div>
            <PieChart className="w-10 h-10 text-purple-400" />
          </div>
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Performance Chart */}
        <div className="p-5 rounded-xl bg-gray-900/50 border border-gray-800">
          <h3 className="font-semibold text-white mb-4">Portfolio Performance vs Benchmark</h3>
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={performanceData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="portfolioGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="benchmarkGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#6b7280" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#6b7280" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis dataKey="date" stroke="#6b7280" fontSize={12} tickLine={false} axisLine={false} />
                <YAxis stroke="#6b7280" fontSize={12} tickLine={false} axisLine={false}
                  tickFormatter={(v) => `₹${(v / 1e7).toFixed(1)}Cr`} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151', borderRadius: '8px' }}
                  formatter={(value: number) => [`₹${value.toLocaleString()}`, 'Value']}
                />
                <Area
                  type="monotone"
                  dataKey="portfolio_value"
                  stroke="#3b82f6"
                  strokeWidth={2}
                  fillOpacity={1}
                  fill="url(#portfolioGradient)"
                />
                <Area
                  type="monotone"
                  dataKey="benchmark_value"
                  stroke="#6b7280"
                  strokeWidth={2}
                  strokeDasharray="5 5"
                  fillOpacity={1}
                  fill="url(#benchmarkGradient)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
          <div className="flex items-center gap-4 mt-4 text-sm">
            <div className="flex items-center gap-2">
              <div className="w-4 h-4 bg-blue-500 rounded" />
              <span className="text-gray-300">Portfolio</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-4 h-4 border-t-2 border-gray-500 border-dashed" />
              <span className="text-gray-300">Nifty 50</span>
            </div>
          </div>
        </div>

        {/* Sector Allocation */}
        <div className="p-5 rounded-xl bg-gray-900/50 border border-gray-800">
          <h3 className="font-semibold text-white mb-4">Sector Allocation</h3>
          <div className="h-80 flex">
            <ResponsiveContainer width="60%" height="100%">
              <RechartsPieChart>
                <Pie
                  data={sectorAllocation}
                  cx="50%"
                  cy="50%"
                  innerRadius={60}
                  outerRadius={100}
                  paddingAngle={2}
                  dataKey="value"
                  nameKey="sector"
                  label={({ sector, weight }) => `${sector} ${(weight * 100).toFixed(1)}%`}
                  labelLine={false}
                >
                  {sectorAllocation.map((_, i) => (
                    <Cell key={`cell-${i}`} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151', borderRadius: '8px' }}
                  formatter={(value: number) => [`₹${value.toLocaleString()}`, 'Value']}
                />
              </RechartsPieChart>
            </ResponsiveContainer>
            <div className="flex-1 p-4 overflow-y-auto">
              {sectorAllocation.map((sector) => (
                <div key={sector.sector} className="flex items-center gap-3 mb-3">
                  <div className="w-4 h-4 rounded" style={{ backgroundColor: sector.color }} />
                  <div className="flex-1 min-w-0">
                    <p className="font-medium text-white">{sector.sector}</p>
                    <div className="h-2 bg-gray-700 rounded overflow-hidden">
                      <div
                        className="h-full"
                        style={{ width: `${sector.weight * 100}%`, backgroundColor: sector.color }}
                      />
                    </div>
                  </div>
                  <div className="text-right w-24">
                    <p className="text-sm font-mono text-white">₹{(sector.value / 1e5).toFixed(1)}L</p>
                    <p className="text-xs text-gray-400">{(sector.weight * 100).toFixed(1)}%</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Holdings Table */}
      <div className="rounded-xl bg-gray-900/50 border border-gray-800 overflow-hidden">
        <div className="p-4 border-b border-gray-800 flex items-center justify-between">
          <h3 className="font-semibold text-white">Holdings ({positions.length} positions)</h3>
          <div className="flex items-center gap-2 text-sm text-gray-400">
            <span>Total Weight: {(totalWeight * 100).toFixed(1)}%</span>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-gray-800 bg-gray-800/50">
                {['', 'Symbol', 'Sector', 'Qty', 'Avg Price', 'Current', 'Value', 'Weight', 'P&L', 'P&L %', 'Day Chg', 'Day %'].map(col => (
                  <th key={col} className="px-4 py-3 text-left text-xs font-semibold text-gray-400 uppercase tracking-wider">
                    {col}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-800">
              {positions.map(pos => {
                const isExpanded = expandedRows.has(pos.symbol);
                return (
                  <>
                    <tr key={pos.symbol} className="hover:bg-gray-800/50 transition-colors cursor-pointer" onClick={() => setExpandedRows(prev => {
                      const next = new Set(prev);
                      if (isExpanded) next.delete(pos.symbol);
                      else next.add(pos.symbol);
                      return next;
                    })}>
                      <td className="px-4 py-3 text-center">
                        {isExpanded ? <ChevronUp className="w-5 h-5 text-gray-400 mx-auto" /> : <ChevronDown className="w-5 h-5 text-gray-400 mx-auto" />}
                      </td>
                      <td className="px-4 py-3">
                        <span className="font-mono font-medium text-white">{pos.symbol}</span>
                      </td>
                      <td className="px-4 py-3 text-sm text-gray-300">{pos.sector}</td>
                      <td className="px-4 py-3 text-gray-300 font-mono">{pos.quantity.toLocaleString()}</td>
                      <td className="px-4 py-3 text-gray-300 font-mono">₹{pos.avg_price.toLocaleString()}</td>
                      <td className="px-4 py-3 text-white font-mono">₹{pos.current_price.toLocaleString()}</td>
                      <td className="px-4 py-3 text-white font-mono">₹{(pos.value / 1e5).toFixed(1)}L</td>
                      <td className="px-4 py-3">
                        <div className="h-2 bg-gray-700 rounded overflow-hidden w-24">
                          <div
                            className="h-full bg-blue-500"
                            style={{ width: `${pos.weight * 100}%` }}
                          />
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <span className={`font-mono font-medium ${pos.pnl >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                          {pos.pnl >= 0 ? '+' : ''}₹{pos.pnl.toLocaleString()}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        <span className={`font-mono font-medium ${pos.pnl_pct >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                          {pos.pnl_pct >= 0 ? '+' : ''}{pos.pnl_pct.toFixed(2)}%
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        <span className={`font-mono font-medium ${pos.day_change >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                          {pos.day_change >= 0 ? '+' : ''}₹{pos.day_change.toLocaleString()}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        <span className={`font-mono font-medium ${pos.day_change_pct >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                          {pos.day_change_pct >= 0 ? '+' : ''}{pos.day_change_pct.toFixed(2)}%
                        </span>
                      </td>
                    </tr>
                    {isExpanded && (
                      <tr className="bg-gray-800/50">
                        <td colSpan={12} className="px-6 py-4">
                          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
                            <div className="p-3 rounded-lg bg-gray-900/50 border border-gray-700">
                              <p className="text-xs text-gray-500">Unrealized P&L</p>
                              <p className={`font-mono text-lg ${pos.pnl >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                                ₹{pos.pnl.toLocaleString()}
                              </p>
                            </div>
                            <div className="p-3 rounded-lg bg-gray-900/50 border border-gray-700">
                              <p className="text-xs text-gray-500">Day Change</p>
                              <p className={`font-mono text-lg ${pos.day_change >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                                ₹{pos.day_change.toLocaleString()}
                              </p>
                            </div>
                            <div className="p-3 rounded-lg bg-gray-900/50 border border-gray-700">
                              <p className="text-xs text-gray-500">Position Value</p>
                              <p className="font-mono text-lg text-white">₹{(pos.value / 1e5).toFixed(1)}L</p>
                            </div>
                            <div className="p-3 rounded-lg bg-gray-900/50 border border-gray-700">
                              <p className="text-xs text-gray-500">Portfolio Weight</p>
                              <p className="font-mono text-lg text-white">{(pos.weight * 100).toFixed(2)}%</p>
                            </div>
                          </div>
                        </td>
                      </tr>
                    )}
                  </>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Risk Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-5 rounded-xl bg-gray-900/50 border border-gray-800">
          <div className="flex items-center gap-3">
            <Shield className="w-8 h-8 text-blue-400" />
            <div>
              <p className="text-sm text-gray-400">Max Drawdown</p>
              <p className="text-xl font-bold text-red-400">-8.4%</p>
            </div>
          </div>
        </div>
        <div className="p-5 rounded-xl bg-gray-900/50 border border-gray-800">
          <div className="flex items-center gap-3">
            <Target className="w-8 h-8 text-green-400" />
            <div>
              <p className="text-sm text-gray-400">Sharpe Ratio</p>
              <p className="text-xl font-bold text-white">1.84</p>
            </div>
          </div>
        </div>
        <div className="p-5 rounded-xl bg-gray-900/50 border border-gray-800">
          <div className="flex items-center gap-3">
            <AlertTriangle className="w-8 h-8 text-yellow-400" />
            <div>
              <p className="text-sm text-gray-400">VaR (95%)</p>
              <p className="text-xl font-bold text-red-400">₹2.1L</p>
            </div>
          </div>
        </div>
        <div className="p-5 rounded-xl bg-gray-900/50 border border-gray-800">
          <div className="flex items-center gap-3">
            <BarChart3 className="w-8 h-8 text-purple-400" />
            <div>
              <p className="text-sm text-gray-400">Beta</p>
              <p className="text-xl font-bold text-white">0.92</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}