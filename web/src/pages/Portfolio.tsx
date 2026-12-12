import { useStore } from '../store'
import {
  Plus,
  RotateCcw,
  Download,
  Filter,
  PieChart,
  BarChart2,
  Shield,
  Target
} from 'lucide-react'
import {
  PieChart as RechartsPieChart,
  Pie,
  Cell,
  Tooltip,
  Legend,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  ResponsiveContainer
} from 'recharts'
import './Portfolio.css'

export function Portfolio() {
  const { portfolio, positions } = useStore()

  const sectorAllocation = getSectorAllocation()
  const performanceData = getPerformanceData()

  return (
    <div className="portfolio-page">
      <div className="page-header">
        <div className="header-content">
          <h1>Portfolio Management</h1>
          <p>Monitor and manage your investment portfolio</p>
        </div>
        <div className="header-actions">
          <button className="btn secondary">
            <Filter size={18} />
            <span>Filters</span>
          </button>
          <button className="btn secondary">
            <Download size={18} />
            <span>Export</span>
          </button>
          <button className="btn primary">
            <Plus size={18} />
            <span>Add Position</span>
          </button>
        </div>
      </div>

      <div className="portfolio-stats">
        <StatCard
          label="Total Value"
          value={portfolio?.total_value ? `₹${formatNumber(portfolio.total_value)}` : '₹0'}
          icon={PieChart}
          iconColor="var(--color-accent)"
          change={portfolio?.total_pnl_pct ? `${portfolio.total_pnl_pct >= 0 ? '+' : ''}${portfolio.total_pnl_pct.toFixed(2)}%` : '0%'}
          changeType={portfolio?.total_pnl_pct && portfolio.total_pnl_pct >= 0 ? 'positive' : 'negative'}
        />
        <StatCard
          label="Invested"
          value={portfolio?.invested_value ? `₹${formatNumber(portfolio.invested_value)}` : '₹0'}
          icon={BarChart2}
          iconColor="var(--color-info)"
          change={`${((portfolio?.invested_value || 0) / (portfolio?.total_value || 1) * 100).toFixed(1)}% deployed`}
          changeType="neutral"
        />
        <StatCard
          label="Cash Reserve"
          value={portfolio?.cash_balance ? `₹${formatNumber(portfolio.cash_balance)}` : '₹0'}
          icon={Shield}
          iconColor="var(--color-success)"
          change={`${((portfolio?.cash_balance || 0) / (portfolio?.total_value || 1) * 100).toFixed(1)}% in cash`}
          changeType="neutral"
        />
        <StatCard
          label="Total P&L"
          value={portfolio?.total_pnl ? `${portfolio.total_pnl >= 0 ? '+' : ''}₹${formatNumber(Math.abs(portfolio.total_pnl))}` : '₹0'}
          icon={Target}
          iconColor={portfolio?.total_pnl && portfolio.total_pnl >= 0 ? 'var(--color-success)' : 'var(--color-danger)'}
          change={portfolio?.total_pnl_pct ? `${portfolio.total_pnl_pct >= 0 ? '+' : ''}${portfolio.total_pnl_pct.toFixed(2)}%` : '0%'}
          changeType={portfolio?.total_pnl && portfolio.total_pnl >= 0 ? 'positive' : 'negative'}
        />
      </div>

      <div className="portfolio-grid">
        <div className="allocation-section">
          <div className="card">
            <div className="card-header">
              <h2>Sector Allocation</h2>
              <div className="card-actions">
                <button className="icon-btn" title="Rebalance">
                  <RotateCcw size={18} />
                </button>
              </div>
            </div>
            <div className="chart-wrapper">
              <ResponsiveContainer width="100%" height={300}>
                <RechartsPieChart>
                  <Pie
                    data={sectorAllocation}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={100}
                    fill="#8884d8"
                    paddingAngle={2}
                    dataKey="value"
                    nameKey="name"
                    label={({ name, percent }) => `${name} ${(percent * 100).toFixed(1)}%`}
                    labelLine={false}
                  >
                    {sectorAllocation.map((_, index) => (
                      <Cell key={`cell-${index}`} fill={SECTOR_COLORS[index % SECTOR_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      background: 'var(--color-bg-card)',
                      border: '1px solid var(--color-border)',
                      borderRadius: 'var(--radius-md)',
                    }}
                    formatter={(value: number, name: string) => [`₹${formatNumber(value)}`, name]}
                  />
                  <Legend
                    layout="vertical"
                    align="right"
                    verticalAlign="middle"
                    iconType="circle"
                    wrapperStyle={{ paddingRight: '20px' }}
                    formatter={(value) => (
                      <span style={{ color: 'var(--color-text)', fontSize: '12px' }}>{value}</span>
                    )}
                  />
                </RechartsPieChart>
              </ResponsiveContainer>
            </div>
            <div className="allocation-legend">
              {sectorAllocation.map((sector, i) => (
                <div key={sector.name} className="legend-item">
                  <span
                    className="legend-color"
                    style={{ background: SECTOR_COLORS[i % SECTOR_COLORS.length] }}
                  />
                  <span className="legend-name">{sector.name}</span>
                  <span className="legend-value">₹${formatNumber(sector.value)}</span>
                  <span className="legend-pct">{(sector.value / sectorAllocation.reduce((a, b) => a + b.value, 0) * 100).toFixed(1)}%</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="performance-section">
          <div className="card">
            <div className="card-header">
              <h2>Performance Attribution</h2>
            </div>
            <div className="chart-wrapper">
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={performanceData} layout="vertical" margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border)" horizontal={false} />
                  <XAxis type="number" axisLine={false} tick={{ fill: 'var(--color-text-muted)' }} tickFormatter={(v) => `${v >= 0 ? '+' : ''}${v.toFixed(1)}%`} />
                  <YAxis type="category" dataKey="name" axisLine={false} tick={{ fill: 'var(--color-text)' }} width={100} />
                  <Tooltip
                    contentStyle={{
                      background: 'var(--color-bg-card)',
                      border: '1px solid var(--color-border)',
                      borderRadius: 'var(--radius-md)',
                    }}
                    formatter={(value: number) => [`${value >= 0 ? '+' : ''}${value.toFixed(2)}%`, 'Contribution']}
                  />
                  <Legend layout="horizontal" align="center" verticalAlign="bottom" iconType="circle" wrapperStyle={{ paddingTop: '10px' }} />
                  <Bar dataKey="selection" name="Selection Effect" fill="var(--color-accent)" radius={[0, 4, 4, 0]} />
                  <Bar dataKey="allocation" name="Allocation Effect" fill="var(--color-info)" radius={[0, 4, 4, 0]} />
                  <Bar dataKey="interaction" name="Interaction" fill="var(--color-warning)" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </div>

      <div className="positions-section">
        <div className="card">
          <div className="card-header">
            <h2>Holdings Detail</h2>
            <span className="positions-count">{positions.length} positions</span>
          </div>
          <div className="table-wrapper">
            <table className="holdings-table">
              <thead>
                <tr>
                  <th>Symbol</th>
                  <th>Name</th>
                  <th>Sector</th>
                  <th>Quantity</th>
                  <th>Avg Cost</th>
                  <th>Current</th>
                  <th>Market Value</th>
                  <th>Weight</th>
                  <th>Unrealized P&L</th>
                  <th>Return %</th>
                  <th>Realized P&L</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {positions.map((pos, i) => (
                  <tr key={i}>
                    <td><strong>{pos.symbol}</strong></td>
                    <td>{pos.name}</td>
                    <td><span className="sector-badge">{pos.sector}</span></td>
                    <td>{pos.quantity.toLocaleString()}</td>
                    <td>₹${pos.avg_entry_price.toFixed(2)}</td>
                    <td>₹${pos.current_price.toFixed(2)}</td>
                    <td>₹${formatNumber(pos.market_value)}</td>
                    <td>{((pos.market_value / (portfolio?.total_value || 1)) * 100).toFixed(2)}%</td>
                    <td className={pos.unrealized_pnl >= 0 ? 'positive' : 'negative'}>
                      {pos.unrealized_pnl >= 0 ? '+' : ''}₹${formatNumber(Math.abs(pos.unrealized_pnl))}
                    </td>
                    <td className={pos.unrealized_pnl_pct >= 0 ? 'positive' : 'negative'}>
                      {pos.unrealized_pnl_pct >= 0 ? '+' : ''}{pos.unrealized_pnl_pct.toFixed(2)}%
                    </td>
                    <td className={pos.realized_pnl >= 0 ? 'positive' : 'negative'}>
                      {pos.realized_pnl >= 0 ? '+' : ''}₹${formatNumber(Math.abs(pos.realized_pnl))}
                    </td>
                    <td>
                      <div className="action-buttons">
                        <button className="icon-btn-sm" title="Add to position">+</button>
                        <button className="icon-btn-sm" title="Reduce position">−</button>
                        <button className="icon-btn-sm" title="Close position">×</button>
                      </div>
                    </td>
                  </tr>
                ))}
                {positions.length === 0 && (
                  <tr>
                    <td colSpan={12} className="empty-state">
                      <div className="empty-content">
                        <PieChart size={48} style={{ color: 'var(--color-text-dim)', marginBottom: 'var(--space-4)' }} />
                        <p>No positions in portfolio</p>
                        <button className="btn primary" style={{ marginTop: 'var(--space-4)' }}>
                          <Plus size={18} />
                          <span>Add First Position</span>
                        </button>
                      </div>
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  )
}

function StatCard({ label, value, icon: Icon, iconColor, change, changeType }: any) {
  return (
    <div className="stat-card">
      <div className="stat-header">
        <div className="stat-icon" style={{ background: `${iconColor}20`, color: iconColor }}>
          <Icon size={20} />
        </div>
        <span className={`stat-change ${changeType}`}>{change}</span>
      </div>
      <div className="stat-value">{value}</div>
      <div className="stat-label">{label}</div>
    </div>
  )
}

const SECTOR_COLORS = [
  'var(--color-accent)',
  'var(--color-info)',
  'var(--color-warning)',
  'var(--color-success)',
  'var(--color-danger)',
  '#a855f7',
  '#ec4899',
  '#f97316',
]

function getSectorAllocation() {
  return [
    { name: 'Financial Services', value: 3450000 },
    { name: 'Information Technology', value: 2890000 },
    { name: 'Oil & Gas', value: 1870000 },
    { name: 'Consumer Goods', value: 1560000 },
    { name: 'Automobile', value: 1230000 },
    { name: 'Pharmaceuticals', value: 980000 },
    { name: 'Metals & Mining', value: 760000 },
    { name: 'Others', value: 540000 },
  ]
}

function getPerformanceData() {
  return [
    { name: 'Financial Services', selection: 1.2, allocation: 0.8, interaction: 0.3 },
    { name: 'Information Technology', selection: 0.9, allocation: -0.2, interaction: -0.1 },
    { name: 'Oil & Gas', selection: -0.5, allocation: 0.4, interaction: -0.2 },
    { name: 'Consumer Goods', selection: 0.3, allocation: 0.1, interaction: 0.05 },
    { name: 'Automobile', selection: -0.8, allocation: -0.3, interaction: -0.15 },
    { name: 'Pharmaceuticals', selection: 0.6, allocation: 0.2, interaction: 0.1 },
    { name: 'Metals & Mining', selection: -1.2, allocation: 0.5, interaction: -0.3 },
  ]
}

function formatNumber(num: number): string {
  if (num >= 1e7) return (num / 1e7).toFixed(2) + 'Cr'
  if (num >= 1e5) return (num / 1e5).toFixed(2) + 'L'
  if (num >= 1e3) return (num / 1e3).toFixed(2) + 'K'
  return num.toFixed(2)
}