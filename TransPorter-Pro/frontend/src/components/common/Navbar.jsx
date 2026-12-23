import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Bell, ChevronDown, ChevronRight, LogIn, LogOut, Menu, Settings, User } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { NAV_ITEMS } from './Sidebar';

export function Navbar() {
  const {
    user,
    isAuthenticated,
    branches,
    selectedBranchId,
    setSelectedBranch,
    setMobileMenuOpen,
    setNotificationsOpen,
    unreadCount,
    logout,
  } = useApp();
  const [profileOpen, setProfileOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();

  const currentNav =
    NAV_ITEMS.find((item) =>
      item.end ? location.pathname === item.to : location.pathname.startsWith(item.to),
    ) || NAV_ITEMS[0];

  const handleSignOut = async () => {
    setProfileOpen(false);
    await logout();
    navigate('/login');
  };

  return (
    <header className="tp-glass-panel sticky top-0 z-20 border-b border-slate-200/70">
      <div className="h-16 px-4 sm:px-6 flex items-center justify-between gap-4">
        <div className="flex items-center gap-3 min-w-0">
          <button
            type="button"
            onClick={() => setMobileMenuOpen(true)}
            aria-label="Open menu"
            className="lg:hidden w-9 h-9 rounded-xl bg-white border border-slate-200/80 flex items-center justify-center text-slate-700 shrink-0"
          >
            <Menu className="w-4 h-4" />
          </button>

          <nav aria-label="Breadcrumb" className="flex items-center gap-1.5 text-sm min-w-0">
            <Link to="/" className="text-slate-500 hover:text-slate-900 hidden sm:inline whitespace-nowrap">
              TransPorter Pro
            </Link>
            <ChevronRight className="w-3.5 h-3.5 text-slate-400 hidden sm:inline shrink-0" />
            <span className="font-display font-semibold text-slate-900 truncate">
              {currentNav.label}
            </span>
          </nav>
        </div>

        <div className="flex items-center gap-2.5 sm:gap-3 shrink-0">
          <div className="relative">
            <select
              aria-label="Select branch"
              value={selectedBranchId}
              onChange={(e) => setSelectedBranch(e.target.value)}
              disabled={!isAuthenticated || branches.length === 0}
              className="appearance-none bg-white border border-slate-200/90 rounded-xl pl-3 pr-8 py-2 text-xs font-semibold text-slate-800 hover:border-teal-700/40 focus:outline-none focus:ring-2 focus:ring-teal-700/20 cursor-pointer transition-colors disabled:opacity-60 disabled:cursor-not-allowed"
            >
              <option value="ALL">All Branches</option>
              {branches.map((branch) => (
                <option key={branch.id} value={branch.id}>
                  {branch.name}
                </option>
              ))}
            </select>
            <ChevronDown className="w-3.5 h-3.5 text-slate-500 absolute right-2.5 top-1/2 -translate-y-1/2 pointer-events-none" />
          </div>

          <button
            type="button"
            onClick={() => setNotificationsOpen(true)}
            aria-label="Open notifications"
            className="relative w-9 h-9 rounded-xl bg-white border border-slate-200/90 flex items-center justify-center text-slate-700 hover:bg-slate-50 transition-colors"
          >
            <Bell className="w-4 h-4" />
            {unreadCount > 0 ? (
              <span className="absolute -top-1 -right-1 min-w-[18px] h-[18px] px-1 rounded-full bg-[#0b3b42] text-white text-[10px] font-semibold flex items-center justify-center tabular-nums">
                {unreadCount}
              </span>
            ) : null}
          </button>

          {isAuthenticated && user ? (
            <div className="relative">
              <button
                type="button"
                onClick={() => setProfileOpen((o) => !o)}
                className="flex items-center gap-2 pl-1 pr-2 py-1 rounded-xl bg-white border border-slate-200/90 hover:bg-slate-50 transition-colors"
              >
                <div className="w-7 h-7 rounded-lg bg-[#0b3b42] text-white text-xs font-semibold flex items-center justify-center shrink-0">
                  {user.initials}
                </div>
                <span className="hidden sm:inline text-xs font-semibold text-slate-800 max-w-[120px] truncate">
                  {user.name}
                </span>
                <ChevronDown className="w-3.5 h-3.5 text-slate-500 hidden sm:inline" />
              </button>

              {profileOpen ? (
                <>
                  <div onClick={() => setProfileOpen(false)} className="fixed inset-0 z-30" />
                  <div className="absolute right-0 mt-2 w-56 z-40 bg-white rounded-2xl border border-slate-200/80 shadow-xl py-2 overflow-hidden">
                    <div className="px-4 py-2.5 border-b border-slate-100">
                      <div className="text-xs font-semibold text-slate-900 truncate">{user.name}</div>
                      <div className="text-[11px] text-slate-500 truncate">{user.role}</div>
                    </div>
                    <button
                      type="button"
                      onClick={() => {
                        setProfileOpen(false);
                        navigate('/settings');
                      }}
                      className="w-full px-4 py-2 text-left text-xs text-slate-700 hover:bg-slate-50 flex items-center gap-2.5"
                    >
                      <User className="w-3.5 h-3.5 text-slate-400" />
                      Profile & Account
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setProfileOpen(false);
                        navigate('/settings');
                      }}
                      className="w-full px-4 py-2 text-left text-xs text-slate-700 hover:bg-slate-50 flex items-center gap-2.5"
                    >
                      <Settings className="w-3.5 h-3.5 text-slate-400" />
                      Workspace Settings
                    </button>
                    <button
                      type="button"
                      onClick={handleSignOut}
                      className="w-full px-4 py-2 text-left text-xs text-rose-700 hover:bg-rose-50 flex items-center gap-2.5 border-t border-slate-100 mt-1 pt-2.5"
                    >
                      <LogOut className="w-3.5 h-3.5" />
                      Sign out
                    </button>
                  </div>
                </>
              ) : null}
            </div>
          ) : (
            <Link
              to="/login"
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#0b3b42] hover:bg-[#105059] text-white text-xs font-semibold transition-colors whitespace-nowrap"
            >
              <LogIn className="w-3.5 h-3.5" />
              Sign in
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}
