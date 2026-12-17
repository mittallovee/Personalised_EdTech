"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { api, errorMessage } from "@/lib/api";
import {
  BOX_H,
  BOX_W,
  describeEdges,
  layout,
  type Neighbourhood,
  type PlacedEdge,
} from "@/lib/neighbourhood";
import { NETWORK } from "@/lib/use-catalogue";

const ALERT =
  "rounded-md bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300";

/** A curved line from the right side of one box to the left side of another. */
function path(edge: PlacedEdge): string {
  const reach = Math.max(24, Math.abs(edge.x2 - edge.x1) / 2);
  return `M ${edge.x1} ${edge.y1} C ${edge.x1 + reach} ${edge.y1}, ${edge.x2 - reach} ${edge.y2}, ${edge.x2} ${edge.y2}`;
}

/**
 * What a concept needs first and what it leads to, two steps each way, as a picture (C-07).
 * Each concept is a link to its questions, so the picture can be used with a keyboard; the same
 * links are also listed in words under it. The picture is drawn here, from the API's approved
 * links; nothing in it is decided by the browser.
 */
export function NeighbourhoodPicture({
  conceptId,
  version,
}: {
  conceptId: string;
  /** Changes when links change, so the picture is read again. */
  version: number;
}) {
  const [hood, setHood] = useState<Neighbourhood | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        const {
          data,
          error: failure,
          response,
        } = await api().GET("/api/v1/taxonomy/concepts/{concept_id}/links", {
          params: { path: { concept_id: conceptId }, query: { depth: 2 } },
        });
        if (cancelled) return;
        if (data) {
          setHood(data);
          setError(null);
        } else {
          setError(errorMessage(failure as never, response.status));
        }
      } catch {
        if (!cancelled) setError(NETWORK);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [conceptId, version]);

  if (error) {
    return (
      <p role="alert" className={ALERT}>
        {error}
      </p>
    );
  }
  if (!hood) return <p className="text-sm">Loading the picture…</p>;
  if (hood.edges.length === 0) {
    return (
      <p className="text-sm text-zinc-600 dark:text-zinc-400">
        No approved links yet, so there is no picture to draw.
      </p>
    );
  }

  const picture = layout(hood);
  const words = describeEdges(hood);
  return (
    <figure aria-label="Neighbourhood of this concept" className="space-y-2">
      <div className="overflow-x-auto rounded-md border border-zinc-200 dark:border-zinc-800">
        <svg
          role="group"
          aria-label="Concepts around this one: what comes first is on the left"
          width={picture.width}
          height={picture.height}
          viewBox={`0 0 ${picture.width} ${picture.height}`}
          className="text-zinc-700 dark:text-zinc-300"
        >
          <defs>
            <marker
              id="arrow"
              viewBox="0 0 10 10"
              refX="9"
              refY="5"
              markerWidth="7"
              markerHeight="7"
              orient="auto-start-reverse"
            >
              <path d="M 0 0 L 10 5 L 0 10 z" fill="currentColor" />
            </marker>
          </defs>
          {picture.edges.map((edge) => (
            <path
              key={edge.id}
              d={path(edge)}
              fill="none"
              stroke="currentColor"
              strokeWidth={1.5}
              markerEnd="url(#arrow)"
              aria-hidden="true"
            />
          ))}
          {picture.nodes.map((node) => (
            <Link
              key={node.id}
              href={`/questions?concept=${node.id}`}
              aria-label={`${node.name}${node.center ? " (this concept)" : ""}${node.state === "DEPRECATED" ? ", retired" : ""}: find its questions`}
            >
              <rect
                x={node.x}
                y={node.y}
                width={BOX_W}
                height={BOX_H}
                rx={6}
                fill={node.center ? "currentColor" : "transparent"}
                fillOpacity={node.center ? 0.12 : 0}
                stroke="currentColor"
                strokeWidth={node.center ? 2.5 : 1}
                strokeDasharray={node.state === "DEPRECATED" ? "4 3" : undefined}
              />
              <text
                x={node.x + BOX_W / 2}
                y={node.y + BOX_H / 2}
                textAnchor="middle"
                dominantBaseline="central"
                fontSize={13}
                fill="currentColor"
              >
                {node.shown}
              </text>
              <title>{node.name}</title>
            </Link>
          ))}
        </svg>
      </div>
      {hood.truncated && (
        <p className="text-sm text-zinc-600 dark:text-zinc-400">
          There are more links than fit in the picture; only some are shown.
        </p>
      )}
      <figcaption>
        <ul aria-label="The links in words" className="list-disc pl-5 text-sm">
          {words.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
      </figcaption>
    </figure>
  );
}
