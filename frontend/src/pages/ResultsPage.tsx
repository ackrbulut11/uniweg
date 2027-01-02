import { useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router";
import {
  api,
  type Catalog,
  type Check,
  type ProgramResult,
  type Status,
  type StatusChange,
} from "../api";
import { applyTrial, slidersFor, type Trial } from "../explore";
import { currentLanguage, lowerCase, t, type Text } from "../i18n";
import { emptyScores, toApiProfile, toTestDaF, type ProfileForm, type Scores } from "../profile";
import { cityOf, daysText, isOpen, statusText, tabOf, type Tab } from "../programs";
import {
  ExampleTag,
  formatDate,
  Page,
  showDetail,
  showList,
  Source,
  STATUS_LABELS,
  Tabs,
  TrialNote,
  Warning,
} from "../ui";
import { useRanks } from "../useRanks";
import { ScoreInputs } from "./ProfilePage";

/** The date of a row: "15 Mart 2027 (tahmini)", or why there is none. */
function dateText(program: ProgramResult): string {
  if (!program.deadline) {
    // Not entered yet, not in the source, or rolling admission: say which.
    const check = program.checks.find((c) => c.field === "application_deadline");
    return lowerCase(check?.value_text ?? t("Henüz girilmedi"));
  }
  const date = formatDate(program.deadline.date);
  return program.deadline.is_estimate ? t("{date} (tahmini)", { date }) : date;
}

const TABS: [Tab, Text][] = [
  ["open", "Sana açık"],
  ["met", "Tutuyor"],
  ["unclear", "Belirsiz"],
  ["one", "Bir şart eksik"],
  ["all", "Hepsi"],
];

interface Props {
  catalog: Catalog;
  profile: ProfileForm;
  trial: Trial;
  setTrial: (trial: Trial) => void;
}

export function ResultsPage({ catalog, profile, trial, setTrial }: Props) {
  // Which part of the list is shown is in the address, so other pages can link to it.
  const [params, setParams] = useSearchParams();
  const { profile: own, problems } = toApiProfile(profile, catalog);
  const sliders = slidersFor(own, profile, trial);
  const { results, error } = useRanks([applyTrial(own, sliders, trial)]);
  const degree = catalog.degrees.find((d) => d.key === profile.degree)!;

  const programs = results?.[0]?.programs;
  const city = params.get("sehir");
  const here = (programs ?? []).filter((p) => !city || cityOf(p, catalog) === city);
  // With nothing open, an empty list would hide how close the programs are.
  const tab =
    TABS.find(([key]) => key === params.get("sekme"))?.[0] ?? (here.some(isOpen) ? "open" : "all");
  const shown = here.filter(tabOf[tab]);
  const selected = shown.find((p) => p.program_id === params.get("program")) ?? shown[0];

  // Somebody who followed a link to a program wants its detail, not the top of the list.
  const linked = useRef(params.has("program"));
  useEffect(() => {
    if (!programs || !linked.current) return;
    linked.current = false;
    showDetail();
  }, [programs]);

  const change = (values: Record<string, string | null>) =>
    setParams(
      (old) => {
        for (const [key, value] of Object.entries(values)) {
          if (value === null) old.delete(key);
          else old.set(key, value);
        }
        return old;
      },
      { replace: true },
    );

  return (
    <Page
      top={
        <>
          <h1>{t("Programlar")}</h1>
          <p className="lead">
            {degree.label}, {catalog.intake_label}
          </p>
          <div className="bar">
            <Tabs
              label={t("Hangi programlar")}
              value={tab}
              options={TABS.map(([key, text]) => [key, `${t(text)} ${here.filter(tabOf[key]).length}`])}
              onChange={(sekme) => change({ sekme, program: null })}
            />
            {city && (
              <button type="button" className="button" onClick={() => change({ sehir: null })}>
                {t("Yalnızca {city} (kaldır)", { city })}
              </button>
            )}
          </div>
          <TrialNote sliders={sliders} trial={trial} setTrial={setTrial} />
          {error && <p role="alert">{error}</p>}
          {problems.length > 0 && (
            <p className="notice">
              {t("Profilinde okunamayan alan var, hesaba katılmadı: {problems}.", {
                problems: problems.join("; "),
              })}{" "}
              <Link to="/">{t("Düzelt")}</Link>
            </p>
          )}
        </>
      }
      left={
        <>
          <p className="key" aria-hidden="true">
            <span>
              <i className="met" /> {t("tutuyor")}
            </span>
            <span>
              <i className="unclear" /> {t("belirsiz")}
            </span>
            <span>
              <i className="missing" /> {t("eksik")}
            </span>
          </p>
          <div className="sheet">
            {!programs && !error && <p>{t("Karşılaştırılıyor.")}</p>}
            {programs?.length === 0 && (
              <p role="status">
                {t("{degree} için henüz program yok.", { degree: degree.label })}{" "}
                <Link to="/">{t("Hedefini değiştir")}</Link>
              </p>
            )}
            {programs && programs.length > 0 && shown.length === 0 && (
              <p role="status">{t("Bu sekmede program yok.")}</p>
            )}
            <ul>
              {shown.map((program) => (
                <ProgramRow
                  key={program.program_id}
                  program={program}
                  plate={cityOf(program, catalog)}
                  selected={program === selected}
                  onSelect={() => {
                    change({ sekme: tab, program: program.program_id });
                    showDetail();
                  }}
                />
              ))}
            </ul>
          </div>
        </>
      }
    >
      {selected && (
        <ProgramDetail
          key={selected.program_id}
          program={selected}
          city={cityOf(selected, catalog)}
        />
      )}
      <Warning />
      {here.length > 0 && <TestDaFGoal catalog={catalog} profile={profile} />}
    </Page>
  );
}

const DOT_ORDER: [Status, Text][] = [
  ["met", "{count} tutuyor"],
  ["unclear", "{count} belirsiz"],
  ["missing", "{count} eksik"],
  ["eliminated", "{count} eliyor"],
];

/** One dot per requirement. It is a count, not a score. */
function Dots({ checks }: { checks: Check[] }) {
  const counts = DOT_ORDER.map(([status, text]) => ({
    status,
    text,
    count: checks.filter((check) => check.status === status).length,
  })).filter(({ count }) => count > 0);
  if (counts.length === 0) return null;
  return (
    <span
      className="dots"
      role="img"
      aria-label={counts.map(({ count, text }) => t(text, { count })).join(", ")}
    >
      {counts.flatMap(({ status, count }) =>
        Array.from({ length: count }, (_, i) => <i key={`${status}${i}`} className={status} />),
      )}
    </span>
  );
}

function ProgramRow(props: {
  program: ProgramResult;
  plate: string | null;
  selected: boolean;
  onSelect: () => void;
}) {
  const { program, plate } = props;
  const days = daysText(program);
  return (
    <li>
      <button
        type="button"
        className="row program"
        aria-current={props.selected ? "true" : undefined}
        onClick={props.onSelect}
      >
        <span className={isOpen(program) ? "plate" : "plate shut"}>
          {plate ?? t(program.is_example ? "ÖRNEK" : "Şehir yok")}
        </span>{" "}
        <span className="what">
          <span className="line">
            <b>{program.program}</b> {days && <b className="when">{days}</b>}
          </span>{" "}
          <span className="line">
            <span>{program.university}</span> <span className="when">{dateText(program)}</span>
          </span>{" "}
          <span className="state">
            <Dots checks={program.checks} /> <span>{statusText(program)}</span>
          </span>
        </span>
      </button>
    </li>
  );
}

const GROUPS: { title: Text; status: Status; contains: Status[] }[] = [
  { title: "{count} şart eksik", status: "missing", contains: ["eliminated", "missing"] },
  { title: "{count} şart belirsiz", status: "unclear", contains: ["unclear"] },
  { title: "{count} şart tutuyor", status: "met", contains: ["met"] },
];

function ProgramDetail({ program, city }: { program: ProgramResult; city: string | null }) {
  const days = daysText(program);
  return (
    <article className="detail">
      <button type="button" className="button back" onClick={showList}>
        {t("Listeye dön")}
      </button>
      <div className="sign">
        <p>
          {program.university} {program.is_example && <ExampleTag />}
        </p>
        <h2>
          {city && <span className="city">{city}</span>} <span>{program.program}</span>
        </h2>
        <p className="due">
          <span>{t("Son başvuru: {date}", { date: dateText(program) })}</span> {days && <b>{days}</b>}
        </p>
      </div>
      <div className="body">
        {program.area_match === false && (
          <p className="notice">{t("Bu program senin alanınla eşleşmiyor olabilir.")}</p>
        )}
        {program.checks.length === 0 && <p>{program.reason}</p>}
        {GROUPS.map(({ title, status, contains }) => {
          const checks = program.checks.filter((check) => contains.includes(check.status));
          if (checks.length === 0) return null;
          return (
            <section key={status}>
              <h3>
                <i className={status} aria-hidden="true" />
                {t(title, { count: checks.length })}
              </h3>
              <ul className="checks">
                {checks.map((check) => (
                  <CheckItem key={check.field} check={check} />
                ))}
              </ul>
            </section>
          );
        })}
        <div className="buttons">
          {city && (
            <Link
              className="button primary"
              to={`/kesfet?gorunum=harita&sehir=${encodeURIComponent(city)}`}
            >
              {t("Haritada göster")}
            </Link>
          )}
          <Link className="button" to="/soru">
            {t("Soru sor")}
          </Link>
        </div>
      </div>
    </article>
  );
}

function CheckItem({ check }: { check: Check }) {
  return (
    <li>
      <h4>{check.label}</h4>
      <div>
        <p>
          {check.review_status === "pending"
            ? t("{value} (kontrol edilmedi)", { value: check.value_text })
            : check.value_text}
        </p>
        <p className="muted">{check.reason}</p>
        {check.note && check.note !== check.reason && <p>{t("Not: {note}", { note: check.note })}</p>}
        {check.evidence && (
          <details>
            <summary>{t("Kaynakta ne yazıyor?")}</summary>
            {[check.evidence, ...check.evidence.more].map(({ quote, url }) => (
              <Source key={quote} quote={quote} url={url} date={check.evidence!.checked_at} />
            ))}
          </details>
        )}
      </div>
    </li>
  );
}

const STATUS_WORDS: Record<Status, Text> = {
  met: "tutuyor",
  unclear: "belirsiz",
  missing: "eksik",
  eliminated: "elendi",
};

const statusChange = ({ before, after }: { before: Status; after: Status }) =>
  `${t(STATUS_LABELS[before])} → ${t(STATUS_LABELS[after])}`;

function TestDaFGoal({ catalog, profile }: { catalog: Catalog; profile: ProfileForm }) {
  const [scores, setScores] = useState<Scores>(
    profile.germanTest === "testdaf" ? profile.testdaf : emptyScores,
  );
  const [changes, setChanges] = useState<StatusChange[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const goal = toTestDaF(scores);

  async function run() {
    setError(null);
    try {
      setChanges((await api.testdafGoal(toApiProfile(profile, catalog).profile, goal!)).changes);
    } catch (e) {
      setError((e as Error).message);
    }
  }

  // The result contains texts of the backend, so a new language asks again.
  const language = currentLanguage();
  useEffect(() => {
    if (changes) run();
  }, [language]);

  return (
    <section className="card goal">
      <h2>{t("TestDaF hedefini bölüm bölüm dene")}</h2>
      <p>{t("Bu sonucu alsaydın hangi programlarda ne değişirdi? Profilin değişmez.")}</p>
      <ScoreInputs
        scores={scores}
        onChange={(next) => {
          setScores(next);
          setChanges(null);
        }}
      />
      <button type="button" className="button primary" disabled={!goal} onClick={run}>
        {t("Hesapla")}
      </button>
      <div role="status">
        {error && <p>{error}</p>}
        {changes?.length === 0 && <p>{t("Hiçbir programda bir şey değişmez.")}</p>}
        {changes?.map((change) => (
          <div key={change.program_id} className="change">
            <p>
              <strong>{change.university}</strong>, {change.program}:{" "}
              {change.before === change.after
                ? t("yine {status}", { status: t(STATUS_WORDS[change.after]) })
                : statusChange(change)}
              .
            </p>
            <p>
              {change.checks
                .map((check) => `${check.label}: ${statusChange(check)}`)
                .join(", ")}
              .
            </p>
            {change.after !== "met" && (
              <p className="muted">{t("Kalan engel: {reason}", { reason: change.reason })}</p>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}
