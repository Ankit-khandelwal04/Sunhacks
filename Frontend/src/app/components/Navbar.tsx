import { Search, Bell, ChevronDown, Sparkles } from "lucide-react";
import { useState } from "react";

export function Navbar({ title }: { title: string }) {
  const [searchFocused, setSearchFocused] = useState(false);

  return (
    <header className="h-16 bg-white border-b border-[#E2E8F0] flex items-center justify-between px-8 sticky top-0 z-40">
      <div className="flex items-center gap-3">
        <h1 className="text-[#0F172A]" style={{ fontSize: '20px', fontWeight: 600 }}>{title}</h1>
        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-[#EEF2FF] text-[#4F46E5] border border-[#C7D2FE]" style={{ fontSize: '11px', fontWeight: 600 }}>
          <Sparkles className="w-3 h-3" />
          Live
        </span>
      </div>

      <div className="flex items-center gap-4">
        <div
          className={`flex items-center gap-2 px-3 py-2 rounded-xl transition-all duration-200 ${
            searchFocused ? "ring-2 ring-[#4F46E5]/20 bg-white border border-[#4F46E5]/30" : "bg-[#F1F5F9] border border-transparent"
          }`}
          style={{ width: 260 }}
        >
          <Search className="w-4 h-4 text-[#94A3B8]" />
          <input
            type="text"
            placeholder="Search models, risks, audits..."
            className="bg-transparent border-none outline-none text-[#0F172A] placeholder-[#94A3B8] w-full"
            style={{ fontSize: '13px' }}
            onFocus={() => setSearchFocused(true)}
            onBlur={() => setSearchFocused(false)}
          />
          <kbd className="hidden sm:inline-flex items-center px-1.5 py-0.5 rounded bg-[#E2E8F0] text-[#94A3B8]" style={{ fontSize: '10px', fontWeight: 500 }}>/</kbd>
        </div>

        <button className="relative p-2.5 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] hover:bg-[#F1F5F9] hover:border-[#CBD5E1] transition-all">
          <Bell className="w-[18px] h-[18px] text-[#64748B]" />
          <span className="absolute top-2 right-2 w-2 h-2 bg-[#EF4444] rounded-full ring-2 ring-white" />
        </button>

        <div className="flex items-center gap-3 pl-4 border-l border-[#E2E8F0] cursor-pointer group">
          <div className="w-9 h-9 rounded-xl bg-[#4F46E5] flex items-center justify-center text-white ring-2 ring-[#4F46E5]/20" style={{ fontSize: '13px', fontWeight: 600 }}>
            JD
          </div>
          <div className="hidden lg:block">
            <p className="text-[#0F172A] group-hover:text-[#4F46E5] transition-colors" style={{ fontSize: '13px', fontWeight: 600, lineHeight: '1.2' }}>John Doe</p>
            <p className="text-[#94A3B8]" style={{ fontSize: '11px', lineHeight: '1.2' }}>Chief Technology Officer</p>
          </div>
          <ChevronDown className="w-4 h-4 text-[#CBD5E1]" />
        </div>
      </div>
    </header>
  );
}
