import { Search, Bell, ChevronDown, Sparkles, User, Settings, LogOut, HelpCircle } from "lucide-react";
import { useState, useRef, useEffect } from "react";
import { useNavigate } from "react-router";

export function Navbar({ title }: { title: string }) {
  const [searchFocused, setSearchFocused] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [profileOpen, setProfileOpen] = useState(false);
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const profileRef = useRef<HTMLDivElement>(null);
  const notificationsRef = useRef<HTMLDivElement>(null);
  const navigate = useNavigate();

  // Close dropdowns when clicking outside
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (profileRef.current && !profileRef.current.contains(event.target as Node)) {
        setProfileOpen(false);
      }
      if (notificationsRef.current && !notificationsRef.current.contains(event.target as Node)) {
        setNotificationsOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  // Handle search
  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchQuery.trim()) {
      // Navigate to audit page with search filter
      navigate(`/audit?search=${encodeURIComponent(searchQuery)}`);
      setSearchQuery("");
    }
  };

  // Mock notifications
  const notifications = [
    { id: 1, message: "High-risk action blocked", time: "2 min ago", type: "danger" },
    { id: 2, message: "New policy created", time: "15 min ago", type: "success" },
    { id: 3, message: "Agent trust score updated", time: "1 hour ago", type: "info" },
  ];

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
        <form onSubmit={handleSearch}>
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
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onFocus={() => setSearchFocused(true)}
              onBlur={() => setSearchFocused(false)}
            />
            <kbd className="hidden sm:inline-flex items-center px-1.5 py-0.5 rounded bg-[#E2E8F0] text-[#94A3B8]" style={{ fontSize: '10px', fontWeight: 500 }}>/</kbd>
          </div>
        </form>

        {/* Notifications Dropdown */}
        <div className="relative" ref={notificationsRef}>
          <button 
            onClick={() => setNotificationsOpen(!notificationsOpen)}
            className="relative p-2.5 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] hover:bg-[#F1F5F9] hover:border-[#CBD5E1] transition-all"
          >
            <Bell className="w-[18px] h-[18px] text-[#64748B]" />
            <span className="absolute top-2 right-2 w-2 h-2 bg-[#EF4444] rounded-full ring-2 ring-white" />
          </button>

          {notificationsOpen && (
            <div className="absolute right-0 mt-2 w-80 bg-white rounded-xl shadow-lg border border-[#E2E8F0] py-2 z-50">
              <div className="px-4 py-2 border-b border-[#E2E8F0]">
                <p className="text-[#0F172A]" style={{ fontSize: '14px', fontWeight: 600 }}>Notifications</p>
              </div>
              <div className="max-h-96 overflow-y-auto">
                {notifications.map((notif) => (
                  <div
                    key={notif.id}
                    className="px-4 py-3 hover:bg-[#F8FAFC] cursor-pointer border-b border-[#F1F5F9] last:border-0"
                  >
                    <p className="text-[#0F172A]" style={{ fontSize: '13px', fontWeight: 500 }}>{notif.message}</p>
                    <p className="text-[#94A3B8] mt-0.5" style={{ fontSize: '11px' }}>{notif.time}</p>
                  </div>
                ))}
              </div>
              <div className="px-4 py-2 border-t border-[#E2E8F0]">
                <button 
                  onClick={() => {
                    navigate('/alerts');
                    setNotificationsOpen(false);
                  }}
                  className="text-[#4F46E5] hover:text-[#4338CA] w-full text-center" 
                  style={{ fontSize: '12px', fontWeight: 600 }}
                >
                  View All Alerts
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Profile Dropdown */}
        <div className="relative" ref={profileRef}>
          <div 
            onClick={() => setProfileOpen(!profileOpen)}
            className="flex items-center gap-3 pl-4 border-l border-[#E2E8F0] cursor-pointer group"
          >
            <div className="w-9 h-9 rounded-xl bg-[#4F46E5] flex items-center justify-center text-white ring-2 ring-[#4F46E5]/20" style={{ fontSize: '13px', fontWeight: 600 }}>
              JD
            </div>
            <div className="hidden lg:block">
              <p className="text-[#0F172A] group-hover:text-[#4F46E5] transition-colors" style={{ fontSize: '13px', fontWeight: 600, lineHeight: '1.2' }}>John Doe</p>
              <p className="text-[#94A3B8]" style={{ fontSize: '11px', lineHeight: '1.2' }}>Chief Technology Officer</p>
            </div>
            <ChevronDown className={`w-4 h-4 text-[#CBD5E1] transition-transform ${profileOpen ? 'rotate-180' : ''}`} />
          </div>

          {profileOpen && (
            <div className="absolute right-0 mt-2 w-56 bg-white rounded-xl shadow-lg border border-[#E2E8F0] py-2 z-50">
              <div className="px-4 py-3 border-b border-[#E2E8F0]">
                <p className="text-[#0F172A]" style={{ fontSize: '14px', fontWeight: 600 }}>John Doe</p>
                <p className="text-[#94A3B8]" style={{ fontSize: '12px' }}>john.doe@company.com</p>
              </div>
              <div className="py-1">
                <button
                  onClick={() => {
                    navigate('/settings');
                    setProfileOpen(false);
                  }}
                  className="w-full px-4 py-2 text-left hover:bg-[#F8FAFC] flex items-center gap-3 text-[#0F172A]"
                  style={{ fontSize: '13px' }}
                >
                  <User className="w-4 h-4 text-[#64748B]" />
                  Profile
                </button>
                <button
                  onClick={() => {
                    navigate('/settings');
                    setProfileOpen(false);
                  }}
                  className="w-full px-4 py-2 text-left hover:bg-[#F8FAFC] flex items-center gap-3 text-[#0F172A]"
                  style={{ fontSize: '13px' }}
                >
                  <Settings className="w-4 h-4 text-[#64748B]" />
                  Settings
                </button>
                <button
                  onClick={() => {
                    navigate('/ceo-report');
                    setProfileOpen(false);
                  }}
                  className="w-full px-4 py-2 text-left hover:bg-[#F8FAFC] flex items-center gap-3 text-[#0F172A]"
                  style={{ fontSize: '13px' }}
                >
                  <HelpCircle className="w-4 h-4 text-[#64748B]" />
                  Help & Support
                </button>
              </div>
              <div className="border-t border-[#E2E8F0] pt-1">
                <button
                  onClick={() => {
                    // In a real app, this would handle logout
                    alert('Logout functionality would be implemented here');
                    setProfileOpen(false);
                  }}
                  className="w-full px-4 py-2 text-left hover:bg-[#FEF2F2] flex items-center gap-3 text-[#EF4444]"
                  style={{ fontSize: '13px' }}
                >
                  <LogOut className="w-4 h-4" />
                  Sign Out
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
