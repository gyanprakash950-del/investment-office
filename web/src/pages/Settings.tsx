import { useState } from 'react'
import { useStore } from '../store'
import {
  Bell,
  Palette,
  Database,
  Terminal,
  Save,
  RotateCcw,
  Download,
  Upload,
  Trash2,
  AlertTriangle,
  ExternalLink,
  Moon,
  Sun,
  Monitor,
  SlidersHorizontal,
  TrendingUp,
  Users,
} from 'lucide-react'
import './Settings.css'
import './Settings.css'

export function Settings() {
  const { theme, toggleTheme, wsConnected, setSidebarOpen } = useStore()
  const [activeSection, setActiveSection] = useState<'general' | 'appearance' | 'notifications' | 'trading' | 'agents' | 'data' | 'advanced'>('general')
  const [settings, setSettings] = useState<SettingsState>({
    // General
    autoRefresh: true,
    refreshInterval: 30,
    confirmActions: true,
    compactMode: false,
    // Appearance
    theme: theme,
    density: 'comfortable',
    animations: true,
    reducedMotion: false,
    // Notifications
    desktopNotifications: true,
    soundEnabled: true,
    tradeAlerts: true,
    riskAlerts: true,
    newsAlerts: false,
    agentAlerts: true,
    // Trading
    defaultOrderType: 'LIMIT',
    defaultTimeInForce: 'DAY',
    defaultQuantity: 100,
    showCostAnalysis: true,
    confirmOrderSubmit: true,
    maxPositionSize: 10,
    // Agents
    showAgentThoughts: true,
    showVotingDetails: true,
    autoScrollActivity: true,
    agentRefreshRate: 5,
    // Data
    dataProvider: 'yahoo',
    quoteFrequency: 'realtime',
    chartTimeframe: '1D',
    cacheDuration: 60,
    // Advanced
    debugMode: false,
    logLevel: 'info',
    websocketReconnect: true,
    apiTimeout: 30,
  })

  const sections = [
    { id: 'general', label: 'General', icon: SlidersHorizontal, description: 'Basic application behavior' },
    { id: 'appearance', label: 'Appearance', icon: Palette, description: 'Theme, density, and visual preferences' },
    { id: 'notifications', label: 'Notifications', icon: Bell, description: 'Alert and notification settings' },
    { id: 'trading', label: 'Trading', icon: TrendingUp, description: 'Default order and trading preferences' },
    { id: 'agents', label: 'Agents', icon: Users, description: 'Agent display and behavior settings' },
    { id: 'data', label: 'Data Sources', icon: Database, description: 'Market data providers and caching' },
    { id: 'advanced', label: 'Advanced', icon: Terminal, description: 'Debug and developer options' },
  ]

  const handleChange = (key: string, value: unknown) => {
    setSettings(prev => ({ ...prev, [key]: value }))
    if (key === 'theme') {
      if (value !== theme) toggleTheme()
    }
    if (key === 'compactMode') {
      setSidebarOpen(!value)
    }
  }

  return (
    <div className="settings-page">
      <div className="page-header">
        <div className="header-content">
          <h1>Settings</h1>
          <p>Configure your Investment Office experience</p>
        </div>
        <div className="header-actions">
          <button className="btn secondary" onClick={() => setSettings(getDefaultSettings())}>
            <RotateCcw size={18} />
            <span>Reset to Defaults</span>
          </button>
          <button className="btn primary" onClick={saveSettings}>
            <Save size={18} />
            <span>Save Changes</span>
          </button>
        </div>
      </div>

      <div className="settings-layout">
        <aside className="settings-sidebar">
          <nav className="settings-nav">
            {sections.map((section) => (
              <button
                key={section.id}
                className={`nav-item ${activeSection === section.id ? 'active' : ''}`}
                onClick={() => setActiveSection(section.id as 'general' | 'appearance' | 'notifications' | 'trading' | 'agents' | 'data' | 'advanced')}
              >
                <section.icon size={20} />
                <div className="nav-info">
                  <span className="nav-label">{section.label}</span>
                  <span className="nav-description">{section.description}</span>
                </div>
              </button>
            ))}
          </nav>
          <div className="sidebar-footer">
            <div className="version-info">
              <span>Investment Office v1.0.0</span>
              <span className={`connection-status ${wsConnected ? 'connected' : 'disconnected'}`}>
                {wsConnected ? 'Connected' : 'Offline'}
              </span>
            </div>
          </div>
        </aside>

        <main className="settings-content">
          <div className="settings-panel">
            <div className="panel-header">
              <h2>{sections.find(s => s.id === activeSection)?.label}</h2>
              <p>{sections.find(s => s.id === activeSection)?.description}</p>
            </div>

            {activeSection === 'general' && <GeneralSettings settings={settings} onChange={handleChange} />}
            {activeSection === 'appearance' && <AppearanceSettings settings={settings} onChange={handleChange} />}
            {activeSection === 'notifications' && <NotificationSettings settings={settings} onChange={handleChange} />}
            {activeSection === 'trading' && <TradingSettings settings={settings} onChange={handleChange} />}
            {activeSection === 'agents' && <AgentSettings settings={settings} onChange={handleChange} />}
            {activeSection === 'data' && <DataSettings settings={settings} onChange={handleChange} />}
            {activeSection === 'advanced' && <AdvancedSettings settings={settings} onChange={handleChange} />}
          </div>
        </main>
      </div>
    </div>
  )
}

