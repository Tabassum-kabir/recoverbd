"use client";

import { useQuery } from "@tanstack/react-query";
import { useAuthStore } from "@/lib/stores/auth.store";
import { claimsApi } from "@/lib/api/claims";
import Card from "@/components/ui/Card";
import { ClaimStatusBadge } from "@/components/ui/Badge";
import EmptyState from "@/components/ui/EmptyState";
import Spinner from "@/components/ui/Spinner";
import { formatRelative } from "@/lib/utils/format";
import { ClipboardList, ArrowRight } from "lucide-react";
import Link from "next/link";

export default function ClaimsPage() {
  const { isAuthenticated } = useAuthStore();

  const { data, isLoading } = useQuery({
    queryKey: ["my-claims-full"],
    queryFn: () => claimsApi.getMyClaims(0, 50),
    enabled: isAuthenticated,
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-20">
        <Spinner size="lg" text="Loading claims..." />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">My Claims</h1>
        <p className="text-sm text-gray-500 mt-1">
          {data?.total ?? 0} claim{data?.total !== 1 ? "s" : ""} submitted
        </p>
      </div>

      {!data?.items?.length ? (
        <Card>
          <EmptyState
            icon={ClipboardList}
            title="No claims submitted"
            description="When you find a match for your lost item, you can submit a claim to recover it."
          />
        </Card>
      ) : (
        <div className="space-y-4">
          {data.items.map((claim) => (
            <Card key={claim.id} hover>
              <div className="flex items-start justify-between mb-3">
                <div>
                  <p className="text-sm font-semibold text-gray-900">
                    Claim #{claim.id.slice(0, 8)}
                  </p>
                  <p className="text-xs text-gray-400 mt-0.5">
                    {formatRelative(claim.created_at)}
                  </p>
                </div>
                <ClaimStatusBadge status={claim.status} />
              </div>

              <p className="text-sm text-gray-600 line-clamp-2 mb-3">
                {claim.description}
              </p>

              {claim.rejection_reason && (
                <div className="bg-red-50 border border-red-100 rounded-lg p-3 mb-3">
                  <p className="text-xs text-red-600 font-medium">
                    Rejection reason:
                  </p>
                  <p className="text-xs text-red-500 mt-0.5">
                    {claim.rejection_reason}
                  </p>
                </div>
              )}

              <Link
                href={`/dashboard/claims/${claim.id}`}
                className="flex items-center gap-1 text-xs text-primary-600 hover:underline font-medium"
              >
                View details <ArrowRight size={12} />
              </Link>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
