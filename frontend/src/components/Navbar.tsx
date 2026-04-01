import React from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useNavigate } from 'react-router-dom';
import { LogOut, BrainCircuit } from 'lucide-react';

const Navbar: React.FC = () => {
  const { session, supabase } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    const { error } = await supabase.auth.signOut();
    if (error) {
      console.error('Error logging out:', error);
    } else {
      // Redirect to login page after successful logout
      navigate('/login');
    }
  };

  return (
    <nav className="navbar navbar-expand-lg navbar-dark bg-dark">
      <div className="container-fluid">
        <a className="navbar-brand d-flex align-items-center" href="/">
          <BrainCircuit className="me-2" />
          StudyFast AI
        </a>
        <div className="d-flex align-items-center">
          {session ? (
            <>
              <span className="navbar-text me-3">
                Signed in as: {session.user.email}
              </span>
              <button onClick={handleLogout} className="btn btn-outline-light d-flex align-items-center gap-2">
                <LogOut size={18} />
                Logout
              </button>
            </>
          ) : (
            <span className="navbar-text">Not signed in</span>
          )}
        </div>
      </div>
    </nav>
  );
};

export default Navbar;