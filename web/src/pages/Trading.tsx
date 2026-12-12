import { useState } from 'react'
import { useStore } from '../store'
import {
  Plus,
  RotateCcw,
  FileText,
  TrendingUp,
  X,
  AlertTriangle,
  ShoppingCart,
  Zap,
  Settings,
  Eye,
} from 'lucide-react'
import './Trading.css'

export function Trading() {
  const { portfolio, orders, trades, marketData } = useStore()
  const [activeTab, setActiveTab] = useState<'order-entry' | 'orders' | 'trades' | 'algorithms'>('order-entry')
  const [orderForm, setOrderForm] = useState({
    symbol: '',
    side: 'BUY' as 'BUY' | 'SELL',
    quantity: '',
    orderType: 'MARKET' as 'MARKET' | 'LIMIT' | 'STOP' | 'STOP_LIMIT',
    limitPrice: '',
    stopPrice: '',
    timeInForce: 'DAY' as 'DAY' | 'GTC' | 'IOC' | 'FOK',
    strategy: '',
  })
  const [selectedSymbol, setSelectedSymbol] = useState('RELIANCE')
  const [orderPreview, setOrderPreview] = useState<any>(null)

  const symbols = Object.keys(marketData).length > 0 ? Object.keys(marketData) : ['RELIANCE', 'TCS', 'HDFCBANK', 'INFY', 'ICICIBANK', 'BAJFINANCE', 'KOTAKBANK', 'LT', 'AXISBANK', 'SBIN']

  const handleSubmitOrder = async (e: React.FormEvent) => {
    e.preventDefault()
    // In real implementation, this would call the API
    console.log('Submit order:', orderForm)
    alert('Order submitted! (Demo mode - not connected to backend)')
  }

  const tabs = [
    { id: 'order-entry', label: 'Order Entry', icon: ShoppingCart },
    { id: 'orders', label: 'Open Orders', icon: FileText, count: orders.filter(o => ['PENDING', 'OPEN', 'PARTIAL'].includes(o.status)).length },
    { id: 'trades', label: 'Trade History', icon: TrendingUp, count: trades.length },
    { id: 'algorithms', label: 'Algo Orders', icon: Zap, count: 0 },
  ]

  return (
    <div className="trading-page">
      <div className="page-header">
        <div className="header-content">
          <h1>Trading Desk</h1>
          <p>Execute orders with institutional-grade algorithms and cost analysis</p>
        </div>
        <div className="header-status">
          <span className="market-status">Market: <strong>OPEN</strong></span>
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
            {tab.count !== undefined && <span className="tab-count">{tab.count}</span>}
          </button>
        ))}
      </div>

      <div className="trading-content">
        {activeTab === 'order-entry' && (
          <OrderEntryPanel
            orderForm={orderForm}
            setOrderForm={setOrderForm}
            selectedSymbol={selectedSymbol}
            setSelectedSymbol={setSelectedSymbol}
            symbols={symbols}
            marketData={marketData}
            orderPreview={orderPreview}
            setOrderPreview={setOrderPreview}
            portfolio={portfolio}
            onSubmit={handleSubmitOrder}
          />
        )}
        {activeTab === 'orders' && (
          <OrdersPanel orders={orders} />
        )}
        {activeTab === 'trades' && (
          <TradesPanel trades={trades} />
        )}
        {activeTab === 'algorithms' && (
          <AlgorithmsPanel />
        )}
      </div>
    </div>
  )
}