interface SettingsState {
  // General
  autoRefresh: boolean;
  refreshInterval: number;
  confirmActions: boolean;
  compactMode: boolean;
  // Appearance
  theme: 'light' | 'dark' | 'system';
  density: 'compact' | 'comfortable' | 'spacious';
  animations: boolean;
  reducedMotion: boolean;
  // Notifications
  desktopNotifications: boolean;
  soundEnabled: boolean;
  tradeAlerts: boolean;
  riskAlerts: boolean;
  newsAlerts: boolean;
  agentAlerts: boolean;
  // Trading
  defaultOrderType: string;
  defaultTimeInForce: string;
  defaultQuantity: number;
  showCostAnalysis: boolean;
  confirmOrderSubmit: boolean;
  maxPositionSize: number;
  // Agents
  showAgentThoughts: boolean;
  showVotingDetails: boolean;
  autoScrollActivity: boolean;
  agentRefreshRate: number;
  // Data
  dataProvider: string;
  quoteFrequency: string;
  chartTimeframe: string;
  cacheDuration: number;
  // Advanced
  debugMode: boolean;
  logLevel: string;
  websocketReconnect: boolean;
  apiTimeout: number;
}

interface GeneralSettingsProps {
  settings: SettingsState;
  onChange: (key: string, value: unknown) => void;
}

function GeneralSettings({ settings, onChange }: GeneralSettingsProps) {
  return (
    <div className="settings-form">
      <fieldset>
        <legend>Application Behavior</legend>
        <div className="setting-row">
          <div className="setting-info">
            <label>Auto Refresh</label>
            <span className="setting-hint">Automatically refresh data at regular intervals</span>
          </div>
          <label className="toggle">
            <input type="checkbox" checked={settings.autoRefresh} onChange={(e) => onChange('autoRefresh', e.target.checked)} />
            <span className="toggle-slider" />
          </label>
        </div>
        <div className="setting-row">
          <div className="setting-info">
            <label>Refresh Interval (seconds)</label>
            <span className="setting-hint">How often to fetch fresh data when auto-refresh is enabled</span>
          </div>
          <select value={settings.refreshInterval} onChange={(e) => onChange('refreshInterval', parseInt(e.target.value))} className="setting-select">
            <option value={10}>10 seconds</option>
            <option value={30}>30 seconds</option>
            <option value={60}>1 minute</option>
            <option value={120}>2 minutes</option>
            <option value={300}>5 minutes</option>
          </select>
        </div>
        <div className="setting-row">
          <div className="setting-info">
            <label>Confirm Actions</label>
            <span className="setting-hint">Show confirmation dialogs for destructive actions</span>
          </div>
          <label className="toggle">
            <input type="checkbox" checked={settings.confirmActions} onChange={(e) => onChange('confirmActions', e.target.checked)} />
            <span className="toggle-slider" />
          </label>
        </div>
        <div className="setting-row">
          <div className="setting-info">
            <label>Compact Mode</label>
            <span className="setting-hint">Reduce spacing and use smaller UI elements</span>
          </div>
          <label className="toggle">
            <input type="checkbox" checked={settings.compactMode} onChange={(e) => onChange('compactMode', e.target.checked)} />
            <span className="toggle-slider" />
          </label>
        </div>
      </fieldset>

      <fieldset>
        <legend>Keyboard Shortcuts</legend>
        <div className="shortcuts-list">
          <div className="shortcut"><kbd>Ctrl</kbd>+<kbd>B</kbd><span>Toggle Sidebar</span></div>
          <div className="shortcut"><kbd>Ctrl</kbd>+<kbd>K</kbd><span>Command Palette</span></div>
          <div className="shortcut"><kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>T</kbd><span>New Order</span></div>
          <div className="shortcut"><kbd>Ctrl</kbd>+<kbd>D</kbd><span>Toggle Theme</span></div>
          <div className="shortcut"><kbd>?</kbd><span>Show Help</span></div>
        </div>
      </fieldset>
    </div>
  )
}

