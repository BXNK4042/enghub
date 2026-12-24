"use client";

import type { QuizQuestion as QuizQuestionModel } from "@/types/quiz";

export function QuizQuestion({
  question,
  selectedChoiceId,
  onSelect,
}: {
  question: QuizQuestionModel;
  selectedChoiceId?: string;
  onSelect?: (choiceId: string) => void;
}) {
  return (
    <fieldset>
      <legend>{question.prompt}</legend>
      {question.choices.map((choice) => (
        <label key={choice.id}>
          <input
            type="radio"
            name={question.id}
            value={choice.id}
            checked={selectedChoiceId === choice.id}
            onChange={() => onSelect?.(choice.id)}
          />
          {choice.text}
        </label>
      ))}
    </fieldset>
  );
}
