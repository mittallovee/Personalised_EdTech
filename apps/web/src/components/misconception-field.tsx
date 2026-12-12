import { misconceptionOf, setMisconception, type Content } from "@/lib/question-content";

/** The mistake a wrong option targets (Q-05). Students never see it. */
export function MisconceptionField({
  content,
  optionId,
  letter,
  onChange,
}: {
  content: Content;
  optionId: string;
  letter: string;
  onChange: (next: Content) => void;
}) {
  return (
    <label className="grid gap-1 text-sm">
      Mistake this option targets (optional)
      <input
        type="text"
        aria-label={`Mistake option ${letter} targets`}
        maxLength={200}
        value={misconceptionOf(content, optionId)}
        onChange={(event) => onChange(setMisconception(content, optionId, event.target.value))}
        className="w-full rounded-md border border-zinc-300 bg-white px-2 py-1 dark:border-zinc-700 dark:bg-zinc-900"
      />
    </label>
  );
}
