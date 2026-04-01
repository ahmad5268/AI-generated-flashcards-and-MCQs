import { createClient } from '@supabase/supabase-js'

// Get Supabase URL and anon key from environment variables
const supabaseUrl = import.meta.env.VITE_SUPABASE_URL;
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY;

// A robust check to ensure your app doesn't start without the necessary keys.
if (!supabaseUrl || !supabaseAnonKey) {
  throw new Error('Supabase URL and/or anon key are missing from environment variables. Please check your .env file.');
}

// Create and export the Supabase client. This is the single instance
// that the rest of your application will use.
export const supabase = createClient(supabaseUrl, supabaseAnonKey);
