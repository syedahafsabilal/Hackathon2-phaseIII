'use client';

import { useAuth } from '../../context/auth-context';
import { usePathname } from 'next/navigation';
import Link from 'next/link';
import UrduChatbot from './UrduChatbot';

export default function FloatingChatButtons() {
  const { user, isAuthenticated } = useAuth();
  const pathname = usePathname();

  if (!isAuthenticated || pathname?.startsWith('/auth')) return null;

  return (
    <>
      <style>{`
        @keyframes aiFabPulse {
          0%,100%{box-shadow:0 0 0 0 rgba(37,99,235,.5),0 8px 24px rgba(0,0,0,.45)}
          50%{box-shadow:0 0 0 10px rgba(37,99,235,0),0 8px 24px rgba(0,0,0,.45)}
        }
        .ai-fab:hover{transform:translateY(-2px) !important;box-shadow:0 0 30px rgba(56,189,248,.65),0 10px 30px rgba(0,0,0,.55) !important}
      `}</style>

      {/* Urdu chatbot (has its own toggle button at bottom:92px) */}
      <UrduChatbot userId={user?.id} />

      {/* AI Chat FAB – only outside the /chat page */}
      {pathname !== '/chat' && (
        <Link
          href="/chat"
          className="ai-fab"
          title="AI Chat"
          style={{
            position: 'fixed', bottom: '24px', right: '24px',
            width: '54px', height: '54px', borderRadius: '16px',
            background: 'linear-gradient(135deg,#1e3a8a 0%,#2563eb 50%,#1d4ed8 100%)',
            border: '1px solid rgba(147,197,253,.35)',
            boxShadow: '0 0 20px rgba(37,99,235,.4),0 8px 24px rgba(0,0,0,.5)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            flexDirection: 'column', gap: '2px',
            zIndex: 9997, textDecoration: 'none',
            transition: 'all .25s ease',
            animation: 'aiFabPulse 2.8s ease-in-out infinite',
          }}
        >
          <span style={{ fontSize: '22px', lineHeight: 1 }}>✨</span>
          <span style={{ fontSize: '8px', color: 'rgba(255,255,255,.9)', fontWeight: 700, letterSpacing: '.04em' }}>AI</span>
        </Link>
      )}
    </>
  );
}
