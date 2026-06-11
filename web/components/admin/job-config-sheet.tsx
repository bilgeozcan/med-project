"use client";

import { useCallback, useId } from "react";
import { useTranslations } from "next-intl";
import { useForm, useWatch, type SubmitHandler } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { toast } from "sonner";
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetDescription,
  SheetFooter,
} from "@/components/ui/sheet";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useCreateJob } from "@/lib/hooks/use-jobs";
import type { JobKind } from "@/lib/schemas/jobs";
import {
  GenerateFormSchema,
  ValidateFormSchema,
  IndexFormSchema,
  EvaluateFormSchema,
} from "@/lib/schemas/jobs";
import type { BranchItem } from "@/lib/api/meta";

// Infer types directly so they match what Zod produces
type GenerateValues = {
  limit: number;
  branches?: string[];
};
type ValidateValues = Record<string, never>;
type IndexValues = {
  kind: "bm25" | "dense" | "chroma" | "all";
};
type EvaluateValues = {
  baselines: string[];
  split: "test" | "validation";
};

interface JobConfigSheetProps {
  kind: JobKind | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  branches: BranchItem[];
}

function FieldError({ message }: { message?: string }) {
  if (!message) return null;
  return <p className="text-sm text-destructive">{message}</p>;
}

// Checkbox multi-select for branches / baselines
function CheckboxGroup({
  options,
  value,
  onChange,
  label,
}: {
  options: { id: string; label: string }[];
  value: string[];
  onChange: (v: string[]) => void;
  label: string;
}) {
  const toggle = (id: string) => {
    onChange(
      value.includes(id) ? value.filter((v) => v !== id) : [...value, id],
    );
  };

  return (
    <div>
      <p className="mb-2 text-sm font-medium">{label}</p>
      <div className="max-h-48 space-y-1.5 overflow-y-auto rounded-lg border border-input p-2">
        {options.map((opt) => (
          <label
            key={opt.id}
            className="flex cursor-pointer items-center gap-2 text-sm"
          >
            <input
              type="checkbox"
              checked={value.includes(opt.id)}
              onChange={() => toggle(opt.id)}
              className="h-4 w-4 rounded border-input accent-primary focus:ring-ring"
            />
            {opt.label}
          </label>
        ))}
        {options.length === 0 && (
          <p className="text-muted-foreground py-2 text-center text-xs">
            —
          </p>
        )}
      </div>
    </div>
  );
}

function GenerateForm({
  branches,
  onSubmit,
  onCancel,
  isPending,
}: {
  branches: BranchItem[];
  onSubmit: (values: GenerateValues) => void;
  onCancel: () => void;
  isPending: boolean;
}) {
  const t = useTranslations();
  const limitId = useId();

  const {
    register,
    handleSubmit,
    control,
    setValue,
    formState: { errors },
  } = useForm<GenerateValues>({
    resolver: zodResolver(GenerateFormSchema),
    defaultValues: { limit: 100, branches: [] },
    mode: "onBlur",
  });

  const branches_ = useWatch({ control, name: "branches" }) ?? [];
  const branchOptions = branches.map((b) => ({ id: b.id, label: b.label_tr }));

  const submitHandler: SubmitHandler<GenerateValues> = (values) => onSubmit(values);

  return (
    <form onSubmit={handleSubmit(submitHandler)} className="space-y-4 p-4">
      <div className="grid gap-2">
        <Label htmlFor={limitId}>
          {t("admin.config.generate.limit")} <span aria-hidden="true">*</span>
        </Label>
        <Input
          id={limitId}
          type="number"
          min={1}
          max={10000}
          aria-required="true"
          {...register("limit", { valueAsNumber: true })}
        />
        <FieldError message={errors.limit?.message} />
      </div>

      <div className="grid gap-2">
        <CheckboxGroup
          options={branchOptions}
          value={branches_}
          onChange={(v) => setValue("branches", v, { shouldValidate: true })}
          label={t("admin.config.generate.branches")}
        />
      </div>

      <SheetFooter className="-mx-4 px-4 pt-2">
        <Button type="button" variant="outline" onClick={onCancel} disabled={isPending}>
          {t("admin.config.cancel")}
        </Button>
        <Button type="submit" disabled={isPending}>
          {isPending ? t("common.loading") : t("admin.config.submit")}
        </Button>
      </SheetFooter>
    </form>
  );
}

