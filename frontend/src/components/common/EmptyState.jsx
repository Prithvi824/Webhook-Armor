export default function EmptyState({ message, compact = false }) {
  return (
    <div className={`flex items-center justify-center text-[#7d8590] text-xs font-mono ${compact ? 'py-4' : 'py-12'}`}>
      {message}
    </div>
  );
}
