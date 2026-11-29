// Registry numbers computed from the journal list itself (never typed by hand).
export function computeRegistryStats(journals) {
  const list = Array.isArray(journals) ? journals : [];
  const counts = new Map();
  for (const j of list) counts.set(String(j.level), (counts.get(String(j.level)) || 0) + 1);
  const levels = [...counts.entries()]
    .sort(([a], [b]) => a.localeCompare(b, undefined, { numeric: true }))
    .map(([level, count]) => ({ level, count, share: list.length ? count / list.length : 0 }));
  return {
    total: list.length,
    itcs: list.filter((j) => j.is_itcs).length,
    levels,
    max: levels.reduce((m, l) => Math.max(m, l.count), 0),
  };
}
