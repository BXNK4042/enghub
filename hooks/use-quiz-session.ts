"use client";

import { useState } from "react";
import type { Quiz, QuizAnswer, QuizResult } from "@/types/quiz";

export function useQuizSession() {
  const [quiz, setQuiz] = useState<Quiz | null>(null);
  const [answers, setAnswers] = useState<QuizAnswer[]>([]);
  const [result, setResult] = useState<QuizResult | null>(null);

  return { quiz, setQuiz, answers, setAnswers, result, setResult };
}