function AppearanceSettings({ settings, onChange }: GeneralSettingsProps) {
  return (
    <div className="settings-form">
      <fieldset>
        <legend>Theme</legend>
        <div className="setting-row">
          <div className="setting-info">
            <label>Color Theme</label>
            <span className="setting-hint">Choose your preferred color scheme</span>
          </div>
          <div className="theme-options">
            <label className={`theme-option ${settings.theme === 'dark' ? 'active' : ''}`}>
              <input type="radio" name="theme" value="dark" checked={settings.theme === 'dark'} onChange={(e) => onChange('theme', e.target.value)} />
              <div className="theme-preview dark">
                <Moon size={20} />
                <span>Dark</span>
              </div>
            </label>
            <label className={`theme-option ${settings.theme === 'light' ? 'active' : ''}`}>
              <input type="radio" name="theme" value="light" checked={settings.theme === 'light'} onChange={(e) => onChange('theme', e.target.value)} />
              <div className="theme-preview light">
                <Sun size={20} />
                <span>Light</span>
              </div>
            </label>
            <label className={`theme-option ${settings.theme === 'system' ? 'active' : ''}`}>
              <input type="radio" name="theme" value="system" checked={settings.theme === 'system'} onChange={(e) => onChange('theme', e.target.value)} />
              <div className="theme-preview system">
                <Monitor size={20} />
                <span>System</span>
              </div>
            </label>
          </div>
        </div>
      </fieldset>

      <fieldset>
        <legend>Layout Density</legend>
        <div className="setting-row">
          <div className="setting-info">
            <label>Density</label>
            <span className="setting-hint">Adjust spacing and component sizes</span>
          </div>
          <div className="density-options">
            {['compact', 'comfortable', 'spacious'].map(d => (
              <label key={d} className={`density-option ${settings.density === d ? 'active' : ''}`}>
                <input type="radio" name="density" value={d} checked={settings.density === d} onChange={(e) => onChange('density', e.target.value)} />
                <span>{d.charAt(0).toUpperCase() + d.slice(1)}</span>
              </label>
            ))}
          </div>
        </div>
      </fieldset>

      <fieldset>
        <legend>Animations</legend>
        <div className="setting-row">
          <div className="setting-info">
            <label>Enable Animations</label>
            <span className="setting-hint">Smooth transitions and micro-interactions</span>
          </div>
          <label className="toggle">
            <input type="checkbox" checked={settings.animations} onChange={(e) => onChange('animations', e.target.checked)} />
            <span className="toggle-slider" />
          </label>
        </div>
        <div className="setting-row">
          <div className="setting-info">
            <label>Reduced Motion</label>
            <span className="setting-hint">Minimize motion for accessibility (overrides animations)</span>
          </div>
          <label className="toggle">
            <input type="checkbox" checked={settings.reducedMotion} onChange={(e) => onChange('reducedMotion', e.target.checked)} />
            <span className="toggle-slider" />
          </label>
        </div>
      </fieldset>

      <fieldset>
        <legend>Preview</legend>
        <div className="theme-preview-card">
          <div className="preview-header">Dashboard Preview</div>
          <div className="preview-content">
            <div className="preview-stat">
              <span className="preview-label">Portfolio Value</span>
              <span className="preview-value">₹1.25 Cr</span>
            </div>
            <div className="preview-stat positive">
              <span className="preview-label">Daily P&L</span>
              <span className="preview-value">+₹2.34 L (+1.9%)</span>
            </div>
            <div className="preview-chart">
              <svg viewBox="0 0 200 60" preserveAspectRatio="none">
                <path d="M0,50 Q25,30 50,40 T100,25 T150,35 T200,20" stroke="var(--color-accent)" strokeWidth="2" fill="none" />
              </svg>
            </div>
          </div>
        </div>
      </fieldset>
    </div>
  )
}

