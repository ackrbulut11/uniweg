import { useState } from "react";
import { Link, useSearchParams } from "react-router";
import type { Catalog, ProgramResult } from "../api";
import {
  applyTrial,
  chooseTest,
  labelOf,
  move,
  nextPosition,
  slidersFor,
  TESTS,
  typeGrade,
  type Slider,
  type Test,
  type Trial,
} from "../explore";
import { GermanyMap, type TownSign } from "../GermanyMap";
import {
  estimateGermanGrade,
  formatNumber,
  fromGermanGrade,
  parseNumber,
  toApiProfile,
  type ProfileForm,
} from "../profile";
import { blockers, cityOf, daysLeft, daysText, isOpen, statusText } from "../programs";
import { Choice, formatDate, Page, Tabs, TrialNote, Warning } from "../ui";
import { useRanks } from "../useRanks";

const VIEWS = [
  ["elek", "Elek"],
  ["harita", "Harita"],
] as const;

const COUNTS = [
  ["program", "Program say"],
  ["university", "Üniversite say"],
] as const;

const programLink = ({ program_id }: ProgramResult) =>
  `/programlar?sekme=all&program=${encodeURIComponent(program_id)}`;

const shortName = ({ program }: ProgramResult) => program.replace(/ \([^)]*\)$/, "");

interface Props {
  catalog: Catalog;
  profile: ProfileForm;
  trial: Trial;
  setTrial: (trial: Trial) => void;
}

