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
import { emptyScores, toApiProfile, toTestDaF, type ProfileForm, type Scores } from "../profile";
import { cityOf, daysText, isOpen, statusText, tabOf, type Tab } from "../programs";
import {
  ExampleTag,
  formatDate,
  Page,
  REVIEW_LABELS,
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
    return (check?.value_text ?? "Henüz girilmedi").toLocaleLowerCase("tr");
  }
  const date = formatDate(program.deadline.date);
  return program.deadline.is_estimate ? `${date} (tahmini)` : date;
}

const TABS: [Tab, string][] = [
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
  const sliders = slidersFor(own, profile, catalog, trial);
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
          <h1>Programlar</h1>
          <p className="lead">
            {degree.label}, {catalog.intake_label}
          </p>
          <div className="bar">
            <Tabs
              label="Hangi programlar"
              value={tab}
              options={TABS.map(([key, text]) => [key, `${text} ${here.filter(tabOf[key]).length}`])}
              onChange={(sekme) => change({ sekme, program: null })}
            />
            {city && (
              <button type="button" className="button" onClick={() => change({ sehir: null })}>
                Yalnızca {city} (kaldır)
              </button>
            )}
          </div>
          <TrialNote sliders={sliders} trial={trial} setTrial={setTrial} />
          {error && <p role="alert">{error}</p>}
          {problems.length > 0 && (
            <p className="notice">
              Profilinde okunamayan alan var, hesaba katılmadı: {problems.join("; ")}.{" "}
              <Link to="/">Düzelt</Link>
            </p>
          )}
        </>
      }
      left={
        <>
          <p className="key" aria-hidden="true">
            <span>
              <i className="met" /> tutuyor
            </span>
            <span>
              <i className="unclear" /> belirsiz
            </span>
            <span>
              <i className="missing" /> eksik
            </span>
          </p>
          <div className="sheet">
            {!programs && !error && <p>Karşılaştırılıyor.</p>}
            {programs?.length === 0 && (
              <p role="status">
                {degree.label} için henüz program yok. <Link to="/">Hedefini değiştir</Link>
              </p>
            )}
            {programs && programs.length > 0 && shown.length === 0 && (
              <p role="status">Bu sekmede program yok.</p>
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

const DOT_ORDER: [Status, string][] = [
  ["met", "tutuyor"],
  ["unclear", "belirsiz"],
  ["missing", "eksik"],
  ["eliminated", "eliyor"],
];

/** One dot per requirement. It is a count, not a score. */
function Dots({ checks }: { checks: Check[] }) {
  const counts = DOT_ORDER.map(([status, word]) => ({
    status,
    word,
    count: checks.filter((check) => check.status === status).length,
  })).filter(({ count }) => count > 0);
  if (counts.length === 0) return null;
  return (
    <span
      className="dots"
      role="img"
      aria-label={counts.map(({ count, word }) => `${count} ${word}`).join(", ")}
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
          {plate ?? (program.is_example ? "ÖRNEK" : "Şehir yok")}
        </span>{" "}
        <span className="what">
          <b>{program.program}</b> <span>{program.university}</span>{" "}
          <span className="state">
            <Dots checks={program.checks} /> {statusText(program)}
          </span>
        </span>{" "}
        <span className="when">
          {days && <b>{days}</b>} <span>{dateText(program)}</span>
        </span>
      </button>
    </li>
  );
}

const GROUPS: { title: string; status: Status; contains: Status[] }[] = [
  { title: "şart eksik", status: "missing", contains: ["eliminated", "missing"] },
  { title: "şart belirsiz", status: "unclear", contains: ["unclear"] },
  { title: "şart tutuyor", status: "met", contains: ["met"] },
];

function ProgramDetail({ program, city }: { program: ProgramResult; city: string | null }) {
  const days = daysText(program);
  return (
    <article className="detail">
      <button type="button" className="button back" onClick={showList}>
        Listeye dön
      </button>
      <div className="sign">
        <p>
          {program.university} {program.is_example && <ExampleTag />}
        </p>
        <h2>
          {city && <span className="city">{city}</span>} <span>{program.program}</span>
        </h2>
        <p className="due">
          <span>Son başvuru: {dateText(program)}</span> {days && <b>{days}</b>}
        </p>
      </div>
      <div className="body">
        {program.area_match === false && (
          <p className="notice">Bu program senin alanınla eşleşmiyor olabilir.</p>
        )}
        {program.checks.length === 0 && <p>{program.reason}</p>}
        {GROUPS.map(({ title, status, contains }) => {
          const checks = program.checks.filter((check) => contains.includes(check.status));
          if (checks.length === 0) return null;
          return (
            <section key={title}>
              <h3>
                <i className={status} aria-hidden="true" />
                {checks.length} {title}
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
              Haritada göster
            </Link>
          )}
          <Link className="button" to="/soru">
            Soru sor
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
          {check.value_text}
          {check.review_status === "pending" && ` (${REVIEW_LABELS.pending.toLowerCase()})`}
        </p>
        <p className="muted">{check.reason}</p>
        {check.note && check.note !== check.reason && <p>Not: {check.note}</p>}
        {check.evidence && (
          <details>
            <summary>Kaynakta ne yazıyor?</summary>
            {[check.evidence, ...check.evidence.more].map(({ quote, url }) => (
              <Source key={quote} quote={quote} url={url} date={check.evidence!.checked_at} />
            ))}
          </details>
        )}
      </div>
    </li>
  );
}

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

  return (
    <section className="card goal">
      <h2>TestDaF hedefini bölüm bölüm dene</h2>
      <p>Bu sonucu alsaydın hangi programlarda ne değişirdi? Profilin değişmez.</p>
      <ScoreInputs
        scores={scores}
        onChange={(next) => {
          setScores(next);
          setChanges(null);
        }}
      />
      <button type="button" className="button primary" disabled={!goal} onClick={run}>
        Hesapla
      </button>
      <div role="status">
        {error && <p>{error}</p>}
        {changes?.length === 0 && <p>Hiçbir programda bir şey değişmez.</p>}
        {changes?.map((change) => (
          <div key={change.program_id} className="change">
            <p>
              <strong>{change.university}</strong>, {change.program}:{" "}
              {change.before === change.after
                ? `yine ${STATUS_LABELS[change.after].toLowerCase()}`
                : `${STATUS_LABELS[change.before]} → ${STATUS_LABELS[change.after]}`}
              .
            </p>
            <p>
              {change.checks
                .map((c) => `${c.label}: ${STATUS_LABELS[c.before]} → ${STATUS_LABELS[c.after]}`)
                .join(", ")}
              .
            </p>
            {change.after !== "met" && <p className="muted">Kalan engel: {change.reason}</p>}
          </div>
        ))}
      </div>
    </section>
  );
}
