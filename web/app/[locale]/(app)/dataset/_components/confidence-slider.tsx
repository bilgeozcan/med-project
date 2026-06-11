"use client";

import { useRef, useCallback, useId } from "react";
import { cn } from "@/lib/utils";

interface ConfidenceSliderProps {
  min: number;
  max: number;
  onChangeMin: (val: number) => void;
  onChangeMax: (val: number) => void;
  label: string;
}

const STEP = 0.05;
const TRACK_MIN = 0;
const TRACK_MAX = 1;

export function ConfidenceSlider({
  min,
  max,
  onChangeMin,
  onChangeMax,
  label,
}: ConfidenceSliderProps) {
  const trackRef = useRef<HTMLDivElement>(null);
  const minId = useId();
  const maxId = useId();

  const handleMinChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const val = parseFloat(e.target.value);
      if (val <= max) onChangeMin(val);
    },
    [max, onChangeMin],
  );

  const handleMaxChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const val = parseFloat(e.target.value);
      if (val >= min) onChangeMax(val);
    },
    [min, onChangeMax],
  );

  const leftPercent = ((min - TRACK_MIN) / (TRACK_MAX - TRACK_MIN)) * 100;
  const rightPercent = ((max - TRACK_MIN) / (TRACK_MAX - TRACK_MIN)) * 100;

  return (
    <div className="flex flex-col gap-1">
      <span className="text-muted-foreground text-xs">
        {label}:{" "}
        <span className="text-foreground tabular-nums font-medium">
          {min.toFixed(2)} – {max.toFixed(2)}
        </span>
      </span>
      <div
        ref={trackRef}
        className="relative flex h-5 w-40 items-center"
        role="group"
        aria-label={label}
      >
        {/* Track background */}
        <div className="bg-muted pointer-events-none absolute inset-x-0 h-1.5 rounded-full" />
        {/* Active range fill */}
        <div
          className="bg-primary pointer-events-none absolute h-1.5 rounded-full"
          style={{ left: `${leftPercent}%`, right: `${100 - rightPercent}%` }}
          aria-hidden="true"
        />
        {/* Min thumb */}
        <input
          id={minId}
          type="range"
          min={TRACK_MIN}
          max={TRACK_MAX}
          step={STEP}
          value={min}
          onChange={handleMinChange}
          className={cn(
            "pointer-events-auto absolute inset-0 h-full w-full cursor-pointer appearance-none bg-transparent",
            "[&::-webkit-slider-thumb]:bg-primary [&::-webkit-slider-thumb]:h-4 [&::-webkit-slider-thumb]:w-4 [&::-webkit-slider-thumb]:appearance-none [&::-webkit-slider-thumb]:rounded-full [&::-webkit-slider-thumb]:border-2 [&::-webkit-slider-thumb]:border-background [&::-webkit-slider-thumb]:shadow-sm",
            "[&::-moz-range-thumb]:bg-primary [&::-moz-range-thumb]:h-4 [&::-moz-range-thumb]:w-4 [&::-moz-range-thumb]:rounded-full [&::-moz-range-thumb]:border-2 [&::-moz-range-thumb]:border-background",
            "focus-visible:outline-none focus-visible:[&::-webkit-slider-thumb]:ring-2 focus-visible:[&::-webkit-slider-thumb]:ring-ring focus-visible:[&::-webkit-slider-thumb]:ring-offset-2",
          )}
          aria-label={`Minimum ${label}`}
          aria-valuemin={TRACK_MIN}
          aria-valuemax={TRACK_MAX}
          aria-valuenow={min}
        />
        {/* Max thumb */}
        <input
          id={maxId}
          type="range"
          min={TRACK_MIN}
          max={TRACK_MAX}
          step={STEP}
          value={max}
          onChange={handleMaxChange}
          className={cn(
            "pointer-events-auto absolute inset-0 h-full w-full cursor-pointer appearance-none bg-transparent",
            "[&::-webkit-slider-thumb]:bg-primary [&::-webkit-slider-thumb]:h-4 [&::-webkit-slider-thumb]:w-4 [&::-webkit-slider-thumb]:appearance-none [&::-webkit-slider-thumb]:rounded-full [&::-webkit-slider-thumb]:border-2 [&::-webkit-slider-thumb]:border-background [&::-webkit-slider-thumb]:shadow-sm",
            "[&::-moz-range-thumb]:bg-primary [&::-moz-range-thumb]:h-4 [&::-moz-range-thumb]:w-4 [&::-moz-range-thumb]:rounded-full [&::-moz-range-thumb]:border-2 [&::-moz-range-thumb]:border-background",
            "focus-visible:outline-none focus-visible:[&::-webkit-slider-thumb]:ring-2 focus-visible:[&::-webkit-slider-thumb]:ring-ring focus-visible:[&::-webkit-slider-thumb]:ring-offset-2",
          )}
          aria-label={`Maximum ${label}`}
          aria-valuemin={TRACK_MIN}
          aria-valuemax={TRACK_MAX}
          aria-valuenow={max}
        />
      </div>
    </div>
  );
}
