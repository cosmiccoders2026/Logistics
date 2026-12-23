import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { ArrowRight, ShieldCheck, Truck } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { FormInput } from '../../components/forms/FormControls';

export default function LoginPage() {
  const { login } = useApp();
  const navigate = useNavigate();

  const [email, setEmail] = useState('ananya.k@transporterpro.example');
  const [password, setPassword] = useState('••••••••••••');
  const [branch, setBranch] = useState('All Branches');
  const [errors, setErrors] = useState({});

  const handleSubmit = (e) => {
    e.preventDefault();
    const nextErrors = {};
    if (!email.trim() || !email.includes('@')) {
      nextErrors.email = 'Enter a valid corporate email address.';
    }
    if (!password || password.trim().length < 6) {
      nextErrors.password = 'Password must be at least 6 characters.';
    }
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) return;

    login(email.trim(), branch);
    navigate('/');
  };

  return (
    <div className="tp-ambient-canvas min-h-screen flex items-center justify-center p-4 sm:p-8">
      <motion.div
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.35, ease: [0.16, 1, 0.3, 1] }}
        className="w-full max-w-4xl grid grid-cols-1 md:grid-cols-12 rounded-3xl overflow-hidden shadow-2xl shadow-teal-950/15 border border-white/80 bg-white"
      >
        <div className="md:col-span-5 tp-sidebar-bg text-white p-8 sm:p-10 flex flex-col justify-between gap-10">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-emerald-300/20 border border-emerald-200/30 flex items-center justify-center">
              <Truck className="w-5 h-5 text-emerald-200" />
            </div>
            <span className="font-display text-lg font-bold tracking-tight">TransPorter Pro</span>
          </div>

          <div className="space-y-4">
            <h1 className="font-display text-2xl sm:text-3xl font-bold leading-tight">
              Unified logistics operations across three branches
            </h1>
            <p className="text-sm text-teal-100/80 leading-relaxed">
              Manage FTL and PTL shipments, multi-shipment trips, weight and volume utilization,
              and district transfer hubs from a single control workspace.
            </p>
          </div>

          <div className="flex items-center gap-2.5 text-xs text-teal-100/80">
            <ShieldCheck className="w-4 h-4 text-emerald-300 shrink-0" />
            <span>Branches: Chennai · Madurai · Coimbatore</span>
          </div>
        </div>

        <div className="md:col-span-7 p-8 sm:p-10 flex flex-col justify-center">
          <div className="mb-7">
            <h2 className="font-display text-xl font-bold text-slate-900">Sign in to workspace</h2>
            <p className="mt-1 text-sm text-slate-500">
              Demonstration mode — sign in opens the interactive dashboard ready for FastAPI JWT integration.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            <FormInput
              label="Work Email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="name@company.com"
              error={errors.email}
            />
            <FormInput
              label="Password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter password"
              error={errors.password}
            />
            <FormInput
              label="Default Branch Scope"
              as="select"
              value={branch}
              onChange={(e) => setBranch(e.target.value)}
              options={['All Branches', 'Chennai', 'Madurai', 'Coimbatore']}
            />

            <button
              type="submit"
              className="w-full mt-2 inline-flex items-center justify-center gap-2 px-5 py-3 rounded-xl bg-[#0b3b42] hover:bg-[#105059] text-white text-sm font-semibold transition-colors shadow-lg shadow-teal-950/15"
            >
              Sign in to Dashboard
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>
        </div>
      </motion.div>
    </div>
  );
}
