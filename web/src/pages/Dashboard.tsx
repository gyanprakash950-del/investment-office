import { useEffect } from 'react';
import {
  Users,
  TrendingUp,
  DollarSign,
  Activity,
  Brain,
  Shield,
  Zap,
  ArrowUpRight,
  ArrowDownLeft,
  Target,
  BarChart3,
} from 'lucide-react';
import { useStore, Agent } from '../store';

interface StatCardProps {
  title: string;
  value: string | number;
  change?: string;
  changeType?: 'positive' | 'negative' | 'neutral';
  icon: React.ReactNode;
  bgColor: string;
}

function StatCard({ title, value, change, changeType, icon, bgColor }: StatCardProps) {
  return (
    <div className="p-6 rounded-xl bg-gray-900/50 border border-gray-800 hover:border-gray-700 transition-colors">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm font-medium text-gray-400">{title}</p>
          <p className="mt-2 text-3xl font-bold text-white">{value}</p>
          {change && (
            <p className={`
              mt-1 text-sm flex items-center gap-1
              ${changeType === 'positive' ? 'text-green-400' : changeType === 'negative' ? 'text-red-400' : 'text-gray-400'}
            `}>
              {changeType === 'positive' && <ArrowUpRight className="w-4 h-4" />}
              {changeType === 'negative' && <ArrowDownLeft className="w-4 h-4" />}
              {change}
            </p>
          )}
        </div>
        <div className={`p-3 rounded-xl ${bgColor}`}>
          {icon}
        </div>
      </div>
    </div>
  );
}

function AgentStatusCard({ agent }: { agent: Agent }) {
  const getStatusColor = (status: string) => {
    switch (status) {
      case 'working':
      case 'active':
        return 'bg-green-500';
      case 'idle':
        return 'bg-blue-500';
      case 'warning':
      case 'probation':
        return 'bg-yellow-500';
      case 'offline':
      case 'error':
        return 'bg-red-500';
      default:
        return 'bg-gray-500';
    }
  };

  const getRoleIcon = (role: string) => {
    switch (role) {
      case 'ceo': return <Target className="w-4 h-4" />;
      case 'cio': return <Brain className="w-4 h-4" />;
      case 'cro': return <Shield className="w-4 h-4" />;
      case 'cco': return <Shield className="w-4 h-4" />;
      case 'pm_equity':
      case 'pm_fixed_income':
      case 'pm_quant':
        return <TrendingUp className="w-4 h-4" />;
      case 'analyst_fundamental':
      case 'analyst_technical':
      case 'analyst_macro':
        return <Brain className="w-4 h-4" />;
      case 'trader_execution':
        return <Zap className="w-4 h-4" />;
      case 'risk_analyst':
        return <Shield className="w-4 h-4" />;
      case 'compliance_officer':
        return <Shield className="w-4 h-4" />;
      default:
        return <Users className="w-4 h-4" />;
    }
  };

  const getRoleColor = (role: string) => {
    const colors: Record<string, string> = {
      ceo: 'bg-red-500/20 text-red-400 border-red-500/30',
      cio: 'bg-blue-500/20 text-blue-400 border-blue-500/30',
      cro: 'bg-red-500/20 text-red-400 border-red-500/30',
      cco: 'bg-purple-500/20 text-purple-400 border-purple-500/30',
      pm_equity: 'bg-purple-500/20 text-purple-400 border-purple-500/30',
      pm_fixed_income: 'bg-purple-500/20 text-purple-400 border-purple-500/30',
      pm_quant: 'bg-purple-500/20 text-purple-400 border-purple-500/30',
      analyst_fundamental: 'bg-blue-500/20 text-blue-400 border-blue-500/30',
      analyst_technical: 'bg-blue-500/20 text-blue-400 border-blue-500/30',
      analyst_macro: 'bg-blue-500/20 text-blue-400 border-blue-500/30',
      trader_execution: 'bg-orange-500/20 text-orange-400 border-orange-500/30',
      risk_analyst: 'bg-red-500/20 text-red-400 border-red-500/30',
      compliance_officer: 'bg-purple-500/20 text-purple-400 border-purple-500/30',
    };
    return colors[role] || 'bg-gray-500/20 text-gray-400 border-gray-500/30';
  };

  return (
    <div className="p-4 rounded-lg bg-gray-900/50 border border-gray-800">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <div className={`p-2 rounded-lg ${getRoleColor(agent.role)}`}>
            {getRoleIcon(agent.role)}
          </div>
          <div>
            <p className="font-medium text-white">{agent.name}</p>
            <p className="text-xs text-gray-400 capitalize">{agent.role.replace('_', ' ')}</p>
          </div>
        </div>
        <div className={`w-2 h-2 rounded-full ${getStatusColor(agent.status)}`} />
      </div>
      <div className="grid grid-cols-3 gap-4 text-center">
        <div>
          <p className="text-2xl font-bold text-white">{agent.performance_score.toFixed(1)}%</p>
          <p className="text-xs text-gray-400">Performance</p>
        </div>
        <div>
          <p className="text-2xl font-bold text-white">{agent.voting_weight}x</p>
          <p className="text-xs text-gray-400">Vote Weight</p>
        </div>
        <div>
          <p className="text-2xl font-bold text-white">{agent.office || 'N/A'}</p>
          <p className="text-xs text-gray-400">Office</p>
        </div>
      </div>
      {agent.current_task && (
        <div className="mt-3 p-2 rounded bg-gray-800/50">
          <p className="text-xs text-gray-500">Current Task</p>
          <p className="text-sm text-gray-300 truncate">{agent.current_task}</p>
        </div>
      )}
    </div>
  );
}