function NotificationSettings({ settings, onChange }: GeneralSettingsProps) {
  return (
    <div className="settings-form">
      <fieldset>
        <legend>Desktop Notifications</legend>
        <div className="setting-row">
          <div className="setting-info">
            <label>Enable Desktop Notifications</label>
            <span className="setting-hint">Show system notifications for important events</span>
          </div>
          <label className="toggle">
            <input type="checkbox" checked={settings.desktopNotifications} onChange={(e) => onChange('desktopNotifications', e.target.checked)} />
            <span className="toggle-slider" />
          </label>
        </div>
        <div className="setting-row">
          <div className="setting-info">
            <label>Notification Sounds</label>
            <span className="setting-hint">Play sound when notifications arrive</span>
          </div>
          <label className="toggle">
            <input type="checkbox" checked={settings.soundEnabled} onChange={(e) => onChange('soundEnabled', e.target.checked)} />
            <span className="toggle-slider" />
          </label>
        </div>
      </fieldset>

      <fieldset>
        <legend>Alert Categories</legend>
        <AlertToggle label="Trade Execution Alerts" hint="Notifications when orders are filled or rejected" value={settings.tradeAlerts} onChange={(v) => onChange('tradeAlerts', v)} />
        <AlertToggle label="Risk Limit Alerts" hint="Warnings when portfolio approaches risk limits" value={settings.riskAlerts} onChange={(v) => onChange('riskAlerts', v)} />
        <AlertToggle label="Breaking News Alerts" hint="Market-moving news and announcements" value={settings.newsAlerts} onChange={(v) => onChange('newsAlerts', v)} />
        <AlertToggle label="Agent Activity Alerts" hint="Key agent decisions and voting activity" value={settings.agentAlerts} onChange={(v) => onChange('agentAlerts', v)} />
      </fieldset>

      <fieldset>
        <legend>Notification Preferences</legend>
        <div className="setting-row">
          <div className="setting-info">
            <label>Notification Position</label>
          </div>
          <select className="setting-select" defaultValue="top-right">
            <option value="top-right">Top Right</option>
            <option value="top-left">Top Left</option>
            <option value="bottom-right">Bottom Right</option>
            <option value="bottom-left">Bottom Left</option>
            <option value="center">Center</option>
          </select>
        </div>
        <div className="setting-row">
          <div className="setting-info">
            <label>Auto-dismiss Delay (seconds)</label>
          </div>
          <select className="setting-select" defaultValue="5">
            <option value="3">3 seconds</option>
            <option value="5">5 seconds</option>
            <option value="10">10 seconds</option>
            <option value="0">Never auto-dismiss</option>
          </select>
        </div>
      </fieldset>
    </div>
  )
}

function AlertToggle({ label, hint, value, onChange }: { label: string; hint: string; value: boolean; onChange: (value: boolean) => void }) {
  return (
    <div className="setting-row alert-toggle">
      <div className="setting-info">
        <label>{label}</label>
        <span className="setting-hint">{hint}</span>
      </div>
      <label className="toggle">
        <input type="checkbox" checked={value} onChange={(e) => onChange(e.target.checked)} />
        <span className="toggle-slider" />
      </label>
    </div>
  )
}

