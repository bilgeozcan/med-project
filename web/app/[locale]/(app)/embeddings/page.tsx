import { Suspense } from "react";
import { getTranslations } from "next-intl/server";
import { EmbeddingsClient } from "./_components/embeddings-client";
import { EmbeddingsSkeleton } from "./_components/embeddings-skeleton";

export async function generateMetadata() {
  const t = await getTranslations("embeddings");
  return {
    title: t("page.title"),
    description: t("page.subtitle"),
  };
}

export default async function EmbeddingsPage() {
  return (
    <Suspense fallback={<EmbeddingsSkeleton />}>
      <EmbeddingsClient />
    </Suspense>
  );
}
