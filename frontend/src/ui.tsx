// Small pieces shared by the pages.

import { useEffect, useState, type ReactNode } from "react";
import { NavLink } from "react-router";
import type { Catalog, Status } from "./api";
import { api } from "./api";

export const STATUS_LABELS: Record<Status, string> = {
  met: "Tutuyor",
  unclear: "Belirsiz",
  missing: "Eksik",
  eliminated: "Elendi",
};

export const REVIEW_LABELS = {
  absent: "Henüz girilmedi",
  pending: "Kontrol edilmedi",
  approved: "Onaylandı",
  rejected: "Reddedildi",
};

export function formatDate(iso: string): string {
  // Plain dates are read as UTC midnight, so they are also shown in UTC.
  return new Date(iso).toLocaleDateString("tr-TR", {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
}

const isLocal = ["localhost", "127.0.0.1", "[::1]"].includes(window.location.hostname);

export function Page({ left, children }: { left: ReactNode; children: ReactNode }) {
  return (
    <div className="page">
      <nav className="nav" aria-label="Sayfalar">
        <NavLink to="/">Profil</NavLink>
        <NavLink to="/sonuclar">Sonuçlar</NavLink>
        <NavLink to="/soru">Soru sor</NavLink>
        {isLocal && <NavLink to="/onay">Onay</NavLink>}
      </nav>
      <section className="left">
        <div className="brand">zulassung</div>
        {left}
      </section>
      <main className="right">{children}</main>
    </div>
  );
}

/** One line of a left-hand list: name, dotted line, value, small text below. */
export function Row(props: {
  name: string;
  value: string;
  detail?: ReactNode;
  selected: boolean;
  onSelect: () => void;
}) {
  return (
    <li>
      <button
        type="button"
        className="row"
        aria-current={props.selected ? "true" : undefined}
        onClick={props.onSelect}
      >
        <span>{props.name}</span>
        <i aria-hidden="true" />
        <b>{props.value}</b>
        {props.detail && <small>{props.detail}</small>}
      </button>
    </li>
  );
}

export function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
    </label>
  );
}

export function ExampleTag() {
  return <strong className="tag">ÖRNEK</strong>;
}

export function Warning() {
  return (
    <p className="notice">
      Son kararı üniversite verir, başvurmadan önce resmi sayfayı kontrol et.
    </p>
  );
}

/** Splits a passage into text and tables. Table lines start with a vertical bar. */
function blocksOf(quote: string): { isTable: boolean; lines: string[] }[] {
  const blocks: { isTable: boolean; lines: string[] }[] = [];
  for (const line of quote.trim().split("\n")) {
    const isTable = line.startsWith("|");
    const last = blocks.at(-1);
    if (last?.isTable === isTable) last.lines.push(line);
    else blocks.push({ isTable, lines: [line] });
  }
  return blocks.filter((block) => block.lines.some((line) => line.trim()));
}

const cellsOf = (row: string) => row.replace(/^\||\|$/g, "").split("|").map((cell) => cell.trim());

function QuotedTable({ lines }: { lines: string[] }) {
  const [head, ...rows] = lines.filter((line) => !/^\|( --- \|)+\s*$/.test(line)).map(cellsOf);
  if (!head) return null;
  return (
    <div className="table">
      <table lang="de">
        <thead>
          <tr>
            {head.map((cell, i) => (
              <th key={i}>{cell}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, y) => (
            <tr key={y}>
              {row.map((cell, x) => (
                <td key={x}>{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const MAX_AGE_DAYS = 30;

function isOld(checkedAt: string): boolean {
  return Date.now() - Date.parse(checkedAt) > MAX_AGE_DAYS * 86_400_000;
}

interface SourceProps {
  quote: string;
  url: string;
  date: string;
  page?: number | null;
}

export function Source({ quote, url, date, page }: SourceProps) {
  const blocks = blocksOf(quote);
  return (
    <blockquote>
      {blocks.map(({ isTable, lines }, i) =>
        isTable ? (
          <QuotedTable key={i} lines={lines} />
        ) : (
          <p key={i} lang="de">
            {i === 0 && "“"}
            {/* Single line breaks come from the page layout. Blank lines and lists stay. */}
            {lines.join("\n").trim().replace(/(?<!\n)\n(?!\n|- )/g, " ")}
            {i === blocks.length - 1 && "”"}
          </p>
        ),
      )}
      <cite>
        <a href={page ? `${url}#page=${page}` : url} target="_blank" rel="noreferrer">
          {url.replace(/^https?:\/\//, "")}
        </a>
        <br />
        Kontrol tarihi: {formatDate(date)}
        {isOld(date) && (
          <strong> (30 günden eski, resmi sayfadan tekrar kontrol et)</strong>
        )}
      </cite>
    </blockquote>
  );
}

/** On a phone the detail is below the list, so selecting a row scrolls and moves the focus to it. */
export function showDetail() {
  if (!window.matchMedia?.("(max-width: 820px)").matches) return;
  // Wait until React has drawn the newly selected detail.
  requestAnimationFrame(() => {
    document.querySelector(".right")?.scrollIntoView();
    const heading = document.querySelector<HTMLElement>(".right h2");
    if (!heading) return;
    heading.tabIndex = -1; // lets a script focus it, without adding a Tab stop
    heading.focus({ preventScroll: true });
  });
}

/** The way back from the detail to the selected row. The browser scrolls to the focused row. */
export function showList() {
  document.querySelector<HTMLElement>(".row[aria-current]")?.focus();
}

export function useCatalog() {
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    api.catalog().then(setCatalog, (e: Error) => setError(e.message));
  }, []);
  return { catalog, error };
}
