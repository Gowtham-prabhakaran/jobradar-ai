"use client";

import { useState, useTransition } from "react";
import { toast } from "sonner";

import { FIELD_COPY, type SearchField } from "@/lib/settings";

import { saveSearchListAction } from "./actions";
import { ChipEditor, SaveBar } from "./ChipEditor";

/** One editable search-settings list with its own Save. */
export function SearchListEditor({ field, initial }: { field: SearchField; initial: string[] }) {
  const copy = FIELD_COPY[field];
  const [values, setValues] = useState(initial);
  const [saved, setSaved] = useState(initial);
  const [pending, startTransition] = useTransition();
  const dirty = values.join("\n") !== saved.join("\n");

  function save() {
    startTransition(async () => {
      const result = await saveSearchListAction(field, values);
      if (result.ok) {
        setSaved(values);
        toast.success(`${copy.label} saved. The next run uses them.`);
      } else {
        toast.error(result.error);
      }
    });
  }

  return (
    <div className="py-5 first:pt-0">
      <h3 className="font-medium">{copy.label}</h3>
      <p className="mt-0.5 mb-3 max-w-prose text-sm text-muted-foreground">{copy.help}</p>
      <ChipEditor
        label={copy.label}
        values={values}
        onChange={setValues}
        placeholder={copy.placeholder}
        noun={copy.noun}
        disabled={pending}
      />
      <SaveBar dirty={dirty} pending={pending} onSave={save} onReset={() => setValues(saved)} />
    </div>
  );
}
