"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import Link from "next/link";
import {
  Plus,
  Search,
  MapPin,
  Calendar,
  Sparkles,
  Loader2,
  CheckCircle2,
} from "lucide-react";
import toast from "react-hot-toast";

import { useAuthStore } from "@/lib/stores/auth.store";
import { lostItemsApi } from "@/lib/api/lost-items";
import { searchApi } from "@/lib/api";
import Card from "@/components/ui/Card";
import Button from "@/components/ui/Button";
import { ItemStatusBadge } from "@/components/ui/Badge";
import EmptyState from "@/components/ui/EmptyState";
import Spinner from "@/components/ui/Spinner";
import { formatDate } from "@/lib/utils/format";

// ─── Lost Item Card with Find Matches ──────────────────────────────────────
function LostItemCard({
  item,
  onFindMatches,
  isMatching,
}: {
  item: any;
  onFindMatches: (id: string) => void;
  isMatching: boolean;
}) {
  const detailHref = `/dashboard/lost-items/${item.id}`;
  return (
    <Card hover>
      <Link href={detailHref} className="block">
        <div className="flex items-start justify-between mb-3">
          <div className="flex-1 min-w-0">
            <h3 className="font-semibold text-gray-900 truncate">
              {item.title}
            </h3>
            <p className="text-xs text-gray-500 mt-0.5">
              {(item.category ?? "")
                .replace(/_/g, " ")
                .replace(/\b\w/g, (l: string) => l.toUpperCase())}
            </p>
          </div>
          <ItemStatusBadge status={item.status} />
        </div>
        <p className="text-sm text-gray-600 line-clamp-2 mb-3">
          {item.description}
        </p>
        <div className="flex items-center justify-between text-xs text-gray-400">
          <span className="flex items-center gap-1">
            <MapPin size={12} />
            {item.lost_district ?? item.lost_location ?? "Unknown location"}
          </span>
          <span className="flex items-center gap-1">
            <Calendar size={12} />
            {formatDate(item.lost_date)}
          </span>
        </div>
      </Link>

      {/* Find Matches Action */}
      <div className="mt-3 pt-3 border-t border-gray-100 flex gap-2">
        <button
          onClick={(e) => {
            e.preventDefault();
            onFindMatches(item.id);
          }}
          disabled={isMatching}
          className="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-2 text-xs font-medium rounded-md bg-primary-50 text-primary-700 hover:bg-primary-100 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          {isMatching ? (
            <>
              <Loader2 size={14} className="animate-spin" />
              AI searching...
            </>
          ) : (
            <>
              <Sparkles size={14} />
              Find AI Matches
            </>
          )}
        </button>
        <Link
          href={detailHref}
          className="px-3 py-2 text-xs font-medium rounded-md text-gray-600 hover:bg-gray-100 transition-colors"
        >
          Details
        </Link>
      </div>
    </Card>
  );
}

// ─── Page ──────────────────────────────────────────────────────────────────
export default function LostItemsPage() {
  const { isAuthenticated } = useAuthStore();
  const router = useRouter();
  const queryClient = useQueryClient();

  const { data, isLoading } = useQuery({
    queryKey: ["my-lost-items-full"],
    queryFn: () => lostItemsApi.getMine({ limit: 50 }),
    enabled: isAuthenticated,
  });

  const findMatchesMutation = useMutation({
    mutationFn: (lostItemId: string) => searchApi.matchLostItem(lostItemId),
    onSuccess: (res, lostItemId) => {
      const count = res.matches_created ?? res.matches?.length ?? 0;
      toast.success(
        count > 0
          ? `🎯 Found ${count} new match${count !== 1 ? "es" : ""}!`
          : "🤖 AI ran but found no matches yet. Try posting more details."
      );
      queryClient.invalidateQueries({ queryKey: ["my-matches-full"] });
      queryClient.invalidateQueries({ queryKey: ["matches", "lost-item", lostItemId] });
    },
    onError: (err: any) => {
      toast.error(
        err?.response?.data?.detail ?? "AI matching failed. Please try again."
      );
    },
  });

  const matchingId = findMatchesMutation.isPending
    ? findMatchesMutation.variables
    : null;

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-20">
        <Spinner size="lg" text="Loading your lost items..." />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">My Lost Items</h1>
          <p className="text-sm text-gray-500 mt-1">
            {data?.total ?? 0} item{data?.total !== 1 ? "s" : ""} reported •{" "}
            <span className="text-primary-600">
              Tap “Find AI Matches” to run matching
            </span>
          </p>
        </div>
        <Link href="/dashboard/lost-items/new">
          <Button leftIcon={<Plus size={16} />}>Report Lost Item</Button>
        </Link>
      </div>

      {!data?.items?.length ? (
        <Card>
          <EmptyState
            icon={Search}
            title="No lost items reported"
            description="Report a lost item and run our AI matching engine to find potential matches."
            action={{
              label: "Report Lost Item",
              onClick: () => router.push("/dashboard/lost-items/new"),
            }}
          />
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {data.items.map((item) => (
            <LostItemCard
              key={item.id}
              item={item}
              onFindMatches={(id) => findMatchesMutation.mutate(id)}
              isMatching={matchingId === item.id}
            />
          ))}
        </div>
      )}
    </div>
  );
}
