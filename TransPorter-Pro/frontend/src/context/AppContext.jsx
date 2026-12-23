import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import {
  clearLegacyClientStorage,
  extractApiErrorMessage,
  getRefreshToken,
  setAuthToken,
  setRefreshToken,
  setSelectedBranchHeader,
  setSessionHandlers,
} from '../services/apiClient';
import { transporterApi } from '../services/transporterApi';

const AppContext = createContext(null);

function getInitials(name) {
  if (!name || typeof name !== 'string') return 'U';
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return 'U';
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

export function AppProvider({ children }) {
  const [user, setUser] = useState(null);
  const [isAuthenticated, setIsAuthenticated] = useState(false);

  const [selectedBranchId, setSelectedBranchIdState] = useState('ALL');
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [notificationsOpen, setNotificationsOpen] = useState(false);

  // Live backend state — initialized strictly empty, never populated with fabricated data.
  const [branches, setBranches] = useState([]);
  const [branchPerformance, setBranchPerformance] = useState({});
  const [hubs, setHubs] = useState([]);
  const [vehicles, setVehicles] = useState([]);
  const [drivers, setDrivers] = useState([]);
  const [shipments] = useState([]);
  const [trips] = useState([]);
  const [invoices] = useState([]);
  const [notifications, setNotifications] = useState([]);

  const [loading, setLoading] = useState({
    branches: false,
    hubs: false,
    fleet: false,
    drivers: false,
  });
  const [errors, setErrors] = useState({
    branches: null,
    hubs: null,
    fleet: null,
    drivers: null,
  });

  useEffect(() => {
    clearLegacyClientStorage();
  }, []);

  const setSelectedBranch = useCallback((branchId) => {
    const next = branchId || 'ALL';
    setSelectedBranchIdState(next);
    setSelectedBranchHeader(next);
  }, []);

  const selectedBranch = useMemo(() => {
    if (selectedBranchId === 'ALL') return 'All Branches';
    const match = branches.find((b) => b.id === selectedBranchId);
    return match ? match.name : 'Selected Branch';
  }, [branches, selectedBranchId]);

  const clearOperationalState = useCallback(() => {
    setBranches([]);
    setBranchPerformance({});
    setHubs([]);
    setVehicles([]);
    setDrivers([]);
    setNotifications([]);
    setErrors({ branches: null, hubs: null, fleet: null, drivers: null });
    setSelectedBranch('ALL');
  }, [setSelectedBranch]);

  const refreshBranches = useCallback(async () => {
    if (!isAuthenticated) return;
    setLoading((prev) => ({ ...prev, branches: true }));
    setErrors((prev) => ({ ...prev, branches: null }));
    try {
      const resp = await transporterApi.branches.list();
      const items = resp?.data?.items || [];
      setBranches(items);

      // Load real aggregate metrics per branch without fabricating values on error.
      const perfEntries = await Promise.all(
        items.map(async (b) => {
          try {
            const pResp = await transporterApi.branches.performance(b.id);
            return [b.id, pResp.data];
          } catch {
            return [b.id, null];
          }
        }),
      );
      setBranchPerformance(Object.fromEntries(perfEntries.filter(([, val]) => val !== null)));
    } catch (err) {
      setBranches([]);
      setBranchPerformance({});
      setErrors((prev) => ({
        ...prev,
        branches: extractApiErrorMessage(err, 'Unable to load branches.'),
      }));
    } finally {
      setLoading((prev) => ({ ...prev, branches: false }));
    }
  }, [isAuthenticated]);

  const refreshHubs = useCallback(async () => {
    if (!isAuthenticated) return;
    setLoading((prev) => ({ ...prev, hubs: true }));
    setErrors((prev) => ({ ...prev, hubs: null }));
    try {
      const params = selectedBranchId !== 'ALL' ? { branch_id: selectedBranchId } : undefined;
      const resp = await transporterApi.hubs.list(params);
      setHubs(resp?.data?.items || []);
    } catch (err) {
      setHubs([]);
      setErrors((prev) => ({
        ...prev,
        hubs: extractApiErrorMessage(err, 'Unable to load distribution hubs.'),
      }));
    } finally {
      setLoading((prev) => ({ ...prev, hubs: false }));
    }
  }, [isAuthenticated, selectedBranchId]);

  const refreshFleet = useCallback(async () => {
    if (!isAuthenticated) return;
    setLoading((prev) => ({ ...prev, fleet: true }));
    setErrors((prev) => ({ ...prev, fleet: null }));
    try {
      const params = selectedBranchId !== 'ALL' ? { branch_id: selectedBranchId } : undefined;
      const resp = await transporterApi.fleet.list(params);
      setVehicles(resp?.data?.items || []);
    } catch (err) {
      setVehicles([]);
      setErrors((prev) => ({
        ...prev,
        fleet: extractApiErrorMessage(err, 'Unable to load vehicles.'),
      }));
    } finally {
      setLoading((prev) => ({ ...prev, fleet: false }));
    }
  }, [isAuthenticated, selectedBranchId]);

  const refreshDrivers = useCallback(async () => {
    if (!isAuthenticated) return;
    setLoading((prev) => ({ ...prev, drivers: true }));
    setErrors((prev) => ({ ...prev, drivers: null }));
    try {
      const params = selectedBranchId !== 'ALL' ? { branch_id: selectedBranchId } : undefined;
      const resp = await transporterApi.drivers.list(params);
      setDrivers(resp?.data?.items || []);
    } catch (err) {
      setDrivers([]);
      setErrors((prev) => ({
        ...prev,
        drivers: extractApiErrorMessage(err, 'Unable to load drivers.'),
      }));
    } finally {
      setLoading((prev) => ({ ...prev, drivers: false }));
    }
  }, [isAuthenticated, selectedBranchId]);

  useEffect(() => {
    if (!isAuthenticated) return;
    refreshBranches();
  }, [isAuthenticated, refreshBranches]);

  useEffect(() => {
    if (!isAuthenticated) return;
    refreshHubs();
    refreshFleet();
    refreshDrivers();
  }, [isAuthenticated, selectedBranchId, refreshHubs, refreshFleet, refreshDrivers]);

  const mapUserProfile = useCallback((profile) => ({
    id: profile.id,
    name: profile.full_name,
    email: profile.email,
    phone: profile.phone || null,
    role: profile.role,
    branchId: profile.branch_id,
    branchName: profile.branch_name,
    mfaEnabled: Boolean(profile.mfa_enabled),
    initials: getInitials(profile.full_name),
  }), []);

  const clearAuthSession = useCallback(() => {
    setAuthToken(null);
    setRefreshToken(null);
    clearLegacyClientStorage();
    setUser(null);
    setIsAuthenticated(false);
    clearOperationalState();
  }, [clearOperationalState]);

  useEffect(() => {
    setSessionHandlers({
      onSessionExpired: clearAuthSession,
      onTokenRotated: (data) => {
        if (data?.user) {
          setUser(mapUserProfile(data.user));
        }
      },
    });
    return () => setSessionHandlers({});
  }, [clearAuthSession, mapUserProfile]);

  const login = useCallback(async (email, password) => {
    const resp = await transporterApi.auth.login({ email: email.trim(), password });
    const data = resp.data;
    setAuthToken(data.access_token);
    setRefreshToken(data.refresh_token || null);
    const profile = data.user;
    setUser(mapUserProfile(profile));
    if (profile.branch_id && profile.role !== 'SUPER_ADMIN') {
      setSelectedBranch(profile.branch_id);
    } else {
      setSelectedBranch('ALL');
    }
    setIsAuthenticated(true);
    return profile;
  }, [mapUserProfile, setSelectedBranch]);

  const logout = useCallback(async () => {
    const currentRefresh = getRefreshToken();
    try {
      if (currentRefresh) {
        await transporterApi.auth.logout({ refresh_token: currentRefresh });
      }
    } catch {
      // Proceed clearing local session even if server logout call fails.
    } finally {
      clearAuthSession();
    }
  }, [clearAuthSession]);

  const logoutAll = useCallback(async () => {
    try {
      await transporterApi.auth.logoutAll();
    } catch {
      // Proceed clearing local session even if server call fails.
    } finally {
      clearAuthSession();
    }
  }, [clearAuthSession]);

  const updateProfile = useCallback(async (payload) => {
    const resp = await transporterApi.auth.updateMe(payload);
    setUser(mapUserProfile(resp.data));
    return resp.data;
  }, [mapUserProfile]);

  const changePassword = useCallback(async (payload) => {
    const resp = await transporterApi.auth.changePassword(payload);
    clearAuthSession();
    return resp.data;
  }, [clearAuthSession]);

  const markAllRead = useCallback(
    () => setNotifications((prev) => prev.map((n) => ({ ...n, read: true }))),
    [],
  );

  const unreadCount = useMemo(
    () => notifications.filter((n) => !n.read).length,
    [notifications],
  );

  const branchMatches = useCallback(
    (branchIdOrName) =>
      selectedBranchId === 'ALL' ||
      branchIdOrName === selectedBranchId ||
      branchIdOrName === selectedBranch,
    [selectedBranchId, selectedBranch],
  );

  const canManageResources =
    isAuthenticated && (user?.role === 'SUPER_ADMIN' || user?.role === 'BRANCH_MANAGER');
  const isSuperAdmin = isAuthenticated && user?.role === 'SUPER_ADMIN';

  const value = {
    user,
    isAuthenticated,
    isSuperAdmin,
    canManageResources,
    login,
    logout,
    logoutAll,
    updateProfile,
    changePassword,
    selectedBranchId,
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
    branches,
    branchPerformance,
    hubs,
    vehicles,
    drivers,
    shipments,
    trips,
    invoices,
    loading,
    errors,
    refreshBranches,
    refreshHubs,
    refreshFleet,
    refreshDrivers,
  };

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error('useApp must be used inside AppProvider');
  return ctx;
}
