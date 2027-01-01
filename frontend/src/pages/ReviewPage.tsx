import { useEffect, useState } from "react";
import { api, type ReviewItem, type ReviewStatus } from "../api";
import { ExampleTag, Page, REVIEW_LABELS, Row, showDetail, Source } from "../ui";

export function ReviewPage() {
  const [items, setItems] = useState<ReviewItem[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.review().then(setItems, (e: Error) => setError(e.message));
  }, []);

  const pending = items.filter((i) => i.review_status === "pending");
  const selected = items.find((i) => i.requirement_id === selectedId) ?? pending[0] ?? items[0];
  const programs = [...new Set(items.map((i) => i.program_id))];

  async function decide(item: ReviewItem, review_status: ReviewStatus) {
    setError(null);
    try {
      await api.decide(item.requirement_id, review_status);
      // Stay on this item, so the result of the click is visible.
      setSelectedId(item.requirement_id);
      setItems((all) =>
        all.map((i) => (i.requirement_id === item.requirement_id ? { ...i, review_status } : i)),
      );
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <Page
      left={
        <>
          <h1>Onay</h1>
          <p>{pending.length} değer kontrol bekliyor. Onaylamadığın değer bir programı tutturmaz.</p>
          {programs.map((id) => {
            const own = items.filter((i) => i.program_id === id);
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
                      value={REVIEW_LABELS[item.review_status]}
                      detail={item.value_text}
                      selected={item === selected}
                      onSelect={() => {
                        setSelectedId(item.requirement_id);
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
      {selected && (
        <>
          <h2>{selected.label}</h2>
          <p>
            {selected.is_example && <ExampleTag />} {selected.program}, {selected.university}
          </p>
          <p className="answer">{selected.value_text}</p>
          {selected.alternatives.length > 0 && (
            <p className="notice">
              VEYA şartı: bunun yerine {selected.alternatives.join(" veya ")} de yeterli sayılacak.
              Kaynakta gerçekten “veya” dendiğini kontrol et.
            </p>
          )}
          {selected.note && <p>{selected.note}</p>}
          {selected.quote && selected.url ? (
            <Source quote={selected.quote} url={selected.url} date={selected.checked_at} />
          ) : (
            <p>Bu şart için kaynakta bir ifade bulunmadı. Onaylarsan “kaynakta yok” kesinleşir.</p>
          )}
          <p role="status">
            Durumu: <strong>{REVIEW_LABELS[selected.review_status]}</strong>
          </p>
          <div className="buttons">
            <button
              type="button"
              className="button primary"
              disabled={selected.review_status === "approved"}
              onClick={() => decide(selected, "approved")}
            >
              Onayla
            </button>
            <button
              type="button"
              className="button"
              disabled={selected.review_status === "rejected"}
              onClick={() => decide(selected, "rejected")}
            >
              Reddet
            </button>
            <button
              type="button"
              className="button"
              disabled={selected.review_status === "pending"}
              onClick={() => decide(selected, "pending")}
            >
              Kararı geri al
            </button>
          </div>
        </>
      )}
    </Page>
  );
}
