"use client";

import { use } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowLeft,
  MapPin,
  Calendar,
  Tag,
  Sparkles,
  CheckCircle2,
  XCircle,
  FileText,
} from "lucide-react";

import { useAuthStore } from "@/lib/stores/auth.store";
import { matchesApi } from "@/lib/api/matches";
import { claimsApi } from "@/lib/api/claims";
import Card from "@/components/ui/Card";
import { MatchStatusBadge } from "@/components/ui/Badge";
import Spinner from "@/components/ui/Spinner";
import Button from "@/components/ui/Button";
import {
  formatConfidenceNumber,
  formatDate,
  formatDateTime,
  formatCategory,
} from "@/lib/utils/format";
import { cn } from "@/lib/utils/cn";
import toast from "react-hot-toast";

// ─── Confidence Bar ────────────────────────────────────────────────────────
function ConfidenceBar({ score }: { score: number }) {
  const pct = formatConfidenceNumber(score);
  const color =
    pct >= 80 ? "bg-green-500" : pct >= 60 ? "bg-yellow-500" : "bg-red-400";

  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-2.5 bg-gray-100 rounded-full overflow-hidden">
        <div
          className={cn("h-full rounded-full transition-all", color)}
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className="text-sm font-semibold text-gray-700 w-12 text-right">
        {pct}%
      </span>
    </div>
  );
}

// ─── Score cell ────────────────────────────────────────────────────────────
function ScoreCell({
  label,
  score,
}: {
  label: string;
  score: number;
}) {
  const pct = formatConfidenceNumber(score);
  const color =
    pct >= 80 ? "text-green-700" : pct >= 60 ? "text-yellow-700" : "text-red-600";
  return (
    <div className="bg-white border border-gray-100 rounded-lg p-3 text-center">
      <p className="text-[11px] uppercase tracking-wider text-gray-500 mb-1">
        {label}
      </p>
      <p className={cn("text-lg font-bold", color)}>{pct}%</p>
    </div>
  );
}

// ─── Item panel ────────────────────────────────────────────────────────────
function ItemPanel({
  label,
  item,
  accent,
}: {
  label: string;
  item: any;
  accent: "red" | "green";
}) {
  return (
    <Card>
      <div className="flex items-center justify-between mb-3">
        <span
          className={cn(
            "badge",
            accent === "red"
              ? "bg-red-50 text-red-700"
              : "bg-green-50 text-green-700"
          )}
        >
          {label}
        </span>
        {item?.status && (
          <span className="text-xs text-gray-400 capitalize">
            {item.status}
          </span>
        )}
      </div>

      {/* Image */}
      <div className="w-full aspect-square rounded-lg bg-gray-100 overflow-hidden mb-4 flex items-center justify-center">
        {item?.image_url ? (
          <img
            src={item.image_url}
            alt={item.title}
            className="w-full h-full object-cover"
          />
        ) : (
          <FileText size={48} className="text-gray-300" />
        )}
      </div>

      <h3 className="text-lg font-bold text-gray-900 mb-2">
        {item?.title ?? "—"}
      </h3>

      <div className="space-y-1.5 text-sm text-gray-600">
        {item?.category && (
          <p className="flex items-center gap-2">
            <Tag size={14} className="text-gray-400" />
            <span>{formatCategory(item.category)}</span>
          </p>
        )}
        {item?.location && (
          <p className="flex items-center gap-2">
            <MapPin size={14} className="text-gray-400" />
            <span>{item.location}</span>
          </p>
        )}
        {item?.date && (
          <p className="flex items-center gap-2">
            <Calendar size={14} className="text-gray-400" />
            <span>{formatDate(item.date)}</span>
          </p>
        )}
      </div>

      {(item?.brand || item?.color) && (
        <div className="mt-3 pt-3 border-t border-gray-100 flex gap-2 flex-wrap">
          {item?.brand && (
            <span className="text-xs px-2 py-1 bg-gray-100 rounded">
              Brand: <strong>{item.brand}</strong>
            </span>
          )}
          {item?.color && (
            <span className="text-xs px-2 py-1 bg-gray-100 rounded">
              Color: <strong>{item.color}</strong>
            </span>
          )}
        </div>
      )}
    </Card>
  );
}

