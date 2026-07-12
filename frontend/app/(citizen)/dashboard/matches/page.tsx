"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import {
  BarChart3,
  ArrowRight,
  Zap,
  MapPin,
  Calendar,
  Tag,
  Search,
} from "lucide-react";

import { useAuthStore } from "@/lib/stores/auth.store";
import { matchesApi, searchApi } from "@/lib/api";
import Card from "@/components/ui/Card";
import { MatchStatusBadge } from "@/components/ui/Badge";
import EmptyState from "@/components/ui/EmptyState";
import Spinner from "@/components/ui/Spinner";
import {
  formatRelative,
  formatConfidenceNumber,
  formatDate,
  formatCategory,
} from "@/lib/utils/format";
import { cn } from "@/lib/utils/cn";

// ─── Confidence Bar ────────────────────────────────────────────────────────
function ConfidenceBar({ score }: { score: number }) {
  const pct = formatConfidenceNumber(score);
  const color =
    pct >= 80 ? "bg-green-500" : pct >= 60 ? "bg-yellow-500" : "bg-red-400";

  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-2 bg-gray-100 rounded-full overflow-hidden">
        <div
          className={cn("h-full rounded-full transition-all", color)}
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className="text-xs font-semibold text-gray-700 w-10 text-right">
        {pct}%
      </span>
    </div>
  );
}

// ─── Item card (lost or found) ─────────────────────────────────────────────
function ItemCard({
  label,
  title,
  category,
  location,
  date,
  imageUrl,
  color,
  brand,
}: {
  label: string;
  title: string;
  category?: string;
  location?: string;
  date?: string;
  imageUrl?: string;
  color?: string;
  brand?: string;
}) {
  return (
    <div className="bg-gray-50 rounded-lg p-3">
      <p className="text-[10px] uppercase tracking-wider text-gray-400 font-semibold mb-2">
        {label}
      </p>
      <div className="flex gap-3">
        <div className="w-16 h-16 rounded-md bg-white border border-gray-200 overflow-hidden flex items-center justify-center flex-shrink-0">
          {imageUrl ? (
            <img
              src={imageUrl}
              alt={title}
              className="w-full h-full object-cover"
            />
          ) : (
            <Search size={20} className="text-gray-300" />
          )}
        </div>
        <div className="flex-1 min-w-0">
          <p className="text-sm font-semibold text-gray-900 line-clamp-2">
            {title}
          </p>
          {category && (
            <p className="text-xs text-gray-500 mt-0.5 flex items-center gap-1">
              <Tag size={10} />
              {formatCategory(category)}
            </p>
          )}
          {location && (
            <p className="text-xs text-gray-500 mt-0.5 flex items-center gap-1 truncate">
              <MapPin size={10} />
              {location}
            </p>
          )}
          {date && (
            <p className="text-xs text-gray-400 mt-0.5 flex items-center gap-1">
              <Calendar size={10} />
              {formatDate(date)}
            </p>
          )}
          {(color || brand) && (
            <p className="text-[11px] text-gray-400 mt-1 truncate">
              {[brand, color].filter(Boolean).join(" • ")}
            </p>
          )}
        </div>
      </div>
    </div>
  );
}

// ─── Score Breakdown ───────────────────────────────────────────────────────
function ScoreBreakdown({ match }: { match: any }) {
  const cells = [
    { label: "Text",     score: match.text_similarity },
    { label: "Image",    score: match.image_similarity },
    { label: "Location", score: match.location_similarity },
    { label: "Date",     score: match.date_similarity },
    { label: "Category", score: match.category_similarity },
    { label: "Attrs",    score: match.attribute_similarity },
  ];
  return (
    <div className="grid grid-cols-3 gap-2">
      {cells.map((c) => (
        <div key={c.label} className="bg-gray-50 rounded-lg p-2 text-center">
          <p className="text-[10px] uppercase tracking-wide text-gray-500">
            {c.label}
          </p>
          <p className="text-sm font-semibold text-gray-900">
            {formatConfidenceNumber(c.score ?? 0)}%
          </p>
        </div>
      ))}
    </div>
  );
}

// ─── Page ──────────────────────────────────────────────────────────────────
export default function MatchesPage() {
  const { isAuthenticated } = useAuthStore();
  const queryClient = useQueryClient();

  const { data, isLoading, refetch } = useQuery({
    queryKey: ["my-matches-full"],
    queryFn: () => matchesApi.getMyMatches(0, 50),
    enabled: isAuthenticated,
  });

  const matches = data?.matches ?? [];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">AI Matches</h1>
          <p className="text-sm text-gray-500 mt-1">
            {matches.length} potential match{matches.length !== 1 ? "es" : ""} found
          </p>
        </div>
        <button
          onClick={() => refetch()}
          className="btn-secondary text-sm flex items-center gap-2"
        >
          <Zap size={14} />
          Refresh
        </button>
      </div>

      {isLoading ? (
        <div className="flex items-center justify-center py-20">
          <Spinner size="lg" text="Loading matches..." />
        </div>
      ) : matches.length === 0 ? (
        <Card>
          <EmptyState
            icon={BarChart3}
            title="No matches yet"
            description="Use the AI matching engine on your lost items to find potential matches."
          />
        </Card>
      ) : (
        <div className="space-y-4">
          {matches.map((match) => (
            <Card key={match.id} className="hover:shadow-card-hover transition-shadow">
              {/* Header */}
              <div className="flex items-start justify-between mb-4">
                <div>
                  <p className="text-sm font-semibold text-gray-900">
                    Match #{match.id.slice(0, 8)}
                  </p>
                  <p className="text-xs text-gray-400 mt-0.5">
                    {formatRelative(match.created_at)}
                  </p>
                </div>
                <MatchStatusBadge status={match.status} />
              </div>

              {/* AI Reasoning */}
              {match.ai_reasoning && (
                <div className="bg-blue-50 border border-blue-100 rounded-lg p-3 mb-4">
                  <p className="text-xs text-blue-700 leading-relaxed">
                    🤖 {match.ai_reasoning}
                  </p>
                </div>
              )}

              {/* Side-by-side lost vs found */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 mb-4">
                <ItemCard
                  label="Lost Item"
                  title={match.lost_item?.title ?? "Unknown item"}
                  category={match.lost_item?.category}
                  location={match.lost_item?.location}
                  date={match.lost_item?.date}
                  imageUrl={match.lost_item?.image_url}
                  brand={match.lost_item?.brand}
                  color={match.lost_item?.color}
                />
                <ItemCard
                  label="Found Item"
                  title={match.found_item?.title ?? "Unknown item"}
                  category={match.found_item?.category}
                  location={match.found_item?.location}
                  date={match.found_item?.date}
                  imageUrl={match.found_item?.image_url}
                  brand={match.found_item?.brand}
                  color={match.found_item?.color}
                />
              </div>

              {/* Overall confidence */}
              <div className="mb-4">
                <p className="text-xs text-gray-500 mb-1.5">
                  Overall Confidence
                </p>
                <ConfidenceBar score={match.confidence_score} />
              </div>

              {/* Score breakdown */}
              <div className="mb-4">
                <p className="text-xs text-gray-500 mb-1.5">
                  Match Score Breakdown
                </p>
                <ScoreBreakdown match={match} />
              </div>

              <Link
                href={`/dashboard/matches/${match.id}`}
                className="flex items-center gap-1 text-xs text-primary-600 hover:underline font-medium"
              >
                View full details & submit claim <ArrowRight size={12} />
              </Link>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
