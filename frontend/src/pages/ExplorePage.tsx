import { useState, type ReactNode } from "react";
import { Link, useSearchParams } from "react-router";
import type { Catalog, ProgramResult } from "../api";
import {
  applyTrial,
  chooseTest,
  FEE_LIMITS,
  labelOf,
  move,
  nextPosition,
  slidersFor,
  testsOf,
  typeGrade,
  type Slider,
  type Test,
  type Trial,
} from "../explore";
import { GermanyMap, type TownSign } from "../GermanyMap";
import { t, type Text } from "../i18n";
import {
  estimateGermanGrade,
  formatNumber,
  fromGermanGrade,
  parseNumber,
  toApiProfile,
  type ProfileForm,
} from "../profile";
import { blockers, cityOf, daysLeft, daysText, isOpen, statusText } from "../programs";
import { Sentence } from "../Sentence";
import { Choice, formatDate, Page, Tabs, TrialNote, Warning } from "../ui";
import { useRanks } from "../useRanks";

const bold = (text: string) => <b>{text}</b>;

/** "1 üniversite, 2 program", the two parts of a sentence about a town. */
function countsOf(open: ProgramResult[]) {
  const universities = new Set(open.map((p) => p.university)).size;
  return {
    universities: t("{count} üniversite", { count: universities }),
    programs: t("{count} program", { count: open.length }),
  };
}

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
  const sliders = slidersFor(own, profile, trial);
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
          ? t("{town}: {universities}, {programs} sana açık olabilir", {
              town: town.name,
              ...countsOf(here),
            })
          : t("{town}: sana uyan program yok", { town: town.name }),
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
      {t("Küçük kareler: henüz program eklenmemiş şehirler.")}{" "}
      {withoutCity > 0 &&
        t("{count} programın şehri kayıtlı değil, haritada yok.", { count: withoutCity })}
    </p>
  );
  const sign = city && <CitySign city={city} programs={byCity.get(city)!} />;
  const degree = catalog.degrees.find((d) => d.key === profile.degree)!;

  return (
    <Page>
      <h1>
        {results ? (
          <Sentence
            text={t("*{count}* program sana açık olabilir.", { count: open.length })}
            // The key makes a new element of every new number, so it rolls in again.
            part={(number) => (
              <span key={number} className="rolled">
                {number}
              </span>
            )}
          />
        ) : (
          t("Keşfet")
        )}
      </h1>
      <p className="lead">
        {results &&
          t("Kayıtlı {count} {degree} programı şartlarına göre eleniyor.", {
            count: programs.length,
            degree: degree.label,
          })}{" "}
        {t("Sürgüleri oynat, ne değiştiğini gör.")}
      </p>
      <div className="bar">
        <Tabs
          label={t("Görünüm")}
          value={view}
          options={[
            ["elek", t("Elek")],
            ["harita", t("Harita")],
          ]}
          onChange={(value) => show("gorunum", value)}
        />
        {view === "harita" && (
          <Tabs
            label={t("Ne sayılsın")}
            value={count}
            options={[
              ["program", t("Program say")],
              ["university", t("Üniversite say")],
            ]}
            onChange={setCount}
          />
        )}
      </div>
      <TrialNote sliders={sliders} trial={trial} setTrial={setTrial} />
      {error && <p role="alert">{error}</p>}

      {!results ? (
        !error && <p className="lead">{t("Karşılaştırılıyor.")}</p>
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
              <section className="sieve" aria-label={t("Diğer şartlar")}>
                <div className="control">
                  <h2>{t("Diğer şartlar")}</h2>
                  <p className="muted small">
                    {t("Tarih ve AKTS gibi, sürgüsü olmayan şartlar.")}
                  </p>
                </div>
                <Stopped programs={stoppedAt.get("others")!} near={[]} catalog={catalog} />
              </section>
            )}
            <section className="sieve result" aria-label={t("Kalanlar")}>
              <p className="total">
                <Sentence
                  text={t("*{count}* program kaldı", { count: open.length })}
                  part={bold}
                />
              </p>
              <div className="ends">
                <End
                  status="met"
                  text="*{count}* tutuyor. Bütün şartlar net."
                  programs={open}
                  catalog={catalog}
                />
                <End
                  status="unclear"
                  text="*{count}* belirsiz. En az bir şartı net değil."
                  programs={open}
                  catalog={catalog}
                />
              </div>
            </section>
            <p className="muted small">
              {t("Sarı tabela bir adım uzağında: o şartta bir basamak ilerlersen açılır.")}
            </p>
            <Link className="button primary" to="/programlar">
              {t("Listele")}
            </Link>
          </div>
          <aside className="beside" aria-label={t("Harita")}>
            {map}
            <div className="bar">
              {mapKey}
              <button type="button" className="button" onClick={() => show("gorunum", "harita")}>
                {t("Haritayı büyüt")}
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
              <h2>{t("Değerlerini oynat, tabelalar değişsin")}</h2>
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

/** The scale of the grade in the profile. Somebody with a German grade gets the GPA up to 4. */
function scaleOf(profile: ProfileForm): Scale {
  const { value, system, best, passing } = profile.grades[profile.degree];
  const own = { best: parseNumber(best), passing: parseNumber(passing) };
  if (system === "de" || own.best === null || own.passing === null || own.best === own.passing) {
    return { name: t("GPA"), best: 4, passing: 2, value: null };
  }
  return {
    name: system === "other" ? t("Kendi notun") : t("GPA"),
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

  const names = { own: scale.name, german: t("Alman notu") };
  const [low, high] = [best, passing].sort((a, b) => a - b).map((n) => formatNumber(n));
  return (
    <div className="grade">
      <Choice
        label={t("Hangi notla yazacaksın?")}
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
        placeholder={t("yaz")}
        value={text}
        onChange={(e) => type(e.target.value)}
        onBlur={() => setDraft(null)}
      />
      {unit === "own" && best > passing && (
        <small>{t("{best} üzerinden", { best: formatNumber(best) })}</small>
      )}
      {text !== "" && !isValid(text) && (
        <p role="alert">
          {t("{low} ile {high} arasında bir not yaz.", { low: low!, high: high! })}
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
          aria-label={t("{language} sınavı", { language: slider.name })}
          value={slider.test}
          onChange={(e) => setTrial(chooseTest(slider, trial, e.target.value as Test))}
        >
          {testsOf(slider.key).map(([test, name]) => (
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
      </div>
      <Stopped programs={props.stopped} near={gain} catalog={props.catalog}>
        {next !== null && gain.length > 0 ? (
          <button
            type="button"
            className={props.best ? "gain best" : "gain"}
            onClick={() => setTrial(move(slider, trial, next))}
          >
            <span>{stepText(slider, next, props.scale)}</span> <b>+{gain.length}</b>
          </button>
        ) : (
          <p className="muted small hint">
            {next !== null
              ? props.onlyUnclear > 0
                ? t("{label} ile {count} program yalnızca belirsiz olur.", {
                    label: slider.options[next]!.label,
                    count: props.onlyUnclear,
                  })
                : t("Bir adım fazlası yeni program açmıyor.")
              : trial[slider.key] === undefined && slider.own === null
                ? slider.test
                  ? t("Profilinde bu sınav yok. Denemek için sürgüyü oynat.")
                  : t("Profilinde bu değer yok.")
                : t("Daha yükseği yok.")}
          </p>
        )}
      </Stopped>
    </section>
  );
}

function stepText({ key, options }: Slider, position: number, scale: Scale): string {
  const { label } = options[position]!;
  if (key === "grade") {
    const own = formatNumber(fromGermanGrade(parseNumber(label)!, scale));
    return t("{name} {grade} olsaydı (Alman notu {german})", {
      name: scale.name,
      grade: scale.best > scale.passing ? `${own} / ${formatNumber(scale.best)}` : own,
      german: label,
    });
  }
  if (key === "max_tuition") {
    const amount = FEE_LIMITS[position]!;
    return amount === null
      ? t("1000 € üstünü de ödersen")
      : t("En çok {amount} € ödersen", { amount });
  }
  return t("{label} alırsan", { label });
}

function Stopped(props: {
  programs: ProgramResult[];
  near: string[];
  catalog: Catalog;
  children?: ReactNode; // what one step more would change
}) {
  return (
    <div className="stopped">
      <p>
        <Sentence text={t("*{count}* takıldı", { count: props.programs.length })} part={bold} />
      </p>
      <Plates programs={props.programs} near={props.near} catalog={props.catalog} />
      {props.children}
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
      {sorted.length > MAX_PLATES && (
        <li>{t("ve {count} program daha", { count: sorted.length - MAX_PLATES })}</li>
      )}
    </ul>
  );
}

function End(props: {
  status: "met" | "unclear";
  text: Text;
  programs: ProgramResult[];
  catalog: Catalog;
}) {
  const own = props.programs.filter((p) => p.status === props.status);
  return (
    <div className={`end ${props.status}`}>
      <p>
        <Sentence text={t(props.text, { count: own.length })} part={bold} />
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
          ? t("{universities}, {programs} sana açık olabilir", countsOf(open))
          : t("Sana uyan program yok")}
      </p>
      <h2 className="city">{city}</h2>
      <ul>
        {programs.map((program) => (
          <li key={program.program_id}>
            <Link to={programLink(program)}>
              <b>{program.program}</b>{" "}
              <span>{program.deadline ? formatDate(program.deadline.date) : t("Tarih yok")}</span>{" "}
              <span className="state">{statusText(program)}</span>
            </Link>
          </li>
        ))}
      </ul>
      <Link className="button primary" to={`/programlar?sehir=${encodeURIComponent(city)}`}>
        {t("{city} listesini aç", { city })}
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
      <h2>{t("Son başvuruya ne kadar var?")}</h2>
      <ul className="ways">
        {next.map((program) => (
          <li key={program.program_id}>
            <Link to={programLink(program)}>
              <span>
                <b>{cityOf(program, catalog) ?? program.university}</b> {shortName(program)}
              </span>{" "}
              <span>
                {program.deadline!.is_estimate
                  ? t("{date} (tahmini)", { date: daysText(program)! })
                  : daysText(program)}
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
