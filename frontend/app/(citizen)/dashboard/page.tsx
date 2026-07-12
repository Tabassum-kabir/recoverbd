"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuthStore } from "@/lib/stores/auth.store";
import { useQuery } from "@tanstack/react-query";
import { lostItemsApi } from "@/lib/api/lost-items";
import { foundItemsApi } from "@/lib/api/found-items";
import { matchesApi } from "@/lib/api/matches";
import { claimsApi } from "@/lib/api/claims";
import Card, { CardHeader, CardTitle } from "@/components/ui/Card";
import { PageSpinner } from "@/components/ui/Spinner";
import { formatRelative } from "@/lib/utils/format";
import { ItemStatusBadge, MatchStatusBadge } from "@/components/ui/Badge";
import {
  Search, Package, BarChart3,
  ClipboardList, Plus, ArrowRight,
} from "lucide-react";
import Link from "next/link";

export default function DashboardPage() {
  const { user, isAuthenticated } = useAuthStore();
  const router = useRouter();

  useEffect(() => {
    if (!isAuthenticated) router.push("/login");
  }, [isAuthenticated, router]);

  const { data: lostItems } = useQuery({
    queryKey: ["my-lost-items"],
    queryFn: () => lostItemsApi.getMine({ limit: 5 }),
    enabled: isAuthenticated,
  });

  const { data: foundItems } = useQuery({
    queryKey: ["my-found-items"],
    queryFn: () => foundItemsApi.getMine({ limit: 5 }),
    enabled: isAuthenticated,
  });

 const { data: matches } = useQuery({
  queryKey: ["my-matches"],
  queryFn: () => matchesApi.getMyMatches(0, 5),
  enabled: isAuthenticated,
});


  const { data: claims } = useQuery({
    queryKey: ["my-claims"],
    queryFn: () => claimsApi.getMyClaims(0, 5),
    enabled: isAuthenticated,
  });

  if (!isAuthenticated || !user) return <PageSpinner />;

  const stats = [
    {
      label: "Lost Items",
      value: lostItems?.total ?? 0,
      icon: Search,
      color: "text-red-600 bg-red-50",
      href: "/dashboard/lost-items",
    },
    {
      label: "Found Items",
      value: foundItems?.total ?? 0,
      icon: Package,
      color: "text-green-600 bg-green-50",
      href: "/dashboard/found-items",
    },
    {
      label: "Matches",
      value: matches?.total ?? 0,
      icon: BarChart3,
      color: "text-primary-600 bg-primary-50",
      href: "/dashboard/matches",
    },
    {
      label: "Claims",
      value: claims?.total ?? 0,
      icon: ClipboardList,
      color: "text-yellow-600 bg-yellow-50",
      href: "/dashboard/claims",
    },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">
            Welcome back, {user.full_name.split(" ")[0]} 👋
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            Here&apos;s what&apos;s happening with your items
          </p>
        </div>
        <div className="flex gap-3">
          <Link href="/dashboard/lost-items/new" className="btn-secondary text-sm">
            <Plus size={16} className="mr-1" /> Report Lost
          </Link>
          <Link href="/dashboard/found-items/new" className="btn-primary text-sm">
            <Plus size={16} className="mr-1" /> Report Found
          </Link>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((stat) => {
          const Icon = stat.icon;
          return (
            <Link key={stat.label} href={stat.href}>
              <Card hover className="flex items-center gap-4">
                <div className={`p-3 rounded-xl ${stat.color}`}>
                  <Icon size={20} />
                </div>
                <div>
                  <p className="text-2xl font-bold text-gray-900">{stat.value}</p>
                  <p className="text-xs text-gray-500">{stat.label}</p>
                </div>
              </Card>
            </Link>
          );
        })}
      </div>

      {/* Recent items */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Lost Items */}
        <Card>
          <CardHeader>
            <CardTitle>Recent Lost Items</CardTitle>
            <Link
              href="/dashboard/lost-items"
              className="text-xs text-primary-600 hover:underline flex items-center gap-1"
            >
              View all <ArrowRight size={12} />
            </Link>
          </CardHeader>
          <div className="space-y-3">
            {lostItems?.items?.length ? (
              lostItems.items.map((item) => (
                <div
                  key={item.id}
                  className="flex items-center justify-between py-2 border-b border-gray-50 last:border-0"
                >
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-gray-900 truncate">
                      {item.title}
                    </p>
                    <p className="text-xs text-gray-400">
                      {formatRelative(item.created_at)}
                    </p>
                  </div>
                  <ItemStatusBadge status={item.status} />
                </div>
              ))
            ) : (
              <p className="text-sm text-gray-400 text-center py-4">
                No lost items reported yet
              </p>
            )}
          </div>
        </Card>

        {/* Recent Matches */}
      {/* Recent Matches */}
<Card>
  <CardHeader>
    <CardTitle>Recent Matches</CardTitle>
    <Link
      href="/dashboard/matches"
      className="text-xs text-primary-600 hover:underline flex items-center gap-1"
    >
      View all <ArrowRight size={12} />
    </Link>
  </CardHeader>
  <div className="space-y-3">
    {matches?.matches?.length ? (
      matches.matches.map((match) => (
        <div
          key={match.id}
          className="flex items-center justify-between py-2 border-b border-gray-50 last:border-0"
        >
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-gray-900">
              {(match.confidence_score * 100).toFixed(1)}% confidence
            </p>
            <p className="text-xs text-gray-400">
              {formatRelative(match.created_at)}
            </p>
          </div>
          <MatchStatusBadge status={match.status} />
        </div>
      ))
    ) : (
      <p className="text-sm text-gray-400 text-center py-4">
        No matches found yet
      </p>
    )}
  </div>
</Card>

      </div>
    </div>
  );
}
