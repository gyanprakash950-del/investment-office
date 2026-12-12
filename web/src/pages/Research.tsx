import { useState } from 'react'
import {
  Search,
  Filter,
  FileText,
  TrendingUp,
  BarChart2,
  Globe,
  Newspaper,
  Lightbulb,
  Download,
  Clock,
  ExternalLink,
  ChevronRight,
  AlertTriangle,
  CheckCircle,
  XCircle
} from 'lucide-react'
import './Research.css'

export function Research() {
  const [activeTab, setActiveTab] = useState<'reports' | 'signals' | 'news' | 'macro'>('reports')
  const [searchQuery, setSearchQuery] = useState('')

  const researchReports = getResearchReports()
  const tradingSignals = getTradingSignals()
  const newsItems = getNewsItems()
  const macroEvents = getMacroEvents()

  const filteredReports = researchReports.filter(r =>
    r.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
    r.sector.toLowerCase().includes(searchQuery.toLowerCase()) ||
    r.symbol.toLowerCase().includes(searchQuery.toLowerCase())
  )

  const tabs = [
    { id: 'reports', label: 'Research Reports', icon: FileText, count: researchReports.length },
    { id: 'signals', label: 'Trading Signals', icon: TrendingUp, count: tradingSignals.length },
    { id: 'news', label: 'Market News', icon: Newspaper, count: newsItems.length },
    { id: 'macro', label: 'Macro Events', icon: Globe, count: macroEvents.length },
  ]

  return (
    <div className="research-page">
      <div className="page-header">
        <div className="header-content">
          <h1>Research Center</h1>
          <p>Institutional-grade research, signals, and market intelligence</p>
        </div>
        <div className="header-actions">
          <div className="search-box">
            <Search size={18} />
            <input
              type="text"
              placeholder="Search reports, signals, news..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>
          <button className="btn secondary">
            <Filter size={18} />
            <span>Filters</span>
          </button>
        </div>
      </div>

      <div className="tabs-nav">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            className={`tab-btn ${activeTab === tab.id ? 'active' : ''}`}
            onClick={() => setActiveTab(tab.id as any)}
          >
            <tab.icon size={18} />
            <span>{tab.label}</span>
            <span className="tab-count">{tab.count}</span>
          </button>
        ))}
      </div>

      <div className="research-content">
        {activeTab === 'reports' && (
          <ReportsList reports={filteredReports} />
        )}
        {activeTab === 'signals' && (
          <SignalsList signals={tradingSignals} />
        )}
        {activeTab === 'news' && (
          <NewsList news={newsItems} />
        )}
        {activeTab === 'macro' && (
          <MacroList events={macroEvents} />
        )}
      </div>
    </div>
  )
}

function ReportsList({ reports }: { reports: any[] }) {
  return (
    <div className="reports-grid">
      {reports.map((report, i) => (
        <ReportCard key={i} report={report} />
      ))}
      {reports.length === 0 && (
        <div className="empty-state">
          <FileText size={48} style={{ color: 'var(--color-text-dim)', marginBottom: 'var(--space-4)' }} />
          <p>No research reports found</p>
        </div>
      )}
    </div>
  )
}

function ReportCard({ report }: { report: any }) {
  const typeColors: Record<string, string> = {
    fundamental: 'var(--color-info)',
    technical: 'var(--color-accent)',
    macro: 'var(--color-warning)',
    sector: 'var(--color-success)',
  }

  return (
    <div className="report-card">
      <div className="report-header">
        <span className="report-type" style={{ background: `${typeColors[report.type]}20`, color: typeColors[report.type] }}>
          {report.type.toUpperCase()}
        </span>
        <span className="report-rating">
          {report.rating} {report.rating === 'BUY' && <CheckCircle size={14} />}
          {report.rating === 'SELL' && <XCircle size={14} />}
          {report.rating === 'HOLD' && <AlertTriangle size={14} />}
        </span>
      </div>
      <h3 className="report-title">{report.title}</h3>
      <p className="report-summary">{report.summary}</p>
      <div className="report-meta">
        <div className="report-symbol">
          <span className="symbol">{report.symbol}</span>
          <span className="sector">{report.sector}</span>
        </div>
        <div className="report-details">
          <span><Clock size={14} /> {report.timeframe}</span>
          <span><BarChart2 size={14} /> Target: ₹${report.target_price}</span>
        </div>
      </div>
      <div className="report-footer">
        <div className="analyst">
          <div className="analyst-avatar">{report.analyst.charAt(0)}</div>
          <span>{report.analyst}</span>
        </div>
        <div className="report-actions">
          <button className="icon-btn" title="View Report">
            <FileText size={16} />
          </button>
          <button className="icon-btn" title="Download">
            <Download size={16} />
          </button>
          <button className="icon-btn" title="Share">
            <ExternalLink size={16} />
          </button>
        </div>
      </div>
    </div>
  )
}

