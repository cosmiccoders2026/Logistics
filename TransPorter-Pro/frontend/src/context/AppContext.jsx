import { createContext, useContext, useMemo, useState } from 'react';
import {
  BRANCHES,
  DEMO_NOTIFICATIONS,
  DISTRIBUTION_HUBS,
  INITIAL_DRIVERS,
  INITIAL_SHIPMENTS,
  INITIAL_TRIPS,
  INITIAL_VEHICLES,
  INVOICES,
} from '../data/mockData';

const AppContext = createContext(null);

export function AppProvider({ children }) {
  const [user, setUser] = useState({
    name: 'Ananya Krishnan',
    email: 'ananya.k@transporterpro.example',
    role: 'Operations Director',
    initials: 'AK',
  });
  const [isAuthenticated, setIsAuthenticated] = useState(true);
  const [selectedBranch, setSelectedBranch] = useState('All Branches');
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const [notifications, setNotifications] = useState(DEMO_NOTIFICATIONS);

  // Local demonstration state so interactive forms & tables persist across navigation
  const [vehicles, setVehicles] = useState(INITIAL_VEHICLES);
  const [drivers, setDrivers] = useState(INITIAL_DRIVERS);
  const [shipments, setShipments] = useState(INITIAL_SHIPMENTS);
  const [trips, setTrips] = useState(INITIAL_TRIPS);
  const [invoices, setInvoices] = useState(INVOICES);

  const login = (email, branchChoice) => {
    setUser((prev) => ({
      ...prev,
      email: email || prev.email,
      name: email ? email.split('@')[0].replace(/[._]/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase()) : prev.name,
    }));
    if (branchChoice) setSelectedBranch(branchChoice);
    setIsAuthenticated(true);
  };

  const logout = () => setIsAuthenticated(false);

  const markAllRead = () =>
    setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));

  const unreadCount = useMemo(
    () => notifications.filter((n) => !n.read).length,
    [notifications],
  );

  const branchMatches = (branchName) =>
    selectedBranch === 'All Branches' || branchName === selectedBranch;

  const value = {
    user,
    isAuthenticated,
    login,
    logout,
    selectedBranch,
    setSelectedBranch,
    branchMatches,
    sidebarCollapsed,
    setSidebarCollapsed,
    mobileMenuOpen,
    setMobileMenuOpen,
    notificationsOpen,
    setNotificationsOpen,
    notifications,
    unreadCount,
    markAllRead,
    branches: BRANCHES,
    hubs: DISTRIBUTION_HUBS,
    vehicles,
    setVehicles,
    drivers,
    setDrivers,
    shipments,
    setShipments,
    trips,
    setTrips,
    invoices,
    setInvoices,
  };

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error('useApp must be used inside AppProvider');
  return ctx;
}