export function ExplorePage({ catalog, profile, trial, setTrial }: Props) {
  const [params, setParams] = useSearchParams();
  const [count, setCount] = useState<"program" | "university">("program");
  const view = params.get("gorunum") === "harita" ? "harita" : "elek";

  const own = toApiProfile(profile, catalog).profile;
  const sliders = slidersFor(own, profile, catalog, trial);
  const now = applyTrial(own, sliders, trial);
  const scale = scaleOf(profile);
  // One more question per slider: what would one step better open?
  const steps = sliders.flatMap((slider) => {
    const position = nextPosition(slider, trial);
    return position === null ? [] : [{ slider, position }];
  });
  const { results, error } = useRanks([
    now,
    ...steps.map(({ slider, position }) => slider.options[position]!.apply(now)),
  ]);

  const programs = results?.[0]?.programs ?? [];
  const open = programs.filter(isOpen);
  const wasOpen = new Set(open.map((p) => p.program_id));
  const gains = new Map<string, string[]>();
  const onlyUnclear = new Map<string, number>();
  steps.forEach(({ slider }, i) => {
    const opened = (results?.[i + 1]?.programs ?? []).filter(
      (p) => isOpen(p) && !wasOpen.has(p.program_id),
    );
    // An exam the source does not name makes a requirement unclear. That is not a gain.
    const met = opened.filter((p) =>
      p.checks.some((check) => check.field === slider.field && check.status === "met"),
    );
    gains.set(
      slider.key,
      met.map((p) => p.program_id),
    );
    onlyUnclear.set(slider.key, opened.length - met.length);
  });
  const best = Math.max(0, ...[...gains.values()].map((ids) => ids.length));

  // Every program stops at the first slider it fails, or at the end if none covers it.
  const stoppedAt = new Map<string, ProgramResult[]>();
  for (const program of programs.filter((p) => !isOpen(p))) {
    const fields = blockers(program).map((check) => check.field);
    const key = sliders.find((slider) => fields.includes(slider.field))?.key ?? "others";
    stoppedAt.set(key, [...(stoppedAt.get(key) ?? []), program]);
  }

  const byCity = new Map<string, ProgramResult[]>();
  for (const program of [...open, ...programs.filter((p) => !isOpen(p))]) {
    const city = cityOf(program, catalog);
    if (city) byCity.set(city, [...(byCity.get(city) ?? []), program]);
  }
  const wanted = params.get("sehir");
  const city = wanted && byCity.has(wanted) ? wanted : ([...byCity.keys()][0] ?? null);
  const withoutCity = programs.filter((p) => !cityOf(p, catalog)).length;

  const show = (key: string, value: string) =>
    setParams(
      (old) => {
        old.set(key, value);
        return old;
      },
      { replace: true },
    );

  const towns = Object.entries(catalog.cities).map(([name, at]) => ({ name, ...at }));
  const signs: TownSign[] = towns
    .filter(({ name }) => byCity.has(name))
    .map((town) => {
      const here = byCity.get(town.name)!.filter(isOpen);
      const universities = new Set(here.map((p) => p.university)).size;
      return {
        ...town,
        count: count === "university" ? universities : here.length,
        label: here.length
          ? `${town.name}: ${universities} üniversite, ${here.length} program sana açık olabilir`
          : `${town.name}: sana uyan program yok`,
      };
    });

  const map = (
    <GermanyMap
      signs={signs}
      others={towns.filter(({ name }) => !byCity.has(name))}
      selected={city}
      onSelect={(name) => show("sehir", name)}
    />
  );
  const mapKey = (
    <p className="muted small">
      Küçük kareler: henüz program eklenmemiş şehirler.
      {withoutCity > 0 && ` ${withoutCity} programın şehri kayıtlı değil, haritada yok.`}
    </p>
  );
  const sign = city && <CitySign city={city} programs={byCity.get(city)!} />;
  const degree = catalog.degrees.find((d) => d.key === profile.degree)!;

  return (
    <Page>
      <h1>{results ? `${open.length} program sana açık olabilir.` : "Keşfet"}</h1>
      <p className="lead">
        {results && `Kayıtlı ${programs.length} ${degree.label} programı şartlarına göre eleniyor. `}
        Sürgüleri oynat, ne değiştiğini gör.
      </p>
      <div className="bar">
        <Tabs
          label="Görünüm"
          value={view}
          options={VIEWS}
          onChange={(value) => show("gorunum", value)}
        />
        {view === "harita" && (
          <Tabs label="Ne sayılsın" value={count} options={COUNTS} onChange={setCount} />
        )}
      </div>
      <TrialNote sliders={sliders} trial={trial} setTrial={setTrial} />
      {error && <p role="alert">{error}</p>}

      {!results ? (
        !error && <p className="lead">Karşılaştırılıyor.</p>
      ) : view === "elek" ? (
        <div className="explore">
          <div className="sieves">
            {sliders.map((slider) => {
              const gain = gains.get(slider.key) ?? [];
              return (
                <Sieve
                  key={slider.key}
                  slider={slider}
                  trial={trial}
                  setTrial={setTrial}
                  scale={scale}
                  stopped={stoppedAt.get(slider.key) ?? []}
                  gain={gain}
                  onlyUnclear={onlyUnclear.get(slider.key) ?? 0}
                  best={best > 0 && gain.length === best}
                  catalog={catalog}
                />
              );
            })}
            {stoppedAt.has("others") && (
              <section className="sieve" aria-label="Diğer şartlar">
                <div className="control">
                  <h2>Diğer şartlar</h2>
                  <p className="muted small">Tarih ve toplam AKTS gibi, sürgüsü olmayan şartlar.</p>
                </div>
                <Stopped programs={stoppedAt.get("others")!} near={[]} catalog={catalog} />
              </section>
            )}
            <section className="sieve result" aria-label="Kalanlar">
              <p className="total">
                <b>{open.length}</b> program kaldı
              </p>
              <div className="ends">
                <End
                  status="met"
                  text="tutuyor. Bütün şartlar net."
                  programs={open}
                  catalog={catalog}
                />
                <End
                  status="unclear"
                  text="belirsiz. En az bir şartı net değil."
                  programs={open}
                  catalog={catalog}
                />
              </div>
            </section>
            <p className="muted small">
              Sarı tabela bir adım uzağında: o şartta bir basamak ilerlersen açılır.
            </p>
            <Link className="button primary" to="/programlar">
              Listele
            </Link>
          </div>
          <aside className="beside" aria-label="Harita">
            {map}
            <div className="bar">
              {mapKey}
              <button type="button" className="button" onClick={() => show("gorunum", "harita")}>
                Haritayı büyüt
              </button>
            </div>
            {sign}
          </aside>
        </div>
      ) : (
        <div className="explore large">
          <div>
            {map}
            {mapKey}
          </div>
          <div className="beside">
            {sign}
            <section>
              <h2>Değerlerini oynat, tabelalar değişsin</h2>
              <div className="sliders">
                {sliders.map((slider) => (
                  <div key={slider.key}>
                    <SliderInput
                      slider={slider}
                      trial={trial}
                      setTrial={setTrial}
                      scale={scale}
                    />
                  </div>
                ))}
              </div>
            </section>
            <Deadlines programs={programs} catalog={catalog} />
          </div>
        </div>
      )}
      <Warning />
    </Page>
  );
}

interface Scale {
  name: string;
  best: number;
  passing: number;
  value: number | null; // the grade of the profile, if it is in this scale
}

