"use client";

export function GenerateQuizButton({
  onGenerate,
}: {
  onGenerate?: () => void;
}) {
  return (
    <button type="button" onClick={onGenerate}>
      Generate Quiz
    </button>
  );
}
