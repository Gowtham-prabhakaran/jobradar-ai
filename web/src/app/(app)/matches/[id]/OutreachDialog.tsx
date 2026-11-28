"use client";

import { Copy, MessageSquareText } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

const field =
  "h-9 w-full rounded-md border border-input bg-card px-2.5 text-sm focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none";

/** Draft a referral request. Draft only: you copy it and send it yourself. */
export function OutreachDialog({ matchId, company }: { matchId: string; company: string }) {
  const [draft, setDraft] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function generate(form: FormData) {
    setPending(true);
    setError(null);
    try {
      const response = await fetch("/api/outreach", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          matchId,
          contactName: form.get("contactName"),
          contactRelation: form.get("contactRelation"),
          channel: form.get("channel"),
          note: String(form.get("note") ?? "") || undefined,
        }),
      });
      const body = await response.json();
      if (!response.ok) setError(body.error ?? "Couldn't create the draft.");
      else setDraft(body.draft);
    } catch {
      setError("Couldn't reach the server. Check your connection.");
    } finally {
      setPending(false);
    }
  }

  async function copy() {
    await navigator.clipboard.writeText(draft);
    toast.success("Draft copied");
  }

  return (
    <Dialog>
      <DialogTrigger asChild>
        <Button variant="outline" className="gap-1.5">
          <MessageSquareText className="size-4" aria-hidden />
          Draft referral request
        </Button>
      </DialogTrigger>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>Draft a referral request</DialogTitle>
          <DialogDescription>
            For someone you know at {company}. You review, edit and send it yourself.
          </DialogDescription>
        </DialogHeader>

        <form action={generate} className="space-y-3">
          <div>
            <label htmlFor="contactName" className="text-sm font-medium">
              Contact&apos;s name
            </label>
            <Input id="contactName" name="contactName" required maxLength={100} className="mt-1" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label htmlFor="contactRelation" className="text-sm font-medium">
                How you know them
              </label>
              <select id="contactRelation" name="contactRelation" className={`${field} mt-1`}>
                <option value="alumni">Alumni</option>
                <option value="ex-colleague">Ex-colleague</option>
                <option value="same-role">Same role</option>
                <option value="other">Other</option>
              </select>
            </div>
            <div>
              <label htmlFor="channel" className="text-sm font-medium">
                Send via
              </label>
              <select id="channel" name="channel" className={`${field} mt-1`}>
                <option value="linkedin">LinkedIn</option>
                <option value="email">Email</option>
              </select>
            </div>
          </div>
          <div>
            <label htmlFor="note" className="text-sm font-medium">
              Anything to mention{" "}
              <span className="font-normal text-muted-foreground">(optional)</span>
            </label>
            <Textarea id="note" name="note" maxLength={500} rows={2} className="mt-1" />
          </div>
          <Button type="submit" disabled={pending} className="w-full">
            {pending ? "Writing draft…" : draft ? "Write another draft" : "Write draft"}
          </Button>
          {error && (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          )}
        </form>

        {draft && (
          <div className="space-y-2">
            <label htmlFor="draft" className="text-sm font-medium">
              Your draft
            </label>
            <Textarea
              id="draft"
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              rows={9}
              className="text-sm leading-relaxed"
            />
            <Button type="button" variant="secondary" onClick={copy} className="w-full gap-1.5">
              <Copy className="size-4" aria-hidden />
              Copy draft
            </Button>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}
