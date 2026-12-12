import { useState } from 'react';
import { Outlet, NavLink, useLocation } from 'react-router-dom';
import {
  LayoutDashboard,
  Users,
  BarChart2,
  TrendingUp,
  Briefcase,
  Settings,
  ChevronLeft,
  ChevronRight,
  Bell,
  Moon,
  Sun,
  Menu,
  X,
  Shield,
  Zap,
  Brain,
  Building2,
  DollarSign,
  Activity,
  AlertTriangle,
  CheckCircle,
  XCircle,
  Clock,
  MoreVertical,
  Search,
  RefreshCw,
  Download,
  Upload,
  Filter,
  Columns,
  Grid,
  List,
  Eye,
  EyeOff,
  Lock,
  Unlock,
  Key,
  Wifi,
  WifiOff,
  Server,
  Database,
  Cpu,
  HardDrive,
  Monitor,
  Smartphone,
  Tablet,
  Laptop,
  Watch,
  Headphones,
  Mic,
  Camera,
  Video,
  VideoOff,
  Volume2,
  VolumeX,
  Mic2,
  MicOff,
  ArrowUpRight,
  ArrowDownLeft,
  ArrowLeft,
  ArrowRight,
  ArrowUp,
  ArrowDown,
  Plus,
  Minus,
  Edit,
  Trash2,
  Copy,
  Share2,
  ExternalLink,
  Link2,
  Tag,
  Bookmark,
  Star,
  Heart,
  Flag,
  Mail,
  MessageSquare,
  Send,
  Inbox,
  Archive,
  Trash,
  Spam,
  Draft,
  Sent,
  Deleted,
  Important,
  Unread,
  Read,
  Attachment,
  Paperclip,
  Image,
  File,
  FileText,
  FileSpreadsheet,
  FileVideo,
  FileAudio,
  FileImage,
  FileCode,
  FileJson,
  FileCsv,
  FilePdf,
  FileZip,
  Folder,
  FolderOpen,
  FolderPlus,
  FolderMinus,
  FolderSearch,
  FolderSync,
  FolderLock,
  FolderUnlock,
  FolderKey,
  FolderHeart,
  FolderStar,
  FolderFlag,
  FolderMail,
  FolderMessage,
  FolderSend,
  FolderInbox,
  FolderArchive,
  FolderTrash,
  FolderSpam,
  FolderDraft,
  FolderSent,
  FolderDeleted,
  FolderImportant,
  FolderUnread,
  FolderRead,
  FolderAttachment,
  FolderPaperclip,
  FolderImage,
  FolderFile,
  FolderFileText,
  FolderFileSpreadsheet,
  FolderFileVideo,
  FolderFileAudio,
  FolderFileImage,
  FolderFileCode,
  FolderFileJson,
  FolderFileCsv,
  FolderFilePdf,
  FolderFileZip,
} from 'lucide-react';
import { useStore } from '../store';
import { useWebSocket } from '../hooks/useWebSocket';

const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
  { name: 'Agents', href: '/agents', icon: Users },
  { name: 'Research', href: '/research', icon: BarChart2 },
  { name: 'Trading', href: '/trading', icon: TrendingUp },
  { name: 'Portfolio', href: '/portfolio', icon: Briefcase },
  { name: 'Settings', href: '/settings', icon: Settings },
];