function TradingSettings({ settings, onChange }: GeneralSettingsProps) {
  return (
    <div className="settings-form">
      <fieldset>
        <legend>Default Order Settings</legend>
        <div className="setting-row">
          <div className="setting-info">
            <label>Default Order Type</label>
          </div>
          <select value={settings.defaultOrderType} onChange={(e) => onChange('defaultOrderType', e.target.value)} className="setting-select">
            <option value="MARKET">Market</option>
            <option value="LIMIT">Limit</option>
            <option value="STOP">Stop</option>
            <option value="STOP_LIMIT">Stop Limit</option>
          </select>
        </div>
        <div className="setting-row">
          <div className="setting-info">
            <label>Default Time in Force</label>
          </div>
          <select value={settings.defaultTimeInForce} onChange={(e) => onChange('defaultTimeInForce', e.target.value)} className="setting-select">
            <option value="DAY">DAY</option>
            <option value="GTC">GTC</option>
            <option value="IOC">IOC</option>
            <option value="FOK">FOK</option>
          </select>
        </div>
        <div className="setting-row">
          <div className="setting-info">
            <label>Default Quantity</label>
            <span className="setting-hint">Pre-fill quantity field with this value</span>
          </div>
          <input type="number" value={settings.defaultQuantity} onChange={(e) => onChange('defaultQuantity', parseInt(e.target.value))} className="setting-input" min="1" />
        </div>
      </fieldset>

      <fieldset>
        <legend>Order Confirmation</legend>
        <div className="setting-row">
          <div className="setting-info">
            <label>Show Cost Analysis</label>
            <span className="setting-hint">Display detailed cost breakdown before order submission</span>
          </div>
          <label className="toggle">
            <input type="checkbox" checked={settings.showCostAnalysis} onChange={(e) => onChange('showCostAnalysis', e.target.checked)} />
            <span className="toggle-slider" />
          </label>
        </div>
        <div className="setting-row">
          <div className="setting-info">
            <label>Confirm Order Submit</label>
            <span className="setting-hint">Require confirmation before sending orders to market</span>
          </div>
          <label className="toggle">
            <input type="checkbox" checked={settings.confirmOrderSubmit} onChange={(e) => onChange('confirmOrderSubmit', e.target.checked)} />
            <span className="toggle-slider" />
          </label>
        </div>
      </fieldset>

      <fieldset>
        <legend>Risk Controls</legend>
        <div className="setting-row">
          <div className="setting-info">
            <label>Max Position Size (% of portfolio)</label>
            <span className="setting-hint">Maximum single position as percentage of total portfolio</span>
          </div>
          <input type="number" value={settings.maxPositionSize} onChange={(e) => onChange('maxPositionSize', parseInt(e.target.value))} className="setting-input" min="1" max="50" step="1" />
        </div>
      </fieldset>

      <fieldset>
        <legend>Indian Market Costs (Reference)</legend>
        <div className="cost-reference">
          <div className="cost-item"><span>Brokerage</span><span>0.03% (Min ₹20)</span></div>
          <div className="cost-item"><span>STT (Delivery)</span><span>0.1%</span></div>
          <div className="cost-item"><span>STT (Intraday)</span><span>0.025%</span></div>
          <div className="cost-item"><span>Exchange Charges</span><span>0.00345%</span></div>
          <div className="cost-item"><span>SEBI Fee</span><span>0.0001%</span></div>
          <div className="cost-item"><span>Stamp Duty (Buy)</span><span>0.015%</span></div>
          <div className="cost-item"><span>GST</span><span>18% on brokerage + exchange</span></div>
          <div className="cost-item"><span>DP Charges (Sell)</span><span>₹13.50 per scrip</span></div>
        </div>
      </fieldset>
    </div>
  )
}

