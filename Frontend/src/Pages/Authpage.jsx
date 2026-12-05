import React, { useState } from 'react';
import API, { getApiErrorMessage } from '../Api/axios';

export default function AuthPage({ onLoginSuccess }) {
  const [isLogin, setIsLogin] = useState(true);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError('');
    setNotice('');
    setSubmitting(true);

    try {
      if (!isLogin) {
        await API.post('/auth/register', { email, password });
        setNotice('Registration successful. Sign in with your new account.');
        setIsLogin(true);
        setPassword('');
        return;
      }

      const form = new URLSearchParams();
      form.set('username', email);
      form.set('password', password);
      const { data } = await API.post('/auth/login', form, {
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      });

      if (!data.access_token) {
        throw new Error('The backend did not return an access token.');
      }

      localStorage.setItem('token', data.access_token);
      try {
        const profile = await API.get('/auth/me');
        onLoginSuccess(profile.data);
      } catch (profileError) {
        localStorage.removeItem('token');
        throw profileError;
      }
    } catch (requestError) {
      setError(getApiErrorMessage(requestError, 'Authentication failed.'));
    } finally {
      setSubmitting(false);
    }
  };

  const toggleMode = () => {
    setIsLogin((current) => !current);
    setError('');
    setNotice('');
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-900 px-4">
      <div className="max-w-md w-full bg-slate-800 border border-slate-700 rounded-xl p-8 shadow-2xl">
        <div className="text-center mb-6">
          <span className="text-4xl">??</span>
          <h2 className="text-2xl font-bold text-white mt-2">AI Traceability Platform</h2>
          <p className="text-slate-400 text-sm">{isLogin ? 'Login to your account' : 'Register new account'}</p>
        </div>

        {error && <div role="alert" className="bg-red-500/20 border border-red-500/50 text-red-300 text-sm p-3 rounded-lg mb-4">{error}</div>}
        {notice && <div role="status" className="bg-emerald-500/20 border border-emerald-500/50 text-emerald-300 text-sm p-3 rounded-lg mb-4">{notice}</div>}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="auth-email" className="block text-xs font-semibold text-slate-300 uppercase mb-1">Email</label>
            <input
              id="auth-email"
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-2 text-white focus:outline-none focus:border-blue-500"
            />
          </div>
          <div>
            <label htmlFor="auth-password" className="block text-xs font-semibold text-slate-300 uppercase mb-1">Password</label>
            <input
              id="auth-password"
              type="password"
              autoComplete={isLogin ? 'current-password' : 'new-password'}
              minLength={isLogin ? 1 : 10}
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-2 text-white focus:outline-none focus:border-blue-500"
            />
          </div>
          <button
            type="submit"
            disabled={submitting}
            className="w-full bg-blue-600 hover:bg-blue-500 disabled:opacity-60 text-white font-semibold py-2.5 rounded-lg transition-all shadow-lg shadow-blue-500/20"
          >
            {submitting ? 'Please wait...' : isLogin ? 'Login' : 'Register'}
          </button>
        </form>

        <div className="mt-6 text-center text-sm text-slate-400">
          {isLogin ? "Don't have an account?" : 'Already have an account?'}
          <button
            type="button"
            onClick={toggleMode}
            className="text-blue-400 hover:underline ml-2 font-medium"
          >
            {isLogin ? 'Register' : 'Login'}
          </button>
        </div>
      </div>
    </div>
  );
}