// ─── Page ──────────────────────────────────────────────────────────────────
export default function MatchDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const { user } = useAuthStore();
  const router = useRouter();
  const queryClient = useQueryClient();

  const {
    data: match,
    isLoading,
    error,
  } = useQuery({
    queryKey: ["match", id],
    queryFn: () => matchesApi.getById(id),
    enabled: !!id,
  });

  // Submit claim mutation
  const claimMutation = useMutation({
    mutationFn: (description: string) =>
      claimsApi.create({
        match_id: id,
        description,
      }),
    onSuccess: () => {
      toast.success("Claim submitted successfully!");
      queryClient.invalidateQueries({ queryKey: ["match", id] });
      queryClient.invalidateQueries({ queryKey: ["my-matches-full"] });
      queryClient.invalidateQueries({ queryKey: ["my-claims-full"] });
    },
    onError: (err: any) => {
      toast.error(
        err?.response?.data?.detail ?? "Failed to submit claim"
      );
    },
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-20">
        <Spinner size="lg" text="Loading match..." />
      </div>
    );
  }

  if (error || !match) {
    return (
      <Card>
        <div className="text-center py-12">
          <XCircle size={48} className="mx-auto text-red-300 mb-3" />
          <h3 className="font-semibold text-gray-900 mb-1">Match not found</h3>
          <p className="text-sm text-gray-500 mb-4">
            This match may have been removed or you don't have access.
          </p>
          <Link href="/dashboard/matches">
            <Button variant="secondary">Back to Matches</Button>
          </Link>
        </div>
      </Card>
    );
  }

  const scores = match.match_explanation?.scores ?? {};

  const handleSubmitClaim = () => {
    const description = window.prompt(
      "Describe why this item is yours (include identifying details):"
    );
    if (description && description.trim().length >= 10) {
      claimMutation.mutate(description.trim());
    } else if (description !== null) {
      toast.error("Please provide at least 10 characters.");
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <button
          onClick={() => router.back()}
          className="flex items-center gap-1 text-sm text-gray-600 hover:text-gray-900"
        >
          <ArrowLeft size={16} /> Back
        </button>
        <MatchStatusBadge status={match.status} />
      </div>

      <div>
        <h1 className="text-2xl font-bold text-gray-900">
          Match #{match.id.slice(0, 8)}
        </h1>
        <p className="text-sm text-gray-500 mt-1">
          Created {formatDateTime(match.created_at)}
        </p>
      </div>

      {/* AI Reasoning */}
      {match.ai_reasoning && (
        <Card className="bg-gradient-to-r from-blue-50 to-indigo-50 border-blue-100">
          <div className="flex items-start gap-3">
            <Sparkles size={20} className="text-blue-600 mt-0.5 flex-shrink-0" />
            <div>
              <p className="text-xs uppercase tracking-wider text-blue-700 font-semibold mb-1">
                AI Reasoning
              </p>
              <p className="text-sm text-blue-900 leading-relaxed">
                {match.ai_reasoning}
              </p>
            </div>
          </div>
        </Card>
      )}

      {/* Confidence */}
      <Card>
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-base font-semibold text-gray-900">
            Overall Confidence
          </h2>
          <span className="text-2xl font-bold text-primary-600">
            {formatConfidenceNumber(match.confidence_score)}%
          </span>
        </div>
        <ConfidenceBar score={match.confidence_score} />
      </Card>

      {/* Side-by-side items */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <ItemPanel label="Lost Item" item={match.lost_item} accent="red" />
        <ItemPanel label="Found Item" item={match.found_item} accent="green" />
      </div>

      {/* Score breakdown */}
      <Card>
        <h2 className="text-base font-semibold text-gray-900 mb-3">
          Match Score Breakdown
        </h2>
        <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
          <ScoreCell label="Text Similarity"      score={match.text_similarity} />
          <ScoreCell label="Image Similarity"     score={match.image_similarity} />
          <ScoreCell label="Location Proximity"   score={match.location_similarity} />
          <ScoreCell label="Date Proximity"       score={match.date_similarity} />
          <ScoreCell label="Category Match"       score={match.category_similarity} />
          <ScoreCell label="Attribute Match"      score={match.attribute_similarity} />
        </div>
        <p className="text-[11px] text-gray-400 mt-3">
          Weighted: text 30% • image 25% • location 20% • date 10% • category 8% • attribute 7%
        </p>
      </Card>

      {/* Action buttons */}
      {match.status === "pending" && (
        <Card>
          <h2 className="text-base font-semibold text-gray-900 mb-2">
            Take Action
          </h2>
          <p className="text-sm text-gray-600 mb-4">
            If this is your lost item, submit a claim. The found-item owner and
            admins will review your proof.
          </p>
          <div className="flex gap-3">
            <Button
              onClick={handleSubmitClaim}
              disabled={claimMutation.isPending}
            >
              <CheckCircle2 size={16} className="mr-1" />
              {claimMutation.isPending ? "Submitting..." : "Submit Claim"}
            </Button>
            <Link href="/dashboard/matches">
              <Button variant="secondary">Dismiss</Button>
            </Link>
          </div>
        </Card>
      )}

      {match.status === "confirmed" && (
        <Card className="bg-green-50 border-green-100">
          <div className="flex items-center gap-3">
            <CheckCircle2 size={24} className="text-green-600" />
            <div>
              <p className="font-semibold text-green-900">Match confirmed</p>
              <p className="text-sm text-green-700">
                The two items have been confirmed as a match by an admin.
              </p>
            </div>
          </div>
        </Card>
      )}

      {match.status === "rejected" && (
        <Card className="bg-red-50 border-red-100">
          <div className="flex items-center gap-3">
            <XCircle size={24} className="text-red-600" />
            <div>
              <p className="font-semibold text-red-900">Match rejected</p>
              <p className="text-sm text-red-700">
                This match has been marked as not a real match.
              </p>
            </div>
          </div>
        </Card>
      )}
    </div>
  );
}