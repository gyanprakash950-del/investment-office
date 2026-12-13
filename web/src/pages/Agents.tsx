import { useEffect, useState } from 'react';
import {
  Users,
  Building2,
  Target,
  Shield,
  Brain,
  TrendingUp,
  Zap,
  ChevronDown,
  ChevronUp,
  Search,
  XCircle,
  MoreVertical,
} from 'lucide-react';
import { useStore, Agent, HierarchyNode } from '../store';

interface AgentDetailModalProps {
  agent: Agent | null;
  onClose: () => void;
}

function AgentDetailModal({ agent, onClose }: AgentDetailModalProps) {
  if (!agent) return null;

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'working':
      case 'active':
        return 'text-green-400';
      case 'idle':
        return 'text-blue-400';
      case 'warning':
      case 'probation':
        return 'text-yellow-400';
      case 'offline':
      case 'error':
        return 'text-red-400';
      default:
        return 'text-gray-400';
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/70" onClick={onClose} />
      <div className="relative w-full max-w-2xl max-h-[90vh] overflow-y-auto bg-gray-900 border border-gray-700 rounded-xl p-6">
        <div className="flex items-start justify-between mb-6">
          <div>
            <h2 className="text-2xl font-bold text-white">{agent.name}</h2>
            <p className="text-gray-400 capitalize">{agent.role.replace('_', ' ')}</p>
          </div>
          <button onClick={onClose} className="p-2 hover:bg-gray-800 rounded-lg transition-colors">
            <XCircle className="w-5 h-5 text-gray-400" />
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-6">
          <div className="p-4 rounded-lg bg-gray-800/50 border border-gray-700">
            <p className="text-sm text-gray-400">Agent ID</p>
            <p className="font-mono text-white">{agent.agent_id}</p>
          </div>
          <div className="p-4 rounded-lg bg-gray-800/50 border border-gray-700">
            <p className="text-sm text-gray-400">Status</p>
            <div className="flex items-center gap-2">
              <span className={`w-2 h-2 rounded-full ${getStatusColor(agent.status).replace('text', 'bg')}`} />
              <span className={`font-medium ${getStatusColor(agent.status)} capitalize`}>{agent.status}</span>
            </div>
          </div>
          <div className="p-4 rounded-lg bg-gray-800/50 border border-gray-700">
            <p className="text-sm text-gray-400">Office</p>
            <p className="font-medium text-white">{agent.office || 'Unassigned'}</p>
          </div>
          <div className="p-4 rounded-lg bg-gray-800/50 border border-gray-700">
            <p className="text-sm text-gray-400">Desk</p>
            <p className="font-mono text-white">{agent.desk || 'Unassigned'}</p>
          </div>
          <div className="p-4 rounded-lg bg-gray-800/50 border border-gray-700">
            <p className="text-sm text-gray-400">Voting Weight</p>
            <p className="font-bold text-white">{agent.voting_weight}x</p>
          </div>
          <div className="p-4 rounded-lg bg-gray-800/50 border border-gray-700">
            <p className="text-sm text-gray-400">Veto Power</p>
            <p className="font-medium text-white">{agent.veto_power ? 'Yes' : 'No'}</p>
          </div>
          <div className="p-4 rounded-lg bg-gray-800/50 border border-gray-700">
            <p className="text-sm text-gray-400">Performance Score</p>
            <p className="font-bold text-white">{agent.performance_score.toFixed(1)}%</p>
          </div>
          <div className="p-4 rounded-lg bg-gray-800/50 border border-gray-700">
            <p className="text-sm text-gray-400">Level</p>
            <p className="font-medium text-white">{agent.level}</p>
          </div>
        </div>

        <div className="p-4 rounded-lg bg-gray-800/50 border border-gray-700">
          <h3 className="font-medium text-white mb-3">Personality Traits</h3>
          <div className="flex flex-wrap gap-2">
            {agent.personality_traits.map((trait, idx) => (
              <span key={idx} className="px-3 py-1 rounded-full bg-blue-500/10 text-blue-400 text-sm border border-blue-500/20">
                {trait}
              </span>
            ))}
          </div>
        </div>

        {agent.current_task && (
          <div className="mt-4 p-4 rounded-lg bg-gray-800/50 border border-gray-700">
            <h3 className="font-medium text-white mb-2">Current Task</h3>
            <p className="text-gray-300">{agent.current_task}</p>
          </div>
        )}
      </div>
    </div>
  );
}

