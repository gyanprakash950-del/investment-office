import { useMemo } from 'react'
import { useStore } from '../store'
import {
  DollarSign,
  TrendingUp,
  TrendingDown,
  Briefcase,
  Activity,
  AlertTriangle,
  Users,
  FileText,
  BarChart2,
  Loader2,
} from 'lucide-react'
import { XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, AreaChart, Area } from 'recharts'
import './Dashboard.css'

export function Dashboard() {
  const { portfolio, positions, agents, orders, marketData } = useStore()

  const stats = useMemo(() => {
    if (!portfolio) return null
    return [
      {
        label: 'Portfolio Value',
        value: `₹${formatNumber(portfolio.total_value)}`,
        change: portfolio.daily_pnl_pct,
        changeValue: portfolio.daily_pnl,
        icon: DollarSign,
        positive: portfolio.daily_pnl >= 0,
      },
      {
        label: 'Cash Balance',
        value: `₹${formatNumber(portfolio.cash_balance)}`,
        change: null,
        icon: Briefcase,
        positive: true,
      },
      {
        label: 'Invested Value',
        value: `₹${formatNumber(portfolio.invested_value)}`,
        change: null,
        icon: Activity,
        positive: true,
      },
      {
        label: 'Total P&L',
        value: `₹${formatNumber(portfolio.total_pnl)}`,
        change: portfolio.total_pnl_pct,
        icon: TrendingUp,
        positive: portfolio.total_pnl >= 0,
      },
    ]
  }, [portfolio])

  const topPositions = useMemo(() => {
    if (!positions.length) return []
    return [...positions]
      .sort((a, b) => Math.abs(b.unrealized_pnl) - Math.abs(a.unrealized_pnl))
      .slice(0, 5)
  }, [positions])

  const activeAgents = useMemo(() => {
    return agents.filter(a => a.status === 'active' || a.status === 'thinking' || a.status === 'voting').length
  }, [agents])

  const pendingOrders = useMemo(() => {
    return orders.filter(o => o.status === 'pending' || o.status === 'open').length
  }, [orders])

  if (!portfolio) {
    return (
      <div className="dashboard-loading">
        <Loader2 className="spin" size={40} />
        <p>Loading portfolio data...</p>
      </div>
    )
  }

  const portfolioHistory = generatePortfolioHistory()

  // stats is guaranteed non-null here since portfolio exists
  const statCards = stats as Array<{ label: string; value: string; change: number | null; changeValue: number; icon: React.ComponentType<{ size?: number }>; positive: boolean }>

  return (
    <div className="dashboard-page">
      <div className="stats-grid">
        {statCards.map((stat, i) => (
          <StatCard key={i} {...stat} />
        ))}
      </div>

      <div className="dashboard-grid">
        <div className="chart-panel">
          <div className="panel-header">
            <h2>Portfolio Performance</h2>
            <div className="chart-controls">
              <button className="control-btn active">1D</button>
              <button className="control-btn">1W</button>
              <button className="control-btn">1M</button>
              <button className="control-btn">3M</button>
              <button className="control-btn">1Y</button>
            </div>
          </div>
          <div className="chart-container">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={portfolioHistory} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="colorPortfolio" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="var(--color-success)" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="var(--color-success)" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border)" />
                <XAxis
                  dataKey="time"
                  tick={{ fill: 'var(--color-text-muted)', fontSize: 11 }}
                  axisLine={{ stroke: 'var(--color-border)' }}
                  tickLine={false}
                />
                <YAxis
                  tick={{ fill: 'var(--color-text-muted)', fontSize: 11 }}
                  axisLine={false}
                  tickLine={false}
                  tickFormatter={(value) => `₹${formatCompact(value)}`}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: 'var(--color-bg-card)',
                    border: '1px solid var(--color-border)',
                    borderRadius: 'var(--radius-md)',
                  }}
                  formatter={(value: number) => [`₹${formatNumber(value)}`, 'Portfolio']}
                />
                <Area
                  type="monotone"
                  dataKey="value"
                  stroke="var(--color-success)"
                  strokeWidth={2}
                  fillOpacity={1}
                  fill="url(#colorPortfolio)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="side-panels">
          <div className="panel-card">
            <div className="panel-header">
              <h3>Top Positions</h3>
              <span className="badge">{positions.length} holdings</span>
            </div>
            <div className="positions-list">
              {topPositions.length === 0 ? (
                <div className="empty-state">No positions</div>
              ) : (
                topPositions.map((pos) => (
                  <PositionRow key={pos.id} position={pos} />
                ))
              )}
            </div>
          </div>

          <div className="panel-card">
            <div className="panel-header">
              <h3>Market Overview</h3>
              <span className="badge">{Object.keys(marketData).length} symbols</span>
            </div>
            <div className="market-list">
              {Object.values(marketData).slice(0, 8).map((mkt) => (
                <MarketRow key={mkt.symbol} data={mkt} />
              ))}
            </div>
          </div>

          <div className="panel-card">
            <div className="panel-header">
              <h3>Agent Status</h3>
              <span className="badge">{activeAgents} active / {agents.length} total</span>
            </div>
            <div className="agents-summary">
              {getAgentGroups().map((group) => (
                <AgentGroupRow key={group.name} group={group} agents={agents} />
              ))}
            </div>
          </div>

          <div className="panel-card">
            <div className="panel-header">
              <h3>Recent Activity</h3>
              <span className="badge">{pendingOrders} pending</span>
            </div>
            <div className="activity-feed">
              {getRecentActivity(orders, agents).map((act, i) => (
                <ActivityItem key={i} {...act} />
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

function StatCard({ label, value, change, changeValue, icon: Icon, positive }: any) {
  return (
    <div className="stat-card">
      <div className="stat-header">
        <div className="stat-icon" style={{ color: positive ? 'var(--color-success)' : 'var(--color-danger)' }}>
          <Icon size={24} />
        </div>
        {change !== null && (
          <div className={`stat-change ${positive ? 'positive' : 'negative'}`}>
            {positive ? <TrendingUp size={14} /> : <TrendingDown size={14} />}
            {change >= 0 ? '+' : ''}{change.toFixed(2)}%
          </div>
        )}
      </div>
      <div className="stat-value">{value}</div>
      <div className="stat-label">{label}</div>
      {changeValue !== undefined && (
        <div className={`stat-detail ${positive ? 'positive' : 'negative'}`}>
          {positive ? '+' : ''}₹{formatNumber(Math.abs(changeValue))} today
        </div>
      )}
    </div>
  )
}

function PositionRow({ position }: { position: any }) {
  const pnlPositive = position.unrealized_pnl >= 0
  return (
    <div className="position-row">
      <div className="position-info">
        <span className="position-symbol">{position.symbol}</span>
        <span className="position-qty">{position.quantity} shares</span>
      </div>
      <div className="position-pnl">
        <span className={`pnl-value ${pnlPositive ? 'positive' : 'negative'}`}>
          {pnlPositive ? '+' : ''}₹{formatNumber(position.unrealized_pnl)}
        </span>
        <span className={`pnl-pct ${pnlPositive ? 'positive' : 'negative'}`}>
          ({pnlPositive ? '+' : ''}{position.unrealized_pnl_pct.toFixed(2)}%)
        </span>
      </div>
    </div>
  )
}

function MarketRow({ data }: { data: any }) {
  const positive = data.change_pct >= 0
  return (
    <div className="market-row">
      <div className="market-symbol">{data.symbol}</div>
      <div className="market-price">₹{data.price.toFixed(2)}</div>
      <div className={`market-change ${positive ? 'positive' : 'negative'}`}>
        {positive ? <TrendingUp size={12} /> : <TrendingDown size={12} />}
        {positive ? '+' : ''}{data.change_pct.toFixed(2)}%
      </div>
    </div>
  )
}

function AgentGroupRow({ group, agents }: { group: any, agents: any[] }) {
  const groupAgents = agents.filter(a => group.roles.includes(a.role))
  const activeCount = groupAgents.filter(a => a.status === 'active' || a.status === 'thinking' || a.status === 'voting').length

  return (
    <div className="agent-group-row">
      <div className="group-info">
        <div className="group-icon" style={{ background: `${group.color}20`, color: group.color }}>
          <group.icon size={16} />
        </div>
        <div>
          <span className="group-name">{group.name}</span>
          <span className="group-count">{activeCount}/{groupAgents.length} active</span>
        </div>
      </div>
      <div className="group-status">
        {groupAgents.slice(0, 3).map((agent) => (
          <span
            key={agent.agent_id}
            className={`status-dot ${agent.status}`}
            title={`${agent.name}: ${agent.status}`}
          />
        ))}
        {groupAgents.length > 3 && (
          <span className="status-dot more" title={`${groupAgents.length - 3} more`}>+{groupAgents.length - 3}</span>
        )}
      </div>
    </div>
  )
}

function ActivityItem({ type, title, message, time }: { type: string; title: string; message: string; time: string }) {
  const getIcon = (t: string) => {
    switch (t) {
      case 'trade': return <TrendingUp size={14} />
      case 'alert': return <AlertTriangle size={14} />
      case 'agent': return <Users size={14} />
      case 'system': return <Activity size={14} />
      default: return <Activity size={14} />
    }
  }
  const getColor = (t: string) => {
    switch (t) {
      case 'trade': return 'var(--color-success)'
      case 'alert': return 'var(--color-danger)'
      case 'agent': return 'var(--color-accent)'
      case 'system': return 'var(--color-info)'
      default: return 'var(--color-info)'
    }
  }
  const color = getColor(type)

  return (
    <div className="activity-item">
      <div className="activity-icon" style={{ background: `${color}20`, color }}>
        {getIcon(type)}
      </div>
      <div className="activity-content">
        <div className="activity-title">{title}</div>
        <div className="activity-message">{message}</div>
      </div>
      <div className="activity-time">{time}</div>
    </div>
  )
}

function getAgentGroups() {
  return [
    { name: 'Executive', icon: Users, color: 'var(--color-accent)', roles: ['CEO', 'CFO'] },
    { name: 'Risk & Compliance', icon: AlertTriangle, color: 'var(--color-danger)', roles: ['Risk Officer', 'Compliance Officer'] },
    { name: 'Research', icon: FileText, color: 'var(--color-success)', roles: ['Head of Research', 'Fundamental Analyst', 'Technical Analyst', 'Macro Analyst'] },
    { name: 'Trading', icon: BarChart2, color: 'var(--color-warning)', roles: ['Head of Trading', 'Execution Trader', 'Portfolio Manager'] },
  ]
}

function getRecentActivity(orders: Array<{ side: string; symbol: string; order_type: string; quantity: number; limit_price: number | null; submitted_at: string }>, agents: Array<{ name: string; status: string; current_task: string | null; role: string; last_activity: string }>) {
  const activities: Array<{ type: string; title: string; message: string; time: string }> = []

  orders.slice(-3).forEach(order => {
    activities.push({
      type: 'trade',
      title: `${order.side.toUpperCase()} ${order.symbol}`,
      message: `${order.order_type.toUpperCase()} ${order.quantity} @ ₹${order.limit_price || 'Market'}`,
      time: formatTime(order.submitted_at),
    })
  })

  agents.filter(a => a.status !== 'idle' && a.status !== 'offline').slice(0, 2).forEach(agent => {
    activities.push({
      type: 'agent',
      title: agent.name,
      message: agent.current_task || `${agent.status} - ${agent.role}`,
      time: formatTime(agent.last_activity),
    })
  })

  return activities.sort((a, b) => new Date(b.time).getTime() - new Date(a.time).getTime()).slice(0, 5)
}

function formatNumber(num: number): string {
  if (num >= 1e7) return (num / 1e7).toFixed(2) + ' Cr'
  if (num >= 1e5) return (num / 1e5).toFixed(2) + ' L'
  if (num >= 1e3) return (num / 1e3).toFixed(2) + ' K'
  return num.toFixed(2)
}

function formatCompact(num: number): string {
  if (num >= 1e7) return (num / 1e7).toFixed(1) + 'Cr'
  if (num >= 1e5) return (num / 1e5).toFixed(1) + 'L'
  if (num >= 1e3) return (num / 1e3).toFixed(1) + 'K'
  return num.toFixed(0)
}

function formatTime(isoString: string): string {
  const date = new Date(isoString)
  const now = new Date()
  const diff = now.getTime() - date.getTime()

  if (diff < 60000) return 'Just now'
  if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`
  if (diff < 86400000) return `${Math.floor(diff / 3600000)}h ago`
  return date.toLocaleDateString()
}

function generatePortfolioHistory() {
  const now = new Date()
  const data = []
  let value = 12500000

  for (let i = 23; i >= 0; i--) {
    const time = new Date(now.getTime() - i * 3600000)
    const variation = (Math.random() - 0.48) * 50000
    value = Math.max(10000000, value + variation)
    data.push({
      time: time.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      value: Math.round(value),
    })
  }
  return data
}