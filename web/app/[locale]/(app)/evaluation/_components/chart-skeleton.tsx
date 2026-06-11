import { Skeleton } from "@/components/ui/skeleton";

interface ChartSkeletonProps {
  height?: number;
  className?: string;
}

export function ChartSkeleton({ height = 300, className }: ChartSkeletonProps) {
  return (
    <div
      className={className}
      style={{ height }}
      aria-label="Loading chart..."
      role="status"
    >
      <Skeleton className="h-full w-full rounded-lg" />
    </div>
  );
}
