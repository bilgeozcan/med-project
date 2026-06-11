import { useTranslations } from "next-intl";

export function Abstract() {
  const t = useTranslations("landing");

  // The abstract body is stored as a single string with \n\n paragraph separators.
  const bodyText = t("abstract.body");
  const paragraphs = bodyText.split("\n\n").filter(Boolean);

  return (
    <section
      className="border-t border-border px-4 py-12 md:px-6 md:py-16 lg:px-8 lg:py-24"
      aria-labelledby="abstract-heading"
    >
      <div className="mx-auto max-w-3xl space-y-6">
        <h2
          id="abstract-heading"
          className="text-2xl font-semibold text-foreground"
        >
          {t("abstract.title")}
        </h2>

        <div className="space-y-4">
          {paragraphs.map((para, idx) => (
            <p
              key={idx}
              className="text-base leading-relaxed text-foreground/80"
            >
              {para}
            </p>
          ))}
        </div>
      </div>
    </section>
  );
}