function SignalsList({ signals }: { signals: any[] }) {
  return (
    <div className="signals-table">
      <div className="table-wrapper">
        <table>
          <thead>
            <tr>
              <th>Signal</th>
              <th>Symbol</th>
              <th>Type</th>
              <th>Entry</th>
              <th>Target</th>
              <th>Stop Loss</th>
              <th>R:R</th>
              <th>Confidence</th>
              <th>Timeframe</th>
              <th>Source</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {signals.map((signal, i) => (
              <tr key={i}>
                <td>
                  <span className={`signal-badge ${signal.direction.toLowerCase()}`}>
                    {signal.direction}
                  </span>
                </td>
                <td><strong>{signal.symbol}</strong></td>
                <td>
                  <span className="signal-type">{signal.type}</span>
                </td>
                <td>₹${signal.entry_price}</td>
                <td>₹${signal.target_price}</td>
                <td>₹${signal.stop_loss}</td>
                <td><strong>{signal.risk_reward}</strong></td>
                <td>
                  <div className="confidence-bar">
                    <div className="confidence-fill" style={{ width: `${signal.confidence}%` }} />
                  </div>
                  <span>{signal.confidence}%</span>
                </td>
                <td>{signal.timeframe}</td>
                <td>{signal.source}</td>
                <td>
                  <span className={`status-badge ${signal.status}`}>{signal.status}</span>
                </td>
                <td>
                  <button className="icon-btn-sm" title="Execute">
                    <ChevronRight size={14} />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function NewsList({ news }: { news: any[] }) {
  return (
    <div className="news-feed">
      {news.map((item, i) => (
        <NewsCard key={i} item={item} />
      ))}
    </div>
  )
}

function NewsCard({ item }: { item: any }) {
  const sentimentColors: Record<string, string> = {
    positive: 'var(--color-success)',
    negative: 'var(--color-danger)',
    neutral: 'var(--color-warning)',
  }

  return (
    <div className="news-card">
      <div className="news-header">
        <span className="news-source">{item.source}</span>
        <span className="news-time">{item.time}</span>
      </div>
      <h4 className="news-title">{item.title}</h4>
      <p className="news-summary">{item.summary}</p>
      <div className="news-footer">
        <div className="news-tags">
          {item.symbols.map((sym: string) => (
            <span key={sym} className="news-symbol">{sym}</span>
          ))}
        </div>
        <div className="news-sentiment">
          <span
            className="sentiment-badge"
            style={{ background: `${sentimentColors[item.sentiment]}20`, color: sentimentColors[item.sentiment] }}
          >
            {item.sentiment}
          </span>
          <span className="impact-score">Impact: {item.impact}/10</span>
        </div>
      </div>
    </div>
  )
}

function MacroList({ events }: { events: any[] }) {
  return (
    <div className="macro-calendar">
      {events.map((event, i) => (
        <MacroCard key={i} event={event} />
      ))}
    </div>
  )
}

function MacroCard({ event }: { event: any }) {
  const importanceColors: Record<string, string> = {
    high: 'var(--color-danger)',
    medium: 'var(--color-warning)',
    low: 'var(--color-info)',
  }

  return (
    <div className="macro-card">
      <div className="macro-date">
        <span className="macro-day">{event.day}</span>
        <span className="macro-month">{event.month}</span>
      </div>
      <div className="macro-content">
        <div className="macro-title-row">
          <h4>{event.title}</h4>
          <span
            className="importance-badge"
            style={{ background: `${importanceColors[event.importance]}20`, color: importanceColors[event.importance] }}
          >
            {event.importance.toUpperCase()}
          </span>
        </div>
        <p className="macro-description">{event.description}</p>
        <div className="macro-details">
          <span><Globe size={14} /> {event.country}</span>
          <span><Clock size={14} /> {event.time} IST</span>
          {event.forecast && <span><BarChart2 size={14} /> Forecast: {event.forecast}</span>}
          {event.previous && <span><Lightbulb size={14} /> Previous: {event.previous}</span>}
        </div>
        {event.actual && (
          <div className="macro-actual">
            <span><CheckCircle size={14} /> Actual: {event.actual}</span>
            <span className={`surprise ${event.surprise}`}>{event.surprise > 0 ? '+' : ''}{event.surprise}%</span>
          </div>
        )}
      </div>
    </div>
  )
}

function getResearchReports() {
  return [
    {
      title: 'Banking Sector: Q3 Earnings Preview - Credit Growth Accelerates',
      summary: 'Strong loan growth, stable NIMs, and improving asset quality set up banking sector for beat. ICICI Bank and HDFC Bank top picks.',
      type: 'fundamental',
      rating: 'BUY',
      symbol: 'BANKNIFTY',
      sector: 'Financial Services',
      timeframe: '3-6 months',
      target_price: '52,000',
      analyst: 'Deepak Joshi',
    },
    {
      title: 'NIFTY 50 Technical Breakout - Resistance at 22,400 Cleared',
      summary: 'Index breaks multi-month resistance with volume confirmation. Next targets 23,000 and 23,500. Momentum oscillators supportive.',
      type: 'technical',
      rating: 'BUY',
      symbol: 'NIFTY50',
      sector: 'Broad Market',
      timeframe: '1-3 months',
      target_price: '23,500',
      analyst: 'Meera Nair',
    },
    {
      title: 'RBI Policy Pivot: Rate Cut Cycle Initiation in H1 FY25',
      summary: 'Inflation trajectory supports 50-75bps rate cuts. Beneficiaries: rate-sensitive sectors (banking, auto, real estate).',
      type: 'macro',
      rating: 'BUY',
      symbol: 'RATESENS',
      sector: 'Macro',
      timeframe: '6-12 months',
      target_price: 'N/A',
      analyst: 'Suresh Reddy',
    },
    {
      title: 'IT Sector: Margin Recovery Story - TCS, INFY Lead',
      summary: 'Utilization rates improving, pricing stabilizing, deal pipeline robust. Margin expansion of 150-200bps expected over 4 quarters.',
      type: 'sector',
      rating: 'BUY',
      symbol: 'NIFTYIT',
      sector: 'Information Technology',
      timeframe: '6-12 months',
      target_price: '38,000',
      analyst: 'Deepak Joshi',
    },
    {
      title: 'RELIANCE: New Energy Capex Ramp - Valuation Re-rating Catalyst',
      summary: 'Green energy investments reaching inflection point. Jio Financial demerger unlocking value. Sum-of-parts suggests 25% upside.',
      type: 'fundamental',
      rating: 'BUY',
      symbol: 'RELIANCE',
      sector: 'Oil & Gas',
      timeframe: '12-18 months',
      target_price: '3,100',
      analyst: 'Deepak Joshi',
    },
    {
      title: 'Auto Sector: Volume Recovery + Margin Expansion = Double Engine',
      summary: 'Rural demand recovery, new model cycles, commodity tailwinds. M&M, Maruti, Tata Motors preferred.',
      type: 'sector',
      rating: 'BUY',
      symbol: 'NIFTYAUTO',
      sector: 'Automobile',
      timeframe: '6-12 months',
      target_price: '22,000',
      analyst: 'Vikram Singh',
    },
  ]
}

function getTradingSignals() {
  return [
    { symbol: 'HDFCBANK', direction: 'BUY', type: 'Breakout', entry_price: 1567, target_price: 1680, stop_loss: 1520, risk_reward: '2.4:1', confidence: 78, timeframe: '1-2 weeks', source: 'Technical Analyst', status: 'Active' },
    { symbol: 'TCS', direction: 'SELL', type: 'Mean Reversion', entry_price: 3876, target_price: 3720, stop_loss: 3950, risk_reward: '1.9:1', confidence: 72, timeframe: '3-5 days', source: 'Technical Analyst', status: 'Active' },
    { symbol: 'INFY', direction: 'BUY', type: 'Trend Follow', entry_price: 1432, target_price: 1550, stop_loss: 1380, risk_reward: '2.3:1', confidence: 81, timeframe: '2-4 weeks', source: 'Technical Analyst', status: 'Active' },
    { symbol: 'ICICIBANK', direction: 'BUY', type: 'Pullback', entry_price: 987, target_price: 1050, stop_loss: 950, risk_reward: '1.7:1', confidence: 75, timeframe: '1-2 weeks', source: 'Fundamental Analyst', status: 'Pending' },
    { symbol: 'RELIANCE', direction: 'BUY', type: 'Breakout', entry_price: 2456, target_price: 2650, stop_loss: 2350, risk_reward: '1.9:1', confidence: 79, timeframe: '2-3 weeks', source: 'Head of Research', status: 'Active' },
    { symbol: 'BAJFINANCE', direction: 'SELL', type: 'Reversal', entry_price: 6890, target_price: 6500, stop_loss: 7100, risk_reward: '1.9:1', confidence: 68, timeframe: '1 week', source: 'Technical Analyst', status: 'Active' },
  ]
}

function getNewsItems() {
  return [
    {
      title: 'RBI Keeps Repo Rate Unchanged at 6.5%, Maintains Withdrawal of Accommodation Stance',
      summary: 'Monetary Policy Committee votes 5:1 to hold rates. Governor Das signals readiness to act if inflation risks materialize. Growth forecast retained at 7% for FY25.',
      source: 'RBI',
      time: '10:30 AM',
      symbols: ['BANKNIFTY', 'NIFTY50', 'RELIANCE'],
      sentiment: 'neutral',
      impact: 8,
    },
    {
      title: 'TCS Q3 Results: Revenue Beats Estimates, Margin Guidance Raised to 26-28%',
      summary: 'TCS reports 4.2% YoY revenue growth in constant currency. Deal TCV at $10.2B. Management confident on discretionary spending recovery.',
      source: 'ET',
      time: '09:15 AM',
      symbols: ['TCS', 'NIFTYIT', 'INFY'],
      sentiment: 'positive',
      impact: 9,
    },
    {
      title: 'Government Announces PLI Scheme 2.0 for Auto Components - ₹25,000 Cr Outlay',
      summary: 'Extended production-linked incentive scheme targets domestic manufacturing of advanced automotive components. M&M, Tata Motors, Bosch seen as key beneficiaries.',
      source: 'Business Standard',
      time: '08:45 AM',
      symbols: ['M&M', 'TATAMOTORS', 'BOSCHLTD', 'NIFTYAUTO'],
      sentiment: 'positive',
      impact: 7,
    },
    {
      title: 'Crude Oil Surges Past $85/bbl on Middle East Tensions - OMCs Under Pressure',
      summary: 'Brent crude jumps 3% on supply disruption fears. Indian OMCs (IOC, BPCL, HPCL) face marketing margin compression. Government may allow partial price hikes.',
      source: 'Reuters',
      time: '07:30 AM',
      symbols: ['IOC', 'BPCL', 'HPCL', 'RELIANCE', 'ONGC'],
      sentiment: 'negative',
      impact: 8,
    },
    {
      title: 'SEBI Proposes T+0 Settlement for Top 500 Stocks - Implementation by March 2025',
      summary: 'Regulator releases consultation paper on instantaneous settlement. Brokerages, clearing corporations, and depositories to upgrade infrastructure.',
      source: 'SEBI',
      time: '06:00 PM',
      symbols: ['BSE', 'NSE', 'CDSL', 'NSDL'],
      sentiment: 'positive',
      impact: 6,
    },
  ]
}

function getMacroEvents() {
  return [
    {
      day: '15',
      month: 'JAN',
      title: 'India CPI Inflation (Dec)',
      description: 'Consumer Price Index inflation data for December 2024. Key input for RBI policy stance.',
      country: 'India',
      time: '5:30 PM',
      forecast: '5.2%',
      previous: '5.48%',
      importance: 'high',
    },
    {
      day: '15',
      month: 'JAN',
      title: 'India WPI Inflation (Dec)',
      description: 'Wholesale Price Index inflation for December. Leading indicator for producer prices.',
      country: 'India',
      time: '12:00 PM',
      forecast: '2.1%',
      previous: '1.89%',
      importance: 'medium',
    },
    {
      day: '17',
      month: 'JAN',
      title: 'India Trade Balance (Dec)',
      description: 'Monthly merchandise trade data. Exports/imports trend indicates external demand strength.',
      country: 'India',
      time: '4:00 PM',
      forecast: '-$22.5B',
      previous: '-$23.7B',
      importance: 'medium',
    },
    {
      day: '20',
      month: 'JAN',
      title: 'US FOMC Meeting Minutes',
      description: 'Detailed minutes from January FOMC meeting. Clues on rate cut timeline and terminal rate.',
      country: 'USA',
      time: '12:30 AM',
      importance: 'high',
    },
    {
      day: '22',
      month: 'JAN',
      title: 'India Industrial Production (Nov)',
      description: 'IIP data for November. Manufacturing, mining, and electricity sector performance.',
      country: 'India',
      time: '5:30 PM',
      forecast: '4.8%',
      previous: '3.5%',
      importance: 'medium',
    },
    {
      day: '24',
      month: 'JAN',
      title: 'ECB Monetary Policy Decision',
      description: 'European Central Bank rate decision and Lagarde press conference. Impacts EUR/INR and FPI flows.',
      country: 'Eurozone',
      time: '7:15 PM',
      importance: 'high',
    },
    {
      day: '29',
      month: 'JAN',
      title: 'US Q4 GDP Advance Estimate',
      description: 'First look at Q4 2024 US economic growth. Critical for global risk sentiment.',
      country: 'USA',
      time: '7:00 PM',
      forecast: '2.1%',
      previous: '4.9%',
      importance: 'high',
    },
  ]
}