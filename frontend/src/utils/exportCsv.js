/**
 * Export array of journals to CSV with UTF-8 BOM for proper Excel display in Cyrillic
 */
export function exportToCsv(items, filename = 'koxnvo_journals_export.csv') {
  if (!items || items.length === 0) {
    alert('No data to export');
    return;
  }

  const headers = ['No', 'Title', 'Level', 'Subject', 'Publisher', 'Inclusion', 'Order', 'IT/CS', 'Score'];

  const rows = items.map(j => [
    j.no || '',
    `"${(j.title || '').replace(/"/g, '""')}"`,
    `"${j.level || ''}"`,
    `"${(j.subject || '').replace(/"/g, '""')}"`,
    `"${(j.publisher || '').replace(/"/g, '""')}"`,
    `"${(j.inclusion || '').replace(/"/g, '""')}"`,
    `"${(j.order || '').replace(/"/g, '""')}"`,
    j.is_itcs ? 'Yes' : 'No',
    j.score !== undefined ? j.score : ''
  ]);

  const csvContent = '\uFEFF' + [headers.join(','), ...rows.map(r => r.join(','))].join('\r\n');
  const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.setAttribute('href', url);
  link.setAttribute('download', filename);
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
}
