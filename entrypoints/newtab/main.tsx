import React, { useState, useEffect } from 'react';
import '@/assets/global.css';
import { createRoot } from 'react-dom/client';
import { getConversations, type Conversation } from '../../lib/storage';

function NewTab() {
    const [time, setTime] = useState(new Date());
    const [query, setQuery] = useState('');
    const [recentConversations, setRecentConversations] = useState<Conversation[]>([]);

    useEffect(() => {
        const timer = setInterval(() => setTime(new Date()), 1000);
        
        // Fetch recent conversations for background usage, even if UI is hidden for now
        getConversations().then((convs: Conversation[]) => {
            setRecentConversations(convs.slice(0, 4));
        });

        return () => clearInterval(timer);
    }, []);

    const getTimeGreeting = () => {
        const hour = time.getHours();
        if (hour < 12) return 'Good Morning';
        if (hour < 17) return 'Good Afternoon';
        return 'Good Evening';
    };

    const handleSearch = (e: React.FormEvent) => {
        e.preventDefault();
        if (!query.trim()) return;
        window.location.href = `https://www.google.com/search?q=${encodeURIComponent(query.trim())}`;
    };

    const openSidepanel = async (convId?: string) => {
        try {
            const win = await chrome.windows.getCurrent();
            // @ts-ignore
            await chrome.sidePanel.open({ windowId: win.id });
            if (convId) {
                chrome.runtime.sendMessage({ type: 'OPEN_SIDEPANEL', conversationId: convId });
            }
        } catch (err) {
            console.error('Direct sidepanel open failed, falling back to message:', err);
            chrome.runtime.sendMessage({ type: 'OPEN_SIDEPANEL', conversationId: convId });
        }
    };

    return (
        <div className="relative min-h-screen w-full bg-[#0f1117] overflow-hidden font-sans text-[#e8eaf6]">
            {/* Background Accent Blobs - Static */}
            <div className="fixed top-[-10%] left-[-10%] w-[40%] h-[40%] bg-blue-600/10 blur-[120px] rounded-full pointer-events-none" />
            <div className="fixed bottom-[-10%] right-[-10%] w-[40%] h-[40%] bg-indigo-600/10 blur-[120px] rounded-full pointer-events-none" />

            {/* Main Content - No fade-in to prevent flickering */}
            <div className="relative z-10 flex flex-col items-center pt-[15vh] px-6">
                
                {/* Clock & Greeting */}
                <div className="text-center mb-12 select-none">
                    <h1 className="text-7xl font-light tracking-tight mb-2 drop-shadow-2xl">
                        {time.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                    </h1>
                    <p className="text-xl text-[#8b92a8] font-medium tracking-wide">
                        {getTimeGreeting()}, Pavan
                    </p>
                </div>

                {/* Google Search Bar */}
                <form 
                    onSubmit={handleSearch}
                    className="group relative w-full max-w-2xl mb-12 transition-transform duration-300 transform hover:scale-[1.01]"
                >
                    <div className="absolute inset-y-0 left-5 flex items-center pointer-events-none z-20">
                        {/* Always visible Google Logo */}
                        <svg className="w-6 h-6" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                            <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4"/>
                            <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-1 .67-2.28 1.07-3.71 1.07-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853"/>
                            <path d="M5.84 14.11c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l3.66-2.82z" fill="#FBBC05"/>
                            <path d="M12 5.38c1.62 0 3.06.56 4.21 1.66l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335"/>
                        </svg>
                    </div>
                    <input
                        type="text"
                        value={query}
                        onChange={(e) => setQuery(e.target.value)}
                        placeholder="Search Google..."
                        className="w-full h-14 pl-14 pr-32 bg-[#1a1d27]/80 backdrop-blur-xl border border-[#2a2d3e] rounded-2xl outline-none focus:border-[#5c73f2] focus:ring-4 focus:ring-[#5c73f2]/10 transition-all text-lg shadow-2xl placeholder:text-[#8b92a8]/50"
                        autoFocus
                    />
                    <div className="absolute inset-y-2 right-2 flex items-center gap-2">
                        <button 
                            type="submit"
                            className="h-10 px-6 bg-[#5c73f2] hover:bg-[#7b92ff] text-white rounded-xl font-medium transition-all active:scale-95 shadow-lg"
                        >
                            Search
                        </button>
                    </div>
                </form>

                {/* Launcher Button */}
                <button
                    onClick={() => openSidepanel()}
                    className="flex items-center gap-3 px-8 py-4 bg-white/5 backdrop-blur-md border border-white/10 rounded-2xl hover:bg-white/10 hover:border-white/20 transition-all group active:scale-95"
                >
                    <div className="w-6 h-6 rounded-full bg-[#5c73f2] flex items-center justify-center shadow-[0_0_15px_rgba(92,115,242,0.5)]">
                        <div className="w-2 h-2 bg-white rounded-full animate-pulse" />
                    </div>
                    <span className="font-semibold tracking-wide">Open EDITH Assistant</span>
                    <svg className="w-5 h-5 transform transition-transform group-hover:translate-x-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 7l5 5m0 0l-5 5m5-5H6" />
                    </svg>
                </button>
            </div>
        </div>
    );
}

const root = createRoot(document.getElementById('root')!);
root.render(
    <React.StrictMode>
        <NewTab />
    </React.StrictMode>,
);
