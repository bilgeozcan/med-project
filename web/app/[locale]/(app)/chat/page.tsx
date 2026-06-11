import { Suspense } from "react";
import { getTranslations } from "next-intl/server";
import { ChatClient } from "./_components/chat-client";
import { ResultSkeleton } from "./_components/result-skeleton";

export async function generateMetadata() {
  const t = await getTranslations("chat");
  return {
    title: t("page.title"),
    description: t("page.subtitle"),
  };
}

export default async function ChatPage() {
  return (
    <Suspense fallback={<ResultSkeleton />}>
      <ChatClient />
    </Suspense>
  );
}
