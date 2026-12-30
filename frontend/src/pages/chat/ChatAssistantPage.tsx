import React, { useEffect, useRef, useState } from 'react';
import { motion } from 'framer-motion';
import {
  AlertTriangle,
  BookOpen,
  Bot,
  Briefcase,
  Check,
  Copy,
  MessageSquarePlus,
  Send,
  Sparkles,
  Trash2,
  User,
} from 'lucide-react';
import { apiFetch } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../components/ToastContext';
import { formatDateTime } from '../../components/UI';

interface Citation {
  type: string;
  label: string;
  detail: string;
}

interface ChatMsg {
  id: number;
  role: 'user' | 'assistant';
  content: string;
  engine_mode: string;
  model_name: string;
  citations: Citation[];
  needs_human: boolean;
  created_at: string;
}

interface Conversation {
  id: number;
  title: string;
  case_id: number | null;
  updated_at: string;
  message_count: number;
  messages?: ChatMsg[];
}

const STARTERS = [
  'What is my active case status?',
  'What documents do I need for ITR-1?',
  'Difference between service fees and tax challans',
  'How does CA review and approval work?',
  'I received an income tax notice 143(1)',
];

// Minimal safe Markdown renderer (bold, italic, inline code, bullets, paragraphs)
function renderFormatted(text: string): React.ReactNode {
  const inline = (line: string) => {
    const parts = line.split(/(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*|_[^_]+_)/g);
    return parts.map((p, idx) => {
      if (p.startsWith('**') && p.endsWith('**')) {
        return <strong key={idx} className="font-semibold text-navy-900 dark:text-white">{p.slice(2, -2)}</strong>;
      }
      if (p.startsWith('`') && p.endsWith('`')) {
        return <code key={idx} className="px-1.5 py-0.5 rounded bg-slate-100 dark:bg-navy-800 font-mono text-[12px]">{p.slice(1, -1)}</code>;
      }
      if ((p.startsWith('*') && p.endsWith('*')) || (p.startsWith('_') && p.endsWith('_'))) {
        return <em key={idx} className="italic opacity-90">{p.slice(1, -1)}</em>;
      }
      return <React.Fragment key={idx}>{p}</React.Fragment>;
    });
  };

  return text.split('\n\n').map((block, bIdx) => {
    const lines = block.split('\n').filter((l) => l.trim().length > 0);
    const isList = lines.length > 0 && lines.every((l) => l.trim().startsWith('- '));
    if (isList) {
      return (
        <ul key={bIdx} className="list-disc pl-5 space-y-1 my-2">
          {lines.map((l, i) => (
            <li key={i}>{inline(l.trim().slice(2))}</li>
          ))}
        </ul>
      );
    }
    return (
      <p key={bIdx} className="whitespace-pre-wrap leading-relaxed my-1.5">
        {lines.map((l, i) => (
          <React.Fragment key={i}>
            {inline(l)}
            {i < lines.length - 1 && <br />}
          </React.Fragment>
        ))}
      </p>
    );
  });
}

