import { Auth } from '@supabase/auth-ui-react';
import { ThemeSupa } from '@supabase/auth-ui-shared';
import { useAuth } from '../contexts/AuthContext';

const LoginPage = () => {
  const { supabase } = useAuth();

  if (!supabase) {
    // A simple loading state while the Supabase client is initializing
    return (
      <div className="container-fluid d-flex justify-content-center align-items-center vh-100">
        <div>Loading...</div>
      </div>
    );
  }

  return (
    <div className="container-fluid d-flex justify-content-center align-items-center vh-100 bg-light">
      <div className="card shadow-lg p-4" style={{ width: '100%', maxWidth: '420px' }}>
        <div className="card-body">
          {/* Title and subtitle from your design */}
          <div className="text-center mb-4">
            <h1 className="main-title h2">StudyFast AI</h1>
            <p className="main-subtitle text-muted">
              Transform your notes into flashcards and quizzes instantly
            </p>
          </div>

          {/* Supabase's pre-built Auth component handles login, signup, and password reset */}
          <Auth
            supabaseClient={supabase}
            appearance={{ theme: ThemeSupa }}
            providers={['google', 'github']} // Optional: Add social providers like Google
            theme="dark"
          />
        </div>
      </div>
    </div>
  );
};

export default LoginPage;