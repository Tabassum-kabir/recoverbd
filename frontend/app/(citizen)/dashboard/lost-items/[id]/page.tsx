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
  FileText,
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
import Spinner from "@/components/ui/Spinner";
import { formatDate, formatDateTime, formatCategory } from "@/lib/utils/format";

export default function LostItemDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const router = useRouter();
  const queryClient = useQueryClient();

  const { data: item, isLoading } = useQuery({
    queryKey: ["lost-item", id],
    queryFn: () => lostItemsApi.getById(id),
    enabled: !!id,
  });

  const findMatchesMutation = useMutation({
    mutationFn: () => searchApi.matchLostItem(id),
    onSuccess: (res) => {
      const count = res.matches_created ?? res.matches?.length ?? 0;
      toast.success(
        count > 0
          ? `🎯 Found ${count} new match${count !== 1 ? "es" : ""}!`
          : "🤖 AI ran but found no matches yet."
      );
      queryClient.invalidateQueries({ queryKey: ["my-matches-full"] });
    },
    onError: (err: any) => {
      toast.error(
        err?.response?.data?.detail ?? "AI matching failed. Please try again."
      );
    },
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-20">
        <Spinner size="lg" text="Loading lost item..." />
      </div>
    );
  }

  if (!item) {
    return (
      <Card>
        <div className="text-center py-12">
          <p className="text-sm text-gray-500">Item not found.</p>
          <Link href="/dashboard/lost-items">
            <Button variant="secondary" className="mt-3">
              Back
            </Button>
          </Link>
        </div>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <button
          onClick={() => router.back()}
          className="flex items-center gap-1 text-sm text-gray-600 hover:text-gray-900"
        >
          <ArrowLeft size={16} /> Back
        </button>
        <ItemStatusBadge status={item.status} />
      </div>

      <div>
        <h1 className="text-2xl font-bold text-gray-900">{item.title}</h1>
        <p className="text-sm text-gray-500 mt-1">
          Reported {formatDateTime(item.created_at)}
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <Card>
          <h2 className="text-base font-semibold text-gray-900 mb-3">
            Description
          </h2>
          <p className="text-sm text-gray-700 whitespace-pre-line">
            {item.description}
          </p>
          {item.distinctive_features && (
            <div className="mt-3 pt-3 border-t border-gray-100">
              <p className="text-xs uppercase tracking-wider text-gray-500 mb-1">
                Distinctive Features
              </p>
              <p className="text-sm text-gray-700">
                {item.distinctive_features}
              </p>
            </div>
          )}
        </Card>

        <Card>
          <h2 className="text-base font-semibold text-gray-900 mb-3">Details</h2>
          <div className="space-y-2 text-sm text-gray-600">
            <p className="flex items-center gap-2">
              <Tag size={14} className="text-gray-400" />
              {formatCategory(item.category)}
            </p>
            {item.brand && (
              <p className="flex items-center gap-2">
                <span className="text-gray-400">Brand:</span> {item.brand}
              </p>
            )}
            {item.color && (
              <p className="flex items-center gap-2">
                <span className="text-gray-400">Color:</span> {item.color}
              </p>
            )}
            <p className="flex items-center gap-2">
              <MapPin size={14} className="text-gray-400" />
              {item.lost_district ?? item.lost_location ?? "—"}
              {item.lost_division ? `, ${item.lost_division}` : ""}
            </p>
            <p className="flex items-center gap-2">
              <Calendar size={14} className="text-gray-400" />
              Lost on {formatDate(item.lost_date)}
            </p>
          </div>
        </Card>
      </div>

      <Card className="bg-gradient-to-r from-primary-50 to-blue-50 border-primary-100">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold text-gray-900 mb-1 flex items-center gap-2">
              <Sparkles size={16} className="text-primary-600" />
              Run AI Matching
            </h2>
            <p className="text-sm text-gray-600">
              Search our database of found items for potential matches.
            </p>
          </div>
          <Button
            onClick={() => findMatchesMutation.mutate()}
            disabled={findMatchesMutation.isPending}
            leftIcon={
              findMatchesMutation.isPending ? (
                <Loader2 size={16} className="animate-spin" />
              ) : (
                <Sparkles size={16} />
              )
            }
          >
            {findMatchesMutation.isPending ? "Searching..." : "Find Matches"}
          </Button>
        </div>
      </Card>
    </div>
  );
}