function OrderEntryPanel({
  orderForm, setOrderForm, selectedSymbol, setSelectedSymbol,
  symbols, marketData, orderPreview, setOrderPreview, portfolio, onSubmit
}: any) {
  const market = marketData[selectedSymbol]

  const handleSymbolChange = (symbol: string) => {
    setSelectedSymbol(symbol)
    setOrderForm((prev: typeof orderForm) => ({ ...prev, symbol }))
    recalculatePreview(symbol)
  }

  const recalculatePreview = (sym: string) => {
    const mkt = marketData[sym] || marketData[selectedSymbol]
    if (!mkt) return

    const qty = parseFloat(orderForm.quantity) || 0
    const price = orderForm.orderType === 'MARKET' ? mkt.price : (parseFloat(orderForm.limitPrice) || mkt.price)

    if (qty <= 0) {
      setOrderPreview(null)
      return
    }

    const grossValue = price * qty
    const brokerage = Math.max(grossValue * 0.0003, 20)
    const stt = grossValue * 0.001
    const exchangeCharge = grossValue * 0.0000345
    const sebiFee = grossValue * 0.000001
    const stampDuty = orderForm.side === 'BUY' ? grossValue * 0.00015 : 0
    const gst = (brokerage + exchangeCharge) * 0.18
    const dpCharges = orderForm.side === 'SELL' ? 13.5 : 0
    const totalCosts = brokerage + stt + exchangeCharge + sebiFee + stampDuty + gst + dpCharges
    const netValue = grossValue + (orderForm.side === 'BUY' ? totalCosts : -totalCosts)

    setOrderPreview({
      grossValue,
      brokerage,
      stt,
      exchangeCharge,
      sebiFee,
      stampDuty,
      gst,
      dpCharges,
      totalCosts,
      netValue,
      estimatedFill: price,
    })
  }

  return (
    <div className="order-entry-panel">
      <div className="order-main">
        <div className="symbol-selector">
          <label>Symbol</label>
          <div className="symbol-input-wrapper">
            <select
              value={selectedSymbol}
              onChange={(e) => handleSymbolChange(e.target.value)}
              className="symbol-select"
            >
              {symbols.map((sym: string) => (
                <option key={sym} value={sym}>
                  {sym} {marketData[sym] ? `₹${marketData[sym].price.toFixed(2)}` : ''}
                </option>
              ))}
            </select>
            {market && (
              <div className="symbol-quote">
                <span className="quote-price">₹${market.price.toFixed(2)}</span>
                <span className={`quote-change ${market.change >= 0 ? 'positive' : 'negative'}`}>
                  {market.change >= 0 ? '+' : ''}{market.change.toFixed(2)} ({market.change_pct >= 0 ? '+' : ''}{market.change_pct.toFixed(2)}%)
                </span>
              </div>
            )}
          </div>
        </div>

        <form onSubmit={onSubmit} className="order-form">
          <div className="form-row">
            <div className="form-group">
              <label>Side</label>
              <div className="side-buttons">
                <button
                  type="button"
                  className={`side-btn ${orderForm.side === 'BUY' ? 'active buy' : ''}`}
                  onClick={() => {
                    setOrderForm((prev: typeof orderForm) => ({ ...prev, side: 'BUY' }))
                    recalculatePreview(selectedSymbol)
                  }}
                >
                  BUY
                </button>
                <button
                  type="button"
                  className={`side-btn ${orderForm.side === 'SELL' ? 'active sell' : ''}`}
                  onClick={() => {
                    setOrderForm((prev: typeof orderForm) => ({ ...prev, side: 'SELL' }))
                    recalculatePreview(selectedSymbol)
                  }}
                >
                  SELL
                </button>
              </div>
            </div>

            <div className="form-group">
              <label>Order Type</label>
              <select
                value={orderForm.orderType}
                onChange={(e) => {
                  setOrderForm((prev: typeof orderForm) => ({ ...prev, orderType: e.target.value as 'MARKET' | 'LIMIT' | 'STOP' | 'STOP_LIMIT' }))
                  recalculatePreview(selectedSymbol)
                }}
                className="form-select"
              >
                <option value="MARKET">Market</option>
                <option value="LIMIT">Limit</option>
                <option value="STOP">Stop</option>
                <option value="STOP_LIMIT">Stop Limit</option>
              </select>
            </div>

            <div className="form-group">
              <label>Time in Force</label>
              <select
                value={orderForm.timeInForce}
                onChange={(e) => setOrderForm((prev: typeof orderForm) => ({ ...prev, timeInForce: e.target.value as 'DAY' | 'GTC' | 'IOC' | 'FOK' }))}
                className="form-select"
              >
                <option value="DAY">DAY</option>
                <option value="GTC">GTC</option>
                <option value="IOC">IOC</option>
                <option value="FOK">FOK</option>
              </select>
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label>Quantity</label>
              <div className="quantity-input">
                <input
                  type="number"
                  value={orderForm.quantity}
                  onChange={(e) => {
                    setOrderForm((prev: typeof orderForm) => ({ ...prev, quantity: e.target.value }))
                    recalculatePreview(selectedSymbol)
                  }}
                  placeholder="Enter quantity"
                  min="1"
                  step="1"
                  className="form-input"
                />
                <div className="qty-buttons">
                  <button type="button" onClick={() => adjustQty(100)}>+100</button>
                  <button type="button" onClick={() => adjustQty(1000)}>+1K</button>
                  <button type="button" onClick={() => adjustQty(-100)}>-100</button>
                </div>
              </div>
            </div>

            {(orderForm.orderType === 'LIMIT' || orderForm.orderType === 'STOP_LIMIT') && (
              <div className="form-group">
                <label>Limit Price (₹)</label>
                <input
                  type="number"
                  value={orderForm.limitPrice}
                  onChange={(e: React.ChangeEvent<HTMLInputElement>) => {
                    setOrderForm((prev: typeof orderForm) => ({ ...prev, limitPrice: e.target.value }))
                    recalculatePreview(selectedSymbol)
                  }}
                  placeholder="Limit price"
                  step="0.05"
                  min="0.05"
                  className="form-input"
                />
              </div>
            )}

            {(orderForm.orderType === 'STOP' || orderForm.orderType === 'STOP_LIMIT') && (
              <div className="form-group">
                <label>Stop Price (₹)</label>
                <input
                  type="number"
                  value={orderForm.stopPrice}
                  onChange={(e) => setOrderForm((prev: typeof orderForm) => ({ ...prev, stopPrice: e.target.value }))}
                  placeholder="Stop price"
                  step="0.05"
                  min="0.05"
                  className="form-input"
                />
              </div>
            )}
          </div>

          <div className="form-row">
            <div className="form-group">
              <label>Strategy (Optional)</label>
              <input
                type="text"
                value={orderForm.strategy}
                onChange={(e) => setOrderForm((prev: typeof orderForm) => ({ ...prev, strategy: e.target.value }))}
                placeholder="e.g., momentum_breakout"
                className="form-input"
              />
            </div>
          </div>

          <div className="form-actions">
            <button type="submit" className={`btn submit-btn ${orderForm.side.toLowerCase()}`} disabled={!orderForm.quantity || parseFloat(orderForm.quantity) <= 0}>
              <Zap size={18} />
              <span>Submit {orderForm.side} Order</span>
            </button>
            <button type="button" className="btn secondary" onClick={() => setOrderForm((prev: typeof orderForm) => ({ ...prev, quantity: '', limitPrice: '', stopPrice: '', strategy: '' }))}>
              <RotateCcw size={18} />
              <span>Clear</span>
            </button>
          </div>
        </form>
      </div>

      <div className="order-sidebar">
        {market && (
          <MarketDepthPanel symbol={selectedSymbol} market={market} />
        )}

        {orderPreview && (
          <CostAnalysisPanel preview={orderPreview} side={orderForm.side} portfolio={portfolio} />
        )}

        <QuickActionsPanel />
      </div>
    </div>
  )

  function adjustQty(delta: number) {
    setOrderForm((prev: typeof orderForm) => {
      const current = parseFloat(prev.quantity) || 0
      const newQty = Math.max(1, current + delta)
      return { ...prev, quantity: newQty.toString() }
    })
    // Recalculate preview will be triggered by the onChange handler
  }
}

