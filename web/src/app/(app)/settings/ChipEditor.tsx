"use client";

import { Plus, X } from "lucide-react";
import { useId, useState } from "react";

import { cleanList } from "@/lib/settings";

type Props = {
  label: string;
  values: string[];
  onChange: (values: string[]) => void;
  placeholder: string;
  noun: string;
  disabled?: boolean;
};

/** A list of removable chips plus an input that adds one (Enter or comma also adds). */
export function ChipEditor({ label, values, onChange, placeholder, noun, disabled }: Props) {
  const [draft, setDraft] = useState("");
  const inputId = useId();

  function add() {
    const parts = draft.split(",");
    if (parts.every((p) => !p.trim())) return;
    onChange(cleanList([...values, ...parts]));
    setDraft("");
  }

  return (
    <div>
      {values.length > 0 ? (
        <ul className="flex flex-wrap gap-1.5" aria-label={label}>
          {values.map((value) => (
            <li
              key={value}
              className="inline-flex h-8 items-center gap-1 rounded-full border border-input bg-card pr-1 pl-3 text-sm"
            >
              {value}
              <button
                type="button"
                disabled={disabled}
                onClick={() => onChange(values.filter((v) => v !== value))}
                aria-label={`Remove ${value}`}
                className="inline-flex size-6 items-center justify-center rounded-full text-muted-foreground transition-colors hover:bg-muted hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none disabled:opacity-50"
              >
                <X className="size-3.5" aria-hidden />
              </button>
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-sm text-muted-foreground">No {noun} yet.</p>
      )}
      <div className="mt-2.5 flex max-w-md gap-2">
        <label htmlFor={inputId} className="sr-only">
          Add a {noun}
        </label>
        <input
          id={inputId}
          value={draft}
          disabled={disabled}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === ",") {
              e.preventDefault();
              add();
            }
          }}
          placeholder={placeholder}
          maxLength={80}
          className="h-8 min-w-0 flex-1 rounded-md border border-input bg-card px-2.5 text-sm placeholder:text-muted-foreground focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none disabled:opacity-50"
        />
        <button
          type="button"
          onClick={add}
          disabled={disabled || !draft.trim()}
          className="inline-flex h-8 items-center gap-1 rounded-md border border-input bg-card px-2.5 text-sm font-medium transition-colors hover:bg-muted focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none disabled:opacity-50"
        >
          <Plus className="size-3.5" aria-hidden />
          Add
        </button>
      </div>
    </div>
  );
}

/** Save and Undo-changes buttons shared by every editable section. */
export function SaveBar({
  dirty,
  pending,
  onSave,
  onReset,
}: {
  dirty: boolean;
  pending: boolean;
  onSave: () => void;
  onReset: () => void;
}) {
  if (!dirty && !pending) return null;
  return (
    <div className="mt-3 flex items-center gap-2">
      <button
        type="button"
        onClick={onSave}
        disabled={pending}
        className="inline-flex h-8 items-center rounded-md bg-primary px-3 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90 focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:outline-none disabled:opacity-60"
      >
        {pending ? "Saving…" : "Save"}
      </button>
      <button
        type="button"
        onClick={onReset}
        disabled={pending}
        className="inline-flex h-8 items-center rounded-md px-3 text-sm font-medium text-muted-foreground transition-colors hover:bg-muted hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none disabled:opacity-60"
      >
        Undo changes
      </button>
    </div>
  );
}
