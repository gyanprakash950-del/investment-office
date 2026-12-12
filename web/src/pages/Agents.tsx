import { useStore } from '../store'
import {
  Brain,
  Shield,
  TrendingUp,
  Vote,
  Gavel,
  Crown,
  Activity,
  Clock,
  XCircle,
  MessageSquare,
  Trophy,
  RefreshCw
} from 'lucide-react'
import './Agents.css'

export function Agents() {
  const { agents, connected } = useStore()

  const agentGroups = getAgentGroups()
  const deliberationLog = getDeliberationLog()

  return (
    <div className="agents-page">
      <div className="page-header">
        <div className="header-content">
          <h1>Agent Office</h1>
          <p>Real-time view of the investment firm hierarchy and decision-making</p>
        </div>
        <div className="header-status">
          <div className={`connection-status ${connected ? 'connected' : 'disconnected'}`}>
            <span className="status-dot" />
            <span>{connected ? 'Live Feed' : 'Offline'}</span>
          </div>
          <button className="btn secondary" onClick={() => window.location.reload()}>
            <RefreshCw size={18} />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      <div className="agents-grid">
        <div className="office-layout">
          {agentGroups.map((group) => (
            <OfficeSection key={group.id} group={group} agents={agents} />
          ))}
        </div>

        <div className="side-panel">
          <DeliberationPanel deliberationLog={deliberationLog} />
          <VotingPanel />
          <AgentMetrics agents={agents} />
        </div>
      </div>

      <div className="activity-feed-section">
        <ActivityFeed />
      </div>
    </div>
  )
}

function OfficeSection({ group, agents }: { group: any; agents: any[] }) {
  const groupAgents = agents.filter(a => group.agentIds.includes(a.agent_id))

  return (
    <div className="office-section">
      <div className="office-header">
        <div className="office-info">
          <div className="office-icon" style={{ background: group.color }}>
            <group.icon size={24} />
          </div>
          <div>
            <h3>{group.name}</h3>
            <span className="office-room">{group.room}</span>
          </div>
        </div>
        <div className="office-stats">
          <span className="agent-count">{groupAgents.length} Agents</span>
          <div className="office-status">
            {groupAgents.map(a => (
              <span
                key={a.agent_id}
                className={`status-indicator ${a.status}`}
                title={`${a.name}: ${a.status}`}
              />
            ))}
          </div>
        </div>
      </div>

      <div className="desks-grid">
        {groupAgents.map((agent) => (
          <DeskCard key={agent.agent_id} agent={agent} groupColor={group.color} />
        ))}
      </div>
    </div>
  )
}

function DeskCard({ agent, groupColor }: { agent: any; groupColor: string }) {
  type Status = 'active' | 'thinking' | 'voting' | 'idle' | 'offline'
  const statusConfig: Record<Status, { label: string; icon: React.ReactNode; color: string }> = {
    active: { label: 'Active', icon: <Activity size={12} />, color: 'var(--color-success)' },
    thinking: { label: 'Analyzing', icon: <Brain size={12} />, color: 'var(--color-info)' },
    voting: { label: 'Voting', icon: <Vote size={12} />, color: 'var(--color-accent)' },
    idle: { label: 'Idle', icon: <Clock size={12} />, color: 'var(--color-warning)' },
    offline: { label: 'Offline', icon: <XCircle size={12} />, color: 'var(--color-text-dim)' },
  }

  const config = statusConfig[agent.status as Status] || statusConfig.idle

  return (
    <div className="desk-card" style={{ borderColor: groupColor }}>
      <div className="desk-header">
        <div className="desk-number">Desk {agent.desk}</div>
        <div className="desk-status" style={{ background: `${config.color}20`, color: config.color }}>
          {config.icon}
          <span>{config.label}</span>
        </div>
      </div>

      <div className="agent-profile">
        <div className="agent-avatar" style={{ background: `${groupColor}20`, color: groupColor }}>
          {agent.name.split(' ').map((n: string) => n[0]).join('')}
        </div>
        <div className="agent-info">
          <h4>{agent.name}</h4>
          <div className="agent-role-row">
            <span className="agent-role">{agent.role}</span>
            {agent.veto_power && <span className="veto-badge" title="Veto Power"><Gavel size={10} /></span>}
            {agent.voting_weight >= 2.5 && <span className="weight-badge" title={`Weight: ${agent.voting_weight}`}><Crown size={10} /></span>}
          </div>
        </div>
      </div>

      <div className="agent-metrics">
        <div className="metric">
          <span className="metric-label">Weight</span>
          <span className="metric-value">{agent.voting_weight}x</span>
        </div>
        <div className="metric">
          <span className="metric-label">Score</span>
          <span className="metric-value">{agent.performance_score}%</span>
        </div>
      </div>

      <div className="current-task">
        <span className="task-label">Current Task:</span>
        <span className="task-value">{agent.current_task || 'Awaiting assignment'}</span>
      </div>

      <div className="agent-traits">
        {agent.personality_traits.slice(0, 3).map((trait: string, i: number) => (
          <span key={i} className="trait-tag">{trait}</span>
        ))}
      </div>

      <div className="last-activity">
        <Clock size={12} />
        <span>Last active: {formatRelativeTime(agent.last_activity)}</span>
      </div>
    </div>
  )
}

