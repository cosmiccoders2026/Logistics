import { NavLink, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  BarChart3,
  Building2,
  ChevronLeft,
  ChevronRight,
  Compass,
  CreditCard,
  LayoutDashboard,
  LogOut,
  MapPinned,
  Network,
  Package,
  Route,
  Settings,
  Truck,
  Users,
  X,
} from 'lucide-react';
import { useApp } from '../../context/AppContext';

export const NAV_ITEMS = [
  { to: '/', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/branches', label: 'Branches', icon: Building2 },
  { to: '/fleet', label: 'Fleet', icon: Truck },
  { to: '/drivers', label: 'Drivers', icon: Users },
  { to: '/shipments', label: 'Shipments', icon: Package },
  { to: '/trips', label: 'Trips & Dispatch', icon: Route },
  { to: '/tracking', label: 'Live Tracking', icon: MapPinned },
  { to: '/hubs', label: 'Distribution Hubs', icon: Network },
  { to: '/optimization', label: 'Optimization', icon: Compass },
  { to: '/billing', label: 'Billing & Finance', icon: CreditCard },
  { to: '/reports', label: 'Reports', icon: BarChart3 },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export function Sidebar() {
  const {
    sidebarCollapsed,
    setSidebarCollapsed,
    mobileMenuOpen,
    setMobileMenuOpen,
    logout,
  } = useApp();
  const navigate = useNavigate();

  const handleSignOut = () => {
    logout();
    setMobileMenuOpen(false);
    navigate('/login');
  };

  const renderContent = (isMobile = false) => {
    const collapsed = !isMobile && sidebarCollapsed;
    return (
      <div className="tp-sidebar-bg text-white h-full flex flex-col">
        <div className={`h-16 px-4 flex items-center border-b border-white/10 ${collapsed ? 'justify-center' : 'justify-between'}`}>
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="w-9 h-9 rounded-xl bg-emerald-300/20 border border-emerald-200/30 flex items-center justify-center shrink-0">
              <Truck className="w-[18px] h-[18px] text-emerald-200" />
            </div>
            {!collapsed ? (
              <span className="font-display text-[15px] font-bold tracking-tight whitespace-nowrap truncate">
                TransPorter Pro
              </span>
            ) : null}
          </div>
          {isMobile ? (
            <button
              type="button"
              onClick={() => setMobileMenuOpen(false)}
              aria-label="Close navigation"
              className="w-8 h-8 rounded-lg flex items-center justify-center text-white/80 hover:bg-white/10"
            >
              <X className="w-4 h-4" />
            </button>
          ) : null}
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              onClick={() => isMobile && setMobileMenuOpen(false)}
              title={collapsed ? label : undefined}
              className={({ isActive }) =>
                `group flex items-center gap-3 px-3 py-2.5 rounded-xl text-[13px] font-medium transition-colors whitespace-nowrap ${
                  collapsed ? 'justify-center' : ''
                } ${
                  isActive
                    ? 'bg-white/16 text-white shadow-sm'
                    : 'text-teal-100/80 hover:bg-white/10 hover:text-white'
                }`
              }
            >
              <Icon className="w-[18px] h-[18px] shrink-0" />
              {!collapsed ? <span className="truncate">{label}</span> : null}
            </NavLink>
          ))}
        </nav>

        <div className="p-3 border-t border-white/10 space-y-1.5">
          {!isMobile ? (
            <button
              type="button"
              onClick={() => setSidebarCollapsed((c) => !c)}
              className={`w-full flex items-center gap-3 px-3 py-2 rounded-xl text-xs font-medium text-teal-100/80 hover:bg-white/10 hover:text-white transition-colors ${
                collapsed ? 'justify-center' : ''
              }`}
            >
              {collapsed ? (
                <ChevronRight className="w-4 h-4 shrink-0" />
              ) : (
                <>
                  <ChevronLeft className="w-4 h-4 shrink-0" />
                  <span>Collapse sidebar</span>
                </>
              )}
            </button>
          ) : null}
          <button
            type="button"
            onClick={handleSignOut}
            className={`w-full flex items-center gap-3 px-3 py-2 rounded-xl text-xs font-medium text-teal-100/80 hover:bg-white/10 hover:text-white transition-colors ${
              collapsed ? 'justify-center' : ''
            }`}
          >
            <LogOut className="w-4 h-4 shrink-0" />
            {!collapsed ? <span>Sign out</span> : null}
          </button>
        </div>
      </div>
    );
  };

  return (
    <>
      <motion.aside
        animate={{ width: sidebarCollapsed ? 76 : 248 }}
        transition={{ duration: 0.24, ease: [0.16, 1, 0.3, 1] }}
        className="hidden lg:block shrink-0 h-screen sticky top-0 z-30 overflow-hidden shadow-xl shadow-teal-950/15"
      >
        {renderContent(false)}
      </motion.aside>

      {mobileMenuOpen ? (
        <div className="lg:hidden fixed inset-0 z-50 flex">
          <div
            onClick={() => setMobileMenuOpen(false)}
            className="fixed inset-0 bg-[#08272c]/50 backdrop-blur-xs"
          />
          <motion.aside
            initial={{ x: -260 }}
            animate={{ x: 0 }}
            exit={{ x: -260 }}
            transition={{ duration: 0.22, ease: [0.16, 1, 0.3, 1] }}
            className="relative z-10 w-64 max-w-[82vw] h-full shadow-2xl"
          >
            {renderContent(true)}
          </motion.aside>
        </div>
      ) : null}
    </>
  );
}
