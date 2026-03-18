'use client';

import { useState, useRef, useEffect, useCallback } from 'react';
import { sendMessage } from '../../lib/api';

interface Message {
  id: string;
  role: 'user' | 'bot';
  content: string;
  time: string;
}

interface UrduChatbotProps {
  userId?: string;
}

export default function UrduChatbot({ userId }: UrduChatbotProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 'welcome',
      role: 'bot',
      content: 'آپ کا خیر مقدم ہے! 🌟\nمیں آپ کا اردو معاون ہوں۔\nآپ کے کاموں کی فہرست میں کس طرح مدد کر سکتا ہوں؟',
      time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, []);

  useEffect(() => {
    if (isOpen) {
      scrollToBottom();
      setTimeout(() => inputRef.current?.focus(), 100);
    }
  }, [messages, isOpen, scrollToBottom]);

  // Load Urdu font once
  useEffect(() => {
    const id = 'urdu-font-link';
    if (!document.getElementById(id)) {
      const link = document.createElement('link');
      link.id = id;
      link.rel = 'stylesheet';
      link.href = 'https://fonts.googleapis.com/css2?family=Noto+Nastaliq+Urdu:wght@400;700&display=swap';
      document.head.appendChild(link);
    }
  }, []);

  // Listen for external trigger from navbar buttons
  useEffect(() => {
    const handler = () => setIsOpen(true);
    window.addEventListener('openUrduChat', handler);
    return () => window.removeEventListener('openUrduChat', handler);
  }, []);

  const handleSend = async () => {
    if (!input.trim() || loading) return;
    const text = input.trim();
    setInput('');

    const userMsg: Message = {
      id: `u-${Date.now()}`,
      role: 'user',
      content: text,
      time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };
    setMessages(prev => [...prev, userMsg]);
    setLoading(true);

    try {
      let responseText: string;
      if (userId) {
        const result = await sendMessage(
          userId,
          `[URDU MODE: Respond ONLY in Urdu Nastaliq script. Be concise and friendly.] ${text}`
        );
        responseText = result.response;
      } else {
        responseText = 'براہ کرم پہلے لاگ ان کریں۔\n(Please log in first.)';
      }
      setMessages(prev => [...prev, {
        id: `b-${Date.now()}`,
        role: 'bot',
        content: responseText,
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      }]);
    } catch {
      setMessages(prev => [...prev, {
        id: `e-${Date.now()}`,
        role: 'bot',
        content: 'معذرت، کچھ مسئلہ ہو گیا۔ دوبارہ کوشش کریں۔',
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      }]);
    } finally {
      setLoading(false);
    }
  };

  const urduFont = '"Noto Nastaliq Urdu", "Jameel Noori Nastaleeq", "Noto Sans Arabic", Arial, sans-serif';

  return (
    <>
      <style>{`
        @keyframes urduPulse {
          0%,100%{box-shadow:0 0 0 0 rgba(139,92,246,.5),0 8px 24px rgba(0,0,0,.45)}
          50%{box-shadow:0 0 0 10px rgba(139,92,246,0),0 8px 24px rgba(0,0,0,.45)}
        }
        @keyframes urduSlideUp {
          from{opacity:0;transform:translateY(18px) scale(.96)}
          to{opacity:1;transform:translateY(0) scale(1)}
        }
        @keyframes urduDot {
          0%,60%,100%{transform:translateY(0);opacity:.35}
          30%{transform:translateY(-5px);opacity:1}
        }
        .urdu-toggle:hover{transform:translateY(-2px) !important;box-shadow:0 0 30px rgba(139,92,246,.7),0 10px 30px rgba(0,0,0,.55) !important}
        .urdu-close:hover{background:rgba(255,255,255,.18) !important;color:#fff !important}
        .urdu-hint:hover{background:rgba(139,92,246,.24) !important}
        .urdu-send:not(:disabled):hover{box-shadow:0 0 22px rgba(139,92,246,.65) !important;transform:scale(1.06)}
      `}</style>

      {/* ── Chat window ── */}
      {isOpen && (
        <div style={{
          position: 'fixed', bottom: '160px', right: '24px',
          width: '340px', height: '490px', borderRadius: '20px',
          background: 'linear-gradient(145deg,rgba(5,8,28,.97) 0%,rgba(9,14,44,.97) 100%)',
          backdropFilter: 'blur(24px)', WebkitBackdropFilter: 'blur(24px)',
          border: '1px solid rgba(139,92,246,.3)',
          boxShadow: '0 28px 80px rgba(0,0,0,.75),0 0 0 1px rgba(139,92,246,.08),0 0 50px rgba(139,92,246,.1)',
          zIndex: 9999, display: 'flex', flexDirection: 'column',
          animation: 'urduSlideUp .22s ease-out', overflow: 'hidden',
        }}>

          {/* Header */}
          <div style={{
            padding: '13px 16px', flexShrink: 0,
            background: 'linear-gradient(135deg,rgba(72,20,108,.72) 0%,rgba(109,40,217,.52) 50%,rgba(55,18,88,.72) 100%)',
            borderBottom: '1px solid rgba(139,92,246,.2)',
            display: 'flex', alignItems: 'center', justifyContent: 'space-between', position: 'relative',
          }}>
            <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: '1px', background: 'linear-gradient(90deg,transparent 5%,rgba(196,181,253,.65) 50%,transparent 95%)' }} />
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <div style={{
                width: '38px', height: '38px', borderRadius: '50%', flexShrink: 0,
                background: 'radial-gradient(circle at 35% 35%,#c4b5fd,#7c3aed 55%,#4c1d95 100%)',
                boxShadow: '0 0 14px rgba(139,92,246,.6),0 0 30px rgba(139,92,246,.25),inset 0 1px 0 rgba(255,255,255,.3)',
                border: '1.5px solid rgba(196,181,253,.5)',
                display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '18px',
              }}>🤖</div>
              <div>
                <div style={{ color: '#fff', fontWeight: 700, fontSize: '14px', fontFamily: urduFont, direction: 'rtl' }}>اردو معاون</div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '4px', marginTop: '2px' }}>
                  <span style={{ color: '#86efac', fontSize: '8px' }}>●</span>
                  <span style={{ color: 'rgba(196,181,253,.7)', fontSize: '11px', fontFamily: urduFont, direction: 'rtl' }}>آن لائن</span>
                </div>
              </div>
            </div>
            <button
              className="urdu-close"
              onClick={() => setIsOpen(false)}
              style={{
                background: 'rgba(255,255,255,.07)', border: '1px solid rgba(255,255,255,.14)',
                borderRadius: '8px', color: 'rgba(255,255,255,.65)', width: '28px', height: '28px',
                cursor: 'pointer', fontSize: '13px', display: 'flex', alignItems: 'center', justifyContent: 'center',
                transition: 'all .2s', flexShrink: 0,
              }}
            >✕</button>
          </div>

          {/* Messages */}
          <div style={{
            flex: 1, overflowY: 'auto', padding: '14px 12px',
            display: 'flex', flexDirection: 'column', gap: '10px',
            scrollbarWidth: 'thin', scrollbarColor: 'rgba(139,92,246,.3) transparent',
          }}>
            {messages.map(msg => (
              <div key={msg.id} style={{
                display: 'flex',
                justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start',
                alignItems: 'flex-end', gap: '7px',
              }}>
                {/* Bot avatar – left */}
                {msg.role === 'bot' && (
                  <div style={{
                    width: '26px', height: '26px', borderRadius: '50%', flexShrink: 0,
                    background: 'radial-gradient(circle,#c4b5fd,#7c3aed)',
                    display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '12px',
                    boxShadow: '0 0 8px rgba(139,92,246,.45)',
                  }}>🤖</div>
                )}
                {/* Bubble */}
                <div style={{
                  maxWidth: '73%', padding: '9px 13px',
                  borderRadius: msg.role === 'user' ? '18px 18px 4px 18px' : '18px 18px 18px 4px',
                  background: msg.role === 'user'
                    ? 'linear-gradient(135deg,#1e3a8a 0%,#2563eb 100%)'
                    : 'linear-gradient(135deg,rgba(72,20,108,.6) 0%,rgba(109,40,217,.42) 100%)',
                  border: msg.role === 'user'
                    ? '1px solid rgba(59,130,246,.45)'
                    : '1px solid rgba(139,92,246,.32)',
                  boxShadow: msg.role === 'user'
                    ? '0 2px 14px rgba(37,99,235,.32),inset 0 1px 0 rgba(255,255,255,.1)'
                    : '0 2px 14px rgba(139,92,246,.2),inset 0 1px 0 rgba(255,255,255,.05)',
                }}>
                  <div style={{
                    color: '#fff', fontSize: '13.5px', lineHeight: '1.75',
                    whiteSpace: 'pre-wrap', direction: 'rtl', textAlign: 'right',
                    fontFamily: urduFont,
                  }}>{msg.content}</div>
                  <div style={{
                    color: 'rgba(255,255,255,.35)', fontSize: '10px', marginTop: '4px',
                    textAlign: msg.role === 'user' ? 'left' : 'right', direction: 'ltr',
                  }}>{msg.time}</div>
                </div>
                {/* User avatar – right */}
                {msg.role === 'user' && (
                  <div style={{
                    width: '26px', height: '26px', borderRadius: '50%', flexShrink: 0,
                    background: 'linear-gradient(135deg,#2563eb,#1d4ed8)',
                    display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '12px',
                    boxShadow: '0 0 8px rgba(37,99,235,.5)',
                  }}>👤</div>
                )}
              </div>
            ))}

            {/* Typing indicator */}
            {loading && (
              <div style={{ display: 'flex', justifyContent: 'flex-start', alignItems: 'flex-end', gap: '7px' }}>
                <div style={{
                  width: '26px', height: '26px', borderRadius: '50%',
                  background: 'radial-gradient(circle,#c4b5fd,#7c3aed)',
                  display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '12px',
                }}>🤖</div>
                <div style={{
                  padding: '11px 15px', borderRadius: '18px 18px 18px 4px',
                  background: 'linear-gradient(135deg,rgba(72,20,108,.6) 0%,rgba(109,40,217,.42) 100%)',
                  border: '1px solid rgba(139,92,246,.32)',
                  display: 'flex', gap: '5px', alignItems: 'center',
                }}>
                  {[0, 160, 320].map(d => (
                    <span key={d} style={{
                      width: '6px', height: '6px', borderRadius: '50%', background: '#c4b5fd', display: 'block',
                      animation: 'urduDot 1.3s infinite ease-in-out', animationDelay: `${d}ms`,
                    }} />
                  ))}
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Quick hints (shown only on welcome state) */}
          {messages.length <= 1 && !loading && (
            <div style={{ padding: '0 12px 10px', display: 'flex', gap: '6px', flexWrap: 'wrap', justifyContent: 'flex-end' }}>
              {['کام شامل کریں', 'فہرست دکھائیں', 'مدد چاہیے'].map(hint => (
                <button key={hint} className="urdu-hint" onClick={() => setInput(hint)} style={{
                  fontSize: '11px', padding: '4px 10px', borderRadius: '20px',
                  background: 'rgba(139,92,246,.12)', border: '1px solid rgba(139,92,246,.28)',
                  color: 'rgba(196,181,253,.88)', cursor: 'pointer', transition: 'all .2s',
                  fontFamily: urduFont, direction: 'rtl',
                }}>{hint}</button>
              ))}
            </div>
          )}

          {/* Input row */}
          <div style={{
            padding: '10px 12px', borderTop: '1px solid rgba(139,92,246,.15)',
            display: 'flex', gap: '8px', alignItems: 'center',
            background: 'rgba(3,5,18,.65)', flexShrink: 0,
          }}>
            <input
              ref={inputRef}
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend(); } }}
              placeholder="اردو میں لکھیں..."
              dir="rtl"
              disabled={loading}
              style={{
                flex: 1, padding: '9px 13px',
                background: 'rgba(255,255,255,.04)',
                border: '1px solid rgba(139,92,246,.25)',
                borderRadius: '12px', color: '#fff', fontSize: '13px',
                outline: 'none', direction: 'rtl', fontFamily: urduFont,
                transition: 'border-color .2s,box-shadow .2s',
                opacity: loading ? .6 : 1,
              }}
              onFocus={e => {
                (e.currentTarget as HTMLInputElement).style.borderColor = 'rgba(167,139,250,.6)';
                (e.currentTarget as HTMLInputElement).style.boxShadow = '0 0 0 3px rgba(139,92,246,.1)';
              }}
              onBlur={e => {
                (e.currentTarget as HTMLInputElement).style.borderColor = 'rgba(139,92,246,.25)';
                (e.currentTarget as HTMLInputElement).style.boxShadow = 'none';
              }}
            />
            <button
              className="urdu-send"
              onClick={handleSend}
              disabled={loading || !input.trim()}
              style={{
                width: '38px', height: '38px', borderRadius: '10px', flexShrink: 0,
                background: loading || !input.trim()
                  ? 'rgba(109,40,217,.14)'
                  : 'linear-gradient(135deg,#7c3aed 0%,#6d28d9 100%)',
                border: '1px solid rgba(139,92,246,.4)',
                color: '#fff', cursor: loading || !input.trim() ? 'not-allowed' : 'pointer',
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                fontSize: '15px', transition: 'all .2s',
                boxShadow: loading || !input.trim() ? 'none' : '0 0 14px rgba(139,92,246,.4)',
                opacity: loading || !input.trim() ? .45 : 1,
              }}
            >➤</button>
          </div>
        </div>
      )}

      {/* ── Toggle FAB ── */}
      <button
        className="urdu-toggle"
        onClick={() => setIsOpen(v => !v)}
        title="اردو چیٹ"
        style={{
          position: 'fixed', bottom: '92px', right: '24px',
          width: '54px', height: '54px', borderRadius: '16px',
          background: isOpen
            ? 'linear-gradient(135deg,rgba(72,20,108,.92) 0%,rgba(109,40,217,.88) 100%)'
            : 'linear-gradient(135deg,#5b21b6 0%,#7c3aed 50%,#6d28d9 100%)',
          border: '1px solid rgba(196,181,253,.35)',
          boxShadow: '0 0 20px rgba(139,92,246,.38),0 8px 24px rgba(0,0,0,.5)',
          cursor: 'pointer',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          flexDirection: 'column', gap: '2px',
          zIndex: 9998, transition: 'all .25s ease',
          animation: !isOpen ? 'urduPulse 2.8s ease-in-out infinite' : 'none',
        }}
      >
        <span style={{ fontSize: isOpen ? '18px' : '22px', lineHeight: 1 }}>{isOpen ? '✕' : '🇵🇰'}</span>
        {!isOpen && (
          <span style={{ fontSize: '8.5px', color: 'rgba(255,255,255,.92)', fontWeight: 700, fontFamily: urduFont }}>اردو</span>
        )}
      </button>
    </>
  );
}