function MarketDepthPanel({ symbol, market }: { symbol: string; market: any }) {
  return (
    <div className="panel-card">
      <div className="panel-header">
        <h3>Market Depth - {symbol}</h3>
      </div>
      <div className="depth-data">
        <div className="depth-side asks">
          <div className="depth-header">ASKS</div>
          <div className="depth-levels">
            {[1,2,3,4,5].map((i: number) => (
              <div key={i} className="depth-level ask">
                <span>₹${(market.ask + i * 0.05).toFixed(2)}</span>
                <span>{(Math.random() * 50000 + 10000).toFixed(0)}</span>
              </div>
            ))}
          </div>
        </div>
        <div className="spread">
          <div className="spread-value">Spread: ₹${(market.ask - market.bid).toFixed(2)}</div>
          <div className="spread-pct">({((market.ask - market.bid) / market.price * 100).toFixed(3)}%)</div>
        </div>
        <div className="depth-side bids">
          <div className="depth-levels">
            {[1,2,3,4,5].map((i: number) => (
              <div key={i} className="depth-level bid">
                <span>₹${(market.bid - i * 0.05).toFixed(2)}</span>
                <span>{(Math.random() * 50000 + 10000).toFixed(0)}</span>
              </div>
            ))}
          </div>
          <div className="depth-header">BIDS</div>
        </div>
      </div>
      <div className="market-stats">
        <div className="stat"><span>Open</span><strong>₹${market.price.toFixed(2)}</strong></div>
        <div className="stat"><span>High</span><strong>₹${market.high.toFixed(2)}</strong></div>
        <div className="stat"><span>Low</span><strong>₹${market.low.toFixed(2)}</strong></div>
        <div className="stat"><span>Volume</span><strong>${(market.volume / 1e5).toFixed(1)}L</strong></div>
      </div>
    </div>
  )
}

