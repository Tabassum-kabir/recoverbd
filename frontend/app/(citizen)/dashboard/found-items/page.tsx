"use client";

import { useQuery } from "@tanstack/react-query";
import { useAuthStore } from "@/lib/stores/auth.store";
import { foundItemsApi } from "@/lib/api/found-items";
import Card from "@/components/ui/Card";
import Button from "@/components/ui/Button";
import { ItemStatusBadge } from "@/components/ui/Badge";
import EmptyState from "@/components/ui/EmptyState";
import Spinner from "@/components/ui/Spinner";
import { formatDate, formatCategory } from "@/lib/utils/format";
import { Plus, Package, MapPin } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";

export default function FoundItemsPage() {
  const { isAuthenticated } = useAuthStore();
  const router = useRouter();

  const { data, isLoading } = useQuery({
    queryKey: ["my-found-items-full"],
    queryFn: () => foundItemsApi.getMine({ limit: 50 }),
    enabled: isAuthenticated,
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-20">
        <Spinner size="lg" text="Loading your found items..." />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">My Found Items</h1>
          <p className="text-sm text-gray-500 mt-1">
            {data?.total ?? 0} item{data?.total !== 1 ? "s" : ""} reported
          </p>
        </div>
        <Link href="/dashboard/found-items/new">
          <Button leftIcon={<Plus size={16} />}>Report Found Item</Button>
        </Link>
      </div>

      {!data?.items?.length ? (
        <Card>
          <EmptyState
            icon={Package}
            title="No found items reported"
            description="Found something? Report it and help reunite it with its owner."
            action={{
              label: "Report Found Item",
              onClick: () => router.push("/dashboard/found-items/new"),
            }}
          />
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {data.items.map((item) => (
            <Link key={item.id} href={`/dashboard/found-items/${item.id}`}>
              <Card hover>
                <div className="flex items-start justify-between mb-3">
                  <div className="flex-1 min-w-0">
                    <h3 className="font-semibold text-gray-900 truncate">
                      {item.title}
                    </h3>
                    <p className="text-xs text-gray-500 mt-0.5">
                      {formatCategory(item.category)}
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
                    {item.found_district ?? item.found_location ?? "Unknown location"}
                  </span>
                  <span>Found on {formatDate(item.found_date)}</span>
                </div>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
