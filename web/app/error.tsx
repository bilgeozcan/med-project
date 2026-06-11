"use client";

import { AlertCircle } from "lucide-react";
import { useEffect } from "react";

export default function ErrorPage({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <main
      className="flex min-h-screen flex-col items-center justify-center px-4 py-24 text-center md:px-6 lg:px-8"
      role="alert"
      aria-live="assertive"
    >
      <div className="mx-auto max-w-md space-y-6">
        <div className="flex justify-center">
          <AlertCircle
            className="text-destructive h-12 w-12"
            aria-hidden="true"
          />
        </div>
        <h1 className="text-foreground text-3xl leading-snug font-semibold">
          Bir hata oluştu
        </h1>
        <p className="text-muted-foreground text-base leading-relaxed">
          Bir şeyler ters gitti. Lütfen tekrar deneyin.
        </p>
        {error.digest && (
          <p className="text-muted-foreground font-mono text-xs">
            Hata kodu: {error.digest}
          </p>
        )}
        <button
          onClick={reset}
          className="bg-primary text-primary-foreground hover:bg-primary/90 focus-visible:ring-ring inline-flex h-11 min-w-[44px] items-center justify-center rounded-md px-6 text-base font-medium transition-colors duration-150 ease-out focus-visible:ring-2 focus-visible:ring-offset-2 focus-visible:outline-none"
        >
          Tekrar Dene
        </button>
      </div>
    </main>
  );
}
