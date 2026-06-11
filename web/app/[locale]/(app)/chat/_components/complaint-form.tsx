"use client";

import { useRef, forwardRef, useImperativeHandle } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Loader2, SendHorizonal } from "lucide-react";
import { useTranslations } from "next-intl";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormMessage,
} from "@/components/ui/form";
import { cn } from "@/lib/utils";

const EXAMPLE_COMPLAINTS = [
  "baş ağrısı",
  "göğüs ağrısı",
  "mide bulantısı",
  "boğaz ağrısı",
  "eklem ağrısı",
];

type ComplaintFormValues = { complaint: string };

export interface ComplaintFormHandle {
  prefill: (value: string) => void;
}

interface ComplaintFormProps {
  isPending: boolean;
  onSubmit: (complaint: string) => void;
  onReset: () => void;
}

export const ComplaintForm = forwardRef<ComplaintFormHandle, ComplaintFormProps>(
  function ComplaintForm({ isPending, onSubmit, onReset }, ref) {
    const t = useTranslations("chat");
    const submitRef = useRef<HTMLButtonElement>(null);

    const complaintSchema = z.object({
      complaint: z
        .string()
        .min(4, t("form.validation.tooShort"))
        .max(1000, t("form.validation.tooLong")),
    });

    const form = useForm<ComplaintFormValues>({
      resolver: zodResolver(complaintSchema),
      defaultValues: { complaint: "" },
      mode: "onBlur",
    });

    useImperativeHandle(ref, () => ({
      prefill: (value: string) => {
        form.setValue("complaint", value, { shouldValidate: false });
        submitRef.current?.focus();
      },
    }));

    function handleSubmit(values: ComplaintFormValues) {
      onSubmit(values.complaint);
    }

    function handleExampleClick(complaint: string) {
      form.setValue("complaint", complaint, { shouldValidate: false });
      submitRef.current?.focus();
    }

    function handleClear() {
      form.reset();
      onReset();
    }

    function handleKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
      if ((e.metaKey || e.ctrlKey) && e.key === "Enter") {
        e.preventDefault();
        void form.handleSubmit(handleSubmit)();
      }
    }

    return (
      <Form {...form}>
        <form onSubmit={form.handleSubmit(handleSubmit)} noValidate>
          <FormField
            control={form.control}
            name="complaint"
            render={({ field, fieldState }) => (
              <FormItem>
                <Label htmlFor="complaint-input">{t("form.inputLabel")}</Label>
                <FormControl>
                  <Textarea
                    {...field}
                    id="complaint-input"
                    placeholder={t("form.placeholder")}
                    className={cn(
                      "min-h-32 max-h-60 resize-none",
                      fieldState.error && "aria-invalid:true",
                    )}
                    aria-required="true"
                    aria-describedby="complaint-helper complaint-error"
                    disabled={isPending}
                    onKeyDown={handleKeyDown}
                  />
                </FormControl>
                <p
                  id="complaint-helper"
                  className="text-xs text-muted-foreground"
                >
                  {t("form.helper")}
                </p>
                <FormMessage id="complaint-error" />
              </FormItem>
            )}
          />

          {/* Example chips */}
          <div className="mt-3">
            <p className="mb-2 text-xs text-muted-foreground">
              {t("form.examples.title")}:
            </p>
            <div className="flex flex-wrap gap-2">
              {EXAMPLE_COMPLAINTS.map((complaint) => (
                <button
                  key={complaint}
                  type="button"
                  onClick={() => handleExampleClick(complaint)}
                  disabled={isPending}
                  className="inline-flex min-h-[44px] items-center rounded-full border border-border bg-background px-3 py-1 text-sm text-foreground transition-colors hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50"
                >
                  {complaint}
                </button>
              ))}
            </div>
          </div>

          {/* Form actions */}
          <div className="mt-4 flex items-center justify-end gap-2">
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={handleClear}
              disabled={isPending}
            >
              {t("form.clear")}
            </Button>
            <Button
              ref={submitRef}
              type="submit"
              size="sm"
              disabled={isPending}
              className="min-w-[120px] gap-2"
            >
              {isPending ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                  {t("form.analyzing")}
                </>
              ) : (
                <>
                  <SendHorizonal className="h-4 w-4" aria-hidden="true" />
                  {t("form.submit")}
                </>
              )}
            </Button>
          </div>
        </form>
      </Form>
    );
  }
);
