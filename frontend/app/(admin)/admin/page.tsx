"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuthStore } from "@/lib/stores/auth.store";
import { useQuery } from "@tanstack/react-query";
import apiClient from "@/lib/api/client";
import Card, { CardHeader, CardTitle } from "@/components/ui/Card";
import { PageSpinner } from "@/components/ui/Spinner";
import type { AnalyticsSummary } from "@/lib/types";
import {
  Users, Search, Package,
  BarChart3, ClipboardList, TrendingUp,
} from "lucide-react";

export default function AdminDashboardPage() {
  const { user, isAuthenticated } = useAuthStore();
  const router = useRouter();

  useEffect(() => {
    if (!isAuthenticated) router.push("/login");
    else if (user && user.role !== "admin") router.push("/dashboard");
  }, [isAuthenticated, user, router]);

  const { data: stats } = useQuery({
    queryKey: ["admin-stats"],
    queryFn: async () => {
      const res = await apiClient.get<AnalyticsSummary>("/analytics/summary");
      return res.data;
    },
    enabled: isAuthenticated && user?.role === "admin",
  });

  if (!isAuthenticated || !user) return <PageSpinner />;

  const cards = [
    {
      label: "Total Lost Items",
      value: stats?.total_lost_items ?? 0,
      icon: Search,
      color: "text-red-600 bg-red-50",
    },
    {
      label: "Total Found Items",
      value: stats?.total_found_items ?? 0,
      icon: Package,
      color: "text-green-600 bg-green-50",
    },
    {
      label: "Total Matches",
      value: stats?.total_matches ?? 0,
      icon: BarChart3,
      color: "text-primary-600 bg-primary-50",
    },
    {
      label: "Total Claims",
      value: stats?.total_claims ?? 0,
      icon: ClipboardList,
      color: "text-yellow-600 bg-yellow-50",
    },
    {
      label: "Active Users",
      value: stats?.active_users ?? 0,
      icon: Users,
      color: "text-purple-600 bg-purple-50",
    },
    {
      label: "Recovery Rate",
      value: stats ? `${(stats.recovery_rate * 100).toFixed(1)}%` : "0%",
      icon: TrendingUp,
      color: "text-teal-600 bg-teal-50",
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Admin Dashboard</h1>
        <p className="text-sm text-gray-500 mt-1">
          Platform overview and management
        </p>
      </div>

      {/* Stats grid */}
      <div className="grid grid-cols-2 lg:grid-cols-3 gap-4">
        {cards.map((card) => {
          const Icon = card.icon;
          return (
            <Card key={card.label}>
              <div className="flex items-center gap-4">
                <div className={`p-3 rounded-xl ${card.color}`}>
                  <Icon size={20} />
                </div>
                <div>
                  <p className="text-2xl font-bold text-gray-900">
                    {card.value}
                  </p>
                  <p className="text-xs text-gray-500">{card.label}</p>
                </div>
              </div>
            </Card>
          );
        })}
      </div>

      {/* Quick links */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {[
          { title: "Manage Users",         href: "/admin/users",         desc: "View, suspend, or delete user accounts" },
          { title: "Organizations",        href: "/admin/organizations",  desc: "Verify or reject organization accounts" },
          { title: "Analytics",            href: "/admin/analytics",      desc: "View platform trends and reports" },
        ].map((link) => (
          <Card
            key={link.href}
            hover
            onClick={() => router.push(link.href)}
          >
            <CardHeader>
              <CardTitle>{link.title}</CardTitle>
            </CardHeader>
            <p className="text-sm text-gray-500">{link.desc}</p>
          </Card>
        ))}
      </div>
    </div>
  );
}
