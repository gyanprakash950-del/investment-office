import { useEffect, useState } from 'react';
import {
  Brain,
  TrendingUp,
  Search,
  Download,
  RefreshCw,
  BarChart3,
  Zap,
  Shield,
  Target,
  ExternalLink,
} from 'lucide-react';
import { useStore } from '../store';

interface ResearchSignal {
  id: number;
  symbol: string;
  signal_type: 'buy' | 'sell' | 'hold';
  strength: number;
  confidence: number;
  agent_id: string;
  agent_name: string;
  agent_role: string;
  reasoning: string;
  created_at: string;
  status: 'pending' | 'approved' | 'rejected' | 'executed';
  price_target?: number;
  stop_loss?: number;
}

export function Research() {
  const { marketData, initialize, loading } = useStore();
  const [signals, setSignals] = useState<ResearchSignal[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [filterType, setFilterType] = useState<'all' | 'buy' | 'sell' | 'hold'>('all');
  const [filterAgent, setFilterAgent] = useState<string>('all');
  const [selectedSignal, setSelectedSignal] = useState<ResearchSignal | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    initialize();
    // Mock signals for demo
    const mockSignals: ResearchSignal[] = [
      {
        id: 1,
        symbol: 'RELIANCE',
        signal_type: 'buy',
        strength: 0.85,
        confidence: 0.92,
        agent_id: 'analyst_fundamental_001',
        agent_name: 'Deepika Nair',
        agent_role: 'analyst_fundamental',
        reasoning: 'Strong quarterly earnings beat, refining margins improving, Jio ARPU growth trajectory intact. Valuation attractive at current levels.',
        created_at: new Date(Date.now() - 2 * 60 * 60 * 1000).toISOString(),
        status: 'approved',
        price_target: 2850,
        stop_loss: 2450,
      },
      {
        id: 2,
        symbol: 'TCS',
        signal_type: 'buy',
        strength: 0.72,
        confidence: 0.78,
        agent_id: 'analyst_technical_001',
        agent_name: 'Karan Malhotra',
        agent_role: 'analyst_technical',
        reasoning: 'Bullish cup-and-handle pattern forming on weekly chart. RSI at 58 showing momentum without overbought. Volume confirming breakout.',
        created_at: new Date(Date.now() - 4 * 60 * 60 * 1000).toISOString(),
        status: 'pending',
        price_target: 3800,
        stop_loss: 3450,
      },
      {
        id: 3,
        symbol: 'HDFCBANK',
        signal_type: 'hold',
        strength: 0.45,
        confidence: 0.65,
        agent_id: 'analyst_macro_001',
        agent_name: 'Meera Joshi',
        agent_role: 'analyst_macro',
        reasoning: 'Interest rate cycle peaking, NIM compression risk. Wait for clarity on rate cuts before adding.',
        created_at: new Date(Date.now() - 6 * 60 * 60 * 1000).toISOString(),
        status: 'approved',
      },
      {
        id: 4,
        symbol: 'INFY',
        signal_type: 'sell',
        strength: 0.68,
        confidence: 0.71,
        agent_id: 'pm_equity_001',
        agent_name: 'Vikram Singh',
        agent_role: 'pm_equity',
        reasoning: 'Guidance cut, discretionary spending slowdown visible. Reducing position size by 30%.',
        created_at: new Date(Date.now() - 8 * 60 * 60 * 1000).toISOString(),
        status: 'executed',
        price_target: 1400,
        stop_loss: 1550,
      },
      {
        id: 5,
        symbol: 'ICICIBANK',
        signal_type: 'buy',
        strength: 0.79,
        confidence: 0.83,
        agent_id: 'analyst_fundamental_001',
        agent_name: 'Deepika Nair',
        agent_role: 'analyst_fundamental',
        reasoning: 'Best-in-class asset quality, loan growth accelerating, RoA expanding. Top pick in private banks.',
        created_at: new Date(Date.now() - 10 * 60 * 60 * 1000).toISOString(),
        status: 'approved',
        price_target: 1150,
        stop_loss: 980,
      },
    ];
    setSignals(mockSignals);
  }, [initialize]);

  const filteredSignals = signals.filter(signal => {
    const matchesSearch = signal.symbol.toLowerCase().includes(searchQuery.toLowerCase()) ||
      signal.agent_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      signal.reasoning.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesType = filterType === 'all' || signal.signal_type === filterType;
    const matchesAgent = filterAgent === 'all' || signal.agent_id === filterAgent;
    return matchesSearch && matchesType && matchesAgent;
  });

  const agents = [...new Set(signals.map(s => ({ id: s.agent_id, name: s.agent_name, role: s.agent_role })))];

  const getSignalColor = (type: string) => {
    switch (type) {
      case 'buy': return 'text-green-400 bg-green-500/10 border-green-500/20';
      case 'sell': return 'text-red-400 bg-red-500/10 border-red-500/20';
      case 'hold': return 'text-yellow-400 bg-yellow-500/10 border-yellow-500/20';
      default: return 'text-gray-400 bg-gray-500/10 border-gray-500/20';
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'approved': return 'text-green-400 bg-green-500/10';
      case 'pending': return 'text-yellow-400 bg-yellow-500/10';
      case 'rejected': return 'text-red-400 bg-red-500/10';
      case 'executed': return 'text-blue-400 bg-blue-500/10';
      default: return 'text-gray-400 bg-gray-500/10';
    }
  };

  const getRoleIcon = (role: string) => {
    switch (role) {
      case 'analyst_fundamental': return <Brain className="w-4 h-4" />;
      case 'analyst_technical': return <TrendingUp className="w-4 h-4" />;
      case 'analyst_macro': return <BarChart3 className="w-4 h-4" />;
      case 'pm_equity': return <Target className="w-4 h-4" />;
      case 'pm_fixed_income': return <Shield className="w-4 h-4" />;
      case 'pm_quant': return <Zap className="w-4 h-4" />;
      default: return <Brain className="w-4 h-4" />;
    }
  };

  if (loading && Object.keys(marketData).length === 0) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin spinner-lg" style={{ borderTopColor: 'var(--color-accent)' }} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Research Signals</h1>
          <p className="text-gray-400">AI-generated trading signals from analyst agents</p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => setRefreshing(true)}
            disabled={refreshing}
            className="px-4 py-2 rounded-lg bg-blue-500/20 text-blue-400 border border-blue-500/30 hover:bg-blue-500/30 transition-colors flex items-center gap-2 disabled:opacity-50"
          >
            <RefreshCw className={`w-5 h-5 ${refreshing ? 'animate-spin' : ''}`} />
            Refresh
          </button>
          <button className="px-4 py-2 rounded-lg bg-gray-800 border border-gray-700 text-gray-400 hover:text-white transition-colors flex items-center gap-2">
            <Download className="w-5 h-5" />
            Export
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-4 p-4 rounded-xl bg-gray-900/50 border border-gray-800">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-500" />
          <input
            type="text"
            placeholder="Search signals, symbols, reasoning..."
            value={searchQuery}
            onChange={e => setSearchQuery(e.target.value)}
            className="w-full pl-10 pr-4 py-2 rounded-lg bg-gray-800 border border-gray-700 text-white placeholder-gray-500 focus:border-blue-500 focus:outline-none"
          />
        </div>
        <select
          value={filterType}
          onChange={e => setFilterType(e.target.value as 'all' | 'buy' | 'sell' | 'hold')}
          className="px-4 py-2 rounded-lg bg-gray-800 border border-gray-700 text-white focus:border-blue-500 focus:outline-none min-w-[140px]"
        >
          <option value="all">All Types</option>
          <option value="buy">Buy</option>
          <option value="sell">Sell</option>
          <option value="hold">Hold</option>
        </select>
        <select
          value={filterAgent}
          onChange={e => setFilterAgent(e.target.value)}
          className="px-4 py-2 rounded-lg bg-gray-800 border border-gray-700 text-white focus:border-blue-500 focus:outline-none min-w-[180px]"
        >
          <option value="all">All Analysts</option>
          {agents.map(a => (
            <option key={a.id} value={a.id}>
              {a.name} ({a.role.replace('_', ' ')})
            </option>
          ))}
        </select>
        <span className="text-sm text-gray-400 self-center">
          {filteredSignals.length} / {signals.length} signals
        </span>
      </div>

      {/* Signals Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-4">
        {filteredSignals.map(signal => (
          <div
            key={signal.id}
            className="p-5 rounded-xl bg-gray-900/50 border border-gray-800 hover:border-gray-700 transition-all cursor-pointer"
            onClick={() => setSelectedSignal(signal)}
          >
            <div className="flex items-start justify-between mb-3">
              <div className="flex items-center gap-2">
                <span className={`px-3 py-1 rounded-full text-sm font-medium ${getSignalColor(signal.signal_type)}`}>
                  {signal.signal_type.toUpperCase()}
                </span>
                <span className={`px-2 py-1 rounded text-xs font-medium ${getStatusColor(signal.status)}`}>
                  {signal.status.toUpperCase()}
                </span>
              </div>
              <span className="text-xs text-gray-500">
                {new Date(signal.created_at).toLocaleString()}
              </span>
            </div>

            <div className="mb-3">
              <h3 className="text-xl font-bold text-white">{signal.symbol}</h3>
              <p className="text-sm text-gray-400 capitalize flex items-center gap-1">
                <span>{signal.agent_name} • {signal.agent_role.replace('_', ' ')}</span>
                {getRoleIcon(signal.agent_role)}
              </p>
            </div>

            <div className="grid grid-cols-2 gap-3 mb-3">
              <div className="p-3 rounded-lg bg-gray-800/50">
                <p className="text-xs text-gray-500">Strength</p>
                <div className="flex items-center gap-2">
                  <div className="flex-1 h-2 bg-gray-700 rounded overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-blue-500 to-green-500"
                      style={{ width: `${signal.strength * 100}%` }}
                    />
                  </div>
                  <span className="text-sm font-mono text-white">{Math.round(signal.strength * 100)}%</span>
                </div>
              </div>
              <div className="p-3 rounded-lg bg-gray-800/50">
                <p className="text-xs text-gray-500">Confidence</p>
                <div className="flex items-center gap-2">
                  <div className="flex-1 h-2 bg-gray-700 rounded overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-yellow-500 to-orange-500"
                      style={{ width: `${signal.confidence * 100}%` }}
                    />
                  </div>
                  <span className="text-sm font-mono text-white">{Math.round(signal.confidence * 100)}%</span>
                </div>
              </div>
            </div>

            <p className="text-sm text-gray-300 line-clamp-3 mb-3">{signal.reasoning}</p>

            {(signal.price_target || signal.stop_loss) && (
              <div className="flex items-center gap-4 pt-3 border-t border-gray-700">
                {signal.price_target && (
                  <div className="flex items-center gap-1.5 text-green-400">
                    <Target className="w-4 h-4" />
                    <span className="text-sm font-mono">Target: ₹{signal.price_target.toLocaleString()}</span>
                  </div>
                )}
                {signal.stop_loss && (
                  <div className="flex items-center gap-1.5 text-red-400">
                    <Shield className="w-4 h-4" />
                    <span className="text-sm font-mono">SL: ₹{signal.stop_loss.toLocaleString()}</span>
                  </div>
                )}
              </div>
            )}
          </div>
        ))}
        {filteredSignals.length === 0 && (
          <div className="col-span-full p-12 text-center text-gray-500">
            <Brain className="w-16 h-16 mx-auto mb-4 opacity-30" />
            <p>No signals match your filters</p>
          </div>
        )}
      </div>

      {/* Signal Detail Modal */}
      {selectedSignal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div className="absolute inset-0 bg-black/70" onClick={() => setSelectedSignal(null)} />
          <div className="relative w-full max-w-3xl max-h-[90vh] overflow-y-auto bg-gray-900 border border-gray-700 rounded-xl p-6">
            <div className="flex items-start justify-between mb-6">
              <div>
                <div className="flex items-center gap-3 mb-2">
                  <h2 className="text-2xl font-bold text-white">{selectedSignal.symbol}</h2>
                  <span className={`px-3 py-1 rounded-full text-sm font-medium ${getSignalColor(selectedSignal.signal_type)}`}>
                    {selectedSignal.signal_type.toUpperCase()}
                  </span>
                  <span className={`px-2 py-1 rounded text-xs font-medium ${getStatusColor(selectedSignal.status)}`}>
                    {selectedSignal.status.toUpperCase()}
                  </span>
                </div>
                <p className="text-gray-400 flex items-center gap-1">
                  <span>By {selectedSignal.agent_name} ({selectedSignal.agent_role.replace('_', ' ')})</span>
                  {getRoleIcon(selectedSignal.agent_role)}
                </p>
              </div>
              <button onClick={() => setSelectedSignal(null)} className="p-2 hover:bg-gray-800 rounded-lg transition-colors">
                <ExternalLink className="w-5 h-5 text-gray-400" />
              </button>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-6">
              <div className="p-4 rounded-lg bg-gray-800/50 border border-gray-700">
                <p className="text-sm text-gray-400">Strength</p>
                <p className="text-3xl font-bold text-white">{Math.round(selectedSignal.strength * 100)}%</p>
              </div>
              <div className="p-4 rounded-lg bg-gray-800/50 border border-gray-700">
                <p className="text-sm text-gray-400">Confidence</p>
                <p className="text-3xl font-bold text-white">{Math.round(selectedSignal.confidence * 100)}%</p>
              </div>
              {selectedSignal.price_target && (
                <div className="p-4 rounded-lg bg-gray-800/50 border border-gray-700">
                  <p className="text-sm text-gray-400">Price Target</p>
                  <p className="text-3xl font-bold text-green-400">₹{selectedSignal.price_target.toLocaleString()}</p>
                </div>
              )}
              {selectedSignal.stop_loss && (
                <div className="p-4 rounded-lg bg-gray-800/50 border border-gray-700">
                  <p className="text-sm text-gray-400">Stop Loss</p>
                  <p className="text-3xl font-bold text-red-400">₹{selectedSignal.stop_loss.toLocaleString()}</p>
                </div>
              )}
            </div>

            <div className="p-4 rounded-lg bg-gray-800/50 border border-gray-700">
              <h3 className="font-medium text-white mb-3">Reasoning</h3>
              <p className="text-gray-300 whitespace-pre-wrap">{selectedSignal.reasoning}</p>
            </div>

            <div className="flex items-center justify-end gap-3 mt-6 pt-4 border-t border-gray-700">
              <button className="px-4 py-2 rounded-lg bg-gray-800 border border-gray-700 text-gray-400 hover:text-white transition-colors">
                Dismiss
              </button>
              {selectedSignal.status === 'pending' && (
                <>
                  <button className="px-4 py-2 rounded-lg bg-red-500/20 text-red-400 border border-red-500/30 hover:bg-red-500/30 transition-colors">
                    Reject
                  </button>
                  <button className="px-4 py-2 rounded-lg bg-green-500/20 text-green-400 border border-green-500/30 hover:bg-green-500/30 transition-colors">
                    Approve
                  </button>
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}