export function Dashboard() {
  const { agents, portfolio, marketData, deliberations, initialize, loading } = useStore();

  useEffect(() => {
    initialize();
    const interval = setInterval(initialize, 30000);
    return () => clearInterval(interval);
  }, [initialize]);

  if (loading && agents.length === 0) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin spinner-lg" style={{ borderTopColor: 'var(--color-accent-primary)' }} />
      </div>
    );
  }

  const activeAgents = agents.filter(a => a.is_active !== false).length;
  const totalVoteWeight = agents.reduce((sum, a) => sum + a.voting_weight, 0);
  const avgPerformance = agents.length > 0
    ? agents.reduce((sum, a) => sum + a.performance_score, 0) / agents.length
    : 0;

  return (
    <div className="space-y-6">
      {/* Stats Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Total Portfolio Value"
          value={portfolio ? `₹${(portfolio.total_value / 1e7).toFixed(2)} Cr` : '₹0'}
          change={portfolio ? `${portfolio.daily_pnl_pct >= 0 ? '+' : ''}${portfolio.daily_pnl_pct.toFixed(2)}%` : undefined}
          changeType={portfolio && portfolio.daily_pnl_pct >= 0 ? 'positive' : portfolio ? 'negative' : 'neutral'}
          icon={<DollarSign className="w-6 h-6" />}
          bgColor="bg-green-500/10"
        />
        <StatCard
          title="Active Agents"
          value={activeAgents}
          change={`of ${agents.length} total`}
          changeType="neutral"
          icon={<Users className="w-6 h-6" />}
          bgColor="bg-blue-500/10"
        />
        <StatCard
          title="Avg Performance"
          value={`${avgPerformance.toFixed(1)}%`}
          change={avgPerformance >= 50 ? 'Above threshold' : 'Below threshold'}
          changeType={avgPerformance >= 50 ? 'positive' : 'negative'}
          icon={<Activity className="w-6 h-6" />}
          bgColor="bg-purple-500/10"
        />
        <StatCard
          title="Total Vote Weight"
          value={totalVoteWeight.toFixed(1)}
          change={`${agents.filter(a => a.veto_power).length} veto powers`}
          changeType="neutral"
          icon={<Target className="w-6 h-6" />}
          bgColor="bg-orange-500/10"
        />
      </div>

      {/* Agent Grid & Market Data */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Agents */}
        <div className="lg:col-span-2 space-y-6">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-white">Agent Status</h2>
            <span className="text-sm text-gray-400">{activeAgents} / {agents.length} active</span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {agents.map(agent => (
              <AgentStatusCard key={agent.id} agent={agent} />
            ))}
          </div>
        </div>

        {/* Market Data */}
        <div className="space-y-6">
          <div>
            <h2 className="text-lg font-semibold text-white">Market Overview</h2>
          </div>
          <div className="space-y-3">
            {Object.entries(marketData).slice(0, 10).map(([symbol, data]) => (
              <div
                key={symbol}
                className="p-4 rounded-lg bg-gray-900/50 border border-gray-800 hover:border-gray-700 transition-colors"
              >
                <div className="flex items-center justify-between mb-2">
                  <span className="font-medium text-white">{symbol}</span>
                  <span className={`text-sm font-mono ${
                    data.change_pct >= 0 ? 'text-green-400' : 'text-red-400'
                  }`}>
                    {data.change_pct >= 0 ? '+' : ''}{data.change_pct.toFixed(2)}%
                  </span>
                </div>
                <div className="flex items-center justify-between text-sm">
                  <span className="text-white font-mono">₹{data.price.toFixed(2)}</span>
                  <span className="text-gray-400">Vol: {(data.volume / 1e5).toFixed(1)}L</span>
                </div>
              </div>
            ))}
            {Object.keys(marketData).length === 0 && (
              <div className="p-8 text-center text-gray-500">
                <BarChart3 className="w-12 h-12 mx-auto mb-2 opacity-30" />
                <p>No market data available</p>
                <p className="text-sm mt-1">Connect data providers in Settings</p>
              </div>
            )}
          </div>

          {/* Recent Deliberations */}
          <div>
            <h2 className="text-lg font-semibold text-white">Recent Deliberations</h2>
          </div>
          <div className="space-y-3">
            {deliberations.slice(0, 5).map(d => (
              <div
                key={d.id}
                className="p-4 rounded-lg bg-gray-900/50 border border-gray-800"
              >
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <p className="font-medium text-white">{d.topic}</p>
                    <p className="text-sm text-gray-400 mt-1">
                      Initiated by {d.initiator} • {d.participants.length} participants
                    </p>
                  </div>
                  <span className={`
                    px-2 py-1 rounded text-xs font-medium
                    ${d.status === 'approved' ? 'bg-green-500/20 text-green-400' :
                      d.status === 'rejected' ? 'bg-red-500/20 text-red-400' :
                      d.status === 'pending' ? 'bg-yellow-500/20 text-yellow-400' :
                      'bg-gray-500/20 text-gray-400'}
                  `}>
                    {d.status}
                  </span>
                </div>
              </div>
            ))}
            {deliberations.length === 0 && (
              <div className="p-8 text-center text-gray-500">
                <Brain className="w-12 h-12 mx-auto mb-2 opacity-30" />
                <p>No deliberations yet</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}