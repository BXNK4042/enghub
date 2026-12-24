"use client";

import { useState } from "react";

export function useTranscriptSync() {
  const [currentTimeSeconds, setCurrentTimeSeconds] = useState(0);
  return { currentTimeSeconds, setCurrentTimeSeconds };
}
