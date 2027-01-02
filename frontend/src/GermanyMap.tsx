import { useLayoutEffect, useMemo, useRef, useState } from "react";
import { outlinePath, placeSigns, signFontSize, townPoint, type Town } from "./map";

export interface TownSign extends Town {
  count: number; // 0: nothing here fits
  label: string; // the full sentence, for screen readers and as a tooltip
}

interface Props {
  signs: TownSign[];
  others: Town[]; // towns without a recorded program
  selected: string | null;
  onSelect: (town: string) => void;
}

/** The width of an element, also after it changes. */
function useWidth(initial: number) {
  const ref = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(initial);
  useLayoutEffect(() => {
    // 0 while the map is hidden: the last width stays.
    const measure = () => setWidth((last) => ref.current?.clientWidth || last);
    measure();
    if (!window.ResizeObserver) return; // missing in the tests
    const observer = new ResizeObserver(measure);
    observer.observe(ref.current!);
    return () => observer.disconnect();
  }, []);
  return [ref, width] as const;
}

export function GermanyMap({ signs, others, selected, onSelect }: Props) {
  const [ref, width] = useWidth(480);
  const fontSize = signFontSize(signs.length, width);
  // Only the names and the width decide the places. A slider draws the map again at every step.
  const names = signs.map(({ name }) => name).join();
  const { boxes, height } = useMemo(() => placeSigns(signs, width, fontSize), [names, width]);
  return (
    <div ref={ref} className="map" style={{ height, fontSize }}>
      <svg width={width} height={height} aria-hidden="true">
        <path className="land" d={outlinePath(width)} />
        {others.map((town) => {
          const [x, y] = townPoint(town, width);
          return (
            <rect key={town.name} x={x - 3} y={y - 3} width="6" height="6" rx="1.5">
              <title>{town.name}</title>
            </rect>
          );
        })}
        {boxes.map(({ name, town, left, top, width: w, height: h }) => (
          <g key={name}>
            <line x1={town[0]} y1={town[1]} x2={left + w / 2} y2={top + h / 2} />
            <circle cx={town[0]} cy={town[1]} r="3" />
          </g>
        ))}
      </svg>
      {boxes.map((box, i) => {
        const { name, count, label } = signs[i]!;
        return (
          <button
            key={name}
            type="button"
            className={count ? "plate" : "plate shut"}
            style={{ left: box.left, top: box.top, width: box.width, height: box.height }}
            aria-label={label}
            title={label}
            aria-pressed={name === selected}
            onClick={() => onSelect(name)}
          >
            {name}
            {count > 0 && <i>{count}</i>}
          </button>
        );
      })}
    </div>
  );
}
