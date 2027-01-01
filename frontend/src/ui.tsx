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

export function Source({ quote, url, date }: { quote: string; url: string; date: string }) {
  // Single line breaks come from the page layout; blank lines separate paragraphs.
  const text = quote.trim().replace(/(?<!\n)\n(?!\n)/g, " ");
  return (
    <blockquote>
      <p lang="de">“{text}”</p>
      <cite>
        <a href={url} target="_blank" rel="noreferrer">
          {url.replace(/^https?:\/\//, "")}
        </a>
        <br />
        Kontrol tarihi: {formatDate(date)}
      </cite>
    </blockquote>
  );
}

/** On a phone the detail is below the list, so selecting a row scrolls to it. */
export function showDetail() {
  if (window.matchMedia?.("(max-width: 820px)").matches) {
    requestAnimationFrame(() => document.querySelector(".right")?.scrollIntoView());
  }
}

export function useCatalog() {
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    api.catalog().then(setCatalog, (e: Error) => setError(e.message));
  }, []);
  return { catalog, error };
}
