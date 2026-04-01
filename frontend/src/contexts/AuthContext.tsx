import { createContext, useContext, useEffect, useState, PropsWithChildren } from 'react';
import { Session, SupabaseClient } from '@supabase/supabase-js';
import { supabase } from '../supabaseClient';

// Define the shape of the context's value
interface AuthContextType {
  session: Session | null;
  supabase: SupabaseClient;
  loading: boolean;
}

// Create the context with a default value of null.
// We'll check for undefined in the hook to ensure it's used within a provider.
const AuthContext = createContext<AuthContextType | undefined>(undefined);

// Create the provider component
export const AuthProvider = ({ children }: PropsWithChildren) => {
  const [session, setSession] = useState<Session | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // 1. Fetch the user's session on initial load and set loading to false
    supabase.auth.getSession().then(({ data: { session } }) => {
      setSession(session);
      setLoading(false);
    });

    // 2. Listen for changes in authentication state (login, logout, etc.)
    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, session) => {
      setSession(session);
    });

    // 3. Cleanup the subscription when the component unmounts
    return () => subscription.unsubscribe();
  }, []);

  // The value provided to consuming components, now including the loading state.
  const value = {
    session,
    supabase,
    loading,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};

// Create a custom hook for easy access to the context from any component
export const useAuth = () => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};