function AgentSettings({ settings, onChange }: GeneralSettingsProps) {
  return (
    <div className="settings-form">
      <fieldset>
        <legend>Agent Display</legend>
        <div className="setting-row">
          <div className="setting-info">
            <label>Show Agent Thoughts</label>
            <span className="setting-hint">Display agent reasoning in deliberation log</span>
          </div>
          <label className="toggle">
            <input type="checkbox" checked={settings.showAgentThoughts} onChange={(e) => onChange('showAgentThoughts', e.target.checked)} />
            <span className="toggle-slider" />
          </label>
        </div>
        <div className="setting-row">
          <div className="setting-info">
            <label>Show Voting Details</label>
            <span className="setting-hint">Display individual agent votes and weights</span>
          </div>
          <label className="toggle">
            <input type="checkbox" checked={settings.showVotingDetails} onChange={(e) => onChange('showVotingDetails', e.target.checked)} />
            <span className="toggle-slider" />
          </label>
        </div>
        <div className="setting-row">
          <div className="setting-info">
            <label>Auto-scroll Activity Feed</label>
            <span className="setting-hint">Automatically scroll to latest agent activity</span>
          </div>
          <label className="toggle">
            <input type="checkbox" checked={settings.autoScrollActivity} onChange={(e) => onChange('autoScrollActivity', e.target.checked)} />
            <span className="toggle-slider" />
          </label>
        </div>
        <div className="setting-row">
          <div className="setting-info">
            <label>Agent Refresh Rate (seconds)</label>
            <span className="setting-hint">How often to update agent status</span>
          </div>
          <select value={settings.agentRefreshRate} onChange={(e) => onChange('agentRefreshRate', parseInt(e.target.value))} className="setting-select">
            <option value={1}>1 second</option>
            <option value={5}>5 seconds</option>
            <option value={10}>10 seconds</option>
            <option value={30}>30 seconds</option>
          </select>
        </div>
      </fieldset>

      <fieldset>
        <legend>Agent Hierarchy (Reference)</legend>
        <div className="agent-hierarchy">
          <div className="hierarchy-level executive">
            <div className="hierarchy-node ceo">CEO</div>
            <div className="hierarchy-node cfo">CFO</div>
          </div>
          <div className="hierarchy-level risk">
            <div className="hierarchy-node risk">Risk Officer</div>
            <div className="hierarchy-node compliance">Compliance</div>
          </div>
          <div className="hierarchy-level research">
            <div className="hierarchy-node research-head">Head of Research</div>
            <div className="hierarchy-nodes-row">
              <div className="hierarchy-node fundamental">Fundamental</div>
              <div className="hierarchy-node technical">Technical</div>
              <div className="hierarchy-node macro">Macro</div>
            </div>
          </div>
          <div className="hierarchy-level trading">
            <div className="hierarchy-node head-trading">Head of Trading</div>
            <div className="hierarchy-nodes-row">
              <div className="hierarchy-node execution">Execution</div>
              <div className="hierarchy-node portfolio">Portfolio Mgr</div>
            </div>
          </div>
          <div className="hierarchy-legend">
            <span className="legend-item"><span className="legend-dot executive" /> Executive (Veto: CEO)</span>
            <span className="legend-item"><span className="legend-dot risk" /> Risk & Compliance (Veto)</span>
            <span className="legend-item"><span className="legend-dot research" /> Research</span>
            <span className="legend-item"><span className="legend-dot trading" /> Trading</span>
          </div>
        </div>
      </fieldset>
    </div>
  )
}

