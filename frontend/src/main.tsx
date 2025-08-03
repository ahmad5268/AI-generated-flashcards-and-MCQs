import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './Pages/App';
import './index.css';

// Bootstrap JavaScript (optional - for interactive components)
import 'bootstrap/dist/js/bootstrap.bundle.min.js';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
