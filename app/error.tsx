"use client";

export default function Error({
  retry,
}: {
  error: unknown;
  retry: () => void;
}) {
  return (
    <div>
      <h2>Something went wrong</h2>
      <p>Something went wrong.</p>
      <button type="button" onClick={() => retry()}>
        Try again
      </button>
    </div>
  );
}
