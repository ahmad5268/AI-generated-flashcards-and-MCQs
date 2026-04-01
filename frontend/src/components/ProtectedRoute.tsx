import { Navigate, Outlet } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';

const ProtectedRoute = () => {
  const { session, loading } = useAuth();

  // While the AuthProvider is checking for a session (e.g., on page refresh),
  // it's best to show nothing or a loading spinner to prevent a flicker.
  if (loading) {
    return (
      <div className="vh-100 d-flex justify-content-center align-items-center">
        <div className="spinner-border" role="status">
          <span className="visually-hidden">Loading...</span>
        </div>
      </div>
    );
  }

  // If the session exists, render the nested child routes (e.g., MainLayout -> StudyFastMain).
  // The <Outlet /> component is the placeholder for these child routes.
  return session ? <Outlet /> : <Navigate to="/login" replace />;
};

export default ProtectedRoute;