import { cn } from "@/lib/utils/cn";
import type { ClaimStatus, ItemStatus, MatchStatus, NotificationType } from "@/lib/types";

interface BadgeProps {
  children: React.ReactNode;
  variant?: "primary" | "success" | "warning" | "danger" | "gray";
  className?: string;
}

export default function Badge({ children, variant = "gray", className }: BadgeProps) {
  const variants = {
    primary: "bg-primary-50 text-primary-700",
    success: "bg-green-50 text-green-700",
    warning: "bg-yellow-50 text-yellow-700",
    danger: "bg-red-50 text-red-700",
    gray: "bg-gray-100 text-gray-600",
  };

  return (
    <span className={cn("badge", variants[variant], className)}>
      {children}
    </span>
  );
}

// ─── Status badge helpers ──────────────────────────────────────────────────────

export function ItemStatusBadge({ status }: { status: ItemStatus }) {
  const map: Record<ItemStatus, { label: string; variant: BadgeProps["variant"] }> = {
    active:    { label: "Active",    variant: "success" },
    matched:   { label: "Matched",   variant: "primary" },
    claimed:   { label: "Claimed",   variant: "warning" },
    recovered: { label: "Recovered", variant: "success" },
    closed:    { label: "Closed",    variant: "gray"    },
    expired:   { label: "Expired",   variant: "gray"    },
  };
  const { label, variant } = map[status] ?? { label: status, variant: "gray" };
  return <Badge variant={variant}>{label}</Badge>;
}


export function MatchStatusBadge({ status }: { status: MatchStatus }) {
  const map: Record<MatchStatus, { label: string; variant: BadgeProps["variant"] }> = {
    pending:   { label: "Pending",   variant: "warning" },
    confirmed: { label: "Confirmed", variant: "success" },
    rejected:  { label: "Rejected",  variant: "danger"  },
    expired:   { label: "Expired",   variant: "gray"    },
  };
  const { label, variant } = map[status] ?? { label: status, variant: "gray" };
  return <Badge variant={variant}>{label}</Badge>;
}

export function ClaimStatusBadge({ status }: { status: ClaimStatus }) {
  const map: Record<ClaimStatus, { label: string; variant: BadgeProps["variant"] }> = {
    submitted:    { label: "Submitted",    variant: "primary" },
    under_review: { label: "Under Review", variant: "warning" },
    approved:     { label: "Approved",     variant: "success" },
    rejected:     { label: "Rejected",     variant: "danger"  },
    withdrawn:    { label: "Withdrawn",    variant: "gray"    },
  };
  const { label, variant } = map[status] ?? { label: status, variant: "gray" };
  return <Badge variant={variant}>{label}</Badge>;
}
