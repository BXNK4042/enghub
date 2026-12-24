import { getTranscriptByVideoId } from "@/lib/transcripts";
import type { Quiz, QuizAnswer, QuizResult } from "@/types/quiz";

export function generateQuiz(videoId: string): Quiz | undefined {
  const transcript = getTranscriptByVideoId(videoId);

  if (!transcript) {
    return undefined;
  }

  return {
    videoId,
    questions: [
      {
        id: "q1",
        prompt: "What language is this placeholder transcript in?",
        choices: [
          { id: "a", text: "English" },
          { id: "b", text: "Another language" },
        ],
        correctChoiceId: "a",
        explanation: "EngHub transcripts are English-only.",
      },
    ],
  };
}

export function scoreQuiz(quiz: Quiz, answers: QuizAnswer[]): QuizResult {
  const score = quiz.questions.reduce((total, question) => {
    const answer = answers.find((item) => item.questionId === question.id);
    return answer?.choiceId === question.correctChoiceId ? total + 1 : total;
  }, 0);

  return {
    videoId: quiz.videoId,
    score,
    total: quiz.questions.length,
    answers,
  };
}
