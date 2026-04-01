import React from 'react';
import SignUpForm from '../components/Auth/SignUpForm';

const RegisterPage: React.FC = () => {
  return (
    <div className="auth-page">
      <div className="container">
        <div className="row justify-content-center">
          <div className="col-md-8 col-lg-6">
            <div className="text-center mb-5">
              <h1 className="main-title">StudyFast AI</h1>
              <p className="main-subtitle">Transform your notes into flashcards and quizzes instantly</p>
            </div>
            <SignUpForm />
          </div>
        </div>
      </div>
    </div>
  );
};

export default RegisterPage;