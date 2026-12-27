"use client";

import { QuizLoading } from "@/components/quiz/quiz-loading";
import { QuizQuestion } from "@/components/quiz/quiz-question";
import { QuizResult } from "@/components/quiz/quiz-result";
import type { Quiz, QuizResult as QuizResultModel } from "@/types/quiz";

export function QuizPanel({
  quiz,
  result,
  loading = false,
}: {
  quiz?: Quiz;
  result?: QuizResultModel;
  loading?: boolean;
}) {
  if (loading) {
    return <QuizLoading />;
  }

  if (result) {
    return <QuizResult result={result} />;
  }

  if (!quiz) {
    return <p>Quiz panel placeholder</p>;
  }

  return (
    <section>
      {quiz.questions.map((question) => (
        <QuizQuestion key={question.id} question={question} />
      ))}
    </section>
  );
}
