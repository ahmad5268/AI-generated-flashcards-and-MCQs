import { Routes, Route, Outlet } from 'react-router-dom';
import StudyFastMain from '../components/StudyFastMain';
import LoginPage from './LoginPage';
import Navbar from '../components/Navbar';
import ProtectedRoute from '../components/ProtectedRoute'; 
import { Toaster } from 'sonner';

// A layout component to wrap pages that need the Navbar
const MainLayout = () => {
  return (
    <>
      <Navbar />
      <main className="container-fluid mt-4">
        <Outlet /> {/* This will render the matched child route component, e.g., StudyFastMain */}
      </main>
    </>
  );
};

const App = () => {
  return (
    // The AuthProvider and BrowserRouter are now in main.tsx, where they belong.
    <>
      {/* Add the Toaster component here for global notifications */}
      <Toaster position="top-right" richColors />
      <Routes>
        {/* Public route for login. The Supabase Auth UI handles both login and sign-up. */}
        <Route path="/login" element={<LoginPage />} />
        {/* Protected routes that are rendered within the MainLayout (which includes the Navbar) */}
        <Route element={<ProtectedRoute />}>
          <Route element={<MainLayout />}>
            <Route path="/" element={<StudyFastMain />} />
          </Route>
        </Route>
      </Routes>
    </>
  );
};

export default App;