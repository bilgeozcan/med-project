import Link from "next/link";
import { Compass } from "lucide-react";

export default function NotFound() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center px-4 py-24 text-center md:px-6 lg:px-8">
      <div className="mx-auto max-w-md space-y-6">
        <div className="flex justify-center">
          <Compass
            className="text-muted-foreground h-12 w-12"
            aria-hidden="true"
          />
        </div>
        <h1 className="text-foreground text-3xl leading-snug font-semibold">
          Sayfa Bulunamadı
        </h1>
        <p className="text-muted-foreground text-base leading-relaxed">
          Aradığınız sayfa mevcut değil veya taşınmış olabilir.
        </p>
        <Link
          href="/"
          className="bg-primary text-primary-foreground hover:bg-primary/90 focus-visible:ring-ring inline-flex h-11 min-w-[44px] items-center justify-center rounded-md px-6 text-base font-medium transition-colors duration-150 ease-out focus-visible:ring-2 focus-visible:ring-offset-2 focus-visible:outline-none"
        >
          Ana Sayfaya Dön
        </Link>
      </div>
    </main>
  );
}
