export const formatTimestamp = (isoString: string): string => {
  const date = new Date(isoString);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / 60000);
  const diffHours = Math.floor(diffMs / 3600000);
  const diffDays = Math.floor(diffMs / 86400000);

  if (diffMins < 1) return 'Just now';
  if (diffMins < 60) return `${diffMins}m ago`;
  if (diffHours < 24) return `${diffHours}h ago`;
  if (diffDays < 7) return `${diffDays}d ago`;

  return date.toLocaleDateString();
};

export const getCategoryLabel = (category: string): string => {
  const labels: Record<string, string> = {
    financial: 'Financial',
    credentials: 'Credentials',
    IP: 'Intellectual Property',
    research_data: 'Research Data',
    external_comms: 'External Comms',
    calendar: 'Calendar',
    critical_documents: 'Critical Documents',
  };
  return labels[category] || category;
};

export const truncateHash = (hash: string | undefined, length: number = 8): string => {
  if (!hash) return 'N/A';
  return hash.length > length ? `${hash.substring(0, length)}...` : hash;
};