function DataSettings({ settings, onChange }: GeneralSettingsProps) {
  return (
    <div className="settings-form">
      <fieldset>
        <legend>Market Data Provider</legend>
        <div className="setting-row">
          <div className="setting-info">
            <label>Primary Data Provider</label>
            <span className="setting-hint">Select the primary source for market data</span>
          </div>
          <select value={settings.dataProvider} onChange={(e) => onChange('dataProvider', e.target.value)} className="setting-select">
            <option value="yahoo">Yahoo Finance (Free)</option>
            <option value="nse">NSE India (Free)</option>
            <option value="alpha_vantage">Alpha Vantage (API Key)</option>
            <option value="twelve_data">Twelve Data (API Key)</option>
            <option value="finnhub">Finnhub (API Key)</option>
          </select>
        </div>
        <div className="setting-row">
          <div className="setting-info">
            <label>Quote Frequency</label>
          </div>
          <select value={settings.quoteFrequency} onChange={(e) => onChange('quoteFrequency', e.target.value)} className="setting-select">
            <option value="realtime">Real-time (WebSocket)</option>
            <option value="1s">1 second</option>
            <option value="5s">5 seconds</option>
            <option value="15s">15 seconds</option>
            <option value="60s">1 minute</option>
          </select>
        </div>
      </fieldset>

      <fieldset>
        <legend>Chart Settings</legend>
        <div className="setting-row">
          <div className="setting-info">
            <label>Default Chart Timeframe</label>
          </div>
          <select value={settings.chartTimeframe} onChange={(e) => onChange('chartTimeframe', e.target.value)} className="setting-select">
            <option value="1m">1 Minute</option>
            <option value="5m">5 Minutes</option>
            <option value="15m">15 Minutes</option>
            <option value="1H">1 Hour</option>
            <option value="1D">1 Day</option>
            <option value="1W">1 Week</option>
            <option value="1M">1 Month</option>
          </select>
        </div>
      </fieldset>

      <fieldset>
        <legend>Caching</legend>
        <div className="setting-row">
          <div className="setting-info">
            <label>Cache Duration (seconds)</label>
            <span className="setting-hint">How long to cache API responses</span>
          </div>
          <input type="number" value={settings.cacheDuration} onChange={(e) => onChange('cacheDuration', parseInt(e.target.value))} className="setting-input" min="10" max="3600" step="10" />
        </div>
      </fieldset>

      <fieldset>
        <legend>API Keys Status</legend>
        <div className="api-status">
          <div className="api-item">
            <div className="api-info">
              <span className="api-name">Alpha Vantage</span>
              <span className="api-hint">Free tier: 25 requests/day</span>
            </div>
            <span className="api-status-badge missing">Not Configured</span>
          </div>
          <div className="api-item">
            <div className="api-info">
              <span className="api-name">NewsAPI</span>
              <span className="api-hint">Free tier: 100 requests/day</span>
            </div>
            <span className="api-status-badge missing">Not Configured</span>
          </div>
          <div className="api-item">
            <div className="api-info">
              <span className="api-name">Twelve Data</span>
              <span className="api-hint">Free tier: 800 requests/day</span>
            </div>
            <span className="api-status-badge missing">Not Configured</span>
          </div>
          <div className="api-item">
            <div className="api-info">
              <span className="api-name">Finnhub</span>
              <span className="api-hint">Free tier: 60 requests/minute</span>
            </div>
            <span className="api-status-badge missing">Not Configured</span>
          </div>
        </div>
        <div className="setting-row">
          <div className="setting-info">
            <label>Configure API Keys</label>
            <span className="setting-hint">Add keys to .env file for enhanced data</span>
          </div>
          <a href="#" className="btn secondary" target="_blank" rel="noopener noreferrer">
            <ExternalLink size={16} />
            <span>Edit .env</span>
          </a>
        </div>
      </fieldset>
    </div>
  )
}

function AdvancedSettings({ settings, onChange }: GeneralSettingsProps) {
  return (
    <div className="settings-form">
      <fieldset>
        <legend>Developer Options</legend>
        <div className="setting-row">
          <div className="setting-info">
            <label>Debug Mode</label>
            <span className="setting-hint">Enable verbose logging and debug panels</span>
          </div>
          <label className="toggle">
            <input type="checkbox" checked={settings.debugMode} onChange={(e) => onChange('debugMode', e.target.checked)} />
            <span className="toggle-slider" />
          </label>
        </div>
        <div className="setting-row">
          <div className="setting-info">
            <label>Log Level</label>
          </div>
          <select value={settings.logLevel} onChange={(e) => onChange('logLevel', e.target.value)} className="setting-select">
            <option value="debug">Debug</option>
            <option value="info">Info</option>
            <option value="warn">Warning</option>
            <option value="error">Error</option>
          </select>
        </div>
        <div className="setting-row">
          <div className="setting-info">
            <label>WebSocket Auto-reconnect</label>
            <span className="setting-hint">Automatically attempt to reconnect on disconnect</span>
          </div>
          <label className="toggle">
            <input type="checkbox" checked={settings.websocketReconnect} onChange={(e) => onChange('websocketReconnect', e.target.checked)} />
            <span className="toggle-slider" />
          </label>
        </div>
        <div className="setting-row">
          <div className="setting-info">
            <label>API Timeout (seconds)</label>
          </div>
          <input type="number" value={settings.apiTimeout} onChange={(e) => onChange('apiTimeout', parseInt(e.target.value))} className="setting-input" min="5" max="120" />
        </div>
      </fieldset>

      <fieldset>
        <legend>Data Management</legend>
        <div className="data-actions">
          <button className="btn secondary" onClick={exportSettings}>
            <Download size={18} />
            <span>Export Settings</span>
          </button>
          <button className="btn secondary" onClick={importSettings}>
            <Upload size={18} />
            <span>Import Settings</span>
          </button>
          <button className="btn danger" onClick={clearAllData}>
            <Trash2 size={18} />
            <span>Clear All Data</span>
          </button>
        </div>
      </fieldset>

      <fieldset>
        <legend>System Information</legend>
        <div className="system-info">
          <div className="info-row"><span>Version</span><span>1.0.0</span></div>
          <div className="info-row"><span>Build</span><span>2024.12.12</span></div>
          <div className="info-row"><span>Environment</span><span>Development</span></div>
          <div className="info-row"><span>Database</span><span>SQLite (Local)</span></div>
          <div className="info-row"><span>WebSocket</span><span>{settings.websocketReconnect ? 'Auto-reconnect' : 'Manual'}</span></div>
          <div className="info-row"><span>API Timeout</span><span>{settings.apiTimeout}s</span></div>
        </div>
      </fieldset>

      <fieldset>
        <legend>Danger Zone</legend>
        <div className="danger-zone">
          <div className="danger-item">
            <div className="danger-info">
              <h4>Reset Application</h4>
              <p>Clear all settings, cache, and local data. This cannot be undone.</p>
            </div>
            <button className="btn danger" onClick={resetApplication}>
              <AlertTriangle size={18} />
              <span>Reset Application</span>
            </button>
          </div>
          <div className="danger-item">
            <div className="danger-info">
              <h4>Clear Database</h4>
              <p>Remove all trading data, positions, orders, and agent history.</p>
            </div>
            <button className="btn danger" onClick={clearDatabase}>
              <Database size={18} />
              <span>Clear Database</span>
            </button>
          </div>
        </div>
      </fieldset>
    </div>
  )
}

