import { useEffect, useState } from "react";
import { Link } from "react-router";
import {
  api,
  type Catalog,
  type ProgramResult,
  type RankResponse,
  type Status,
  type StatusChange,
} from "../api";
import { emptyScores, toApiProfile, toTestDaF, type ProfileForm, type Scores } from "../profile";
import {
  ExampleTag,
  formatDate,
  Page,
  REVIEW_LABELS,
  Row,
  showDetail,
  showList,
  Source,
  STATUS_LABELS,
  Warning,
} from "../ui";
import { ScoreInputs } from "./ProfilePage";

function deadlineText(program: ProgramResult): string {
  if (!program.deadline) {
    // Not entered yet, not in the source, or rolling admission: say which.
    const check = program.checks.find((c) => c.field === "application_deadline");
    return `Son başvuru: ${(check?.value_text ?? "Henüz girilmedi").toLocaleLowerCase("tr")}`;
  }
  const date = formatDate(program.deadline.date);
  return program.deadline.is_estimate ? `Son başvuru ${date} (tahmini)` : `Son başvuru ${date}`;
}

const COUNT_WORDS: [Status, string][] = [
  ["met", "tutuyor"],
  ["unclear", "belirsiz"],
  ["missing", "eksik"],
  ["eliminated", "eliyor"],
];

/** Short text for the list, e.g. "7 tutuyor, 3 belirsiz: En düşük not vb." It is a count, not a score. */
function checksText({ checks, status, reason }: ProgramResult): string {
  if (checks.length === 0) return reason;
  const counts = COUNT_WORDS.map(([key, word]) => ({
    word,
    count: checks.filter((check) => check.status === key).length,
  }))
    .filter(({ count }) => count > 0)
    .map(({ word, count }) => `${count} ${word}`)
    .join(", ");
  if (status === "met") return `${counts}.`;
  // A program has the status of its worst check, so the last count is the one to explain.
  const obstacles = checks.filter((check) => check.status === status);
  return `${counts}: ${obstacles[0]?.label}${obstacles.length > 1 ? " vb." : "."}`;
}

export function ResultsPage({ catalog, profile }: { catalog: Catalog; profile: ProfileForm }) {
  const [result, setResult] = useState<RankResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const { problems } = toApiProfile(profile, catalog);
  const degree = catalog.degrees.find((d) => d.key === profile.degree)!;

  useEffect(() => {
    api.rank(toApiProfile(profile, catalog).profile).then(setResult, (e: Error) =>
      setError(e.message),
    );
  }, [profile, catalog]);

  const programs = result?.programs ?? [];
  const selected = programs.find((p) => p.program_id === selectedId) ?? programs[0];

  return (
    <Page
      left={
        <>
          <h1>Sonuçlar</h1>
          <p>
            {degree.label}, {catalog.intake_label}
          </p>
          {error && <p role="alert">{error}</p>}
          {!result && !error && <p>Karşılaştırılıyor.</p>}
          {result && programs.length === 0 && (
            <p role="status">
              {degree.label} için henüz program yok. <Link to="/">Hedefini değiştir</Link>
            </p>
          )}
          <ul className="rows">
            {programs.map((program) => (
              <Row
                key={program.program_id}
                name={program.university}
                value={STATUS_LABELS[program.status]}
                detail={
                  <>
                    <span className="program">{program.program}</span>. {deadlineText(program)}.
                    <br />
                    {checksText(program)}
                  </>
                }
                selected={program === selected}
                onSelect={() => {
                  setSelectedId(program.program_id);
                  showDetail();
                }}
              />
            ))}
          </ul>
          {problems.length > 0 && (
            <p className="notice">
              Profilinde okunamayan alan var, hesaba katılmadı: {problems.join("; ")}.{" "}
              <Link to="/">Düzelt</Link>
            </p>
          )}
        </>
      }
    >
      <Warning />
      {selected && <ProgramDetail key={selected.program_id} program={selected} />}
      {programs.length > 0 && <TestDaFGoal catalog={catalog} profile={profile} />}
    </Page>
  );
}

function ProgramDetail({ program }: { program: ProgramResult }) {
  return (
    <>
      <h2>
        {program.university} <small>{program.program}</small>
      </h2>
      <p>
        {program.is_example && <ExampleTag />} {deadlineText(program)}.
      </p>
      {program.area_match === false && (
        <p className="notice">Bu program senin alanınla eşleşmiyor olabilir.</p>
      )}
      <p className="verdict">
        <strong>{STATUS_LABELS[program.status]}.</strong> {program.reason}
      </p>
      <ul className="checks">
        {program.checks.map((check) => (
          <li key={check.field}>
            <h3>{check.label}</h3>
            <strong className={`status ${check.status}`}>{STATUS_LABELS[check.status]}</strong>
            <p>
              {check.value_text}
              {check.review_status === "pending" && ` (${REVIEW_LABELS.pending.toLowerCase()})`}
            </p>
            <p className="muted">{check.reason}</p>
            {check.note && check.note !== check.reason && <p>Not: {check.note}</p>}
            {check.evidence && (
              <details>
                <summary>Kaynağı göster</summary>
                {[check.evidence, ...check.evidence.more].map(({ quote, url }) => (
                  <Source key={quote} quote={quote} url={url} date={check.evidence!.checked_at} />
                ))}
              </details>
            )}
          </li>
        ))}
      </ul>
      <button type="button" className="button back" onClick={showList}>
        Listeye dön
      </button>
    </>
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
    <section className="goal">
      <h2>TestDaF hedefini dene</h2>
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