export const ChatAssistantPage: React.FC = () => {
  const { user } = useAuth();
  const { toast } = useToast();
  const [status, setStatus] = useState<any>(null);
  const [convs, setConvs] = useState<Conversation[]>([]);
  const [activeId, setActiveId] = useState<number | null>(null);
  const [messages, setMessages] = useState<ChatMsg[]>([]);
  const [cases, setCases] = useState<any[]>([]);
  const [linkedCaseId, setLinkedCaseId] = useState<string>('');
  const [draft, setDraft] = useState('');
  const [sending, setSending] = useState(false);
  const [copiedId, setCopiedId] = useState<number | null>(null);
  const endRef = useRef<HTMLDivElement>(null);

  const loadList = async () => {
    const rows = await apiFetch<Conversation[]>('/api/chat/conversations');
    setConvs(rows);
    return rows;
  };

  useEffect(() => {
    apiFetch('/api/chat/status').then(setStatus).catch(() => {});
    apiFetch('/api/cases').then(setCases).catch(() => {});
    loadList().then((rows) => {
      if (rows.length > 0) {
        selectConv(rows[0].id);
      }
    });
  }, []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, sending]);

  const selectConv = async (id: number) => {
    setActiveId(id);
    const detail = await apiFetch<Conversation>(`/api/chat/conversations/${id}`);
    setMessages(detail.messages || []);
    setLinkedCaseId(detail.case_id ? String(detail.case_id) : '');
  };

  const createNewChat = async () => {
    const created = await apiFetch<Conversation>('/api/chat/conversations', {
      method: 'POST',
      body: JSON.stringify({
        title: 'New Conversation',
        case_id: linkedCaseId ? Number(linkedCaseId) : null,
      }),
    });
    await loadList();
    setActiveId(created.id);
    setMessages([]);
    return created.id;
  };

  const removeConv = async (id: number, e: React.MouseEvent) => {
    e.stopPropagation();
    await apiFetch(`/api/chat/conversations/${id}`, { method: 'DELETE' });
    const rows = await loadList();
    if (activeId === id) {
      if (rows.length > 0) selectConv(rows[0].id);
      else {
        setActiveId(null);
        setMessages([]);
      }
    }
  };

  const sendMessage = async (textOverride?: string) => {
    const content = (textOverride ?? draft).trim();
    if (!content || sending) return;
    setSending(true);
    setDraft('');
    try {
      let targetId = activeId;
      if (!targetId) {
        targetId = await createNewChat();
      }
      const optimistic: ChatMsg = {
        id: -Date.now(),
        role: 'user',
        content,
        engine_mode: 'user',
        model_name: '',
        citations: [],
        needs_human: false,
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, optimistic]);

      const res = await apiFetch(`/api/chat/conversations/${targetId}/messages`, {
        method: 'POST',
        body: JSON.stringify({ content }),
      });
      setMessages((prev) => [
        ...prev.filter((m) => m.id !== optimistic.id),
        res.user_message,
        res.assistant_message,
      ]);
      await loadList();
    } catch (err: any) {
      toast(err.message || 'Failed to send message', 'error');
    } finally {
      setSending(false);
    }
  };

  const copyMsg = (m: ChatMsg) => {
    navigator.clipboard.writeText(m.content);
    setCopiedId(m.id);
    setTimeout(() => setCopiedId(null), 1500);
  };

  const engineOnline = status?.online;

  return (
    <div className="h-[calc(100vh-8.5rem)] min-h-[540px] flex rounded-2xl overflow-hidden aq-card">
      {/* Left Sidebar — Conversations */}
      <aside className="hidden md:flex w-64 lg:w-72 shrink-0 flex-col border-r border-slate-200 dark:border-navy-800 bg-slate-50/70 dark:bg-navy-950/60">
        <div className="p-3.5 border-b border-slate-200 dark:border-navy-800">
          <button onClick={createNewChat} className="aq-btn-primary w-full justify-center text-xs py-2.5">
            <MessageSquarePlus className="h-4 w-4" /> New Chat
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-2.5 space-y-1">
          {convs.length === 0 ? (
            <div className="text-xs text-slate-400 text-center py-8 px-3">
              Your conversations are saved here automatically.
            </div>
          ) : (
            convs.map((c) => (
              <div
                key={c.id}
                onClick={() => selectConv(c.id)}
                className={`group flex items-center justify-between gap-2 px-3 py-2.5 rounded-xl cursor-pointer text-xs transition ${
                  activeId === c.id
                    ? 'aq-nav-active shadow-sm'
                    : 'text-slate-600 dark:text-slate-300 hover:bg-slate-200/60 dark:hover:bg-navy-800/70'
                }`}
              >
                <div className="min-w-0 flex-1">
                  <div className="font-semibold truncate">{c.title}</div>
                  <div className="text-[10px] opacity-65 mt-0.5">{c.message_count} msg(s)</div>
                </div>
                <button
                  onClick={(e) => removeConv(c.id, e)}
                  title="Delete chat"
                  className="opacity-0 group-hover:opacity-100 p-1 rounded hover:bg-rose-100 dark:hover:bg-rose-950/50 text-rose-600 transition"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))
          )}
        </div>

        <div className="p-3 border-t border-slate-200 dark:border-navy-800 text-[11px]">
          <div className="flex items-center gap-2 font-semibold">
            <span className={`h-2 w-2 rounded-full ${engineOnline ? 'bg-emerald-500' : 'bg-amber-500'}`} />
            {engineOnline ? `${status.provider.toUpperCase()} Live (${status.configured_model})` : 'Grounded DB Mode'}
          </div>
          {!engineOnline && (
            <p className="text-[10px] text-slate-400 mt-1">
              Run <code className="font-mono">ollama serve</code> + <code className="font-mono">llama3.2</code> for live open-ended LLM chat.
            </p>
          )}
        </div>
      </aside>

      {/* Main Chat Pane */}
      <div className="flex-1 min-w-0 flex flex-col bg-white dark:bg-navy-900">
        {/* Header */}
        <div className="px-5 py-3.5 border-b border-slate-200 dark:border-navy-800 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="h-8 w-8 rounded-xl aq-accent-bg flex items-center justify-center shrink-0">
              <Sparkles className="h-4 w-4" />
            </div>
            <div className="min-w-0">
              <h1 className="text-sm font-bold truncate">ARTHIQON AI Assistant</h1>
              <p className="text-[11px] text-slate-400 truncate">
                Multi-turn conversational assistant grounded in your live cases & approved KB
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            {cases.length > 0 && (
              <select
                value={linkedCaseId}
                onChange={(e) => setLinkedCaseId(e.target.value)}
                className="hidden sm:block text-xs rounded-lg border border-slate-200 dark:border-navy-700 bg-slate-50 dark:bg-navy-800 px-2.5 py-1.5"
                title="Link context to a tax case"
              >
                <option value="">All Accessible Cases</option>
                {cases.map((c) => (
                  <option key={c.id} value={c.id}>{c.case_number} ({c.service_type})</option>
                ))}
              </select>
            )}
            <button onClick={createNewChat} className="md:hidden aq-btn-secondary text-xs py-1.5 px-2.5">
              <MessageSquarePlus className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>

        {/* Message Stream */}
        <div className="flex-1 overflow-y-auto px-4 sm:px-6 py-5 space-y-5">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center max-w-2xl mx-auto py-8">
              <div className="h-14 w-14 rounded-2xl aq-accent-bg flex items-center justify-center mb-4 shadow-elevated">
                <Bot className="h-7 w-7" />
              </div>
              <h2 className="text-xl font-extrabold tracking-tight">
                How can I help you today, {user?.full_name?.split(' ')[0]}?
              </h2>
              <p className="text-sm text-slate-500 mt-1.5 max-w-md">
                Ask about your tax cases, required document checklists, service fees vs tax challans, or any firm policy.
              </p>
              <div className="grid sm:grid-cols-2 gap-2.5 mt-6 w-full">
                {STARTERS.map((prompt) => (
                  <button
                    key={prompt}
                    onClick={() => sendMessage(prompt)}
                    className="text-left p-3.5 rounded-xl border border-slate-200 dark:border-navy-700 hover:border-blue-400 hover:bg-slate-50 dark:hover:bg-navy-800/60 transition text-xs font-medium"
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((m) => {
              const isUser = m.role === 'user';
              return (
                <motion.div
                  key={m.id}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.2 }}
                  className={`flex gap-3 max-w-4xl mx-auto ${isUser ? 'justify-end' : 'justify-start'}`}
                >
                  {!isUser && (
                    <div className="h-8 w-8 rounded-xl aq-accent-bg flex items-center justify-center shrink-0 mt-0.5">
                      <Bot className="h-4 w-4" />
                    </div>
                  )}

                  <div className={`min-w-0 max-w-[85%] ${isUser ? 'items-end flex flex-col' : 'flex-1'}`}>
                    <div
                      className={`rounded-2xl px-4 py-3 text-sm ${
                        isUser
                          ? 'aq-accent-bg text-white rounded-br-md'
                          : 'bg-slate-50 dark:bg-navy-800/75 border border-slate-200/70 dark:border-navy-700/70 rounded-bl-md'
                      }`}
                    >
                      {isUser ? (
                        <div className="whitespace-pre-wrap">{m.content}</div>
                      ) : (
                        renderFormatted(m.content)
                      )}

                      {!isUser && m.needs_human && (
                        <div className="mt-2.5 flex items-center gap-1.5 text-xs font-semibold text-amber-700 dark:text-amber-300 bg-amber-50 dark:bg-amber-950/40 px-2.5 py-1.5 rounded-lg">
                          <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                          Escalated to Human Support & CA Exception Queue
                        </div>
                      )}

                      {!isUser && m.citations && m.citations.length > 0 && (
                        <div className="mt-3 pt-2.5 border-t border-slate-200/70 dark:border-navy-700 flex flex-wrap gap-1.5">
                          {m.citations.map((ci, idx) => (
                            <span
                              key={idx}
                              className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 text-[10px] font-semibold"
                            >
                              {ci.type === 'kb' ? <BookOpen className="h-3 w-3 aq-accent-text" /> : <Briefcase className="h-3 w-3 aq-accent-text" />}
                              {ci.label}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>

                    {!isUser && (
                      <div className="flex items-center gap-3 mt-1 px-1 text-[10px] text-slate-400">
                        <span>
                          {m.engine_mode === 'ollama' || m.engine_mode === 'openai'
                            ? `${m.engine_mode.toUpperCase()} (${m.model_name})`
                            : 'Grounded DB'}
                        </span>
                        <span>• {formatDateTime(m.created_at)}</span>
                        <button onClick={() => copyMsg(m)} className="inline-flex items-center gap-1 hover:text-navy-900 dark:hover:text-white transition">
                          {copiedId === m.id ? <Check className="h-3 w-3 text-emerald-500" /> : <Copy className="h-3 w-3" />}
                          {copiedId === m.id ? 'Copied' : 'Copy'}
                        </button>
                      </div>
                    )}
                  </div>

                  {isUser && (
                    <div className="h-8 w-8 rounded-xl bg-navy-900 dark:bg-slate-700 text-white flex items-center justify-center shrink-0 mt-0.5">
                      <User className="h-4 w-4" />
                    </div>
                  )}
                </motion.div>
              );
            })
          )}

          {sending && (
            <div className="flex gap-3 max-w-4xl mx-auto">
              <div className="h-8 w-8 rounded-xl aq-accent-bg flex items-center justify-center shrink-0">
                <Bot className="h-4 w-4" />
              </div>
              <div className="px-4 py-3 rounded-2xl bg-slate-50 dark:bg-navy-800/75 border border-slate-200/70 dark:border-navy-700 flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-slate-400 animate-bounce" style={{ animationDelay: '0ms' }} />
                <span className="h-2 w-2 rounded-full bg-slate-400 animate-bounce" style={{ animationDelay: '150ms' }} />
                <span className="h-2 w-2 rounded-full bg-slate-400 animate-bounce" style={{ animationDelay: '300ms' }} />
              </div>
            </div>
          )}
          <div ref={endRef} />
        </div>

        {/* Composer */}
        <div className="p-3.5 sm:p-4 border-t border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            className="max-w-4xl mx-auto flex items-end gap-2.5 rounded-2xl border border-slate-200 dark:border-navy-700 bg-slate-50 dark:bg-navy-800/80 px-3.5 py-2 focus-within:ring-2 focus-within:ring-blue-500/25 focus-within:border-blue-500 transition"
          >
            <textarea
              rows={1}
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  sendMessage();
                }
              }}
              placeholder="Message ARTHIQON AI Assistant… (Enter to send, Shift+Enter for new line)"
              className="flex-1 bg-transparent text-sm resize-none max-h-36 py-1.5 focus:outline-none text-navy-900 dark:text-slate-100 placeholder:text-slate-400"
            />
            <button
              type="submit"
              disabled={!draft.trim() || sending}
              aria-label="Send message"
              className="aq-btn-primary p-2.5 rounded-xl shrink-0"
            >
              <Send className="h-4 w-4" />
            </button>
          </form>
          <p className="text-[10px] text-slate-400 text-center mt-2">
            AI never approves tax returns or asks for government portal passwords/OTPs. Verify final tax positions with your assigned CA.
          </p>
        </div>
      </div>
    </div>
  );
};
