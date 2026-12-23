import { Routes, Route } from 'react-router-dom';

/**
 * Top-level route registry. Feature routes will be wired progressively
 * as each domain page module is implemented.
 */
export default function AppRoutes() {
  return (
    <Routes>
      <Route
        path="*"
        element={
          <main style={{ padding: '2rem', fontFamily: 'system-ui, sans-serif' }}>
            <h1>TransPorter Pro</h1>
            <p>Frontend architecture foundation initialized.</p>
          </main>
        }
      />
    </Routes>
  );
}
