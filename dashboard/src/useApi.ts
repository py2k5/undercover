import { useEffect, useState } from "react";

interface Loaded<T> {
  data?: T;
  error?: string;
}

/**
 * Loads something from the backend, by its id when it has one.
 * With refreshMs it loads again after each reply, and keeps the last data if
 * the backend stops answering.
 */
export function useApi<T>(
  load: (id: string) => Promise<T>,
  id = "",
  refreshMs?: number,
): Loaded<T> {
  const [loaded, setLoaded] = useState<Loaded<T>>({});

  useEffect(() => {
    let current = true;
    let timer: number | undefined;

    async function refresh() {
      const next = await load(id).then(
        (data) => ({ data }),
        (error: unknown) => ({ error: (error as Error).message }),
      );
      if (!current) return;
      setLoaded((last) => ("data" in next ? next : { ...last, ...next }));
      if (refreshMs) timer = window.setTimeout(() => void refresh(), refreshMs);
    }

    void refresh();
    return () => {
      current = false;
      window.clearTimeout(timer);
    };
  }, [load, id, refreshMs]);

  return loaded;
}
