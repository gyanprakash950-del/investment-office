import { useEffect, useState } from 'react';
import {
  TrendingUp,
  Zap,
  ShoppingCart,
  RotateCcw,
  Clock,
  XCircle,
  DollarSign,
  BarChart3,
  Plus,
  Minus,
  Send,
} from 'lucide-react';
import { useStore } from '../store';

interface Order {
  id: number;
  symbol: string;
  side: 'buy' | 'sell';
  quantity: number;
  price: number;
  order_type: 'market' | 'limit' | 'stop';
  status: 'pending' | 'filled' | 'partial' | 'cancelled' | 'rejected';
  algorithm: 'twap' | 'vwap' | 'pov' | 'is';
  agent_id: string;
  agent_name: string;
  created_at: string;
  filled_quantity: number;
  avg_fill_price: number;
}

interface Position {
  symbol: string;
  quantity: number;
  avg_price: number;
  current_price: number;
  pnl: number;
  pnl_pct: number;
  value: number;
}

export function Trading() {
  const { initialize } = useStore();
  const [orders, setOrders] = useState<Order[]>([]);
  const [positions, setPositions] = useState<Position[]>([]);
  const [activeTab, setActiveTab] = useState<'orders' | 'positions' | 'algorithms'>('orders');
  const [showOrderForm, setShowOrderForm] = useState(false);
  const [orderForm, setOrderForm] = useState({
    symbol: '',
    side: 'buy' as 'buy' | 'sell',
    quantity: 0,
    price: 0,
    order_type: 'market' as 'market' | 'limit' | 'stop',
    algorithm: 'twap' as 'twap' | 'vwap' | 'pov' | 'is',
  });

  useEffect(() => {
    initialize();
    // Mock data
    const mockOrders: Order[] = [
      {
        id: 1,
        symbol: 'RELIANCE',
        side: 'buy',
        quantity: 500,
        price: 2650,
        order_type: 'limit',
        status: 'filled',
        algorithm: 'twap',
        agent_id: 'trader_execution_001',
        agent_name: 'Amit Shah',
        created_at: new Date(Date.now() - 2 * 60 * 60 * 1000).toISOString(),
        filled_quantity: 500,
        avg_fill_price: 2648.50,
      },
      {
        id: 2,
        symbol: 'TCS',
        side: 'buy',
        quantity: 200,
        price: 3650,
        order_type: 'limit',
        status: 'partial',
        algorithm: 'vwap',
        agent_id: 'trader_execution_001',
        agent_name: 'Amit Shah',
        created_at: new Date(Date.now() - 1 * 60 * 60 * 1000).toISOString(),
        filled_quantity: 120,
        avg_fill_price: 3645.00,
      },
      {
        id: 3,
        symbol: 'INFY',
        side: 'sell',
        quantity: 300,
        price: 1480,
        order_type: 'market',
        status: 'filled',
        algorithm: 'is',
        agent_id: 'pm_equity_001',
        agent_name: 'Vikram Singh',
        created_at: new Date(Date.now() - 4 * 60 * 60 * 1000).toISOString(),
        filled_quantity: 300,
        avg_fill_price: 1482.00,
      },
      {
        id: 4,
        symbol: 'HDFCBANK',
        side: 'buy',
        quantity: 400,
        price: 1580,
        order_type: 'limit',
        status: 'pending',
        algorithm: 'pov',
        agent_id: 'trader_execution_001',
        agent_name: 'Amit Shah',
        created_at: new Date(Date.now() - 30 * 60 * 1000).toISOString(),
        filled_quantity: 0,
        avg_fill_price: 0,
      },
    ];
    setOrders(mockOrders);

    const mockPositions: Position[] = [
      { symbol: 'RELIANCE', quantity: 1500, avg_price: 2580, current_price: 2650, pnl: 105000, pnl_pct: 2.71, value: 3975000 },
      { symbol: 'TCS', quantity: 800, avg_price: 3580, current_price: 3650, pnl: 56000, pnl_pct: 1.96, value: 2920000 },
      { symbol: 'ICICIBANK', quantity: 2000, avg_price: 1020, current_price: 1085, pnl: 130000, pnl_pct: 6.37, value: 2170000 },
      { symbol: 'HDFCBANK', quantity: 1200, avg_price: 1560, current_price: 1580, pnl: 24000, pnl_pct: 1.28, value: 1896000 },
      { symbol: 'BAJFINANCE', quantity: 500, avg_price: 7200, current_price: 7450, pnl: 125000, pnl_pct: 3.47, value: 3725000 },
    ];
    setPositions(mockPositions);
  }, [initialize]);

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'filled': return 'text-green-400 bg-green-500/10';
      case 'partial': return 'text-yellow-400 bg-yellow-500/10';
      case 'pending': return 'text-blue-400 bg-blue-500/10';
      case 'cancelled': return 'text-gray-400 bg-gray-500/10';
      case 'rejected': return 'text-red-400 bg-red-500/10';
      default: return 'text-gray-400 bg-gray-500/10';
    }
  };

  const getSideBg = (side: string) => side === 'buy' ? 'bg-green-500/10 border-green-500/20' : 'bg-red-500/10 border-red-500/20';

  const totalPnl = positions.reduce((sum, p) => sum + p.pnl, 0);
  const totalValue = positions.reduce((sum, p) => sum + p.value, 0);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Trading Desk</h1>
          <p className="text-gray-400">Order management and execution monitoring</p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => setShowOrderForm(true)}
            className="px-4 py-2 rounded-lg bg-green-500/20 text-green-400 border border-green-500/30 hover:bg-green-500/30 transition-colors flex items-center gap-2"
          >
            <Plus className="w-5 h-5" />
            New Order
          </button>
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-5 rounded-xl bg-gray-900/50 border border-gray-800">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-400">Total Portfolio Value</p>
              <p className="text-2xl font-bold text-white">₹{(totalValue / 1e7).toFixed(2)} Cr</p>
            </div>
            <DollarSign className="w-8 h-8 text-green-400" />
          </div>
        </div>
        <div className="p-5 rounded-xl bg-gray-900/50 border border-gray-800">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-400">Total P&L</p>
              <p className={`text-2xl font-bold ${totalPnl >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                {totalPnl >= 0 ? '+' : ''}₹{totalPnl.toLocaleString()}
              </p>
            </div>
            <TrendingUp className="w-8 h-8 text-green-400" />
          </div>
        </div>
        <div className="p-5 rounded-xl bg-gray-900/50 border border-gray-800">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-400">Active Orders</p>
              <p className="text-2xl font-bold text-white">
                {orders.filter(o => o.status === 'pending' || o.status === 'partial').length}
              </p>
            </div>
            <Clock className="w-8 h-8 text-blue-400" />
          </div>
        </div>
        <div className="p-5 rounded-xl bg-gray-900/50 border border-gray-800">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-400">Open Positions</p>
              <p className="text-2xl font-bold text-white">{positions.length}</p>
            </div>
            <ShoppingCart className="w-8 h-8 text-purple-400" />
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex rounded-lg bg-gray-900/50 border border-gray-800 p-1">
        {(['orders', 'positions', 'algorithms'] as const).map(tab => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            className={`flex-1 py-2 px-4 rounded-md text-sm font-medium transition-colors ${
              activeTab === tab
                ? 'bg-blue-500/20 text-blue-400'
                : 'text-gray-400 hover:text-white'
            }`}
          >
            {tab.charAt(0).toUpperCase() + tab.slice(1)}
          </button>
        ))}
      </div>

      {/* Orders Tab */}
      {activeTab === 'orders' && (
        <div className="rounded-xl bg-gray-900/50 border border-gray-800 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-800 bg-gray-800/50">
                  {['Symbol', 'Side', 'Qty', 'Filled', 'Price', 'Avg Fill', 'Type', 'Algo', 'Agent', 'Status', 'Time', 'Actions'].map(col => (
                    <th key={col} className="px-4 py-3 text-left text-xs font-semibold text-gray-400 uppercase tracking-wider">
                      {col}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-800">
                {orders.map(order => (
                  <tr key={order.id} className="hover:bg-gray-800/50 transition-colors">
                    <td className="px-4 py-3">
                      <span className="font-mono font-medium text-white">{order.symbol}</span>
                    </td>
                    <td className="px-4 py-3">
                      <span className={`px-2 py-0.5 rounded text-xs font-medium ${getSideBg(order.side)}`}>
                        {order.side.toUpperCase()}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-gray-300 font-mono">{order.quantity.toLocaleString()}</td>
                    <td className="px-4 py-3 text-gray-300 font-mono">{order.filled_quantity.toLocaleString()}</td>
                    <td className="px-4 py-3 text-gray-300 font-mono">₹{order.price.toLocaleString()}</td>
                    <td className="px-4 py-3 text-gray-300 font-mono">
                      {order.avg_fill_price > 0 ? `₹${order.avg_fill_price.toLocaleString()}` : '-'}
                    </td>
                    <td className="px-4 py-3">
                      <span className="px-2 py-0.5 rounded text-xs bg-gray-700 text-gray-300">
                        {order.order_type.toUpperCase()}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <span className="px-2 py-0.5 rounded text-xs bg-purple-500/20 text-purple-400">
                        {order.algorithm.toUpperCase()}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-300">{order.agent_name}</td>
                    <td className="px-4 py-3">
                      <span className={`px-2 py-0.5 rounded text-xs font-medium ${getStatusColor(order.status)}`}>
                        {order.status.toUpperCase()}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-400">
                      {new Date(order.created_at).toLocaleTimeString()}
                    </td>
                    <td className="px-4 py-3">
                      {order.status === 'pending' || order.status === 'partial' ? (
                        <button className="p-1.5 hover:bg-red-500/20 text-red-400 rounded transition-colors" title="Cancel">
                          <XCircle className="w-4 h-4" />
                        </button>
                      ) : (
                        <span className="text-gray-500">-</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Positions Tab */}
      {activeTab === 'positions' && (
        <div className="rounded-xl bg-gray-900/50 border border-gray-800 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-800 bg-gray-800/50">
                  {['Symbol', 'Quantity', 'Avg Price', 'Current', 'Value', 'P&L', 'P&L %', 'Actions'].map(col => (
                    <th key={col} className="px-4 py-3 text-left text-xs font-semibold text-gray-400 uppercase tracking-wider">
                      {col}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-800">
                {positions.map(pos => (
                  <tr key={pos.symbol} className="hover:bg-gray-800/50 transition-colors">
                    <td className="px-4 py-3">
                      <span className="font-mono font-medium text-white">{pos.symbol}</span>
                    </td>
                    <td className="px-4 py-3 text-gray-300 font-mono">{pos.quantity.toLocaleString()}</td>
                    <td className="px-4 py-3 text-gray-300 font-mono">₹{pos.avg_price.toLocaleString()}</td>
                    <td className="px-4 py-3 text-white font-mono">₹{pos.current_price.toLocaleString()}</td>
                    <td className="px-4 py-3 text-white font-mono">₹{(pos.value / 1e5).toFixed(1)}L</td>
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
                      <div className="flex items-center gap-2">
                        <button className="p-1.5 hover:bg-green-500/20 text-green-400 rounded transition-colors" title="Add">
                          <Plus className="w-4 h-4" />
                        </button>
                        <button className="p-1.5 hover:bg-red-500/20 text-red-400 rounded transition-colors" title="Reduce">
                          <Minus className="w-4 h-4" />
                        </button>
                        <button className="p-1.5 hover:bg-blue-500/20 text-blue-400 rounded transition-colors" title="Close">
                          <RotateCcw className="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Algorithms Tab */}
      {activeTab === 'algorithms' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {[
            { id: 'twap', name: 'TWAP', desc: 'Time-Weighted Average Price - Execute evenly over time', icon: Clock },
            { id: 'vwap', name: 'VWAP', desc: 'Volume-Weighted Average Price - Follow market volume profile', icon: BarChart3 },
            { id: 'pov', name: 'POV', desc: 'Percentage of Volume - Participate at fixed % of market volume', icon: TrendingUp },
            { id: 'is', name: 'Implementation Shortfall', desc: 'Minimize market impact vs arrival price', icon: Zap },
          ].map(algo => (
            <div key={algo.id} className="p-5 rounded-xl bg-gray-900/50 border border-gray-800 hover:border-gray-700 transition-colors">
              <div className="flex items-start gap-4">
                <div className="p-3 rounded-xl bg-purple-500/10 text-purple-400">
                  <algo.icon className="w-6 h-6" />
                </div>
                <div className="flex-1">
                  <h3 className="font-semibold text-white">{algo.name}</h3>
                  <p className="text-sm text-gray-400 mt-1">{algo.desc}</p>
                  <div className="mt-3 flex items-center gap-3 text-xs text-gray-500">
                    <span className="px-2 py-0.5 rounded bg-gray-700">Best for: Large orders</span>
                    <span className="px-2 py-0.5 rounded bg-gray-700">Low urgency</span>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Order Form Modal */}
      {showOrderForm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div className="absolute inset-0 bg-black/70" onClick={() => setShowOrderForm(false)} />
          <div className="relative w-full max-w-md bg-gray-900 border border-gray-700 rounded-xl p-6">
            <div className="flex items-center justify-between mb-6">
              <h2 className="text-xl font-bold text-white">New Order</h2>
              <button onClick={() => setShowOrderForm(false)} className="p-2 hover:bg-gray-800 rounded-lg transition-colors">
                <XCircle className="w-5 h-5 text-gray-400" />
              </button>
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-sm text-gray-400 mb-1">Symbol</label>
                <input
                  type="text"
                  value={orderForm.symbol}
                  onChange={e => setOrderForm({ ...orderForm, symbol: e.target.value.toUpperCase() })}
                  className="w-full px-4 py-2 rounded-lg bg-gray-800 border border-gray-700 text-white placeholder-gray-500 focus:border-blue-500 focus:outline-none"
                  placeholder="RELIANCE"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm text-gray-400 mb-1">Side</label>
                  <select
                    value={orderForm.side}
                    onChange={e => setOrderForm({ ...orderForm, side: e.target.value as 'buy' | 'sell' })}
                    className="w-full px-4 py-2 rounded-lg bg-gray-800 border border-gray-700 text-white focus:border-blue-500 focus:outline-none"
                  >
                    <option value="buy">Buy</option>
                    <option value="sell">Sell</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm text-gray-400 mb-1">Order Type</label>
                  <select
                    value={orderForm.order_type}
                    onChange={e => setOrderForm({ ...orderForm, order_type: e.target.value as 'market' | 'limit' | 'stop' })}
                    className="w-full px-4 py-2 rounded-lg bg-gray-800 border border-gray-700 text-white focus:border-blue-500 focus:outline-none"
                  >
                    <option value="market">Market</option>
                    <option value="limit">Limit</option>
                    <option value="stop">Stop</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm text-gray-400 mb-1">Quantity</label>
                  <input
                    type="number"
                    value={orderForm.quantity}
                    onChange={e => setOrderForm({ ...orderForm, quantity: parseInt(e.target.value) || 0 })}
                    className="w-full px-4 py-2 rounded-lg bg-gray-800 border border-gray-700 text-white placeholder-gray-500 focus:border-blue-500 focus:outline-none"
                    placeholder="100"
                  />
                </div>
                <div>
                  <label className="block text-sm text-gray-400 mb-1">Price (Limit/Stop)</label>
                  <input
                    type="number"
                    step="0.01"
                    value={orderForm.price}
                    onChange={e => setOrderForm({ ...orderForm, price: parseFloat(e.target.value) || 0 })}
                    className="w-full px-4 py-2 rounded-lg bg-gray-800 border border-gray-700 text-white placeholder-gray-500 focus:border-blue-500 focus:outline-none"
                    placeholder="2650.00"
                    disabled={orderForm.order_type === 'market'}
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm text-gray-400 mb-1">Algorithm</label>
                <select
                  value={orderForm.algorithm}
                  onChange={e => setOrderForm({ ...orderForm, algorithm: e.target.value as 'twap' | 'vwap' | 'pov' | 'is' })}
                  className="w-full px-4 py-2 rounded-lg bg-gray-800 border border-gray-700 text-white focus:border-blue-500 focus:outline-none"
                >
                  <option value="twap">TWAP</option>
                  <option value="vwap">VWAP</option>
                  <option value="pov">POV</option>
                  <option value="is">Implementation Shortfall</option>
                </select>
              </div>

              <div className="flex gap-3 pt-4">
                <button
                  onClick={() => setShowOrderForm(false)}
                  className="flex-1 px-4 py-2 rounded-lg bg-gray-800 border border-gray-700 text-gray-400 hover:text-white transition-colors"
                >
                  Cancel
                </button>
                <button
                  onClick={() => {
                    // Submit order logic here
                    setShowOrderForm(false);
                  }}
                  className="flex-1 px-4 py-2 rounded-lg bg-green-500/20 text-green-400 border border-green-500/30 hover:bg-green-500/30 transition-colors flex items-center justify-center gap-2"
                >
                  <Send className="w-4 h-4" />
                  Submit Order
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}