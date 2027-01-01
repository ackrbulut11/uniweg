// What the lists, the sieve and the map say about a program. The status itself
// always comes from the backend.

import type { Catalog, Check, ProgramResult } from "./api";
import { t } from "./i18n";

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
  if (program.status === "met") return t("Tutuyor");
  if (program.status === "unclear") {
    const count = program.checks.filter((check) => check.status === "unclear").length;
    return t("Belirsiz: {count} şart", { count });
  }
  const labels = blockers(program).map((check) => check.label);
  return t("Eksik: {labels}", { labels: labels.join(", ") });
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
  if (days < 0) return t("geçti");
  return days === 0 ? t("bugün") : t("{count} gün", { count: days });
}