export function Layout() {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [theme, setTheme] = useStore(state => state.theme);
  const [notifications, setNotifications] = useState([]);
  const [showNotifications, setShowNotifications] = useState(false);
  const [showUserMenu, setShowUserMenu] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const location = useLocation();

  const { isConnected, lastMessage } = useWebSocket();

  const toggleTheme = () => {
    const newTheme = theme === 'dark' ? 'light' : 'dark';
    setTheme(newTheme);
    document.documentElement.setAttribute('data-theme', newTheme);
    localStorage.setItem('theme', newTheme);
  };

  useEffect(() => {
    const savedTheme = localStorage.getItem('theme') || 'dark';
    setTheme(savedTheme);
    document.documentElement.setAttribute('data-theme', savedTheme);
  }, []);

  const handleNotificationClick = (notification) => {
    if (notification.action) {
      notification.action();
    }
    setNotifications(prev => prev.filter(n => n.id !== notification.id));
  };

  return (
    <div className="layout">
      {/* Sidebar */}
      <aside
        className={`sidebar ${sidebarCollapsed ? 'sidebar-collapsed' : ''} ${!sidebarOpen ? 'hidden' : ''}`}
        role="navigation"
        aria-label="Main navigation"
      >
        <div className="flex items-center justify-between h-[var(--header-height)] px-4 border-b border-border-primary">
          {!sidebarCollapsed && (
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-gradient-primary flex items-center justify-center">
                <Shield className="w-5 h-5 text-white" />
              </div>
              <span className="font-semibold text-lg text-text-primary">Investment Office</span>
            </div>
          )}
          <button
            onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
            className="p-2 rounded-md text-text-secondary hover:text-text-primary hover:bg-bg-hover transition-colors"
            aria-label={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {sidebarCollapsed ? <ChevronRight className="w-5 h-5" /> : <ChevronLeft className="w-5 h-5" />}
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto p-4 space-y-1" aria-label="Navigation">
          {navigation.map((item) => {
            const Icon = item.icon;
            const isActive = location.pathname === item.href || location.pathname.startsWith(item.href + '/');
            return (
              <NavLink
                key={item.name}
                to={item.href}
                className={`flex items-center gap-3 px-3 py-2.5 rounded-lg transition-all ${
                  isActive
                    ? 'bg-gradient-primary text-white shadow-glow'
                    : 'text-text-secondary hover:text-text-primary hover:bg-bg-hover'
                } ${sidebarCollapsed ? 'justify-center' : ''}`}
                title={sidebarCollapsed ? item.name : undefined}
                aria-current={isActive ? 'page' : undefined}
              >
                <Icon className="w-5 h-5 flex-shrink-0" aria-hidden="true" />
                {!sidebarCollapsed && <span className="font-medium">{item.name}</span>}
              </NavLink>
            );
          })}
        </nav>

        <div className="p-4 border-t border-border-primary">
          <div className="flex items-center gap-3 px-3 py-2 rounded-lg bg-bg-tertiary">
            <div className={`w-2 h-2 rounded-full ${isConnected ? 'bg-accent-success' : 'bg-accent-danger'}`} />
            {!sidebarCollapsed && (
              <span className="text-xs text-text-secondary">
                {isConnected ? 'Connected' : 'Disconnected'}
              </span>
            )}
          </div>
        </div>
      </aside>

      {/* Mobile sidebar overlay */}
      {!sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-[calc(var(--z-sticky)-1)] md:hidden"
          onClick={() => setSidebarOpen(false)}
          aria-hidden="true"
        />
      )}

      {/* Main content */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Header */}
        <header className="header">
          <div className="flex items-center gap-4">
            <button
              onClick={() => setSidebarOpen(true)}
              className="md:hidden p-2 rounded-md text-text-secondary hover:text-text-primary hover:bg-bg-hover"
              aria-label="Open menu"
            >
              <Menu className="w-6 h-6" />
            </button>
            <h1 className="text-xl font-semibold text-text-primary hidden sm:block">
              {navigation.find(n => location.pathname === n.href || location.pathname.startsWith(n.href + '/'))?.name || 'Dashboard'}
            </h1>
          </div>

          <div className="flex items-center gap-4">
            {/* Search */}
            <div className="relative hidden lg:block">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-text-muted" />
              <input
                type="search"
                placeholder="Search symbols, agents, orders..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="input pl-10 w-72 bg-bg-tertiary border-border-primary text-text-primary placeholder-text-muted"
                aria-label="Search"
              />
            </div>

            {/* Theme toggle */}
            <button
              onClick={toggleTheme}
              className="p-2 rounded-lg text-text-secondary hover:text-text-primary hover:bg-bg-hover transition-colors"
              aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
            >
              {theme === 'dark' ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
            </button>

            {/* Connection status */}
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-bg-tertiary border border-border-primary">
              <div className={`w-2 h-2 rounded-full ${isConnected ? 'bg-accent-success' : 'bg-accent-danger'}`} />
              <span className="text-xs font-medium text-text-secondary">
                {isConnected ? 'Live' : 'Offline'}
              </span>
            </div>

            {/* Notifications */}
            <div className="relative">
              <button
                onClick={() => setShowNotifications(!showNotifications)}
                className="relative p-2 rounded-lg text-text-secondary hover:text-text-primary hover:bg-bg-hover transition-colors"
                aria-label="Notifications"
                aria-expanded={showNotifications}
              >
                <Bell className="w-5 h-5" />
                {notifications.length > 0 && (
                  <span className="absolute -top-1 -right-1 w-5 h-5 rounded-full bg-accent-danger text-white text-xs font-medium flex items-center justify-center">
                    {notifications.length > 9 ? '9+' : notifications.length}
                  </span>
                )}
              </button>

              {showNotifications && (
                <div className="absolute right-0 top-full mt-2 w-80 bg-bg-secondary border border-border-primary rounded-xl shadow-xl py-2 z-[var(--z-dropdown)] animate-slideDown">
                  <div className="px-4 py-3 border-b border-border-primary flex items-center justify-between">
                    <h3 className="font-semibold text-text-primary">Notifications</h3>
                    {notifications.length > 0 && (
                      <button
                        onClick={() => setNotifications([])}
                        className="text-xs text-text-muted hover:text-text-primary"
                      >
                        Clear all
                      </button>
                    )}
                  </div>
                  {notifications.length === 0 ? (
                    <div className="px-4 py-6 text-center text-text-muted">
                      No notifications
                    </div>
                  ) : (
                    <div className="max-h-96 overflow-y-auto">
                      {notifications.map((notification) => (
                        <button
                          key={notification.id}
                          onClick={() => handleNotificationClick(notification)}
                          className="w-full px-4 py-3 hover:bg-bg-hover text-left transition-colors border-b border-border-primary last:border-0"
                        >
                          <p className="font-medium text-text-primary">{notification.title}</p>
                          <p className="text-sm text-text-secondary mt-1">{notification.message}</p>
                          <p className="text-xs text-text-muted mt-1">{notification.time}</p>
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* User menu */}
            <div className="relative">
              <button
                onClick={() => setShowUserMenu(!showUserMenu)}
                className="flex items-center gap-2 p-1.5 rounded-lg hover:bg-bg-hover transition-colors"
                aria-label="User menu"
                aria-expanded={showUserMenu}
              >
                <div className="w-8 h-8 rounded-full bg-gradient-primary flex items-center justify-center">
                  <span className="text-white font-semibold text-sm">IO</span>
                </div>
                <span className="hidden sm:block text-sm font-medium text-text-primary">Admin</span>
                <ChevronDown className="w-4 h-4 text-text-muted" />
              </button>

              {showUserMenu && (
                <div className="absolute right-0 top-full mt-2 w-48 bg-bg-secondary border border-border-primary rounded-xl shadow-xl py-2 z-[var(--z-dropdown)] animate-slideDown">
                  <div className="px-4 py-3 border-b border-border-primary">
                    <p className="font-medium text-text-primary">Admin User</p>
                    <p className="text-sm text-text-secondary">admin@investmentoffice.com</p>
                  </div>
                  <NavLink
                    to="/settings"
                    className="flex items-center gap-2 px-4 py-2 text-text-secondary hover:text-text-primary hover:bg-bg-hover"
                  >
                    <Settings className="w-4 h-4" />
                    Settings
                  </NavLink>
                  <div className="border-t border-border-primary my-2" />
                  <button className="flex items-center gap-2 w-full px-4 py-2 text-text-secondary hover:text-text-primary hover:bg-bg-hover">
                    <Lock className="w-4 h-4" />
                    Lock
                  </button>
                  <button className="flex items-center gap-2 w-full px-4 py-2 text-accent-danger hover:bg-bg-hover">
                    <LogOut className="w-4 h-4" />
                    Sign out
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Main content */}
        <main className="main flex-1">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

// LogOut icon (not in lucide-react, creating inline)
function LogOut({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
      <polyline points="16 17 21 12 16 7" />
      <line x1="21" y1="12" x2="9" y2="12" />
    </svg>
  );
}