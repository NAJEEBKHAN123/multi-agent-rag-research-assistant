import { useState, useRef, useEffect, useCallback } from 'react';
import axios from 'axios';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import {
  LiveKitRoom,
  RoomAudioRenderer,
  BarVisualizer,
  useTracks,
  useMaybeRoomContext,
} from '@livekit/components-react';
import { Track } from 'livekit-client';
import '@livekit/components-styles';

const API_BASE = 'http://localhost:8000';

const SUPPORTED_LANGUAGES = {
  English: 'en', Spanish: 'es', French: 'fr',
  Urdu: 'ur', Arabic: 'ar', Hindi: 'hi', Chinese: 'zh-cn',
};

const AGENTS = [
  { id: 0, label: 'Planner',      icon: '◆', color: '#c084fc', step: 0 },
  { id: 1, label: 'Reformulator', icon: '◈', color: '#67e8f9', step: 1 },
  { id: 2, label: 'Researcher',   icon: '◉', color: '#4ade80', step: 2 },
  { id: 3, label: 'Writer',       icon: '◇', color: '#f9a8d4', step: 3 },
  { id: 4, label: 'Fact-Checker', icon: '◎', color: '#fbbf24', step: 4 },
  { id: 5, label: 'Critic',       icon: '○', color: '#fb923c', step: 5 },
];

const STEPS = [
  'Planner — breaking down your question…',
  'Query Reformulator — optimising search queries…',
  'Researcher — searching knowledge base…',
  'Writer — drafting answer…',
  'Fact-Checker — verifying accuracy…',
  'Critic — reviewing quality…',
  'Finalising…',
];

const HINT_QUESTIONS = [
  'What are the latest advances in quantum computing?',
  'Explain the economic impacts of climate change',
  'How does CRISPR gene editing work?',
];

// ── Sub-components ─────────────────────────────────────────────────────────

function AgentVisualizer() {
  const tracks = useTracks([Track.Source.Microphone]);
  const agentTrack = tracks.find(t => t.participant.identity.startsWith('agent'));
  return (
    <BarVisualizer
      trackRef={agentTrack}
      barCount={48}
      gap={3}
      style={{ width: '100%', height: '100%', color: '#9333ea' }}
    />
  );
}

function TypingDots() {
  return (
    <div className="flex gap-[5px] items-center py-0.5">
      {[0, 1, 2].map(i => (
        <div
          key={i}
          className="w-[7px] h-[7px] rounded-full bg-purple-300/50"
          style={{ animation: `typing 1.2s ease-in-out ${i * 0.2}s infinite` }}
        />
      ))}
    </div>
  );
}

