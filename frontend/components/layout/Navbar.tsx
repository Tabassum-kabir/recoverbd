"use client";

import Link from "next/link";
import { useNotificationStore } from "@/lib/stores/notification.store";
import { useAuthStore } from "@/lib/stores/auth.store";
import { Bell, Menu, X } from "lucide-react";
import { useState } from "react";
import { cn } from "@/lib/utils/cn";

export default function Navbar() {
  const { unreadCount } = useNotificationStore();
  const { user, isAuthenticated, logout } = useAuthStore();
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <header className="sticky top-0 z-40 bg-white border-b border-gray-100 shadow-sm">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Logo */}
          <Link href="/" className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-primary-600 flex items-center justify-center">
              <span className="text-white text-sm font-bold">R</span>
            </div>
            <span className="font-bold text-gray-900 text-lg">
              Recover<span className="text-primary-600">BD</span>
            </span>
          </Link>

          {/* Desktop nav */}
          <nav className="hidden md:flex items-center gap-6">
            <Link href="/search" className="text-sm text-gray-600 hover:text-gray-900 font-medium">
              Search
            </Link>
            <Link href="/items" className="text-sm text-gray-600 hover:text-gray-900 font-medium">
              Browse Items
            </Link>
            {isAuthenticated ? (
              <div className="flex items-center gap-3">
                {/* Notification bell */}
                <Link
                  href="/dashboard/notifications"
                  className="relative p-2 rounded-lg text-gray-500 hover:bg-gray-100 transition-colors"
                >
                  <Bell size={20} />
                  {unreadCount > 0 && (
                    <span className="absolute -top-0.5 -right-0.5 w-4 h-4 bg-red-500 text-white text-xs rounded-full flex items-center justify-center font-medium">
                      {unreadCount > 9 ? "9+" : unreadCount}
                    </span>
                  )}
                </Link>
                <Link
                  href="/dashboard"
                  className="btn-primary text-sm px-4 py-2"
                >
                  Dashboard
                </Link>
              </div>
            ) : (
              <div className="flex items-center gap-3">
                <Link href="/login" className="btn-secondary text-sm px-4 py-2">
                  Sign in
                </Link>
                <Link href="/register" className="btn-primary text-sm px-4 py-2">
                  Get Started
                </Link>
              </div>
            )}
          </nav>

          {/* Mobile menu button */}
          <button
            className="md:hidden p-2 rounded-lg text-gray-500 hover:bg-gray-100"
            onClick={() => setMobileOpen(!mobileOpen)}
          >
            {mobileOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>
      </div>

      {/* Mobile menu */}
      {mobileOpen && (
        <div className="md:hidden border-t border-gray-100 bg-white px-4 py-4 space-y-2">
          <Link href="/search" className="block px-3 py-2 text-sm text-gray-700 rounded-lg hover:bg-gray-50">
            Search
          </Link>
          <Link href="/items" className="block px-3 py-2 text-sm text-gray-700 rounded-lg hover:bg-gray-50">
            Browse Items
          </Link>
          {isAuthenticated ? (
            <>
              <Link href="/dashboard" className="block px-3 py-2 text-sm text-primary-600 font-medium rounded-lg hover:bg-primary-50">
                Dashboard
              </Link>
              <button
                onClick={() => logout()}
                className="block w-full text-left px-3 py-2 text-sm text-red-600 rounded-lg hover:bg-red-50"
              >
                Sign out
              </button>
            </>
          ) : (
            <>
              <Link href="/login" className="block px-3 py-2 text-sm text-gray-700 rounded-lg hover:bg-gray-50">
                Sign in
              </Link>
              <Link href="/register" className="block px-3 py-2 text-sm text-primary-600 font-medium rounded-lg hover:bg-primary-50">
                Get Started
              </Link>
            </>
          )}
        </div>
      )}
    </header>
  );
}
