// What the lists, the sieve and the map say about a program. The status itself
// always comes from the backend.

import type { Catalog, Check, ProgramResult } from "./api";

export const cityOf = (program: ProgramResult, catalog: Catalog): string | null =>
  catalog.university_cities[program.university] ?? null;

const blocks = ({ status }: Check) => status === "missing" || status === "eliminated";

export const blockers = (program: ProgramResult) => program.checks.filter(blocks);

export const isOpen = ({ status }: ProgramResult) => status === "met" || status === "unclear";

export const tabOf = {
  open: isOpen,
  met: (program: ProgramResult) => program.status === "met",
  unclear: (program: ProgramResult) => program.status === "unclear",
  one: (program: ProgramResult) => !isOpen(program) && blockers(program).length === 1,
  all: () => true,
};
export type Tab = keyof typeof tabOf;

/** Short text for a row: what is missing, or how many requirements are unclear. */
export function statusText(program: ProgramResult): string {
  if (program.checks.length === 0) return program.reason;
  if (program.status === "met") return "Tutuyor";
  if (program.status === "unclear") {
    return `Belirsiz: ${program.checks.filter((check) => check.status === "unclear").length} şart`;
  }
  return `Eksik: ${blockers(program)
    .map((check) => check.label)
    .join(", ")}`;
}

/** Whole days until a date like "2027-03-15", counted from the local calendar day. */
export function daysLeft(iso: string, now = new Date()): number {
  const today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
  return Math.round((Date.parse(iso) - today) / 86_400_000);
}

/** Text for the days, or null when the program has no date. */
export function daysText({ deadline }: ProgramResult): string | null {
  if (!deadline) return null;
  const days = daysLeft(deadline.date);
  return days < 0 ? "geçti" : days === 0 ? "bugün" : `${days} gün`;
}