/** The scale of the grade in the profile. Somebody with a German grade still gets the Turkish one. */
function scaleOf(profile: ProfileForm): Scale {
  const { value, system, best, passing } = profile.grades[profile.degree];
  const own = { best: parseNumber(best), passing: parseNumber(passing) };
  if (system === "de" || own.best === null || own.passing === null || own.best === own.passing) {
    return { name: "Türk notu", best: 4, passing: 2, value: null };
  }
  return {
    name: system === "other" ? "Kendi notun" : "Türk notu",
    best: own.best,
    passing: own.passing,
    value: parseNumber(value),
  };
}

interface SliderProps {
  slider: Slider;
  trial: Trial;
  setTrial: (trial: Trial) => void;
  scale: Scale;
}

/** The grade as a number, in the own scale or the German one. Each is converted to the other. */
function GradeInput({ slider, trial, setTrial, scale }: SliderProps) {
  const [unit, setUnit] = useState<"own" | "german">("own");
  const [draft, setDraft] = useState<string | null>(null); // what is being typed right now
  const german = parseNumber(labelOf(slider, trial));
  const { best, passing } = unit === "own" ? scale : { best: 1, passing: 4 };
  const typed = trial.typedGrade;

  let shown = "";
  if (typed && typed.best === best && typed.passing === passing) shown = formatNumber(typed.value);
  else if (trial.grade === undefined && unit === "own" && scale.value !== null) {
    shown = formatNumber(scale.value);
  } else if (german !== null) shown = formatNumber(fromGermanGrade(german, { best, passing }));

  const text = draft ?? shown;
  const isValid = (value: string) =>
    estimateGermanGrade({ value, best: `${best}`, passing: `${passing}` }) !== null;

  function type(value: string) {
    setDraft(value);
    if (isValid(value)) {
      setTrial(typeGrade(slider, trial, { value: parseNumber(value)!, best, passing }));
    }
  }

  const names = { own: scale.name, german: "Alman notu" };
  const [low, high] = [best, passing].sort((a, b) => a - b).map(formatNumber);
  return (
    <div className="grade">
      <Choice
        label="Hangi notla yazacaksın?"
        value={unit}
        options={[
          ["own", names.own],
          ["german", names.german],
        ]}
        onChange={(next) => {
          setUnit(next);
          setDraft(null);
        }}
      />
      <input
        aria-label={names[unit]}
        inputMode="decimal"
        placeholder="yaz"
        value={text}
        onChange={(e) => type(e.target.value)}
        onBlur={() => setDraft(null)}
      />
      {text !== "" && !isValid(text) && (
        <p role="alert">
          {low} ile {high} arasında bir not yaz.
        </p>
      )}
    </div>
  );
}

function SliderInput(props: SliderProps) {
  const { slider, trial, setTrial } = props;
  const id = `slider-${slider.key}`;
  const label = labelOf(slider, trial);
  return (
    <>
      <label htmlFor={id}>
        <b>{slider.name}</b> <span>{label}</span>
      </label>
      <input
        id={id}
        type="range"
        min={0}
        max={slider.options.length - 1}
        value={trial[slider.key] ?? slider.own ?? 0}
        aria-valuetext={label}
        onChange={(e) => setTrial(move(slider, trial, Number(e.target.value)))}
      />
      {slider.key === "grade" && <GradeInput {...props} />}
      {(slider.key === "german" || slider.key === "english") && (
        <select
          aria-label={`${slider.name} sınavı`}
          value={slider.test}
          onChange={(e) => setTrial(chooseTest(slider, trial, e.target.value as Test))}
        >
          {TESTS[slider.key].map(([test, name]) => (
            <option key={test} value={test}>
              {name}
            </option>
          ))}
        </select>
      )}
    </>
  );
}

function Sieve(
  props: SliderProps & {
    stopped: ProgramResult[];
    gain: string[];
    onlyUnclear: number;
    best: boolean;
    catalog: Catalog;
  },
) {
  const { slider, trial, setTrial, gain } = props;
  const next = nextPosition(slider, trial);
  return (
    <section className="sieve" aria-label={slider.name}>
      <div className="control">
        <SliderInput slider={slider} trial={trial} setTrial={setTrial} scale={props.scale} />
        {next !== null && gain.length > 0 ? (
          <button
            type="button"
            className={props.best ? "gain best" : "gain"}
            onClick={() => setTrial(move(slider, trial, next))}
          >
            <span>{stepText(slider, next, props.scale)}</span> <b>+{gain.length}</b>
          </button>
        ) : (
          <p className="muted small">
            {next !== null
              ? props.onlyUnclear > 0
                ? `${slider.options[next]!.label} ile ${props.onlyUnclear} program yalnızca belirsiz olur.`
                : "Bir adım fazlası yeni program açmıyor."
              : trial[slider.key] === undefined && slider.own === null
                ? slider.test
                  ? "Profilinde bu sınav yok. Denemek için sürgüyü oynat."
                  : "Profilinde bu değer yok."
                : "Daha yükseği yok."}
          </p>
        )}
      </div>
      <Stopped programs={props.stopped} near={gain} catalog={props.catalog} />
    </section>
  );
}