function VoiceChatLog({ onVoiceStart, hideVoice = false, hideInput = false, targetLang = 'en' }) {
  const room = useMaybeRoomContext();
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const bottomRef = useRef(null);
  const containerRef = useRef(null);

  useEffect(() => {
    if (!room) return;
    const onTranscription = (segments, participant) => {
      const text = segments.map(s => s.text).join(' ');
      if (!text.trim()) return;
      setMessages(prev => {
        const last = prev[prev.length - 1];
        if (last && last.participantId === participant.identity && !last.imageUrl)
          return [...prev.slice(0, -1), { ...last, text }];
        return [...prev, {
          text, participantId: participant.identity,
          isLocal: participant.isLocal, id: Date.now(),
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        }];
      });
    };
    const onData = (data, participant) => {
      try {
        const payload = JSON.parse(new TextDecoder().decode(data));
        if (payload.type === 'image') {
          setMessages(prev => [...prev, {
            text: 'Generated Image:', imageUrl: payload.url,
            participantId: participant?.identity || 'assistant',
            isLocal: false, id: Date.now(),
            time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          }]);
        }
      } catch (e) { }
    };
    room.on('transcriptionReceived', onTranscription);
    room.on('dataReceived', onData);
    return () => { room.off('transcriptionReceived', onTranscription); room.off('dataReceived', onData); };
  }, [room]);

  useEffect(() => { 
    setTimeout(() => {
      bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }); 
      if (containerRef.current) {
        containerRef.current.scrollTop = containerRef.current.scrollHeight;
      }
    }, 100);
  }, [messages, isLoading]);

  const handleTextSubmit = async () => {
    const userInput = inputText.trim();
    if (!userInput) return;
    const userMsg = {
      text: userInput, participantId: 'local-user', isLocal: true,
      id: Date.now(), time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };
    setMessages(prev => [...prev, userMsg]);
    setInputText('');
    setIsLoading(true);
    try {
      const res = await axios.post(`${API_BASE}/api/chat`, { question: userInput, target_language: targetLang });
      const payload = res?.data || {};
      if (typeof payload.error === 'string' && payload.error.trim()) throw new Error(payload.error);
      const answer = typeof payload.answer === 'string' ? payload.answer.trim() : '';
      if (!answer) throw new Error('No answer returned.');
      const imgRegex = /!\[(.*?)\]\((.*?)\)/;
      const match = answer.match(imgRegex);
      setMessages(prev => [...prev, {
        text: answer.replace(match?.[0] || '', '').trim() || 'Here is your result:',
        imageUrl: payload.image_url || match?.[2] || null,
        participantId: 'ai-assistant', isLocal: false,
        id: Date.now() + 1, time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      }]);
    } catch (err) {
      setMessages(prev => [...prev, {
        text: `Error: ${err?.response?.data?.detail || err?.message || 'Request failed.'}`,
        participantId: 'ai-assistant', isLocal: false,
        id: Date.now() + 1, time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      }]);
    } finally { setIsLoading(false); }
  };

  return (
    <div className="flex-1 flex flex-col min-h-0 overflow-hidden">
      {/* Messages Area */}
      <div ref={containerRef} className="flex-1 overflow-y-auto px-6 py-7 flex flex-col gap-5 min-h-0" style={{scrollbarWidth:'none', scrollBehavior: 'smooth'}}>
        {messages.length === 0 && (
          <div className="flex-1 flex flex-col items-center justify-center gap-5 text-center">
            <div className="relative">
              <div className="w-20 h-20 rounded-[28px] bg-gradient-to-br from-purple-500/10 to-indigo-500/5 border border-purple-500/15 flex items-center justify-center animate-[breathe_4s_ease-in-out_infinite] shadow-2xl shadow-purple-500/10">
                <svg width="34" height="34" viewBox="0 0 24 24" fill="none" strokeWidth="1.4">
                  <defs><linearGradient id="mic-g" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stopColor="#c084fc"/><stop offset="100%" stopColor="#818cf8"/></linearGradient></defs>
                  <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" stroke="url(#mic-g)"/>
                  <path d="M19 10v2a7 7 0 0 1-14 0v-2" stroke="url(#mic-g)"/>
                </svg>
              </div>
              <div className="absolute -inset-3 rounded-[36px] bg-purple-500/5 blur-xl animate-pulse pointer-events-none" />
            </div>
            <div>
              <p className="text-[15px] font-semibold text-white/40 mb-1">
                {hideVoice ? 'Ask me anything' : 'Speak or type to begin'}
              </p>
              <p className="text-[12px] text-white/20">
                {hideVoice ? 'Powered by RAG · 6-Agent Pipeline' : 'Real-time voice session active'}
              </p>
            </div>
          </div>
        )}

        {messages.map(m => (
          <div
            key={m.id}
            className={`flex gap-3 items-end animate-[slideIn_0.25s_ease] ${m.isLocal ? 'flex-row-reverse' : 'flex-row'}`}
          >
            {/* Avatar */}
            <div className={`w-9 h-9 rounded-xl flex-shrink-0 flex items-center justify-center text-[11px] font-black tracking-widest ${
              m.isLocal
                ? 'bg-gradient-to-135deg from-violet-600 via-purple-600 to-indigo-500 text-white shadow-lg shadow-purple-600/40'
                : 'bg-gradient-to-br from-purple-500/15 to-indigo-500/10 border border-purple-400/20 text-purple-300'
            }`} style={m.isLocal ? {background:'linear-gradient(135deg,#7c3aed,#6d28d9,#4f46e5)'} : {}}>
              {m.isLocal ? 'YOU' : '✦'}
            </div>

            {/* Bubble */}
            <div className={`flex flex-col max-w-[74%] gap-1.5 ${m.isLocal ? 'items-end' : 'items-start'}`}>
              <div className={`px-5 py-3.5 text-[13.5px] leading-[1.7] break-words ${
                m.isLocal
                  ? 'bg-gradient-to-br from-violet-600 via-purple-600 to-indigo-600 text-white rounded-3xl rounded-br-lg shadow-xl shadow-purple-600/25'
                  : 'bg-white/[0.04] border border-white/[0.06] text-white/85 rounded-3xl rounded-bl-lg backdrop-blur-sm prose prose-invert prose-sm max-w-none'
              }`}>
                {m.isLocal ? (
                  m.text
                ) : (
                  <ReactMarkdown 
                    remarkPlugins={[remarkGfm]}
                    components={{
                      p: ({node, ...props}) => <p className="mb-2 last:mb-0" {...props} />,
                      ul: ({node, ...props}) => <ul className="list-disc pl-4 mb-2" {...props} />,
                      ol: ({node, ...props}) => <ol className="list-decimal pl-4 mb-2" {...props} />,
                      li: ({node, ...props}) => <li className="mb-1" {...props} />,
                      strong: ({node, ...props}) => <strong className="font-bold text-purple-300" {...props} />,
                      code: ({node, ...props}) => <code className="bg-white/10 rounded px-1 py-0.5 font-mono text-[12px]" {...props} />
                    }}
                  >
                    {m.text}
                  </ReactMarkdown>
                )}
                {m.imageUrl && (
                  <img src={m.imageUrl} alt="AI Result" className="max-w-full rounded-2xl border border-white/10 mt-3 block" />
                )}
              </div>
              <span className="text-[9px] text-white/15 px-2 font-mono tracking-wider">{m.time}</span>
            </div>
          </div>
        ))}

        {isLoading && (
          <div className="flex gap-3 items-end">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-purple-500/15 to-indigo-500/10 border border-purple-400/20 flex items-center justify-center text-[11px] font-black text-purple-300 flex-shrink-0">✦</div>
            <div className="px-5 py-3.5 rounded-3xl rounded-bl-lg bg-white/[0.04] border border-white/[0.06] backdrop-blur-sm">
              <TypingDots />
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input Bar */}
      {!hideInput && (
        <div className="px-5 py-4 border-t border-white/[0.04] bg-gradient-to-t from-black/50 to-transparent backdrop-blur-2xl flex-shrink-0">
          <div className="flex items-center gap-3 bg-white/[0.04] border border-white/[0.07] rounded-2xl pl-5 pr-2.5 py-2.5 focus-within:border-purple-500/40 focus-within:shadow-[0_0_0_3px_rgba(168,85,247,0.08)] transition-all duration-300">
            <input
              className="flex-1 bg-transparent border-none outline-none text-white text-[14px] placeholder:text-white/20 font-medium"
              placeholder={hideVoice ? 'Ask anything…' : 'Type a message…'}
              value={inputText}
              onChange={e => setInputText(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && handleTextSubmit()}
            />
            <div className="flex items-center gap-2">
              {!hideVoice && (
                <button onClick={onVoiceStart} className="w-9 h-9 rounded-xl flex items-center justify-center border border-white/[0.06] bg-white/[0.03] text-white/25 hover:text-purple-400 hover:border-purple-500/30 hover:bg-purple-500/[0.06] transition-all duration-200">
                  <svg className="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/></svg>
                </button>
              )}
              <button
                onClick={handleTextSubmit}
                disabled={!inputText.trim()}
                className={`w-10 h-10 rounded-xl flex items-center justify-center transition-all duration-300 flex-shrink-0 ${
                  inputText.trim()
                    ? 'bg-gradient-to-br from-violet-600 to-purple-600 text-white shadow-lg shadow-purple-600/40 hover:scale-105 hover:shadow-purple-500/60 hover:from-violet-500 hover:to-purple-500'
                    : 'bg-white/[0.03] border border-white/[0.05] text-white/15 cursor-not-allowed'
                }`}
              >
                <svg className="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// ── MetaCard Component ──────────────────────────────────────────────────────

function MetaCard({ title, icon, accent = '#9333ea', children }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="bg-white/[0.015] border border-white/5 rounded-[18px] p-3.5 overflow-hidden">
      <button
        onClick={() => setOpen(o => !o)}
        className="flex items-center gap-2 cursor-pointer w-full bg-transparent border-none text-left p-0"
      >
        <div
          className="w-7 h-7 rounded-[7px] flex items-center justify-center flex-shrink-0"
          style={{ backgroundColor: `${accent}14`, color: accent }}
        >
          {icon}
        </div>
        <span className="flex-1 text-[12.5px] font-semibold text-white/65">{title}</span>
        <svg
          className={`w-[13px] h-[13px] text-white/[0.18] transition-transform duration-200 flex-shrink-0 ${open ? 'rotate-180' : ''}`}
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2.5"
        >
          <polyline points="6 9 12 15 18 9"/>
        </svg>
      </button>
      {open && (
        <div className="mt-2.5 animate-[fadeIn_0.2s_ease]">
          {children}
        </div>
      )}
    </div>
  );
}

// ── Main App ─────────────────────────────────────────────────────────────────

export default function App() {
  const [activeTab, setActiveTab] = useState('research');
  const [targetLang, setTargetLang] = useState('en');
  const [question, setQuestion] = useState('');
  const [isListening, setIsListening] = useState(false);
  const [isRunning, setIsRunning] = useState(false);
  const [currentStep, setCurrentStep] = useState(-1);
  const [plan, setPlan] = useState([]);
  const [queries, setQueries] = useState([]);
  const [factCheck, setFactCheck] = useState('');
  const [finalAnswer, setFinalAnswer] = useState('');
  const [approved, setApproved] = useState(false);
  const [error, setError] = useState('');
  const [uploading, setUploading] = useState(false);
  const [isTTSLoading, setIsTTSLoading] = useState(false);
  const [lkToken, setLkToken] = useState('');
  const [lkUrl, setLkUrl] = useState('');
  const [chatSubMode, setChatSubMode] = useState('selection');
  const [isVoiceConnecting, setIsVoiceConnecting] = useState(false);
  const recognitionRef = useRef(null);
  const audioRef = useRef(null);

  useEffect(() => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) return;
    const rec = new SpeechRecognition();
    rec.continuous = false; rec.interimResults = true; rec.lang = targetLang;
    rec.onstart = () => setIsListening(true);
    rec.onerror = () => setIsListening(false);
    rec.onend = () => {
      setIsListening(false);
      setTimeout(() => {
        const q = document.getElementById('q-input')?.value?.trim();
        if (q) handleResearch(q);
      }, 300);
    };
    rec.onresult = (e) => {
      let final = '';
      for (let i = e.resultIndex; i < e.results.length; i++)
        if (e.results[i].isFinal) final += e.results[i][0].transcript;
      if (final) setQuestion(prev => prev + final);
    };
    recognitionRef.current = rec;
    return () => rec.abort();
  }, [targetLang]);

  const toggleListen = useCallback(() => {
    if (!recognitionRef.current) return;
    if (isListening) recognitionRef.current.stop();
    else { setQuestion(''); recognitionRef.current.start(); }
  }, [isListening]);

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    const form = new FormData();
    form.append('file', file);
    try {
      const res = await axios.post(`${API_BASE}/api/upload`, form);
      alert(res.data.message || 'Document ingested!');
    } catch { alert('Upload failed.'); }
    finally { setUploading(false); e.target.value = ''; }
  };

  const handleResearch = useCallback(async (qText) => {
    if (!qText?.trim() || isRunning) return;
    setIsRunning(true); setCurrentStep(0); setFinalAnswer('');
    setPlan([]); setQueries([]); setFactCheck(''); setApproved(false); setError('');
    try {
      const langName = Object.entries(SUPPORTED_LANGUAGES).find(([, v]) => v === targetLang)?.[0] || 'English';
      const response = await fetch(`${API_BASE}/api/research`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: qText, target_language: langName }),
      });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const reader = response.body.getReader();
      const decoder = new TextDecoder('utf-8');
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        const chunk = decoder.decode(value, { stream: true });
        for (const line of chunk.split('\n\n')) {
          if (!line.startsWith('data: ')) continue;
          const raw = line.slice(6).trim();
          if (!raw) continue;
          try {
            const data = JSON.parse(raw);
            if (data.error) { setError(data.error); setIsRunning(false); return; }
            if (data.state) {
              if (data.state.plan) setPlan(data.state.plan);
              if (data.state.search_queries) setQueries(data.state.search_queries);
              if (data.state.fact_check_result) setFactCheck(data.state.fact_check_result);
              if (data.state.approved !== undefined) setApproved(data.state.approved);
            }
            setCurrentStep(prev => Math.min(prev + 1, STEPS.length - 1));
            if (data.done) { setFinalAnswer(data.final_answer || ''); setIsRunning(false); setCurrentStep(STEPS.length); }
          } catch { }
        }
      }
    } catch (err) { setError(err.message || 'Something went wrong.'); setIsRunning(false); }
  }, [isRunning, targetLang]);

  const playTTS = useCallback(async (text) => {
    if (!text || isTTSLoading) return;
    setIsTTSLoading(true);
    try {
      const res = await axios.post(`${API_BASE}/api/tts`, { text, lang: targetLang }, { responseType: 'blob' });
      const url = URL.createObjectURL(res.data);
      if (audioRef.current) { audioRef.current.src = url; audioRef.current.playbackRate = 1.15; audioRef.current.play(); }
    } catch { alert('TTS failed.'); }
    finally { setIsTTSLoading(false); }
  }, [isTTSLoading, targetLang]);

  const resetVoiceSession = useCallback(() => { setLkToken(''); setLkUrl(''); setIsVoiceConnecting(false); }, []);

  const connectToVoiceAgent = async () => {
    setIsVoiceConnecting(true);
    try {
      const media = await navigator.mediaDevices.getUserMedia({ audio: true });
      media.getTracks().forEach(t => t.stop());
      const res = await axios.get(`${API_BASE}/api/token`);
      setLkUrl(res.data.url);
      setLkToken(res.data.token);
    } catch (err) {
      const isMicError = ['NotAllowedError', 'NotFoundError', 'NotReadableError'].includes(err?.name);
      alert(isMicError ? 'Microphone access failed.' : 'Failed to connect to voice server.');
      resetVoiceSession();
    } finally { setIsVoiceConnecting(false); }
  };

  const progressPct = currentStep < 0 ? 0 : currentStep >= STEPS.length ? 100 : Math.round(5 + (currentStep / STEPS.length) * 90);
  const activeAgentIdx = currentStep >= 0 && currentStep < AGENTS.length ? currentStep : -1;

  const TABS = [
    { id: 'research', label: 'Research Mode', icon: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="w-[13px] h-[13px]"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg> },
    { id: 'chat', label: 'Voice Chatbot', icon: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="w-[13px] h-[13px]"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/></svg> },
  ];

  return (
    <div className="min-h-screen h-screen bg-[#080810] text-[#ede9fe] flex flex-col overflow-hidden font-['DM_Sans',system-ui,sans-serif]">
      <audio ref={audioRef} className="hidden" />

      {/* Rich Ambient Background */}
      <div className="fixed w-[900px] h-[900px] -top-[350px] left-[5%] rounded-full pointer-events-none z-0" style={{background:'radial-gradient(circle,rgba(109,40,217,0.13) 0%,transparent 65%)',filter:'blur(90px)'}} />
      <div className="fixed w-[600px] h-[600px] -bottom-[200px] right-[0%] rounded-full pointer-events-none z-0" style={{background:'radial-gradient(circle,rgba(14,165,233,0.08) 0%,transparent 65%)',filter:'blur(90px)'}} />
      <div className="fixed w-[500px] h-[500px] top-[35%] left-[38%] rounded-full pointer-events-none z-0" style={{background:'radial-gradient(circle,rgba(236,72,153,0.05) 0%,transparent 65%)',filter:'blur(80px)'}} />
      {/* Subtle dot grid */}
      <div className="fixed inset-0 z-0 pointer-events-none" style={{backgroundImage:'radial-gradient(rgba(255,255,255,0.025) 1px,transparent 1px)',backgroundSize:'28px 28px'}} />

      {/* ── Header ── */}
      <header className="relative z-30 flex-shrink-0 flex items-center justify-between px-7 h-[60px] border-b border-white/[0.04] bg-[#080810]/90 backdrop-blur-3xl">
        <div className="flex items-center gap-3.5">
          {/* Logo */}
          <div className="relative w-10 h-10 rounded-2xl flex items-center justify-center shadow-2xl shadow-purple-600/20" style={{background:'linear-gradient(135deg,rgba(124,58,237,0.25),rgba(79,70,229,0.15))',border:'1px solid rgba(168,85,247,0.3)'}}>
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
              <defs><linearGradient id="hex-g" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stopColor="#e879f9"/><stop offset="100%" stopColor="#818cf8"/></linearGradient></defs>
              <polygon points="12,2 22,8.5 22,15.5 12,22 2,15.5 2,8.5" stroke="url(#hex-g)" strokeWidth="1.5" fill="rgba(147,51,234,0.06)"/>
              <polygon points="12,6 18,9.5 18,14.5 12,18 6,14.5 6,9.5" stroke="url(#hex-g)" strokeWidth="1" fill="rgba(147,51,234,0.06)"/>
            </svg>
            <div className="absolute inset-0 rounded-2xl bg-purple-500/10 blur-md -z-10" />
          </div>
          <div>
            <h1 className="text-[16px] font-black text-transparent bg-clip-text bg-gradient-to-r from-[#f5f3ff] to-[#c4b5fd] font-['Syne',sans-serif] m-0 tracking-tight leading-none">
              Multi-Agent Assistant
            </h1>
            <p className="text-[9px] text-white/20 tracking-[0.16em] mt-[3px] font-mono">6-AGENT · RAG · REAL-TIME VOICE</p>
          </div>
        </div>

        {/* Language Selector */}
        <div className="flex items-center gap-2 rounded-xl px-3.5 h-9 cursor-pointer transition-all duration-200 hover:bg-white/[0.04]" style={{background:'rgba(255,255,255,0.025)',border:'1px solid rgba(255,255,255,0.06)'}}>
          <svg className="w-3 h-3 text-white/20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/>
            <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>
          </svg>
          <select value={targetLang} onChange={e => setTargetLang(e.target.value)} className="bg-transparent border-none text-white/35 text-[12.5px] font-semibold outline-none cursor-pointer">
            {Object.entries(SUPPORTED_LANGUAGES).map(([name, code]) => (
              <option key={code} value={code} className="bg-[#0f0f1a] text-[#ede9fe]">{name}</option>
            ))}
          </select>
        </div>
      </header>

      {/* ── Body ── */}
      <div className="relative z-10 flex flex-1 overflow-hidden">
        {/* ── Sidebar ── */}
        <aside className="w-[220px] flex-shrink-0 border-r border-white/5 bg-white/[0.008] flex flex-col gap-3.5 py-4 px-3 overflow-y-auto">
          {/* Navigation */}
          <div className="bg-white/[0.018] border border-white/5 rounded-[18px] p-3.5">
            <div className="flex items-center gap-1.5 mb-3">
              <div className="w-[5px] h-[5px] rounded-full bg-purple-600 shadow-[0_0_6px_#9333ea]" />
              <span className="text-[9px] font-semibold tracking-[0.14em] text-white/[0.18] uppercase">Navigation</span>
            </div>
            <div className="flex flex-col gap-1.5">
              {TABS.map(tab => (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-[12px] font-semibold cursor-pointer transition-all duration-200 w-full text-left ${
                    activeTab === tab.id
                      ? 'text-purple-200 shadow-[inset_0_1px_0_rgba(255,255,255,0.06)]'
                      : 'text-white/20 hover:text-white/40 hover:bg-white/[0.03]'
                  }`}
                  style={activeTab === tab.id ? {background:'linear-gradient(135deg,rgba(109,40,217,0.18),rgba(79,70,229,0.08))',border:'1px solid rgba(139,92,246,0.25)',boxShadow:'0 0 16px rgba(109,40,217,0.12)'} : {border:'1px solid transparent'}}
                >
                  {tab.icon}
                  {tab.label}
                </button>
              ))}
            </div>
          </div>

          {/* Pipeline */}
          <div className="bg-white/[0.018] border border-white/5 rounded-[18px] p-3.5 flex-1">
            <div className="flex items-center gap-1.5 mb-3">
              <div className="w-[5px] h-[5px] rounded-full bg-sky-400 shadow-[0_0_6px_#38bdf8]" />
              <span className="text-[9px] font-semibold tracking-[0.14em] text-white/[0.18] uppercase">Pipeline</span>
            </div>
            <div className="flex flex-col gap-0.5">
              {AGENTS.map(a => {
                const isActive = a.step === activeAgentIdx;
                const isDone = currentStep >= STEPS.length;
                const wasRun = a.step < currentStep;
                return (
                  <div
                    key={a.id}
                    className={`flex items-center gap-2 px-2.5 py-2 rounded-lg border-l-[2px] border-transparent transition-all duration-300 ${
                      isActive ? 'border-l-violet-500' : ''
                    }`}
                    style={isActive ? {background:'linear-gradient(90deg,rgba(109,40,217,0.14),transparent)'} : {}}
                  >
                    <div
                      className="w-[7px] h-[7px] rounded-full flex-shrink-0 transition-all duration-300"
                      style={{
                        background: isActive ? '#a855f7' : (wasRun || isDone) ? '#34d399' : 'rgba(255,255,255,0.07)',
                        boxShadow: isActive ? '0 0 10px rgba(168,85,247,0.9),0 0 4px rgba(168,85,247,0.5)' : 'none',
                      }}
                    />
                    <span
                      className="text-xs font-medium flex-1 transition-colors duration-300"
                      style={{
                        color: isActive ? '#d8b4fe' : (wasRun || isDone) ? '#6ee7b7' : 'rgba(237,233,254,0.18)',
                      }}
                    >
                      {a.label}
                    </span>
                    {isActive && (
                      <div className="w-2.5 h-2.5 border-[1.5px] border-purple-500/20 border-t-purple-600 rounded-full animate-spin flex-shrink-0" />
                    )}
                    {(wasRun || isDone) && !isActive && (
                      <svg className="w-2.5 h-2.5" viewBox="0 0 24 24" fill="none" stroke="#34d399" strokeWidth="3">
                        <polyline points="20 6 9 17 4 12"/>
                      </svg>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          {/* Upload */}
          {activeTab === 'research' && (
            <div className="bg-white/[0.018] border border-white/5 rounded-[18px] p-3.5">
              <div className="flex items-center gap-1.5 mb-3">
                <div className="w-[5px] h-[5px] rounded-full bg-amber-400 shadow-[0_0_6px_rgba(251,191,36,0.38)]" />
                <span className="text-[9px] font-semibold tracking-[0.14em] text-white/[0.18] uppercase">Knowledge</span>
              </div>
              <label className="flex items-center justify-center gap-[7px] py-2.5 px-2 border border-dashed border-white/[0.08] rounded-xl text-[11.5px] font-medium text-white/[0.18] cursor-pointer transition-all duration-200 hover:bg-white/[0.02] hover:border-white/[0.16] hover:text-white/40">
                <input type="file" accept=".pdf,.txt" className="hidden" onChange={handleFileUpload} disabled={uploading} />
                {uploading ? (
                  <>
                    <div className="w-3.5 h-3.5 border-2 border-purple-500/20 border-t-purple-600 rounded-full animate-spin" />
                    Ingesting…
                  </>
                ) : (
                  <>
                    <svg className="w-[13px] h-[13px]" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                      <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                      <polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/>
                    </svg>
                    Upload PDF / TXT
                  </>
                )}
              </label>
            </div>
          )}

          {/* Stats */}
          <div className="bg-white/[0.018] border border-white/5 rounded-[18px] p-3.5">
            <div className="flex items-center justify-around">
              {[
                { val: '6', label: 'Agents', color: '#c084fc' },
                null,
                { val: 'RAG', label: 'Mode', color: '#67e8f9' },
                null,
                { val: '●', label: 'Live', color: '#34d399', pulse: true },
              ].map((s, i) =>
                s === null
                  ? <div key={i} className="w-px h-7 bg-white/5" />
                  : (
                    <div key={i} className="text-center flex-1">
                      <div
                        className="text-[13px] font-bold font-['Syne',sans-serif] leading-none mb-0.5"
                        style={{ color: s.color, animation: s.pulse ? 'pulse 2s ease-in-out infinite' : '' }}
                      >
                        {s.val}
                      </div>
                      <div className="text-[8.5px] font-semibold tracking-[0.12em] text-white/[0.18] uppercase">
                        {s.label}
                      </div>
                    </div>
                  )
              )}
            </div>
          </div>
        </aside>

        {/* ── Main Content ── */}
        <main className="flex-1 overflow-hidden flex flex-col">
          {/* ────── RESEARCH TAB ────── */}
          {activeTab === 'research' && (
            <div className="flex flex-col flex-1 overflow-hidden p-5">
              {/* Search Card */}
              <div className="bg-white/[0.018] border border-white/5 rounded-[24px] p-[18px_20px] flex-shrink-0 flex flex-col gap-3 mb-4 transition-all duration-300 focus-within:border-purple-500/30">
                <div className="flex gap-2.5 items-center">
                  <div className="relative flex-1">
                    <div className="absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none text-white/[0.18]">
                      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                        <circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>
                      </svg>
                    </div>
                    <input
                      id="q-input"
                      type="text"
                      value={question}
                      onChange={e => setQuestion(e.target.value)}
                      onKeyDown={e => e.key === 'Enter' && handleResearch(question)}
                      placeholder="Ask a deep research question…"
                      disabled={isRunning}
                      className="w-full bg-white/[0.03] border border-white/5 rounded-xl text-white text-[14.5px] placeholder:text-white/[0.18] outline-none py-3 pl-[44px] pr-[44px] transition-all duration-200 focus:border-purple-500/30 focus:bg-purple-500/[0.04] disabled:opacity-50"
                    />
                    <button
                      onClick={toggleListen}
                      className={`absolute right-2.5 top-1/2 -translate-y-1/2 p-1.5 rounded-[7px] border border-white/5 bg-white/[0.03] text-white/[0.18] cursor-pointer transition-all duration-200 hover:text-white/40 ${
                        isListening ? 'bg-red-500/10 border-red-500/25 text-red-400' : ''
                      }`}
                    >
                      {isListening ? (
                        <svg className="w-3.5 h-3.5 block" viewBox="0 0 24 24" fill="#f87171"><rect x="6" y="6" width="12" height="12" rx="1"/></svg>
                      ) : (
                        <svg className="w-3.5 h-3.5 block" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                          <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/>
                          <path d="M19 10v2a7 7 0 0 1-14 0v-2"/>
                        </svg>
                      )}
                    </button>
                  </div>
                  <button
                    onClick={() => handleResearch(question)}
                    disabled={isRunning || !question.trim()}
                    className="flex items-center gap-2 px-[22px] h-[46px] rounded-xl bg-gradient-to-br from-purple-700 via-purple-600 to-indigo-500 text-white font-['Syne',sans-serif] text-[13.5px] font-bold tracking-[0.03em] cursor-pointer border-none shadow-lg shadow-purple-500/35 transition-all duration-200 whitespace-nowrap flex-shrink-0 hover:shadow-purple-500/50 hover:-translate-y-0.5 disabled:opacity-45 disabled:cursor-not-allowed disabled:transform-none"
                  >
                    {isRunning ? (
                      <>
                        <div className="w-3.5 h-3.5 border-2 border-white/15 border-t-white rounded-full animate-spin" />
                        Running…
                      </>
                    ) : (
                      <>
                        <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                          <line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/>
                        </svg>
                        Research
                      </>
                    )}
                  </button>
                </div>

                {/* Progress */}
                {isRunning && (
                  <div className="flex flex-col gap-2">
                    <div className="flex items-center gap-[7px] text-xs font-medium text-purple-400">
                      <div className="w-1.5 h-1.5 rounded-full bg-purple-400 shadow-[0_0_8px_rgba(168,85,247,0.7)] animate-pulse" />
                      {STEPS[currentStep] ?? 'Finalising…'}
                    </div>
                    <div className="bg-white/[0.05] rounded-full h-[3px] overflow-hidden">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-purple-700 via-purple-400 to-sky-400 transition-all duration-500 ease-out animate-[shimmer_2s_linear_infinite]"
                        style={{ width: `${progressPct}%`, backgroundSize: '200% 100%' }}
                      />
                    </div>
                  </div>
                )}
              </div>

              {/* Error */}
              {error && (
                <div className="flex items-center gap-2.5 bg-red-500/5 border border-red-500/15 rounded-xl text-red-300 text-[13px] font-medium p-3 mb-3.5">
                  <svg className="w-[13px] h-[13px] flex-shrink-0" viewBox="0 0 24 24" fill="none" stroke="#f87171" strokeWidth="2">
                    <circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>
                  </svg>
                  {error}
                </div>
              )}

              {/* Results */}
              <div className="flex-1 overflow-y-auto flex flex-col gap-3.5">
                {finalAnswer && !isRunning && (
                  <div className="flex flex-col gap-3.5 animate-[fadeIn_0.4s_ease]">
                    {/* Meta Grid */}
                    <div className="grid grid-cols-3 gap-2.5">
                      {[
                        { title: 'Research Plan', accent: '#c084fc', content: plan, type: 'ol',
                          icon: <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg> },
                        { title: 'Search Queries', accent: '#67e8f9', content: queries, type: 'ul',
                          icon: <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg> },
                        { title: 'Fact Check', accent: '#4ade80', content: factCheck ? [factCheck] : [], type: 'p',
                          icon: <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg> },
                      ].map(card => (
                        <MetaCard key={card.title} title={card.title} icon={card.icon} accent={card.accent}>
                          {card.type === 'ol' && (
                            <ol className="pl-4 list-decimal">
                              {(card.content.length ? card.content : ['—']).map((p, i) => (
                                <li key={i} className="text-[11.5px] text-white/[0.18] leading-[1.6] mb-0.5">{p}</li>
                              ))}
                            </ol>
                          )}
                          {card.type === 'ul' && (
                            <ul className="pl-4 list-disc">
                              {(card.content.length ? card.content : ['—']).map((q, i) => (
                                <li key={i} className="text-[11.5px] text-white/[0.18] leading-[1.6] mb-0.5">{q}</li>
                              ))}
                            </ul>
                          )}
                          {card.type === 'p' && (
                            <p className="text-[11.5px] text-white/[0.18] leading-[1.6]">{card.content[0] || '—'}</p>
                          )}
                        </MetaCard>
                      ))}
                    </div>

                    {/* Final Answer */}
                    <div className="bg-white/[0.018] border border-purple-500/20 rounded-[24px] p-7 relative overflow-hidden">
                      <div className="absolute -top-20 -right-20 w-[300px] h-[300px] bg-[radial-gradient(circle,rgba(147,51,234,0.08)_0%,transparent_70%)] pointer-events-none" />
                      <div className="flex items-center justify-between mb-5">
                        <div className="flex items-center gap-3">
                          <div className="w-9 h-9 rounded-xl bg-purple-500/10 border border-purple-500/20 flex items-center justify-center">
                            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#c084fc" strokeWidth="2">
                              <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>
                            </svg>
                          </div>
                          <h2 className="text-[19px] font-extrabold text-[#f5f3ff] font-['Syne',sans-serif] m-0">
                            Final Answer
                          </h2>
                        </div>
                        <div className={`flex items-center gap-[5px] text-[9.5px] font-bold tracking-[0.12em] px-3 py-[5px] rounded-full border ${
                          approved
                            ? 'bg-emerald-400/[0.06] border-emerald-400/20 text-emerald-300'
                            : 'bg-amber-400/[0.05] border-amber-400/15 text-amber-300'
                        }`}>
                          {approved ? (
                            <>
                              <svg width="8" height="8" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3"><polyline points="20 6 9 17 4 12"/></svg>
                              APPROVED
                            </>
                          ) : (
                            <>
                              <svg width="8" height="8" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/></svg>
                              MAX REVISIONS
                            </>
                          )}
                        </div>
                      </div>

                      <div className="text-[14.5px] leading-[1.75] text-white/70 space-y-2.5">
                        {finalAnswer.split('\n').filter(Boolean).map((line, i) => {
                          const imgMatch = line.match(/!\[(.*?)\]\((.*?)\)/);
                          if (imgMatch) return (
                            <div key={i}>
                              {line.replace(imgMatch[0], '').trim() && <p className="mb-2.5 last:mb-0">{line.replace(imgMatch[0], '').trim()}</p>}
                              <img src={imgMatch[2]} alt={imgMatch[1]} className="max-w-full rounded-[18px] border border-white/5 mt-2.5" />
                            </div>
                          );
                          return <p key={i} className="mb-2.5 last:mb-0">{line}</p>;
                        })}
                      </div>

                      <button
                        onClick={() => playTTS(finalAnswer)}
                        disabled={isTTSLoading}
                        className="mt-5 w-full flex items-center justify-center gap-2 bg-purple-500/[0.05] border border-purple-500/14 rounded-xl text-purple-400 text-[13px] font-semibold py-3 cursor-pointer transition-all duration-200 hover:bg-purple-500/10 hover:border-purple-500/25 disabled:opacity-50 disabled:cursor-not-allowed"
                      >
                        {isTTSLoading ? (
                          <>
                            <div className="w-3.5 h-3.5 border-2 border-purple-400/20 border-t-purple-400 rounded-full animate-spin" />
                            Generating audio…
                          </>
                        ) : (
                          <>
                            <svg className="w-[15px] h-[15px]" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                              <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/>
                              <path d="M19.07 4.93a10 10 0 0 1 0 14.14"/>
                              <path d="M15.54 8.46a5 5 0 0 1 0 7.07"/>
                            </svg>
                            Play Answer
                          </>
                        )}
                      </button>
                    </div>
                  </div>
                )}

                {/* Empty State */}
                {!isRunning && !finalAnswer && !error && (
                  <div className="flex-1 flex flex-col items-center justify-center gap-4 p-10 text-center animate-[fadeIn_0.4s_ease]">
                    <div className="w-[90px] h-[90px] rounded-full bg-purple-500/[0.05] border border-purple-500/10 flex items-center justify-center animate-[breathe_4s_ease-in-out_infinite]">
                      <svg width="38" height="38" viewBox="0 0 24 24" fill="none">
                        <polygon points="12,2 22,8.5 22,15.5 12,22 2,15.5 2,8.5" stroke="rgba(147,51,234,0.5)" strokeWidth="1.5" fill="rgba(147,51,234,0.05)"/>
                        <polygon points="12,6 18,9.5 18,14.5 12,18 6,14.5 6,9.5" stroke="rgba(192,132,252,0.3)" strokeWidth="1" fill="none"/>
                      </svg>
                    </div>
                    <h2 className="text-2xl font-extrabold text-white/40 font-['Syne',sans-serif]">Ask anything, deeply</h2>
                    <p className="text-[13px] text-white/[0.18] max-w-[380px] leading-[1.7]">
                      The 6-agent pipeline plans, searches, writes, fact-checks, and critiques — delivering verified answers.
                    </p>
                    <div className="flex flex-col gap-2 w-full max-w-[500px] mt-1.5">
                      {HINT_QUESTIONS.map((hint, i) => (
                        <button
                          key={i}
                          onClick={() => setQuestion(hint)}
                          className="bg-white/[0.015] border border-white/5 rounded-xl text-white/[0.18] text-[13px] py-3 px-4 text-left cursor-pointer transition-all duration-200 hover:bg-purple-500/[0.06] hover:border-purple-500/20 hover:text-purple-300 hover:translate-x-1"
                        >
                          {hint}
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* ────── CHAT TAB ────── */}
          {activeTab === 'chat' && (
            <div className="flex-1 flex flex-col bg-white/[0.012] overflow-hidden">
              {/* Mode Selection */}
              {chatSubMode === 'selection' && (
                <div className="flex-1 flex flex-col items-center justify-center gap-8 p-10 text-center relative overflow-hidden">
                  <div className="absolute inset-0 pointer-events-none bg-[radial-gradient(ellipse_at_50%_40%,rgba(147,51,234,0.08)_0%,transparent_60%)]" />
                  
                  <div className="relative z-10 text-center mb-10">
                    <div className="relative inline-flex w-[88px] h-[88px] rounded-[30px] items-center justify-center mx-auto mb-7 animate-[breathe_4s_ease-in-out_infinite]" style={{background:'linear-gradient(135deg,rgba(109,40,217,0.2),rgba(79,70,229,0.1))',border:'1px solid rgba(168,85,247,0.25)',boxShadow:'0 20px 60px rgba(109,40,217,0.2)'}}>
                      <svg width="38" height="38" viewBox="0 0 24 24" fill="none" strokeWidth="1.4">
                        <defs><linearGradient id="sel-mic" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stopColor="#e879f9"/><stop offset="100%" stopColor="#818cf8"/></linearGradient></defs>
                        <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" stroke="url(#sel-mic)"/>
                        <path d="M19 10v2a7 7 0 0 1-14 0v-2" stroke="url(#sel-mic)"/>
                        <line x1="12" y1="19" x2="12" y2="23" stroke="url(#sel-mic)"/>
                      </svg>
                      <div className="absolute -inset-4 rounded-[42px] bg-purple-600/8 blur-2xl pointer-events-none" />
                    </div>
                    <h2 className="text-[38px] font-black text-transparent bg-clip-text font-['Syne',sans-serif] tracking-[-0.04em] mb-3 leading-none" style={{backgroundImage:'linear-gradient(160deg,#f5f3ff 0%,#c4b5fd 50%,#818cf8 100%)'}}>
                      Intelligent Chatbot
                    </h2>
                    <p className="text-[13.5px] text-white/25 max-w-[300px] leading-[1.7] mx-auto font-medium">
                      Select a specialized AI engine for your next conversation.
                    </p>
                  </div>

                  <div className="grid grid-cols-2 gap-6 w-full max-w-[560px] relative z-10">
                    {/* Text Intelligence Card */}
                    <button
                      onClick={() => setChatSubMode('text')}
                      className="group relative rounded-[28px] p-8 flex flex-col items-center gap-5 cursor-pointer transition-all duration-500 hover:-translate-y-2 overflow-hidden"
                      style={{background:'rgba(14,165,233,0.04)',border:'1px solid rgba(56,189,248,0.12)',boxShadow:'0 4px 24px rgba(0,0,0,0.2)'}}
                      onMouseEnter={e => { e.currentTarget.style.border='1px solid rgba(56,189,248,0.35)'; e.currentTarget.style.boxShadow='0 20px 50px rgba(0,0,0,0.4),0 0 30px rgba(14,165,233,0.1)'; }}
                      onMouseLeave={e => { e.currentTarget.style.border='1px solid rgba(56,189,248,0.12)'; e.currentTarget.style.boxShadow='0 4px 24px rgba(0,0,0,0.2)'; }}
                    >
                      <div className="absolute inset-0 bg-gradient-to-br from-sky-400/5 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500 pointer-events-none" />
                      <div className="w-16 h-16 rounded-[20px] flex items-center justify-center transition-transform duration-500 group-hover:scale-110 group-hover:rotate-3" style={{background:'rgba(14,165,233,0.08)',border:'1px solid rgba(56,189,248,0.2)',boxShadow:'inset 0 1px 0 rgba(56,189,248,0.1)'}}>
                        <svg className="w-7 h-7 text-sky-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6">
                          <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
                        </svg>
                      </div>
                      <div className="text-center">
                        <div className="text-[16px] font-bold text-[#f0f9ff] font-['Syne',sans-serif] mb-1.5 tracking-[-0.01em]">Text Intelligence</div>
                        <div className="text-[11.5px] text-white/22 leading-[1.65] max-w-[160px] mx-auto">Ultra-fast RAG analysis for document queries</div>
                      </div>
                      <span className="inline-flex items-center gap-1.5 text-[9px] font-bold tracking-[0.18em] rounded-full px-3.5 py-1.5" style={{background:'rgba(14,165,233,0.08)',border:'1px solid rgba(56,189,248,0.18)',color:'#7dd3fc'}}>
                        <span className="w-1.5 h-1.5 rounded-full bg-sky-400 animate-pulse"/>INSTANT
                      </span>
                    </button>

                    {/* Voice Assistant Card */}
                    <button
                      onClick={() => setChatSubMode('voice')}
                      className="group relative rounded-[28px] p-8 flex flex-col items-center gap-5 cursor-pointer transition-all duration-500 hover:-translate-y-2 overflow-hidden"
                      style={{background:'rgba(109,40,217,0.05)',border:'1px solid rgba(139,92,246,0.14)',boxShadow:'0 4px 24px rgba(0,0,0,0.2)'}}
                      onMouseEnter={e => { e.currentTarget.style.border='1px solid rgba(139,92,246,0.38)'; e.currentTarget.style.boxShadow='0 20px 50px rgba(0,0,0,0.4),0 0 30px rgba(109,40,217,0.14)'; }}
                      onMouseLeave={e => { e.currentTarget.style.border='1px solid rgba(139,92,246,0.14)'; e.currentTarget.style.boxShadow='0 4px 24px rgba(0,0,0,0.2)'; }}
                    >
                      <div className="absolute inset-0 bg-gradient-to-br from-violet-500/5 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500 pointer-events-none" />
                      <div className="w-16 h-16 rounded-[20px] flex items-center justify-center transition-transform duration-500 group-hover:scale-110 group-hover:-rotate-3" style={{background:'rgba(109,40,217,0.1)',border:'1px solid rgba(139,92,246,0.22)',boxShadow:'inset 0 1px 0 rgba(167,139,250,0.1)'}}>
                        <svg className="w-7 h-7 text-violet-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6">
                          <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/>
                          <path d="M19 10v2a7 7 0 0 1-14 0v-2"/>
                        </svg>
                      </div>
                      <div className="text-center">
                        <div className="text-[16px] font-bold text-[#faf5ff] font-['Syne',sans-serif] mb-1.5 tracking-[-0.01em]">Voice Assistant</div>
                        <div className="text-[11.5px] text-white/22 leading-[1.65] max-w-[160px] mx-auto">Multimodal speech-to-speech real-time AI</div>
                      </div>
                      <span className="inline-flex items-center gap-1.5 text-[9px] font-bold tracking-[0.18em] rounded-full px-3.5 py-1.5" style={{background:'rgba(109,40,217,0.1)',border:'1px solid rgba(139,92,246,0.22)',color:'#c4b5fd'}}>
                        <span className="w-1.5 h-1.5 rounded-full bg-violet-400 animate-ping"/>LIVE
                      </span>
                    </button>
                  </div>
                </div>
              )}

              {/* Text Chat */}
              {chatSubMode === 'text' && (
                <div className="flex-1 flex flex-col min-h-0 overflow-hidden relative">
                  <button
                    onClick={() => setChatSubMode('selection')}
                    className="absolute top-4 left-4 z-20 flex items-center gap-[5px] bg-white/[0.04] border border-white/10 rounded-lg text-white/40 text-xs font-semibold py-1.5 px-3 cursor-pointer transition-all duration-200 hover:bg-white/[0.08] hover:text-white/60 backdrop-blur-md"
                  >
                    <svg className="w-3 h-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><polyline points="15 18 9 12 15 6"/></svg>
                    Back
                  </button>
                  <VoiceChatLog onVoiceStart={() => {}} hideVoice={true} targetLang={targetLang} />
                </div>
              )}

              {/* Voice Chat */}
              {chatSubMode === 'voice' && (
                <div className="flex-1 flex flex-col">
                  {!lkToken ? (
                    <div className="flex-1 flex flex-col items-center justify-center gap-6 p-10 text-center relative overflow-hidden">
                      <div className="absolute inset-0 pointer-events-none bg-[radial-gradient(ellipse_at_50%_40%,rgba(147,51,234,0.1)_0%,transparent_60%)]" />
                      <button
                        onClick={() => setChatSubMode('selection')}
                        className="absolute top-4 left-4 flex items-center gap-[5px] bg-white/[0.03] border border-white/5 rounded-lg text-white/[0.18] text-xs font-semibold py-1.5 px-3 cursor-pointer transition-all duration-200 hover:bg-white/[0.05] hover:text-white/40 z-10"
                      >
                        <svg className="w-3 h-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><polyline points="15 18 9 12 15 6"/></svg>
                        Back
                      </button>

                      <div className="w-[110px] h-[110px] rounded-full bg-purple-500/[0.07] border border-purple-500/[0.18] flex items-center justify-center animate-[breathe_3.5s_ease-in-out_infinite] relative z-10">
                        <svg className="w-[38px] h-[38px] text-purple-400/70" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                          <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/>
                          <path d="M19 10v2a7 7 0 0 1-14 0v-2"/>
                          <line x1="12" y1="19" x2="12" y2="23"/>
                        </svg>
                      </div>

                      <div className="relative z-10">
                        <h2 className="text-[22px] font-extrabold text-[#f5f3ff] font-['Syne',sans-serif] mb-2">Voice Assistant</h2>
                        <p className="text-[13px] text-white/[0.18] leading-[1.65]">Click below to start a real-time multimodal session</p>
                      </div>

                      <button
                        onClick={connectToVoiceAgent}
                        disabled={isVoiceConnecting}
                        className="flex items-center gap-2.5 bg-gradient-to-br from-purple-700 via-purple-600 to-indigo-500 text-white font-['Syne',sans-serif] text-[15px] font-bold py-3.5 px-9 rounded-[18px] border-none cursor-pointer shadow-xl shadow-purple-500/40 transition-all duration-200 relative z-10 tracking-[0.02em] hover:-translate-y-0.5 hover:shadow-purple-500/60 disabled:opacity-60 disabled:cursor-not-allowed disabled:transform-none"
                      >
                        {isVoiceConnecting ? (
                          <>
                            <div className="w-4 h-4 border-2 border-white/15 border-t-white rounded-full animate-spin" />
                            Connecting…
                          </>
                        ) : (
                          <>
                            <svg className="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><polygon points="5 3 19 12 5 21 5 3"/></svg>
                            Start Voice Session
                          </>
                        )}
                      </button>
                    </div>
                  ) : (
                    <LiveKitRoom
                      connect={true}
                      video={false}
                      audio={true}
                      token={lkToken}
                      serverUrl={lkUrl}
                      onDisconnected={resetVoiceSession}
                      onError={(err) => { console.error(err); resetVoiceSession(); }}
                      style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}
                    >
                      <RoomAudioRenderer />
                      
                      {/* Voice Session Header */}
                      <div className="flex items-center justify-between px-[18px] py-3 border-b border-white/5 bg-white/[0.01] flex-shrink-0">
                        <div className="flex items-center gap-3">
                          <div className="w-[38px] h-[38px] rounded-[10px] bg-gradient-to-br from-purple-700 to-purple-600 flex items-center justify-center shadow-lg shadow-purple-500/30 flex-shrink-0">
                            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="1.8">
                              <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/>
                              <path d="M19 10v2a7 7 0 0 1-14 0v-2"/>
                            </svg>
                          </div>
                          <div>
                            <div className="text-[13.5px] font-bold text-[#f5f3ff] font-['Syne',sans-serif]">Voice Assistant</div>
                            <div className="flex items-center gap-[5px] text-[11px] text-purple-400 font-medium mt-0.5">
                              <div className="w-1.5 h-1.5 rounded-full bg-purple-400 animate-pulse"/>
                              Agent is listening
                            </div>
                          </div>
                        </div>
                        <button
                          onClick={resetVoiceSession}
                          className="flex items-center gap-[5px] bg-red-500/[0.06] border border-red-500/[0.18] rounded-xl text-red-300 text-xs font-semibold py-2 px-3.5 cursor-pointer transition-all duration-200 hover:bg-red-500/10"
                        >
                          <svg className="w-3 h-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                          End Call
                        </button>
                      </div>

                      {/* Visualizer */}
                      <div className="h-[70px] px-[18px] border-b border-white/[0.04] bg-purple-500/[0.03] flex items-center flex-shrink-0">
                        <AgentVisualizer />
                      </div>

                      <div className="flex-1 overflow-hidden flex flex-col min-h-0">
                        <VoiceChatLog onVoiceStart={() => {}} hideInput={true} targetLang={targetLang} />
                      </div>

                      {/* Footer */}
                      <div className="px-[18px] py-2 border-t border-white/[0.04] flex items-center justify-between flex-shrink-0">
                        <div className="flex items-center gap-[5px] text-[9px] text-white/[0.12] tracking-[0.08em] font-medium">
                          <div className="w-1 h-1 rounded-full bg-emerald-400 animate-pulse"/>
                          LIVEKIT_SESSION_ACTIVE
                        </div>
                        <span className="text-[9px] bg-emerald-400/[0.04] border border-emerald-400/10 rounded-full text-emerald-400/40 px-2.5 py-[3px] tracking-[0.08em] font-semibold">
                          GEMINI FLASH READY
                        </span>
                      </div>
                    </LiveKitRoom>
                  )}
                </div>
              )}
            </div>
          )}
        </main>
      </div>

      {/* Inject keyframe animations */}
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Sans:ital,wght@0,300;0,400;0,500;1,300&display=swap');
        
        @keyframes spin { to { transform: rotate(360deg); } }
        @keyframes breathe {
          0%, 100% { transform: scale(1); box-shadow: 0 0 0 0 rgba(147,51,234,0.15); }
          50% { transform: scale(1.04); box-shadow: 0 0 0 12px rgba(147,51,234,0); }
        }
        @keyframes shimmer {
          0% { background-position: 200% 0; }
          100% { background-position: -200% 0; }
        }
        @keyframes fadeIn { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
        @keyframes slideIn { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
        @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.4; } }
        @keyframes typing {
          0%, 80%, 100% { transform: scale(0.7); opacity: 0.4; }
          40% { transform: scale(1); opacity: 1; }
        }
      `}</style>
    </div>
  );
}