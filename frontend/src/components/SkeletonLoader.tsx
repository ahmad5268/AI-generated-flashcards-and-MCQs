const SkeletonLoader = ({ type }: { type: 'flashcard' | 'mcq' }) => {
  const skeletonClass = `skeleton-loader ${type}-skeleton`;
  const count = type === 'flashcard' ? 6 : 3;

  return (
    <div className={`${type === 'flashcard' ? 'flashcards-grid' : 'd-flex flex-column gap-4'}`}>
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className={skeletonClass}></div>
      ))}
    </div>
  );
};

export default SkeletonLoader;
