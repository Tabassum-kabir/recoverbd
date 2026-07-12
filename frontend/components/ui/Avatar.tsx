import { cn } from "@/lib/utils/cn";
import { getInitials } from "@/lib/utils/format";
import Image from "next/image";

interface AvatarProps {
  name: string;
  src?: string;
  size?: "sm" | "md" | "lg" | "xl";
  className?: string;
}

const sizes = {
  sm: "w-8 h-8 text-xs",
  md: "w-10 h-10 text-sm",
  lg: "w-12 h-12 text-base",
  xl: "w-16 h-16 text-xl",
};

export default function Avatar({ name, src, size = "md", className }: AvatarProps) {
  if (src) {
    return (
      <div className={cn("relative rounded-full overflow-hidden flex-shrink-0", sizes[size], className)}>
        <Image src={src} alt={name} fill className="object-cover" />
      </div>
    );
  }

  return (
    <div
      className={cn(
        "rounded-full bg-primary-100 text-primary-700 font-semibold",
        "flex items-center justify-center flex-shrink-0",
        sizes[size],
        className
      )}
    >
      {getInitials(name)}
    </div>
  );
}
