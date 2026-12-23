type PageStateProps = {
  loading?: boolean;
  error?: string | null;
  empty?: boolean;
  emptyMessage?: string;
};

export function PageState({
  loading,
  error,
  empty,
  emptyMessage = "موردی برای نمایش وجود ندارد.",
}: PageStateProps) {
  if (loading) {
    return <p className="state-message">در حال بارگذاری...</p>;
  }
  if (error) {
    return (
      <p className="state-message state-error" role="alert">
        {error}
      </p>
    );
  }
  if (empty) {
    return <p className="state-message">{emptyMessage}</p>;
  }
  return null;
}