function ValidateForm({
  onSubmit,
  onCancel,
  isPending,
}: {
  onSubmit: (values: ValidateValues) => void;
  onCancel: () => void;
  isPending: boolean;
}) {
  const t = useTranslations();

  const { handleSubmit } = useForm<ValidateValues>({
    resolver: zodResolver(ValidateFormSchema),
    defaultValues: {},
    mode: "onBlur",
  });

  const submitHandler: SubmitHandler<ValidateValues> = (values) => onSubmit(values);

  return (
    <form onSubmit={handleSubmit(submitHandler)} className="space-y-4 p-4">
      <p className="text-sm text-muted-foreground">
        {t("admin.config.validate.realProviderOnly")}
      </p>

      <SheetFooter className="-mx-4 px-4 pt-2">
        <Button type="button" variant="outline" onClick={onCancel} disabled={isPending}>
          {t("admin.config.cancel")}
        </Button>
        <Button type="submit" disabled={isPending}>
          {isPending ? t("common.loading") : t("admin.config.submit")}
        </Button>
      </SheetFooter>
    </form>
  );
}

function IndexForm({
  onSubmit,
  onCancel,
  isPending,
}: {
  onSubmit: (values: IndexValues) => void;
  onCancel: () => void;
  isPending: boolean;
}) {
  const t = useTranslations();
  const kindId = useId();

  const {
    handleSubmit,
    control,
    setValue,
    formState: { errors },
  } = useForm<IndexValues>({
    resolver: zodResolver(IndexFormSchema),
    defaultValues: { kind: "all" },
    mode: "onBlur",
  });

  const kind = useWatch({ control, name: "kind" });
  const submitHandler: SubmitHandler<IndexValues> = (values) => onSubmit(values);

  return (
    <form onSubmit={handleSubmit(submitHandler)} className="space-y-4 p-4">
      <div className="grid gap-2">
        <Label htmlFor={kindId}>
          {t("admin.config.index.kind")} <span aria-hidden="true">*</span>
        </Label>
        <Select
          value={kind}
          onValueChange={(v) =>
            setValue("kind", v as IndexValues["kind"], { shouldValidate: true })
          }
        >
          <SelectTrigger id={kindId} className="w-full">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="bm25">
              {t("admin.config.index.indexKind.bm25")}
            </SelectItem>
            <SelectItem value="dense">
              {t("admin.config.index.indexKind.dense")}
            </SelectItem>
            <SelectItem value="chroma">
              {t("admin.config.index.indexKind.chroma")}
            </SelectItem>
            <SelectItem value="all">
              {t("admin.config.index.indexKind.all")}
            </SelectItem>
          </SelectContent>
        </Select>
        <FieldError message={errors.kind?.message} />
      </div>

      <SheetFooter className="-mx-4 px-4 pt-2">
        <Button type="button" variant="outline" onClick={onCancel} disabled={isPending}>
          {t("admin.config.cancel")}
        </Button>
        <Button type="submit" disabled={isPending}>
          {isPending ? t("common.loading") : t("admin.config.submit")}
        </Button>
      </SheetFooter>
    </form>
  );
}

function EvaluateForm({
  onSubmit,
  onCancel,
  isPending,
}: {
  onSubmit: (values: EvaluateValues) => void;
  onCancel: () => void;
  isPending: boolean;
}) {
  const t = useTranslations();
  const splitId = useId();

  const {
    handleSubmit,
    control,
    setValue,
    formState: { errors },
  } = useForm<EvaluateValues>({
    resolver: zodResolver(EvaluateFormSchema),
    defaultValues: {
      baselines: ["bm25", "dense", "hybrid_rrf"],
      split: "test",
    },
    mode: "onBlur",
  });

  const baselines = useWatch({ control, name: "baselines" });
  const split = useWatch({ control, name: "split" });

  const baselineOptions = [
    { id: "bm25", label: "BM25" },
    { id: "dense", label: "Dense" },
    { id: "hybrid_rrf", label: "Hybrid RRF" },
  ];

  const submitHandler: SubmitHandler<EvaluateValues> = (values) => onSubmit(values);

  return (
    <form onSubmit={handleSubmit(submitHandler)} className="space-y-4 p-4">
      <div className="grid gap-2">
        <CheckboxGroup
          options={baselineOptions}
          value={baselines}
          onChange={(v) => setValue("baselines", v, { shouldValidate: true })}
          label={t("admin.config.evaluate.baselines")}
        />
        <FieldError message={errors.baselines?.message} />
      </div>

      <div className="grid gap-2">
        <Label htmlFor={splitId}>{t("admin.config.evaluate.split")}</Label>
        <Select
          value={split}
          onValueChange={(v) =>
            setValue("split", v as EvaluateValues["split"], { shouldValidate: true })
          }
        >
          <SelectTrigger id={splitId} className="w-full">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="test">test</SelectItem>
            <SelectItem value="validation">validation</SelectItem>
          </SelectContent>
        </Select>
      </div>

      <SheetFooter className="-mx-4 px-4 pt-2">
        <Button type="button" variant="outline" onClick={onCancel} disabled={isPending}>
          {t("admin.config.cancel")}
        </Button>
        <Button type="submit" disabled={isPending}>
          {isPending ? t("common.loading") : t("admin.config.submit")}
        </Button>
      </SheetFooter>
    </form>
  );
}

