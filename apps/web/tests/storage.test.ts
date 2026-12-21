import { describe, expect, it } from "vitest";

import {
  bytesText,
  filesText,
  kindText,
  listCutText,
  notCountedText,
  pagesText,
  picturesText,
  questionsMadeText,
} from "../src/lib/storage";

describe("the Storage screen's words", () => {
  it("writes a size the way people read it", () => {
    expect(bytesText(0)).toBe("0 bytes");
    expect(bytesText(1)).toBe("1 byte");
    expect(bytesText(850)).toBe("850 bytes");
    expect(bytesText(1024)).toBe("1 KB");
    expect(bytesText(1536)).toBe("1.5 KB");
    expect(bytesText(12 * 1024)).toBe("12 KB");
    expect(bytesText(1024 * 1024 * 1.5)).toBe("1.5 MB");
    expect(bytesText(50 * 1024 * 1024)).toBe("50 MB");
    expect(bytesText(3 * 1024 ** 3)).toBe("3 GB");
  });

  it("writes a size that rounds up to 1024 in the next unit", () => {
    expect(bytesText(1024 * 1024 - 1)).toBe("1 MB");
    expect(bytesText(1024 * 1024 - 2048)).toBe("1022 KB");
    expect(bytesText(1024 ** 3 - 1)).toBe("1 GB");
  });

  it("counts things with the right singular and plural", () => {
    expect(filesText(1)).toBe("1 file");
    expect(filesText(0)).toBe("0 files");
    expect(pagesText(2)).toBe("2 pages");
    expect(picturesText(1)).toBe("1 picture");
  });

  it("names the kind of file", () => {
    expect(kindText("PDF")).toBe("PDF");
    expect(kindText("DOCX")).toBe("DOCX");
    expect(kindText("IMAGE")).toBe("Picture");
  });

  it("says none yet when no question came from a file", () => {
    expect(questionsMadeText(0)).toBe("None yet");
    expect(questionsMadeText(7)).toBe("7");
  });

  it("warns only when some pages are not counted", () => {
    expect(notCountedText(0)).toBe("");
    expect(notCountedText(1)).toContain("1 page made before sizes were kept is not counted yet");
    expect(notCountedText(3)).toContain("3 pages made before sizes were kept are not counted yet");
  });

  it("says when the list is shorter than the coaching's originals", () => {
    const some = { originals: { files: 80, bytes: 1 }, files: new Array(50).fill(null) };
    expect(listCutText(some as never)).toBe("Showing the 50 largest of 80 originals.");
    const all = { originals: { files: 2, bytes: 1 }, files: new Array(2).fill(null) };
    expect(listCutText(all as never)).toBe("");
  });
});
