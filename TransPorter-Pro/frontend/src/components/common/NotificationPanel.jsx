import { AnimatePresence, motion } from 'framer-motion';
import { Bell, CheckCheck, X } from 'lucide-react';
import { useApp } from '../../context/AppContext';

export function NotificationPanel() {
  const {
    notifications,
    notificationsOpen,
    setNotificationsOpen,
    markAllRead,
    branchMatches,
  } = useApp();

  const visible = notifications.filter((n) => branchMatches(n.branch));

  return (
    <AnimatePresence>
      {notificationsOpen ? (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={() => setNotificationsOpen(false)}
            className="fixed inset-0 z-40 bg-[#08272c]/20"
          />
          <motion.aside
            initial={{ opacity: 0, x: 24 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: 24 }}
            transition={{ duration: 0.22, ease: [0.16, 1, 0.3, 1] }}
            className="fixed top-4 right-4 bottom-4 z-50 w-[min(380px,calc(100vw-2rem))] bg-white/95 backdrop-blur-xl rounded-2xl border border-slate-200/80 shadow-2xl flex flex-col overflow-hidden"
          >
            <div className="px-5 py-4 flex items-center justify-between border-b border-slate-100">
              <div className="flex items-center gap-2.5">
                <Bell className="w-4 h-4 text-[#0b3b42]" />
                <h2 className="font-display text-sm font-bold text-slate-900">Alerts & Notifications</h2>
              </div>
              <div className="flex items-center gap-2">
                {visible.length > 0 ? (
                  <button
                    type="button"
                    onClick={markAllRead}
                    className="inline-flex items-center gap-1 px-2.5 py-1 text-[11px] font-medium text-teal-800 hover:bg-teal-50 rounded-lg transition-colors"
                  >
                    <CheckCheck className="w-3.5 h-3.5" />
                    Mark read
                  </button>
                ) : null}
                <button
                  type="button"
                  onClick={() => setNotificationsOpen(false)}
                  aria-label="Close notifications"
                  className="w-8 h-8 rounded-lg flex items-center justify-center text-slate-500 hover:bg-slate-100"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            </div>

            <div className="flex-1 overflow-y-auto divide-y divide-slate-100">
              {visible.length === 0 ? (
                <div className="h-full flex flex-col items-center justify-center p-8 text-center gap-2">
                  <div className="w-10 h-10 rounded-xl bg-slate-100 text-slate-400 flex items-center justify-center">
                    <Bell className="w-5 h-5" />
                  </div>
                  <p className="text-sm font-semibold text-slate-900">You&apos;re all caught up.</p>
                  <p className="text-xs text-slate-500 max-w-[240px]">
                    Real operational alerts will appear here once events are recorded.
                  </p>
                </div>
              ) : (
                visible.map((item) => (
                  <div
                    key={item.id}
                    className={`p-4 transition-colors ${item.read ? 'bg-white' : 'bg-teal-50/45'}`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <span className="text-xs font-semibold text-slate-900">{item.title}</span>
                      <span className="text-[11px] text-slate-400 shrink-0">{item.time}</span>
                    </div>
                    <p className="mt-1 text-xs leading-relaxed text-slate-600">{item.body}</p>
                  </div>
                ))
              )}
            </div>
            <div className="px-5 py-3 border-t border-slate-100 bg-slate-50/70 text-[11px] text-slate-500">
              Notifications are synced from the backend notifications service when available.
            </div>
          </motion.aside>
        </>
      ) : null}
    </AnimatePresence>
  );
}