export function Agents() {
  const { agents, hierarchy, officeLayout, initialize, loading } = useStore();
  const [selectedAgent, setSelectedAgent] = useState<Agent | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [filterRole, setFilterRole] = useState<string>('all');
  const [viewMode, setViewMode] = useState<'grid' | 'hierarchy' | 'layout'>('grid');
  const [expandedNodes, setExpandedNodes] = useState<Set<number>>(new Set());

  useEffect(() => {
    initialize();
  }, [initialize]);

  const filteredAgents = agents.filter(agent => {
    const matchesSearch = agent.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      agent.agent_id.toLowerCase().includes(searchQuery.toLowerCase()) ||
      agent.role.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesRole = filterRole === 'all' || agent.role === filterRole;
    return matchesSearch && matchesRole;
  });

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

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'working':
      case 'active': return 'bg-green-500';
      case 'idle': return 'bg-blue-500';
      case 'warning':
      case 'probation': return 'bg-yellow-500';
      case 'offline':
      case 'error': return 'bg-red-500';
      default: return 'bg-gray-500';
    }
  };

  const renderHierarchyNode = (node: HierarchyNode, depth: number = 0) => {
    const isExpanded = expandedNodes.has(node.id);
    const hasChildren = node.subordinates.length > 0;

    return (
      <div key={node.id} className={depth > 0 ? 'ml-8 border-l-2 border-gray-700 pl-4' : ''}>
        <div className="flex items-center gap-3 p-3 rounded-lg bg-gray-800/50 border border-gray-700">
          {hasChildren && (
            <button
              onClick={() => setExpandedNodes(prev => {
                const next = new Set(prev);
                if (isExpanded) next.delete(node.id);
                else next.add(node.id);
                return next;
              })}
              className="p-1 hover:bg-gray-700 rounded transition-colors"
            >
              {isExpanded ? <ChevronUp className="w-5 h-5 text-gray-400" /> : <ChevronDown className="w-5 h-5 text-gray-400" />}
            </button>
          )}
          {!hasChildren && <div className="w-7" />}

          <div className={`p-2 rounded-lg ${getRoleColor(node.role)}`}>
            {getRoleIcon(node.role)}
          </div>
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2">
              <span className="font-medium text-white truncate">{node.name}</span>
              <span className={`px-2 py-0.5 rounded text-xs font-medium ${getRoleColor(node.role)}`}>
                {node.role}
              </span>
              <span className={`w-2 h-2 rounded-full ${getStatusColor(node.status)}`} />
            </div>
            <div className="flex items-center gap-4 text-xs text-gray-400 mt-1">
              <span>Vote: {node.voting_weight}x</span>
              {node.veto_power && <span className="text-purple-400">VETO</span>}
              <span>Perf: {node.performance_score.toFixed(1)}%</span>
            </div>
          </div>
          <button
            onClick={() => setSelectedAgent(agents.find(a => a.id === node.id) || null)}
            className="p-2 hover:bg-gray-700 rounded transition-colors"
          >
            <MoreVertical className="w-5 h-5 text-gray-400" />
          </button>
        </div>

        {isExpanded && hasChildren && (
          <div>
            {node.subordinates.map(child => renderHierarchyNode(child, depth + 1))}
          </div>
        )}
      </div>
    );
  };

  const renderOfficeLayout = () => {
    return (
      <div className="space-y-6">
        {Object.entries(officeLayout).map(([officeName, office]) => (
          <div key={officeName} className="p-4 rounded-xl bg-gray-900/50 border border-gray-800">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-3">
                <Building2 className="w-8 h-8 text-blue-400" />
                <div>
                  <h3 className="font-semibold text-white">{officeName}</h3>
                  <p className="text-sm text-gray-400">Floor {office.floor} • Capacity: {office.capacity}</p>
                </div>
              </div>
              <span className="px-3 py-1 rounded-full bg-gray-800 text-gray-400 text-sm">
                {office.desks.filter(d => d.is_occupied).length} / {office.desks.length} occupied
              </span>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
              {office.desks.map((desk) => (
                <div
                  key={desk.desk_number}
                  className={`p-4 rounded-lg border-2 transition-colors ${
                    desk.is_occupied
                      ? 'border-green-500/30 bg-green-500/5'
                      : 'border-gray-700 bg-gray-800/50'
                  }`}
                >
                  <div className="flex items-center justify-between mb-2">
                    <span className="font-mono text-sm text-gray-400">{desk.desk_number}</span>
                    <span className={`w-2 h-2 rounded-full ${desk.is_occupied ? 'bg-green-500' : 'bg-gray-600'}`} />
                  </div>
                  {desk.agent && (
                    <div className="space-y-1">
                      <p className="font-medium text-white text-sm">{desk.agent.name}</p>
                      <p className="text-xs text-gray-400 capitalize">{desk.agent.role.replace('_', ' ')}</p>
                      <span className={`inline-block px-2 py-0.5 rounded text-xs ${
                        desk.agent.status === 'idle' ? 'bg-blue-500/20 text-blue-400' :
                        desk.agent.status === 'working' ? 'bg-green-500/20 text-green-400' :
                        'bg-gray-500/20 text-gray-400'
                      }`}>
                        {desk.agent.status}
                      </span>
                    </div>
                  )}
                  {!desk.agent && (
                    <p className="text-sm text-gray-500">Empty</p>
                  )}
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    );
  };

  if (loading && agents.length === 0) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin spinner-lg" style={{ borderTopColor: 'var(--color-accent)' }} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header & Controls */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Agents</h1>
          <p className="text-gray-400">Manage and monitor all investment office agents</p>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-500" />
            <input
              type="text"
              placeholder="Search agents..."
              value={searchQuery}
              onChange={e => setSearchQuery(e.target.value)}
              className="pl-10 pr-4 py-2 rounded-lg bg-gray-800 border border-gray-700 text-white placeholder-gray-500 focus:border-blue-500 focus:outline-none w-64"
            />
          </div>
          <select
            value={filterRole}
            onChange={e => setFilterRole(e.target.value)}
            className="px-4 py-2 rounded-lg bg-gray-800 border border-gray-700 text-white focus:border-blue-500 focus:outline-none"
          >
            <option value="all">All Roles</option>
            <option value="ceo">CEO</option>
            <option value="cio">CIO</option>
            <option value="cro">CRO</option>
            <option value="cco">CCO</option>
            <option value="pm_equity">PM Equity</option>
            <option value="pm_fixed_income">PM Fixed Income</option>
            <option value="pm_quant">PM Quant</option>
            <option value="analyst_fundamental">Analyst Fundamental</option>
            <option value="analyst_technical">Analyst Technical</option>
            <option value="analyst_macro">Analyst Macro</option>
            <option value="trader_execution">Trader Execution</option>
            <option value="risk_analyst">Risk Analyst</option>
            <option value="compliance_officer">Compliance Officer</option>
          </select>
          <div className="flex rounded-lg bg-gray-800 border border-gray-700">
            {(['grid', 'hierarchy', 'layout'] as const).map(mode => (
              <button
                key={mode}
                onClick={() => setViewMode(mode)}
                className={`px-4 py-2 rounded-lg transition-colors flex items-center gap-2 ${
                  viewMode === mode
                    ? 'bg-blue-500/20 text-blue-400 border-r border-blue-500/30'
                    : 'text-gray-400 hover:text-white'
                }`}
              >
                {mode === 'grid' && <Users className="w-4 h-4" />}
                {mode === 'hierarchy' && <Target className="w-4 h-4" />}
                {mode === 'layout' && <Building2 className="w-4 h-4" />}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Content */}
      {viewMode === 'grid' && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {filteredAgents.map(agent => (
            <div
              key={agent.id}
              className="p-4 rounded-xl bg-gray-900/50 border border-gray-800 hover:border-gray-700 transition-colors cursor-pointer"
              onClick={() => setSelectedAgent(agent)}
            >
              <div className="flex items-start justify-between mb-3">
                <div className="flex items-center gap-3">
                  <div className={`p-2 rounded-lg ${getRoleColor(agent.role)}`}>
                    {getRoleIcon(agent.role)}
                  </div>
                  <div>
                    <h3 className="font-semibold text-white">{agent.name}</h3>
                    <p className="text-sm text-gray-400 capitalize">{agent.role.replace('_', ' ')}</p>
                  </div>
                </div>
                <div className={`w-2 h-2 rounded-full ${getStatusColor(agent.status)}`} />
              </div>

              <div className="grid grid-cols-3 gap-3 mb-3">
                <div className="text-center p-2 rounded bg-gray-800/50">
                  <p className="text-2xl font-bold text-white">{agent.performance_score.toFixed(1)}%</p>
                  <p className="text-xs text-gray-400">Performance</p>
                </div>
                <div className="text-center p-2 rounded bg-gray-800/50">
                  <p className="text-2xl font-bold text-white">{agent.voting_weight}x</p>
                  <p className="text-xs text-gray-400">Vote Weight</p>
                </div>
                <div className="text-center p-2 rounded bg-gray-800/50">
                  <p className="text-2xl font-bold text-white">{agent.office || 'N/A'}</p>
                  <p className="text-xs text-gray-400">Office</p>
                </div>
              </div>

              <div className="flex items-center justify-between pt-3 border-t border-gray-700">
                <div className="flex items-center gap-2">
                  {agent.veto_power && (
                    <span className="px-2 py-0.5 rounded text-xs bg-purple-500/20 text-purple-400 font-medium">
                      VETO
                    </span>
                  )}
                  <span className="text-xs text-gray-400">Level {agent.level}</span>
                </div>
                <span className="text-xs text-gray-500">{agent.desk || 'No desk'}</span>
              </div>
            </div>
          ))}
          {filteredAgents.length === 0 && (
            <div className="col-span-full p-12 text-center text-gray-500">
              <Users className="w-16 h-16 mx-auto mb-4 opacity-30" />
              <p>No agents match your filters</p>
            </div>
          )}
        </div>
      )}

      {viewMode === 'hierarchy' && (
        <div className="p-4 rounded-xl bg-gray-900/50 border border-gray-800">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="font-semibold text-white">Agent Hierarchy</h2>
            <span className="text-sm text-gray-400">
              {agents.filter(a => a.reports_to_id === null).length} root agents
            </span>
          </div>
          {hierarchy.map(node => renderHierarchyNode(node))}
        </div>
      )}

      {viewMode === 'layout' && (
        <div>
          {renderOfficeLayout()}
        </div>
      )}

      {/* Agent Detail Modal */}
      <AgentDetailModal agent={selectedAgent} onClose={() => setSelectedAgent(null)} />
    </div>
  );
}