import type { QuizResult as QuizResultModel } from "@/types/quiz";

export function QuizResult({ result }: { result: QuizResultModel }) {
  return (
    <p>
      Score: {result.score} / {result.total}
    </p>
  );
}
