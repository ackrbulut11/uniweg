// Small pieces shared by the pages.

import { createContext, useContext, useEffect, useId, useState, type ReactNode } from "react";
import { NavLink } from "react-router";
import type { Catalog, ReviewStatus, Status } from "./api";
import { api } from "./api";
import { labelOf, type Slider, type Trial } from "./explore";
import { currentLanguage, LANGUAGES, locale, t, type Language, type Text } from "./i18n";
import type { AnswerNews } from "./questions";
import { Sentence } from "./Sentence";

export const STATUS_LABELS: Record<Status, Text> = {
  met: "Tutuyor",
  unclear: "Belirsiz",
  missing: "Eksik",
  eliminated: "Elendi",
};

export const REVIEW_LABELS: Record<ReviewStatus, Text> = {
  pending: "Kontrol edilmedi",
  approved: "Onaylandı",
  rejected: "Reddedildi",
};

const DATE_FORMAT = { day: "numeric", month: "long", year: "numeric" } as const;

export function formatDate(iso: string): string {
  // Plain dates are read as UTC midnight, so they are also shown in UTC.
  return new Date(iso).toLocaleDateString(locale(), { ...DATE_FORMAT, timeZone: "UTC" });
}

/** The day on which something happened for the user, in their own time zone. */
export function formatLocalDay(iso: string): string {
  return new Date(iso).toLocaleDateString(locale(), DATE_FORMAT);
}

const isLocal = ["localhost", "127.0.0.1", "[::1]"].includes(window.location.hostname);

/** Set by App. The default lets a page work on its own. */
export const AnswerNewsContext = createContext<AnswerNews>(null);

const NEWS_LABELS: Record<NonNullable<AnswerNews>, Text> = {
  waiting: "cevap hazırlanıyor",
  new: "yeni cevap var",
  failed: "cevap gelmedi",
};

/** Set by App, which draws every page again in the new language. */
export const ChooseLanguageContext = createContext<(language: Language) => void>(() => {});

function LanguageMenu() {
  const choose = useContext(ChooseLanguageContext);
  return (
    <div className="set languages" role="group" aria-label={t("Dil")}>
      {LANGUAGES.map(({ key, name }) => (
        <button
          key={key}
          type="button"
          lang={key}
          aria-pressed={key === currentLanguage()}
          onClick={() => choose(key)}
        >
          {key.toUpperCase()} <span className="sr-only">{name}</span>
        </button>
      ))}
    </div>
  );
}

interface PageProps {
  top?: ReactNode; // across both columns
  left?: ReactNode;
  children: ReactNode;
}

/** With `left` the page has a list and a detail, without it the content takes the full width. */
export function Page({ top, left, children }: PageProps) {
  const news = useContext(AnswerNewsContext);
  return (
    <div className="page">
      <header className="head">
        <strong className="brand">zulassung</strong>
        <nav className="nav" aria-label={t("Sayfalar")}>
          <NavLink to="/">{t("Profil")}</NavLink>
          <NavLink to="/programlar">{t("Programlar")}</NavLink>
          <NavLink to="/kesfet">{t("Keşfet")}</NavLink>
          <NavLink to="/soru">
            {t("Soru sor")}
            {news && (
              <>
                <i className={news === "waiting" ? "dot" : "dot arrived"} />{" "}
                <span className="sr-only">{t(NEWS_LABELS[news])}</span>
              </>
            )}
          </NavLink>
          {isLocal && (
            <NavLink to="/onay" className="wide-only">
              {t("Onay")}
            </NavLink>
          )}
        </nav>
        <LanguageMenu />
      </header>
      {top}
      {left ? (
        <div className="split">
          <section className="left">{left}</section>
          <main className="right">{children}</main>
        </div>
      ) : (
        <main>{children}</main>
      )}
    </div>
  );
}

/** One line of a left-hand list, shaped like a road sign: name, value, small text below. */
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
        className="row way"
        aria-current={props.selected ? "true" : undefined}
        onClick={props.onSelect}
      >
        <b>{props.name}</b> <span className="value">{props.value}</span>{" "}
        {props.detail && <small>{props.detail}</small>}
      </button>
    </li>
  );
}

type Choices<T extends string> = readonly (readonly [T, string])[];

/** A few options side by side. Radio buttons underneath, so the keyboard works as usual. */
export function Choice<T extends string>(props: {
  label: string;
  value: T;
  options: Choices<T>;
  onChange: (value: T) => void;
}) {
  const name = useId();
  return (
    <fieldset className="field">
      <legend>{props.label}</legend>
      <div className="set">
        {props.options.map(([value, text]) => (
          <label key={value}>
            <input
              type="radio"
              name={name}
              checked={value === props.value}
              onChange={() => props.onChange(value)}
            />
            <span>{text}</span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}

/** Buttons that switch what a page shows. */
export function Tabs<T extends string>(props: {
  label: string;
  value: T;
  options: Choices<T>;
  onChange: (value: T) => void;
}) {
  return (
    <div className="set tabs" role="group" aria-label={props.label}>
      {props.options.map(([value, text]) => (
        <button
          key={value}
          type="button"
          aria-pressed={value === props.value}
          onClick={() => props.onChange(value)}
        >
          {text}
        </button>
      ))}
    </div>
  );
}

/** Says that the numbers belong to tried values, and leads back to the profile. */
export function TrialNote(props: {
  sliders: Slider[];
  trial: Trial;
  setTrial: (trial: Trial) => void;
}) {
  const tried = props.sliders.filter(({ key }) => props.trial[key] !== undefined);
  if (tried.length === 0) return null;
  return (
    <div className="trial">
      <span>
        <Sentence
          text={t("*Deneme:* {values}. Profilin değişmedi.", {
            values: tried
              .map((slider) => `${slider.name}: ${labelOf(slider, props.trial)}`)
              .join(", "),
          })}
          part={(name) => <strong>{name}</strong>}
        />
      </span>
      <button type="button" className="button" onClick={() => props.setTrial({})}>
        {t("Profilime dön")}
      </button>
    </div>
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
  return <strong className="tag">{t("ÖRNEK")}</strong>;
}

export function Warning() {
  return (
    <p className="notice">
      {t("Son kararı üniversite verir, başvurmadan önce resmi sayfayı kontrol et.")}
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
        {t("Kontrol tarihi: {date}", { date: formatDate(date) })}
        {isOld(date) && (
          <strong> {t("(30 günden eski, resmi sayfadan tekrar kontrol et)")}</strong>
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

/** Loads the catalog again for another language. The old one stays until then. */
export function useCatalog(language: Language) {
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let outdated = false;
    api.catalog().then(
      (loaded) => {
        if (!outdated) setCatalog(loaded);
      },
      (e: Error) => {
        if (!outdated) setError(e.message);
      },
    );
    return () => {
      outdated = true;
    };
  }, [language]);
  return { catalog, error };
}
