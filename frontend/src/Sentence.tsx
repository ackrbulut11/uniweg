import type { ReactNode } from "react";

/** A translated text in which the part between two * looks different, e.g. bold or as a link. */
export function Sentence({ text, part }: { text: string; part: (text: string) => ReactNode }) {
  const [before, inside, after] = text.split("*");
  return (
    <>
      {before}
      {part(inside!)}
      {after}
    </>
  );
}
