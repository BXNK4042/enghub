export type QuizChoice = {
  id: string;
  text: string;
};

export type QuizQuestion = {
  id: string;
  prompt: string;
  choices: QuizChoice[];
  correctChoiceId: string;
  explanation: string;
};

export type Quiz = {
  videoId: string;
  questions: QuizQuestion[];
};

export type QuizAnswer = {
  questionId: string;
  choiceId: string;
};

export type QuizResult = {
  videoId: string;
  score: number;
  total: number;
  answers: QuizAnswer[];
};
