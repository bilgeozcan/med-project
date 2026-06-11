import { Workflow } from "lucide-react";

interface AdminEmptyProps {
  title: string;
  body: string;
}

export function AdminEmpty({ title, body }: AdminEmptyProps) {
  return (
    <div className="border-border bg-muted/30 flex flex-col items-center gap-3 rounded-lg border px-6 py-12 text-center">
      <Workflow
        className="text-muted-foreground h-8 w-8"
        aria-hidden="true"
      />
      <div>
        <p className="text-foreground text-sm font-medium">{title}</p>
        <p className="text-muted-foreground mt-1 text-sm">{body}</p>
      </div>
    </div>
  );
}