function stepText({ key, options }: Slider, position: number, scale: Scale): string {
  const { label } = options[position]!;
  if (key === "grade") {
    const own = formatNumber(fromGermanGrade(parseNumber(label)!, scale));
    return `Notun ${own} olsaydı (Alman notu ${label})`;
  }
  if (key === "mathematics") return `${label} olursa`;
  return key === "only_free" ? "Ücret ödeyebilirsen" : `${label} alırsan`;
}

function Stopped(props: { programs: ProgramResult[]; near: string[]; catalog: Catalog }) {
  return (
    <div className="stopped">
      <p>
        <b>{props.programs.length}</b> takıldı
      </p>
      <Plates {...props} />
    </div>
  );
}

const MAX_PLATES = 12; // more would push the next slider off the screen

function Plates(props: { programs: ProgramResult[]; near: string[]; catalog: Catalog }) {
  const { near, catalog } = props;
  // The ones within reach first, so they are never in the hidden rest.
  const sorted = props.programs.toSorted(
    (a, b) => Number(near.includes(b.program_id)) - Number(near.includes(a.program_id)),
  );
  return (
    <ul className="plates">
      {sorted.slice(0, MAX_PLATES).map((program) => (
        <li key={program.program_id}>
          <Link
            className={near.includes(program.program_id) ? "near" : undefined}
            to={programLink(program)}
          >
            <b>{cityOf(program, catalog) ?? program.university}</b> <span>{shortName(program)}</span>
          </Link>
        </li>
      ))}
      {sorted.length > MAX_PLATES && <li>ve {sorted.length - MAX_PLATES} program daha</li>}
    </ul>
  );
}

function End(props: {
  status: "met" | "unclear";
  text: string;
  programs: ProgramResult[];
  catalog: Catalog;
}) {
  const own = props.programs.filter((p) => p.status === props.status);
  return (
    <div className={`end ${props.status}`}>
      <p>
        <b>{own.length}</b> {props.text}
      </p>
      <Plates
        programs={own}
        near={props.status === "met" ? own.map((p) => p.program_id) : []}
        catalog={props.catalog}
      />
    </div>
  );
}

function CitySign({ city, programs }: { city: string; programs: ProgramResult[] }) {
  const open = programs.filter(isOpen);
  return (
    <section className={open.length ? "sign" : "sign shut"} aria-live="polite">
      <p>
        {open.length
          ? `${new Set(open.map((p) => p.university)).size} üniversite, ${open.length} program sana açık olabilir`
          : "Sana uyan program yok"}
      </p>
      <h2 className="city">{city}</h2>
      <ul>
        {programs.map((program) => (
          <li key={program.program_id}>
            <Link to={programLink(program)}>
              <b>{program.program}</b>{" "}
              <span>{program.deadline ? formatDate(program.deadline.date) : "Tarih yok"}</span>{" "}
              <span className="state">{statusText(program)}</span>
            </Link>
          </li>
        ))}
      </ul>
      <Link className="button primary" to={`/programlar?sehir=${encodeURIComponent(city)}`}>
        {city} listesini aç
      </Link>
    </section>
  );
}

function Deadlines({ programs, catalog }: { programs: ProgramResult[]; catalog: Catalog }) {
  const next = programs
    .filter((p) => p.deadline && daysLeft(p.deadline.date) >= 0)
    .sort((a, b) => a.deadline!.date.localeCompare(b.deadline!.date))
    .slice(0, 6);
  if (next.length === 0) return null;
  return (
    <section>
      <h2>Son başvuruya ne kadar var?</h2>
      <ul className="ways">
        {next.map((program) => (
          <li key={program.program_id}>
            <Link to={programLink(program)}>
              <span>
                <b>{cityOf(program, catalog) ?? program.university}</b> {shortName(program)}
              </span>{" "}
              <span>
                {daysText(program)}
                {program.deadline!.is_estimate && " (tahmini)"}
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