function getDefaultSettings(): SettingsState {
  return {
    autoRefresh: true,
    refreshInterval: 30,
    confirmActions: true,
    compactMode: false,
    theme: 'dark' as 'dark' | 'light' | 'system',
    density: 'comfortable',
    animations: true,
    reducedMotion: false,
    desktopNotifications: true,
    soundEnabled: true,
    tradeAlerts: true,
    riskAlerts: true,
    newsAlerts: false,
    agentAlerts: true,
    defaultOrderType: 'LIMIT',
    defaultTimeInForce: 'DAY',
    defaultQuantity: 100,
    showCostAnalysis: true,
    confirmOrderSubmit: true,
    maxPositionSize: 10,
    showAgentThoughts: true,
    showVotingDetails: true,
    autoScrollActivity: true,
    agentRefreshRate: 5,
    dataProvider: 'yahoo',
    quoteFrequency: 'realtime',
    chartTimeframe: '1D',
    cacheDuration: 60,
    debugMode: false,
    logLevel: 'info',
    websocketReconnect: true,
    apiTimeout: 30,
  }
}

function saveSettings() {
  localStorage.setItem('investment-office-settings', JSON.stringify(getDefaultSettings()))
  alert('Settings saved! (Demo mode - not persisted to backend)')
}

function exportSettings() {
  const blob = new Blob([JSON.stringify(getDefaultSettings(), null, 2)], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = 'investment-office-settings.json'
  a.click()
  URL.revokeObjectURL(url)
}

function importSettings() {
  const input = document.createElement('input')
  input.type = 'file'
  input.accept = '.json'
  input.onchange = (e: Event) => {
    const target = e.target as HTMLInputElement
    const file = target.files?.[0]
    if (file) {
      const reader = new FileReader()
      reader.onload = (event) => {
        try {
          const settings = JSON.parse(event.target?.result as string)
          localStorage.setItem('investment-office-settings', JSON.stringify(settings))
          alert('Settings imported! Please refresh the page.')
        } catch {
          alert('Invalid settings file')
        }
      }
      reader.readAsText(file)
    }
  }
  input.click()
}

function clearAllData() {
  if (confirm('This will clear all local data including settings, cache, and preferences. Continue?')) {
    localStorage.clear()
    alert('All local data cleared. Please refresh the page.')
  }
}

function resetApplication() {
  if (confirm('This will reset the entire application to defaults. All data will be lost. Continue?')) {
    localStorage.clear()
    sessionStorage.clear()
    alert('Application reset. Please refresh the page.')
  }
}

function clearDatabase() {
  if (confirm('This will clear all trading data from the database. This cannot be undone. Continue?')) {
    alert('Database clear requested. (Demo mode - not connected to backend)')
  }
}