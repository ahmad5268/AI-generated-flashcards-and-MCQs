import React from 'react';
import { Home, FileText, Book, Brain, HelpCircle } from 'lucide-react';

const navItems = [
  { label: 'Dashboard', icon: <Home size={20} />, active: true },
  { label: 'All Notes', icon: <FileText size={20} />, active: false },
  { label: 'Flashcards', icon: <Book size={20} />, active: false },
  { label: 'MCQs', icon: <Brain size={20} />, active: false },
  { label: 'Help', icon: <HelpCircle size={20} />, active: false },
];

const Sidebar: React.FC = () => {
  return (
    <aside className="sidebar">
      <div className="sidebar-brand">STUDYFAST AI</div>
      <nav className="sidebar-nav">
        {navItems.map((item) => (
          <button
            key={item.label}
            className={`sidebar-nav-item ${item.active ? 'active' : ''}`}
          >
            <span className="sidebar-nav-icon">{item.icon}</span>
            <span>{item.label}</span>
          </button>
        ))}
      </nav>
    </aside>
  );
};

export default Sidebar; 