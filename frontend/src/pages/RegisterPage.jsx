import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import toast from 'react-hot-toast';
import { HiOutlineEye, HiOutlineEyeSlash } from 'react-icons/hi2';

export default function RegisterPage() {
  const [form, setForm] = useState({ username: '', email: '', password: '', passwordConfirm: '' });
  const [showPass, setShowPass] = useState(false);
  const [loading, setLoading] = useState(false);
  const { register } = useAuth();
  const navigate = useNavigate();

  const handleChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (form.password !== form.passwordConfirm) {
      toast.error('Passwords do not match');
      return;
    }
    setLoading(true);
    try {
      await register(form.username, form.email, form.password, form.passwordConfirm);
      toast.success('Account created!');
      navigate('/dashboard');
    } catch (err) {
      const errors = err.response?.data;
      const msg = errors ? Object.values(errors).flat().join(', ') : 'Registration failed';
      toast.error(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center px-4">
      <div className="absolute top-1/3 left-1/2 -translate-x-1/2 w-[400px] h-[400px] bg-purple-500/10 rounded-full blur-[100px] pointer-events-none" />

      <div className="glass-card p-8 w-full max-w-md animate-fade-in relative z-10">
        <div className="text-center mb-8">
          <h1 className="text-2xl font-bold gradient-text mb-2">Create Account</h1>
          <p className="text-dark-400 text-sm">Join DocQA and start exploring</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm text-dark-300 mb-1.5">Username</label>
            <input name="username" className="input-field" placeholder="Choose a username" value={form.username} onChange={handleChange} required />
          </div>
          <div>
            <label className="block text-sm text-dark-300 mb-1.5">Email</label>
            <input name="email" type="email" className="input-field" placeholder="your@email.com" value={form.email} onChange={handleChange} required />
          </div>
          <div>
            <label className="block text-sm text-dark-300 mb-1.5">Password</label>
            <div className="relative">
              <input name="password" type={showPass ? 'text' : 'password'} className="input-field pr-10" placeholder="Min 6 characters" value={form.password} onChange={handleChange} required />
              <button type="button" className="absolute right-3 top-1/2 -translate-y-1/2 text-dark-400 hover:text-dark-200" onClick={() => setShowPass(!showPass)}>
                {showPass ? <HiOutlineEyeSlash className="w-5 h-5" /> : <HiOutlineEye className="w-5 h-5" />}
              </button>
            </div>
          </div>
          <div>
            <label className="block text-sm text-dark-300 mb-1.5">Confirm Password</label>
            <input name="passwordConfirm" type="password" className="input-field" placeholder="Repeat your password" value={form.passwordConfirm} onChange={handleChange} required />
          </div>
          <button type="submit" className="btn-primary w-full" disabled={loading}>
            {loading ? 'Creating account...' : 'Create Account'}
          </button>
        </form>

        <p className="text-center text-dark-400 text-sm mt-6">
          Already have an account?{' '}
          <Link to="/login" className="text-primary-400 hover:text-primary-300 transition-colors">Sign in</Link>
        </p>
      </div>
    </div>
  );
}
