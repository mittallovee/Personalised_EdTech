import type { components } from "@qbank/api-client";

export type Neighbourhood = components["schemas"]["Neighbourhood"];

export const BOX_W = 168;
export const BOX_H = 40;
const GAP_X = 72;
const GAP_Y = 16;
const PAD = 12;
/** Longest name drawn inside a box; the full name is the box's tooltip and accessible name. */
const MAX_SHOWN = 24;

export type PlacedNode = {
  id: string;
  name: string;
  shown: string;
  state: "ACTIVE" | "DEPRECATED";
  /** How many steps before (negative) or after (positive) the concept this one is. */
  level: number;
  center: boolean;
  x: number;
  y: number;
};

export type PlacedEdge = {
  id: string;
  from: string;
  to: string;
  x1: number;
  y1: number;
  x2: number;
  y2: number;
};

export type Picture = {
  width: number;
  height: number;
  nodes: PlacedNode[];
  edges: PlacedEdge[];
};

/** A name cut to fit a box, with an ellipsis when something was left off. */
export function shortName(name: string): string {
  return name.length <= MAX_SHOWN ? name : `${name.slice(0, MAX_SHOWN - 1).trimEnd()}…`;
}

/**
 * How many steps each concept is from the one in the middle: what must be learned first has a
 * negative level, what leads on from it a positive one. A link `a → b` puts `b` one step after
 * `a`; links are followed both ways from the middle until nothing new is reached. The links are
 * a graph without loops (the API refuses a loop), so this ends; a concept reached twice keeps the
 * first level it got.
 */
export function levels(hood: Neighbourhood): Map<string, number> {
  const level = new Map<string, number>([[hood.concept_id, 0]]);
  let grew = true;
  while (grew) {
    grew = false;
    for (const edge of hood.edges) {
      const before = level.get(edge.prerequisite_id);
      const after = level.get(edge.dependent_id);
      if (before !== undefined && after === undefined) {
        level.set(edge.dependent_id, before + 1);
        grew = true;
      } else if (after !== undefined && before === undefined) {
        level.set(edge.prerequisite_id, after - 1);
        grew = true;
      }
    }
  }
  return level;
}

/**
 * Where to draw each concept and link: one column per level (what comes first on the left), the
 * concepts of a column in name order, columns centred on each other. Our own small layout, so the
 * picture needs no drawing library; the links list beside it says the same in words.
 */
export function layout(hood: Neighbourhood): Picture {
  const level = levels(hood);
  const known = hood.nodes.filter((n) => level.has(n.id));
  const columns = new Map<number, typeof known>();
  for (const node of known) {
    const at = level.get(node.id) ?? 0;
    columns.set(at, [...(columns.get(at) ?? []), node]);
  }
  const order = [...columns.keys()].sort((a, b) => a - b);
  const tallest = Math.max(1, ...[...columns.values()].map((c) => c.length));
  const height = tallest * BOX_H + (tallest - 1) * GAP_Y + 2 * PAD;
  const width = order.length * BOX_W + (order.length - 1) * GAP_X + 2 * PAD;

  const nodes: PlacedNode[] = [];
  const at = new Map<string, PlacedNode>();
  order.forEach((lv, column) => {
    const members = [...(columns.get(lv) ?? [])].sort(
      (a, b) => a.name.localeCompare(b.name) || a.id.localeCompare(b.id),
    );
    const used = members.length * BOX_H + (members.length - 1) * GAP_Y;
    members.forEach((node, row) => {
      const placed: PlacedNode = {
        id: node.id,
        name: node.name,
        shown: shortName(node.name),
        state: node.state,
        level: lv,
        center: node.id === hood.concept_id,
        x: PAD + column * (BOX_W + GAP_X),
        y: PAD + (height - 2 * PAD - used) / 2 + row * (BOX_H + GAP_Y),
      };
      nodes.push(placed);
      at.set(node.id, placed);
    });
  });

  const edges: PlacedEdge[] = [];
  for (const edge of hood.edges) {
    const from = at.get(edge.prerequisite_id);
    const to = at.get(edge.dependent_id);
    if (!from || !to) continue;
    edges.push({
      id: edge.id,
      from: from.id,
      to: to.id,
      x1: from.x + BOX_W,
      y1: from.y + BOX_H / 2,
      x2: to.x,
      y2: to.y + BOX_H / 2,
    });
  }
  return { width, height, nodes, edges };
}

/** The picture in words, for people who cannot see it: "A comes before B". */
export function describeEdges(hood: Neighbourhood): string[] {
  const names = new Map(hood.nodes.map((n) => [n.id, n.name]));
  return hood.edges.map(
    (e) =>
      `${names.get(e.prerequisite_id) ?? "A concept"} comes before ${names.get(e.dependent_id) ?? "a concept"}`,
  );
}