function DeliberationPanel({ deliberationLog }: { deliberationLog: any[] }) {
  return (
    <div className="panel-card">
      <div className="panel-header">
        <h3>
          <MessageSquare size={18} />
          Deliberation Log
        </h3>
      </div>
      <div className="deliberation-list">
        {deliberationLog.map((entry, i) => (
          <div key={i} className="deliberation-entry">
            <div className="deliberation-meta">
              <span className="deliberation-agent" style={{ color: entry.color }}>
                {entry.agent}
              </span>
              <span className="deliberation-time">{entry.time}</span>
            </div>
            <div className="deliberation-content">
              <span className="deliberation-type">{entry.type}</span>
              <span className="deliberation-message">{entry.message}</span>
            </div>
            <div className="deliberation-votes">
              {entry.votes.map((vote: { agent: string; value: string; type: string }, vi: number) => (
                <span key={vi} className={`vote-tag ${vote.type}`}>
                  {vote.agent}: {vote.value}
                </span>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

function VotingPanel() {
  const activeVotes = getActiveVotes()

  return (
    <div className="panel-card">
      <div className="panel-header">
        <h3>
          <Vote size={18} />
          Active Votes
        </h3>
      </div>
      <div className="voting-list">
        {activeVotes.map((vote, i) => (
          <div key={i} className="voting-entry">
            <div className="voting-question">{vote.question}</div>
            <div className="voting-progress">
              <div className="progress-bar">
                <div
                  className="progress-fill yes"
                  style={{ width: `${vote.yesPct}%` }}
                />
                <div
                  className="progress-fill no"
                  style={{ width: `${vote.noPct}%`, left: `${vote.yesPct}%` }}
                />
                <div
                  className="progress-fill abstain"
                  style={{ width: `${vote.abstainPct}%`, left: `${vote.yesPct + vote.noPct}%` }}
                />
              </div>
              <div className="progress-labels">
                <span className="yes">{vote.yesPct}% Yes</span>
                <span className="no">{vote.noPct}% No</span>
                <span className="abstain">{vote.abstainPct}% Abstain</span>
              </div>
            </div>
            <div className="voting-participants">
              {vote.participants.map((p: { name: string; vote: string }, pi: number) => (
                <span
                  key={pi}
                  className={`participant ${p.vote}`}
                  title={`${p.name}: ${p.vote}`}
                >
                  {p.name.charAt(0)}
                </span>
              ))}
            </div>
            <div className="voting-timer">
              <Clock size={12} />
              <span>{vote.timeRemaining}</span>
            </div>
          </div>
        ))}
        {activeVotes.length === 0 && (
          <div className="empty-votes">No active votes</div>
        )}
      </div>
    </div>
  )
}

function AgentMetrics({ agents }: { agents: any[] }) {
  const topPerformers = agents
    .filter(a => a.status !== 'offline')
    .sort((a, b) => b.performance_score - a.performance_score)
    .slice(0, 5)

  return (
    <div className="panel-card">
      <div className="panel-header">
        <h3>
          <Trophy size={18} />
          Performance Leaderboard
        </h3>
      </div>
      <div className="leaderboard">
        {topPerformers.map((agent, i) => (
          <div key={agent.agent_id} className="leaderboard-entry">
            <span className="rank">{i + 1}</span>
            <div className="agent-mini">
              <div className="agent-mini-avatar" style={{ background: `var(--color-accent-bg)`, color: 'var(--color-accent)' }}>
                {agent.name.charAt(0)}
              </div>
              <div>
                <span className="agent-mini-name">{agent.name}</span>
                <span className="agent-mini-role">{agent.role}</span>
              </div>
            </div>
            <div className="score-badge">{agent.performance_score}%</div>
          </div>
        ))}
      </div>
    </div>
  )
}

function ActivityFeed() {
  const activities = getRecentActivities()

  return (
    <div className="activity-feed-card">
      <div className="panel-header">
        <h3>
          <Activity size={18} />
          Live Activity Feed
        </h3>
      </div>
      <div className="activity-list">
        {activities.map((activity, i) => (
          <div key={i} className={`activity-item ${activity.type}`}>
            <div className="activity-time">{activity.time}</div>
            <div className="activity-content">
              <span className="activity-agent" style={{ color: activity.color }}>{activity.agent}</span>
              <span className="activity-action">{activity.action}</span>
              <span className="activity-details">{activity.details}</span>
            </div>
            <div className="activity-indicator" style={{ background: activity.color }} />
          </div>
        ))}
      </div>
    </div>
  )
}

function getAgentGroups() {
  return [
    {
      id: 'executive',
      name: 'Executive Suite',
      room: 'Corner Office - 10th Floor',
      icon: Crown,
      color: '#fbbf24',
      agentIds: ['ceo', 'cfo'],
    },
    {
      id: 'risk_compliance',
      name: 'Risk & Compliance',
      room: 'Control Room - 9th Floor',
      icon: Shield,
      color: '#ef4444',
      agentIds: ['risk_officer', 'compliance_officer'],
    },
    {
      id: 'research',
      name: 'Research Division',
      room: 'Analyst Floor - 8th Floor',
      icon: Brain,
      color: '#3b82f6',
      agentIds: ['head_of_research', 'fundamental_analyst', 'technical_analyst', 'macro_analyst'],
    },
    {
      id: 'trading',
      name: 'Trading Desk',
      room: 'Trading Floor - 7th Floor',
      icon: TrendingUp,
      color: '#00d4aa',
      agentIds: ['head_of_trading', 'execution_trader', 'portfolio_manager'],
    },
  ]
}

function getDeliberationLog() {
  return [
    { agent: 'Risk Officer', color: '#ef4444', time: '09:42', type: '⚠ VETO', message: 'Position size exceeds 10% limit for RELIANCE', votes: [{ agent: 'CEO', value: 'Overruled' }, { agent: 'CFO', value: 'Support' }] },
    { agent: 'Head of Research', color: '#3b82f6', time: '09:38', type: '📊 ANALYSIS', message: 'Sector rotation signal detected: IT → Financials', votes: [{ agent: 'Fundamental', value: 'Agree' }, { agent: 'Technical', value: 'Confirm' }] },
    { agent: 'Technical Analyst', color: '#3b82f6', time: '09:35', type: '📈 SIGNAL', message: 'NIFTY 50 breaking resistance at 22,400', votes: [{ agent: 'Macro', value: 'Watch' }] },
    { agent: 'Execution Trader', color: '#00d4aa', time: '09:30', type: '⚡ EXECUTION', message: 'TWAP slice 3/10 filled for HDFCBANK BUY 50,000', votes: [] },
    { agent: 'Compliance Officer', color: '#ef4444', time: '09:28', type: '✅ CLEAR', message: 'Pre-trade checks passed for all pending orders', votes: [] },
    { agent: 'CEO', color: '#fbbf24', time: '09:15', type: '🎯 DIRECTIVE', message: 'Market open - initiate morning research cycle', votes: [{ agent: 'All', value: 'Acknowledged' }] },
  ]
}

function getActiveVotes() {
  return [
    {
      question: 'Increase RELIANCE position to 8% portfolio weight?',
      yesPct: 55,
      noPct: 30,
      abstainPct: 15,
      participants: [
        { name: 'CEO', vote: 'yes' },
        { name: 'CFO', vote: 'yes' },
        { name: 'Risk', vote: 'no' },
        { name: 'Compliance', vote: 'abstain' },
        { name: 'Research Head', vote: 'yes' },
        { name: 'Fundamental', vote: 'yes' },
        { name: 'Technical', vote: 'no' },
        { name: 'Macro', vote: 'abstain' },
        { name: 'Head Trading', vote: 'yes' },
        { name: 'Execution', vote: 'yes' },
        { name: 'Portfolio Mgr', vote: 'no' },
      ],
      timeRemaining: '2m 34s',
    },
    {
      question: 'Approve new sector rotation strategy: Financials overweight?',
      yesPct: 70,
      noPct: 20,
      abstainPct: 10,
      participants: [
        { name: 'CEO', vote: 'yes' },
        { name: 'CFO', vote: 'yes' },
        { name: 'Risk', vote: 'yes' },
        { name: 'Compliance', vote: 'yes' },
        { name: 'Research Head', vote: 'yes' },
        { name: 'Fundamental', vote: 'yes' },
        { name: 'Technical', vote: 'no' },
        { name: 'Macro', vote: 'abstain' },
        { name: 'Head Trading', vote: 'yes' },
        { name: 'Execution', vote: 'yes' },
        { name: 'Portfolio Mgr', vote: 'yes' },
      ],
      timeRemaining: '5m 12s',
    },
  ]
}

function getRecentActivities() {
  return [
    { agent: 'Risk Officer', color: '#ef4444', time: '09:42:15', type: 'veto', action: 'VETOED', details: 'RELIANCE position increase - exceeds concentration limit' },
    { agent: 'CEO', color: '#fbbf24', time: '09:42:10', type: 'decision', action: 'OVERRULED', details: 'Risk veto overruled with 2.5x voting weight' },
    { agent: 'Execution Trader', color: '#00d4aa', time: '09:41:33', type: 'execution', action: 'FILLED', details: 'TWAP slice 4/10 - HDFCBANK BUY 12,500 @ ₹1,567.40' },
    { agent: 'Technical Analyst', color: '#3b82f6', time: '09:40:22', type: 'analysis', action: 'SIGNAL', details: 'INFY bullish divergence on 15-min chart' },
    { agent: 'Head of Trading', color: '#00d4aa', time: '09:39:45', type: 'order', action: 'PLACED', details: 'VWAP order for TCS SELL 25,000 shares' },
    { agent: 'Fundamental Analyst', color: '#3b82f6', time: '09:38:12', type: 'research', action: 'REPORT', details: 'Q3 earnings preview: Banking sector positive' },
    { agent: 'Macro Analyst', color: '#3b82f6', time: '09:37:01', type: 'macro', action: 'ALERT', details: 'RBI policy meeting minutes released - dovish tone' },
    { agent: 'Compliance Officer', color: '#ef4444', time: '09:35:30', type: 'compliance', action: 'CLEARED', details: 'All pre-trade checks passed for morning session' },
    { agent: 'Portfolio Manager', color: '#00d4aa', time: '09:34:18', type: 'rebalance', action: 'REBALANCING', details: 'Sector drift detected - Financials +2.3% vs target' },
    { agent: 'CFO', color: '#fbbf24', time: '09:33:05', type: 'finance', action: 'APPROVED', details: 'Capital allocation for new positions authorized' },
  ]
}

function formatRelativeTime(timestamp: string): string {
  const date = new Date(timestamp)
  const now = new Date()
  const diff = now.getTime() - date.getTime()
  const seconds = Math.floor(diff / 1000)
  const minutes = Math.floor(seconds / 60)
  const hours = Math.floor(minutes / 60)

  if (seconds < 60) return `${seconds}s ago`
  if (minutes < 60) return `${minutes}m ago`
  return `${hours}h ago`
}