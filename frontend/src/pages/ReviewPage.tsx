import { type FormEvent, useEffect, useState } from "react";
import { api, type ReviewItem, type ReviewStatus } from "../api";
import { currentLanguage, t } from "../i18n";
import { Sentence } from "../Sentence";
import { ExampleTag, Page, REVIEW_LABELS, Row, showDetail, Source } from "../ui";

function Correction({ item, onSaved }: { item: ReviewItem; onSaved: () => Promise<void> }) {
  const [value, setValue] = useState("");
  const [quote, setQuote] = useState(
    [item.quote, ...item.more_evidence.map((more) => more.quote)].filter(Boolean).join("\n\n"),
  );
  const [separate, setSeparate] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save(event: FormEvent) {
    event.preventDefault();
    setError(null);
    try {
      await api.correct(item, value, quote, separate);
      await onSaved();
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <details className="correction">
      <summary>{t("Değeri düzelt")}</summary>
      <form onSubmit={save}>
        <label className="field">
          <span>{t("Doğru değer")}</span>
          <input value={value} onChange={(e) => setValue(e.target.value)} required />
          <small>{t("Yazım: {hint}", { hint: item.hint })}</small>
        </label>
        <label className="field">
          <span>{t("Alıntı")}</span>
          <textarea rows={4} value={quote} onChange={(e) => setQuote(e.target.value)} />
          <small>
            {t(
              "Kaynaktan harfi harfine. İki alıntı gerekiyorsa araya boş satır koy. “kaynakta yok” yazdıysan boş kalabilir.",
            )}
          </small>
        </label>
        {item.alternatives.length > 0 && (
          <label className="check">
            <input
              type="checkbox"
              checked={separate}
              onChange={(e) => setSeparate(e.target.checked)}
            />
            {t("Bu şart tek başına zorunlu, yerine başkası geçmez")}
          </label>
        )}
        {error && <p role="alert">{error}</p>}
        <button className="button">{t("Kaydet ve onayla")}</button>
      </form>
    </details>
  );
}

/** Grey shapes in the places of the list and the value, until they are loaded. */
function ListSkeleton() {
  return (
    <>
      <p className="sr-only" role="status">
        {t("Yükleniyor")}
      </p>
      <div className="rows skeleton" aria-hidden="true">
        {Array.from({ length: 6 }, (_, i) => (
          <div key={i} className="way">
            <i />
          </div>
        ))}
      </div>
    </>
  );
}

function ValueSkeleton() {
  return (
    <div className="card skeleton" aria-hidden="true">
      <i />
      <i />
      <i className="tall" />
    </div>
  );
}

export function ReviewPage() {
  const [loaded, setItems] = useState<ReviewItem[] | null>(null);
  const items = loaded ?? [];
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [hideApproved, setHideApproved] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const isLoading = loaded === null && error === null;
  // Only a decision made right now draws its check mark, an old one just shows it.
  const [justApproved, setJustApproved] = useState<number | null>(null);

  const language = currentLanguage(); // the values contain texts, so a new language loads them again
  useEffect(() => {
    let outdated = false;
    api.review().then(
      (fresh) => {
        if (!outdated) setItems(fresh);
      },
      (e: Error) => {
        if (!outdated) setError(e.message);
      },
    );
    return () => {
      outdated = true;
    };
  }, [language]);

  const pending = items.filter((i) => i.review_status === "pending");
  const approvedCount = items.filter((i) => i.review_status === "approved").length;
  // The selected value stays in the list, so it does not vanish when it is approved.
  const visible = items.filter(
    (i) => !hideApproved || i.review_status !== "approved" || i.requirement_id === selectedId,
  );
  const selected = visible.find((i) => i.requirement_id === selectedId) ?? pending[0] ?? visible[0];
  const programs = [...new Set(visible.map((i) => i.program_id))];

  async function reload(corrected: ReviewItem) {
    const fresh = await api.review();
    setItems(fresh);
    const same = fresh.find(
      (i) => i.program_id === corrected.program_id && i.field === corrected.field,
    );
    setSelectedId(same?.requirement_id ?? null);
    setJustApproved(same?.requirement_id ?? null);
  }

  async function decide(item: ReviewItem, review_status: ReviewStatus) {
    setError(null);
    try {
      await api.decide(item.requirement_id, review_status);
      // Stay on this item, so the result of the click is visible.
      setSelectedId(item.requirement_id);
      setJustApproved(review_status === "approved" ? item.requirement_id : null);
      setItems((all) =>
        (all ?? []).map((i) => (i.requirement_id === item.requirement_id ? { ...i, review_status } : i)),
      );
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <Page
      left={
        <>
          <h1>{t("Onay")}</h1>
          {isLoading && <ListSkeleton />}
          {items.length > 0 && (
            <>
              <p className="lead">
                {t("{count} değer kontrol bekliyor. Onaylamadığın değer bir programı tutturmaz.", {
                  count: pending.length,
                })}
              </p>
              <label className="check">
                <input
                  type="checkbox"
                  checked={hideApproved}
                  onChange={(e) => setHideApproved(e.target.checked)}
                />
                {t("Onaylananları gizle ({count})", { count: approvedCount })}
              </label>
            </>
          )}
          {programs.map((id) => {
            const own = visible.filter((i) => i.program_id === id);
            return (
              <section key={id}>
                <h2>
                  {own[0].program}
                  <small>{own[0].university}</small>
                </h2>
                <ul className="rows">
                  {own.map((item) => (
                    <Row
                      key={item.requirement_id}
                      name={item.label}
                      value={t(REVIEW_LABELS[item.review_status])}
                      detail={item.value_text}
                      selected={item === selected}
                      onSelect={() => {
                        setSelectedId(item.requirement_id);
                        setJustApproved(null);
                        showDetail();
                      }}
                    />
                  ))}
                </ul>
              </section>
            );
          })}
        </>
      }
    >
      {error && <p role="alert">{error}</p>}
      {isLoading && <ValueSkeleton />}
      {selected && (
        <section className="card">
          <h2>{selected.label}</h2>
          <p>
            {selected.is_example && <ExampleTag />} {selected.program}, {selected.university}
          </p>
          <p className="answer">{selected.value_text}</p>
          {selected.alternatives.length > 0 && (
            <p className="notice">
              {t(
                "VEYA şartı: bunun yerine {alternatives} de yeterli sayılacak. Kaynakta gerçekten “veya” dendiğini kontrol et.",
                { alternatives: selected.alternatives.join(` ${t("veya")} `) },
              )}
            </p>
          )}
          {selected.note && <p>{selected.note}</p>}
          {selected.quote && selected.url ? (
            [{ quote: selected.quote, url: selected.url }, ...selected.more_evidence].map((proof) => (
              <Source key={proof.quote} {...proof} date={selected.checked_at} />
            ))
          ) : (
            selected.is_absent && (
              <p>
                {t(
                  "Bu şart için kaynakta bir ifade bulunmadı. Onaylarsan “kaynakta yok” kesinleşir.",
                )}
              </p>
            )
          )}
          <p role="status">
            <Sentence
              text={t("Durumu: *{status}*", { status: t(REVIEW_LABELS[selected.review_status]) })}
              part={(status) => <strong>{status}</strong>}
            />
            {selected.review_status === "approved" && (
              <svg
                className={selected.requirement_id === justApproved ? "approval drawn" : "approval"}
                viewBox="0 0 24 24"
                aria-hidden="true"
              >
                <circle cx="12" cy="12" r="11" />
                <path d="m6.5 12.5 3.8 3.8 7.2-8" pathLength="1" />
              </svg>
            )}
          </p>
          <div className="buttons">
            <button
              type="button"
              className="button primary"
              disabled={selected.review_status === "approved"}
              onClick={() => decide(selected, "approved")}
            >
              {t("Onayla")}
            </button>
            <button
              type="button"
              className="button"
              disabled={selected.review_status === "rejected"}
              onClick={() => decide(selected, "rejected")}
            >
              {t("Reddet")}
            </button>
            <button
              type="button"
              className="button"
              disabled={selected.review_status === "pending"}
              onClick={() => decide(selected, "pending")}
            >
              {t("Kararı geri al")}
            </button>
          </div>
          <Correction
            key={selected.requirement_id}
            item={selected}
            onSaved={() => reload(selected)}
          />
        </section>
      )}
    </Page>
  );
}
