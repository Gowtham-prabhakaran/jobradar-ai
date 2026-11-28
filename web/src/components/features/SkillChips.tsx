import { cn } from "@/lib/utils";

type Props = { matched: string[]; missing: string[]; limit?: number; className?: string };

/** Matched skills as filled chips, missing skills as outlined chips. */
export function SkillChips({ matched, missing, limit, className }: Props) {
  const shownMatched = limit ? matched.slice(0, limit) : matched;
  const shownMissing = limit ? missing.slice(0, limit) : missing;
  const hidden = matched.length + missing.length - shownMatched.length - shownMissing.length;
  if (!matched.length && !missing.length) return null;
  return (
    <ul className={cn("flex flex-wrap gap-1.5", className)} aria-label="Skills">
      {shownMatched.map((skill) => (
        <li
          key={`m-${skill}`}
          className="rounded-full bg-accent px-2.5 py-0.5 text-xs text-accent-foreground"
        >
          <span className="sr-only">Has: </span>
          {skill}
        </li>
      ))}
      {shownMissing.map((skill) => (
        <li
          key={`x-${skill}`}
          className="rounded-full border border-dashed border-input px-2.5 py-0.5 text-xs text-muted-foreground"
        >
          <span className="sr-only">Missing: </span>
          {skill}
        </li>
      ))}
      {hidden > 0 && <li className="px-1 py-0.5 text-xs text-muted-foreground">+{hidden} more</li>}
    </ul>
  );
}