function CostAnalysisPanel({ preview, side, portfolio }: { preview: any; side: string; portfolio: any }) {
  const isBuy = side === 'BUY'
  const requiredCash = isBuy ? preview.netValue : 0
  const availableCash = portfolio?.cash_balance || 0
  const sufficient = availableCash >= requiredCash

  return (
    <div className="panel-card">
      <div className="panel-header">
        <h3>Cost Analysis</h3>
      </div>
      <div className="cost-breakdown">
        <div className="cost-row"><span>Gross Value</span><strong>₹${formatNumber(preview.grossValue)}</strong></div>
        <div className="cost-divider" />
        <div className="cost-row"><span>Brokerage</span><span>₹${preview.brokerage.toFixed(2)}</span></div>
        <div className="cost-row"><span>STT</span><span>₹${preview.stt.toFixed(2)}</span></div>
        <div className="cost-row"><span>Exchange Charges</span><span>₹${preview.exchangeCharge.toFixed(2)}</span></div>
        <div className="cost-row"><span>SEBI Fee</span><span>₹${preview.sebiFee.toFixed(4)}</span></div>
        <div className="cost-row"><span>Stamp Duty</span><span>₹${preview.stampDuty.toFixed(2)}</span></div>
        <div className="cost-row"><span>GST</span><span>₹${preview.gst.toFixed(2)}</span></div>
        <div className="cost-row"><span>DP Charges</span><span>₹${preview.dpCharges.toFixed(2)}</span></div>
        <div className="cost-divider" />
        <div className="cost-row total"><span>Total Costs</span><strong>₹${formatNumber(preview.totalCosts)}</strong></div>
        <div className="cost-row net"><span>Net {isBuy ? 'Debit' : 'Credit'}</span><strong>₹${formatNumber(preview.netValue)}</strong></div>
      </div>
      {isBuy && (
        <div className="cash-check">
          <div className={`check-row ${sufficient ? 'pass' : 'fail'}`}>
            <span>Available Cash</span>
            <strong>₹${formatNumber(availableCash)}</strong>
          </div>
          <div className={`check-row ${sufficient ? 'pass' : 'fail'}`}>
            <span>Required</span>
            <strong>₹${formatNumber(requiredCash)}</strong>
          </div>
          <div className={`check-row ${sufficient ? 'pass' : 'fail'}`}>
            <span>Remaining</span>
            <strong>₹${formatNumber(availableCash - requiredCash)}</strong>
          </div>
          {!sufficient && (
            <div className="insufficient-warning">
              <AlertTriangle size={16} />
              <span>Insufficient cash for this order</span>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

function QuickActionsPanel() {
  return (
    <div className="panel-card">
      <div className="panel-header">
        <h3>Quick Actions</h3>
      </div>
      <div className="quick-actions-grid">
        <button className="quick-action-btn">
          <Zap size={20} />
          <span>Square Off All</span>
        </button>
        <button className="quick-action-btn">
          <RotateCcw size={20} />
          <span>Rebalance</span>
        </button>
        <button className="quick-action-btn">
          <Settings size={20} />
          <span>Algo Orders</span>
        </button>
        <button className="quick-action-btn">
          <Eye size={20} />
          <span>Order History</span>
        </button>
      </div>
    </div>
  )
}

function OrdersPanel({ orders }: { orders: any[] }) {
  const openOrders = orders.filter(o => ['PENDING', 'OPEN', 'PARTIAL'].includes(o.status))

  return (
    <div className="orders-panel">
      <div className="panel-header">
        <h3>Open Orders ({openOrders.length})</h3>
      </div>
      <div className="table-wrapper">
        <table>
          <thead>
            <tr>
              <th>Order ID</th>
              <th>Symbol</th>
              <th>Side</th>
              <th>Type</th>
              <th>Qty</th>
              <th>Filled</th>
              <th>Price</th>
              <th>Status</th>
              <th>Strategy</th>
              <th>Time</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {openOrders.map((order, i) => (
              <tr key={i}>
                <td>#{order.id}</td>
                <td><strong>{order.symbol}</strong></td>
                <td><span className={`side-badge ${order.side.toLowerCase()}`}>{order.side}</span></td>
                <td>{order.order_type}</td>
                <td>{order.quantity.toLocaleString()}</td>
                <td>{order.filled_quantity.toLocaleString()}</td>
                <td>{order.limit_price ? `₹${order.limit_price}` : 'Market'}</td>
                <td><span className={`status-badge ${order.status.toLowerCase()}`}>{order.status}</span></td>
                <td>{order.strategy_name || '-'}</td>
                <td>{formatTime(order.submitted_at)}</td>
                <td>
                  <button className="icon-btn-sm danger" title="Cancel Order">
                    <X size={14} />
                  </button>
                </td>
              </tr>
            ))}
            {openOrders.length === 0 && (
              <tr>
                <td colSpan={11} className="empty-state">No open orders</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function TradesPanel({ trades }: { trades: any[] }) {
  return (
    <div className="trades-panel">
      <div className="panel-header">
        <h3>Trade History ({trades.length})</h3>
      </div>
      <div className="table-wrapper">
        <table>
          <thead>
            <tr>
              <th>Trade ID</th>
              <th>Symbol</th>
              <th>Side</th>
              <th>Qty</th>
              <th>Price</th>
              <th>Value</th>
              <th>Costs</th>
              <th>Net</th>
              <th>Strategy</th>
              <th>Time</th>
            </tr>
          </thead>
          <tbody>
            {trades.slice().reverse().map((trade, i) => (
              <tr key={i}>
                <td>#{trade.id}</td>
                <td><strong>{trade.symbol}</strong></td>
                <td><span className={`side-badge ${trade.side.toLowerCase()}`}>{trade.side}</span></td>
                <td>{trade.quantity.toLocaleString()}</td>
                <td>₹${trade.price.toFixed(2)}</td>
                <td>₹${formatNumber(trade.price * trade.quantity)}</td>
                <td>₹${formatNumber(trade.total_costs)}</td>
                <td className={trade.net_value >= 0 ? 'positive' : 'negative'}>
                  ₹${formatNumber(trade.net_value)}
                </td>
                <td>{trade.strategy_name || '-'}</td>
                <td>{formatTime(trade.executed_at)}</td>
              </tr>
            ))}
            {trades.length === 0 && (
              <tr>
                <td colSpan={10} className="empty-state">No trades yet</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function AlgorithmsPanel() {
  const algoOrders = [
    { id: 1, name: 'TWAP HDFCBANK BUY', symbol: 'HDFCBANK', side: 'BUY', totalQty: 50000, filled: 12500, slices: 10, interval: '5 min', status: 'RUNNING', avgPrice: 1567.40 },
    { id: 2, name: 'VWAP TCS SELL', symbol: 'TCS', side: 'SELL', totalQty: 25000, filled: 0, slices: 8, interval: 'Volume%', status: 'PENDING', avgPrice: null },
    { id: 3, name: 'POV RELIANCE BUY', symbol: 'RELIANCE', side: 'BUY', totalQty: 10000, filled: 3200, slices: 20, interval: '10%', status: 'RUNNING', avgPrice: 2456.80 },
    { id: 4, name: 'IS INFRAT BUY', symbol: 'INFRAT', side: 'BUY', totalQty: 15000, filled: 15000, slices: 12, interval: 'Adaptive', status: 'COMPLETED', avgPrice: 456.20 },
  ]

  return (
    <div className="algorithms-panel">
      <div className="panel-header">
        <h3>Algorithmic Orders</h3>
        <button className="btn secondary">
          <Plus size={18} />
          <span>New Algo</span>
        </button>
      </div>
      <div className="algo-grid">
        {algoOrders.map((algo, i) => (
          <div key={i} className="algo-card">
            <div className="algo-header">
              <h4>{algo.name}</h4>
              <span className={`algo-status ${algo.status.toLowerCase()}`}>{algo.status}</span>
            </div>
            <div className="algo-details">
              <div className="detail"><span>{algo.symbol}</span><strong>{algo.side}</strong></div>
              <div className="detail"><span>Total Qty</span><strong>{algo.totalQty.toLocaleString()}</strong></div>
              <div className="detail"><span>Filled</span><strong>{algo.filled.toLocaleString()}</strong></div>
              <div className="detail"><span>Progress</span><strong>{((algo.filled / algo.totalQty) * 100).toFixed(1)}%</strong></div>
              <div className="detail"><span>Slices</span><strong>{algo.slices}</strong></div>
              <div className="detail"><span>Interval</span><strong>{algo.interval}</strong></div>
              {algo.avgPrice && <div className="detail"><span>Avg Price</span><strong>₹${algo.avgPrice.toFixed(2)}</strong></div>}
            </div>
            <div className="algo-progress">
              <div className="progress-bar">
                <div className="progress-fill" style={{ width: `${(algo.filled / algo.totalQty) * 100}%` }} />
              </div>
            </div>
            <div className="algo-actions">
              <button className="icon-btn-sm" title="Pause">⏸</button>
              <button className="icon-btn-sm" title="Modify">✎</button>
              <button className="icon-btn-sm danger" title="Cancel">✕</button>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

function formatNumber(num: number): string {
  if (num >= 1e7) return (num / 1e7).toFixed(2) + 'Cr'
  if (num >= 1e5) return (num / 1e5).toFixed(2) + 'L'
  if (num >= 1e3) return (num / 1e3).toFixed(2) + 'K'
  return num.toFixed(2)
}

function formatTime(timestamp: string): string {
  const date = new Date(timestamp)
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}