import { useState, useEffect } from 'react';
import { NavLink, useLocation, Outlet } from 'react-router-dom';
import {
  LayoutDashboard,
  Users,
  Brain,
  TrendingUp,
  Briefcase,
  Settings,
  ChevronLeft,
  ChevronRight,
  Building2,
  RefreshCw,
  MoreVertical,
} from 'lucide-react';
import { useStore } from '../store';

const NAV_ITEMS = [
  { path: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { path: '/agents', label: 'Agents', icon: Users },
  { path: '/research', label: 'Research', icon: Brain },
  { path: '/trading', label: 'Trading', icon: TrendingUp },
  { path: '/portfolio', label: 'Portfolio', icon: Briefcase },
  { path: '/settings', label: 'Settings', icon: Settings },
];

export function Layout() {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);
  const location = useLocation();
  const { wsConnected, setWsConnected } = useStore();

  useEffect(() => {
    const ws = new WebSocket(`ws://${window.location.host}/ws`);
    ws.onopen = () => setWsConnected(true);
    ws.onclose = () => setWsConnected(false);
    ws.onerror = () => setWsConnected(false);
    return () => ws.close();
  }, [setWsConnected]);

  return (
    <div className="min-h-screen bg-gray-950 flex">
      {/* Mobile sidebar overlay */}
      {mobileSidebarOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-40 lg:hidden"
          onClick={() => setMobileSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`
          fixed lg:static inset-y-0 left-0 z-50 bg-gray-900 border-r border-gray-800
          transition-transform duration-300 ease-out
          ${sidebarOpen ? 'w-64' : 'w-20'}
          ${mobileSidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'}
        `}
      >
        <div className="flex h-full flex-col">
          {/* Header */}
          <div className="flex h-16 items-center justify-between px-4 border-b border-gray-800">
            <div className="flex items-center gap-3">
              <Building2 className="w-8 h-8 text-blue-400" />
              {sidebarOpen && (
                <span className="font-bold text-lg text-white">Investment Office</span>
              )}
            </div>
            <button
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="p-1.5 rounded-lg hover:bg-gray-800 transition-colors lg:hidden"
            >
              {sidebarOpen ? <ChevronLeft className="w-5 h-5" /> : <ChevronRight className="w-5 h-5" />}
            </button>
          </div>

          {/* Navigation */}
          <nav className="flex-1 px-2 py-4 space-y-1 overflow-y-auto">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const isActive = location.pathname === item.path;
              return (
                <NavLink
                  key={item.path}
                  to={item.path}
                  onClick={() => setMobileSidebarOpen(false)}
                  className={`
                    flex items-center gap-3 px-3 py-2.5 rounded-lg transition-all
                    ${isActive
                      ? 'bg-blue-500/10 text-blue-400 border border-blue-500/20'
                      : 'text-gray-400 hover:bg-gray-800 hover:text-white'}
                    ${!sidebarOpen && 'justify-center'}
                  `}
                  title={sidebarOpen ? undefined : item.label}
                >
                  <Icon className="w-5 h-5 flex-shrink-0" />
                  {sidebarOpen && <span className="font-medium">{item.label}</span>}
                </NavLink>
              );
            })}
          </nav>

          {/* System Status */}
          <div className="p-4 border-t border-gray-800">
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider">
                System Status
              </span>
              <div className="flex items-center gap-1.5">
                <span className={`
                  w-2 h-2 rounded-full
                  ${wsConnected ? 'bg-green-400 animate-pulse' : 'bg-red-400'}
                `} />
                {sidebarOpen && (
                  <span className="text-xs text-gray-400">
                    {wsConnected ? 'Connected' : 'Disconnected'}
                  </span>
                )}
              </div>
            </div>

            {/* Quick stats */}
            {sidebarOpen && (
              <div className="grid grid-cols-2 gap-2">
                <div className="p-3 rounded-lg bg-gray-800/50 border border-gray-700">
                  <div className="text-xs text-gray-500">Active Agents</div>
                  <div className="text-2xl font-bold text-green-400">13</div>
                </div>
                <div className="p-3 rounded-lg bg-gray-800/50 border border-gray-700">
                  <div className="text-xs text-gray-500">Offices</div>
                  <div className="text-2xl font-bold text-blue-400">11</div>
                </div>
              </div>
            )}
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className={`
        flex-1 lg:ml-0
        ${sidebarOpen ? 'lg:ml-64' : 'lg:ml-20'}
        transition-all duration-300
      `}>
        <header className="sticky top-0 z-30 h-16 bg-gray-900/80 backdrop-blur-sm border-b border-gray-800">
          <div className="flex h-full items-center justify-between px-6">
            <h1 className="text-xl font-semibold text-white">
              {NAV_ITEMS.find(i => location.pathname === i.path)?.label || 'Dashboard'}
            </h1>
            <div className="flex items-center gap-4">
              <button className="p-2 rounded-lg hover:bg-gray-800 transition-colors" title="Refresh">
                <RefreshCw className="w-5 h-5 text-gray-400" />
              </button>
              <button className="p-2 rounded-lg hover:bg-gray-800 transition-colors" title="Notifications">
                <MoreVertical className="w-5 h-5 text-gray-400" />
              </button>
            </div>
          </div>
        </header>

        <div className="p-6">
          <Outlet />
        </div>
      </main>
    </div>
  );
}