import React, { Suspense, lazy } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AuthProvider, useAuth } from './context/AuthContext';
import { FilterProvider, useFilters } from './context/FilterContext';
import { ToastProvider } from './context/ToastContext';
import { AppShell } from './components/layout/AppShell';
import { LoadingSkeleton } from './components/ui/Primitives';
import { LoginPage } from './pages/LoginPage';

const DashboardPage = lazy(() =>
  import('./pages/DashboardPage').then((m) => ({ default: m.DashboardPage }))
);
const ExplorerPage = lazy(() =>
  import('./pages/ExplorerPage').then((m) => ({ default: m.ExplorerPage }))
);
const RootCausePage = lazy(() =>
  import('./pages/RootCausePage').then((m) => ({ default: m.RootCausePage }))
);
const RepeatIntelligencePage = lazy(() =>
  import('./pages/RepeatIntelligencePage').then((m) => ({
    default: m.RepeatIntelligencePage,
  }))
);
const GeoDashboardPage = lazy(() =>
  import('./pages/GeoDashboardPage').then((m) => ({ default: m.GeoDashboardPage }))
);
const InterventionsPage = lazy(() =>
  import('./pages/InterventionsPage').then((m) => ({ default: m.InterventionsPage }))
);
const ImpactTrackerPage = lazy(() =>
  import('./pages/ImpactTrackerPage').then((m) => ({ default: m.ImpactTrackerPage }))
);
const WorkspacePage = lazy(() =>
  import('./pages/WorkspacePage').then((m) => ({ default: m.WorkspacePage }))
);
const DataGovernancePage = lazy(() =>
  import('./pages/DataGovernancePage').then((m) => ({ default: m.DataGovernancePage }))
);

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

const AuthenticatedApp: React.FC = () => {
  const { user, isLoading } = useAuth();
  const { activePage } = useFilters();

  if (isLoading) {
    return (
      <div className="mx-auto max-w-4xl p-8">
        <LoadingSkeleton rows={4} />
      </div>
    );
  }

  if (!user) {
    return <LoginPage />;
  }

  const renderPage = () => {
    switch (activePage) {
      case 'dashboard':
        return <DashboardPage />;
      case 'explorer':
        return <ExplorerPage />;
      case 'root-cause':
        return <RootCausePage />;
      case 'repeat':
        return <RepeatIntelligencePage />;
      case 'geo':
        return <GeoDashboardPage />;
      case 'interventions':
        return <InterventionsPage />;
      case 'impact':
        return <ImpactTrackerPage />;
      case 'workspace':
        return <WorkspacePage />;
      case 'governance':
        return <DataGovernancePage />;
      default:
        return <DashboardPage />;
    }
  };

  return (
    <AppShell>
      <Suspense fallback={<LoadingSkeleton rows={5} />}>{renderPage()}</Suspense>
    </AppShell>
  );
};

export function App(): React.ReactElement {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <FilterProvider>
          <ToastProvider>
            <AuthenticatedApp />
          </ToastProvider>
        </FilterProvider>
      </AuthProvider>
    </QueryClientProvider>
  );
}

export default App;
