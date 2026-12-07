import { describe, expect, it } from "vitest";

import {
  BOX_H,
  BOX_W,
  describeEdges,
  layout,
  levels,
  shortName,
  type Neighbourhood,
} from "../src/lib/neighbourhood";

const node = (id: string, name: string, state: "ACTIVE" | "DEPRECATED" = "ACTIVE") => ({
  id,
  name,
  subject_id: "s",
  state,
});
const edge = (id: string, prerequisite_id: string, dependent_id: string) => ({
  id,
  prerequisite_id,
  dependent_id,
  reason: "",
  source: "PERSON" as const,
});

// Numbers → Vectors → Motion → Forces, and Motion → Energy; Motion is in the middle.
const hood: Neighbourhood = {
  concept_id: "motion",
  depth: 2,
  truncated: false,
  nodes: [
    node("numbers", "Numbers"),
    node("vectors", "Vectors"),
    node("motion", "Motion"),
    node("forces", "Forces"),
    node("energy", "Energy", "DEPRECATED"),
  ],
  edges: [
    edge("e1", "numbers", "vectors"),
    edge("e2", "vectors", "motion"),
    edge("e3", "motion", "forces"),
    edge("e4", "motion", "energy"),
  ],
};

describe("the neighbourhood picture", () => {
  it("puts what comes first on the left and what follows on the right", () => {
    const level = levels(hood);
    expect([...level.entries()].sort()).toEqual([
      ["energy", 1],
      ["forces", 1],
      ["motion", 0],
      ["numbers", -2],
      ["vectors", -1],
    ]);
  });

  it("gives one column per level, centred, with the middle concept marked", () => {
    const picture = layout(hood);
    const byId = new Map(picture.nodes.map((n) => [n.id, n]));
    expect(byId.get("numbers")?.x).toBeLessThan(byId.get("vectors")?.x ?? 0);
    expect(byId.get("vectors")?.x).toBeLessThan(byId.get("motion")?.x ?? 0);
    expect(byId.get("motion")?.x).toBeLessThan(byId.get("forces")?.x ?? 0);
    expect(byId.get("forces")?.x).toBe(byId.get("energy")?.x);
    expect(byId.get("energy")?.y).toBeLessThan(byId.get("forces")?.y ?? 0); // name order
    expect(picture.nodes.filter((n) => n.center).map((n) => n.id)).toEqual(["motion"]);
    expect(picture.width).toBeGreaterThan(4 * BOX_W);
    expect(picture.height).toBeGreaterThan(2 * BOX_H);
  });

  it("draws each link from the right side of one box to the left side of the next", () => {
    const picture = layout(hood);
    const byId = new Map(picture.nodes.map((n) => [n.id, n]));
    const first = picture.edges.find((e) => e.id === "e2");
    expect(first?.x1).toBe((byId.get("vectors")?.x ?? 0) + BOX_W);
    expect(first?.x2).toBe(byId.get("motion")?.x);
    expect(picture.edges).toHaveLength(4);
  });

  it("draws a lone concept, and leaves out a link whose end is not in the picture", () => {
    const alone = layout({ ...hood, nodes: [node("motion", "Motion")], edges: [] });
    expect(alone.nodes).toHaveLength(1);
    expect(alone.edges).toEqual([]);
    const cut = layout({ ...hood, nodes: [node("motion", "Motion")] });
    expect(cut.edges).toEqual([]);
  });

  it("shortens long names and says the links in words", () => {
    expect(shortName("Short")).toBe("Short");
    expect(shortName("Newton's second law of motion for systems").length).toBeLessThanOrEqual(24);
    expect(shortName("Newton's second law of motion for systems").endsWith("…")).toBe(true);
    expect(describeEdges(hood)[1]).toBe("Vectors comes before Motion");
  });
});
