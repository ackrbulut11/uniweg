import { useEffect, useState } from "react";
import { api, type ApiProfile, type RankResponse } from "./api";
import { currentLanguage } from "./i18n";

const WAIT_MS = 150; // a moving slider should not send a request for every step

/** Ranks several profiles at once. The previous results stay until the new ones are here. */
export function useRanks(profiles: ApiProfile[]) {
  const [results, setResults] = useState<RankResponse[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const body = JSON.stringify(profiles);
  const language = currentLanguage(); // the answer contains texts, so a new language asks again

  useEffect(() => {
    let outdated = false;
    const timer = setTimeout(async () => {
      try {
        const answers = await Promise.all((JSON.parse(body) as ApiProfile[]).map(api.rank));
        if (outdated) return;
        setResults(answers);
        setError(null);
      } catch (e) {
        if (!outdated) setError((e as Error).message);
      }
    }, WAIT_MS);
    return () => {
      outdated = true;
      clearTimeout(timer);
    };
  }, [body, language]);

  return { results, error };
}