export function JobConfigSheet({
  kind,
  open,
  onOpenChange,
  branches,
}: JobConfigSheetProps) {
  const t = useTranslations();
  const createJob = useCreateJob();

  const handleClose = useCallback(() => onOpenChange(false), [onOpenChange]);

  const handleSubmitGenerate = useCallback(
    async (values: GenerateValues) => {
      try {
        const job = await createJob.mutateAsync({
          kind: "generate",
          params: {
            limit: values.limit,
            branches: values.branches?.length ? values.branches : undefined,
          },
        });
        toast.success(t("admin.config.queued", { jobId: job.job_id }));
        onOpenChange(false);
      } catch {
        toast.error(t("common.error"));
      }
    },
    [createJob, t, onOpenChange],
  );

  const handleSubmitValidate = useCallback(
    async () => {
      try {
        const job = await createJob.mutateAsync({
          kind: "validate",
          params: {},
        });
        toast.success(t("admin.config.queued", { jobId: job.job_id }));
        onOpenChange(false);
      } catch {
        toast.error(t("common.error"));
      }
    },
    [createJob, t, onOpenChange],
  );

  const handleSubmitIndex = useCallback(
    async (values: IndexValues) => {
      try {
        const job = await createJob.mutateAsync({
          kind: "index",
          params: { kind: values.kind },
        });
        toast.success(t("admin.config.queued", { jobId: job.job_id }));
        onOpenChange(false);
      } catch {
        toast.error(t("common.error"));
      }
    },
    [createJob, t, onOpenChange],
  );

  const handleSubmitEvaluate = useCallback(
    async (values: EvaluateValues) => {
      try {
        const job = await createJob.mutateAsync({
          kind: "evaluate",
          params: { baselines: values.baselines, split: values.split },
        });
        toast.success(t("admin.config.queued", { jobId: job.job_id }));
        onOpenChange(false);
      } catch {
        toast.error(t("common.error"));
      }
    },
    [createJob, t, onOpenChange],
  );

  const kindTitles: Record<JobKind, string> = {
    generate: t("admin.launcher.generate.title"),
    validate: t("admin.launcher.validate.title"),
    index: t("admin.launcher.index.title"),
    evaluate: t("admin.launcher.evaluate.title"),
  };

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent side="right" showCloseButton>
        <SheetHeader className="pr-8">
          <SheetTitle>{kind ? kindTitles[kind] : ""}</SheetTitle>
          <SheetDescription>
            {kind
              ? t(
                  `admin.launcher.${kind}.body` as Parameters<typeof t>[0],
                )
              : ""}
          </SheetDescription>
        </SheetHeader>

        {kind === "generate" && (
          <GenerateForm
            branches={branches}
            onSubmit={(v) => void handleSubmitGenerate(v)}
            onCancel={handleClose}
            isPending={createJob.isPending}
          />
        )}
        {kind === "validate" && (
          <ValidateForm
            onSubmit={() => void handleSubmitValidate()}
            onCancel={handleClose}
            isPending={createJob.isPending}
          />
        )}
        {kind === "index" && (
          <IndexForm
            onSubmit={(v) => void handleSubmitIndex(v)}
            onCancel={handleClose}
            isPending={createJob.isPending}
          />
        )}
        {kind === "evaluate" && (
          <EvaluateForm
            onSubmit={(v) => void handleSubmitEvaluate(v)}
            onCancel={handleClose}
            isPending={createJob.isPending}
          />
        )}
      </SheetContent>
    </Sheet>
  );
}
