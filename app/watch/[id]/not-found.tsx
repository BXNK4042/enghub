import Link from "next/link";

export default function WatchNotFound() {
  return (
    <div>
      <h2>Video not found</h2>
      <p>This video is not in the EngHub catalog.</p>
      <Link href="/">Return home</Link>
    </div>
  );
}
