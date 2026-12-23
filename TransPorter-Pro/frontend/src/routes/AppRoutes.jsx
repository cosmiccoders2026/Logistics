import { Navigate, Route, Routes } from 'react-router-dom';
import { DashboardLayout } from '../layouts/DashboardLayout';
import LoginPage from '../pages/auth/LoginPage';
import OverviewDashboard from '../pages/admin/OverviewDashboard';
import BranchesPage from '../pages/branches/BranchesPage';
import FleetPage from '../pages/fleet/FleetPage';
import DriversPage from '../pages/drivers/DriversPage';
import ShipmentsPage from '../pages/shipments/ShipmentsPage';
import TripsPage from '../pages/trips/TripsPage';
import TrackingPage from '../pages/tracking/TrackingPage';
import HubsPage from '../pages/hubs/HubsPage';
import OptimizationPage from '../pages/optimization/OptimizationPage';
import BillingPage from '../pages/billing/BillingPage';
import ReportsPage from '../pages/reports/ReportsPage';
import SettingsPage from '../pages/admin/SettingsPage';

export default function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<DashboardLayout />}>
        <Route path="/" element={<OverviewDashboard />} />
        <Route path="/branches" element={<BranchesPage />} />
        <Route path="/fleet" element={<FleetPage />} />
        <Route path="/drivers" element={<DriversPage />} />
        <Route path="/shipments" element={<ShipmentsPage />} />
        <Route path="/trips" element={<TripsPage />} />
        <Route path="/tracking" element={<TrackingPage />} />
        <Route path="/hubs" element={<HubsPage />} />
        <Route path="/optimization" element={<OptimizationPage />} />
        <Route path="/billing" element={<BillingPage />} />
        <Route path="/reports" element={<ReportsPage />} />
        <Route path="/settings" element={<SettingsPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
