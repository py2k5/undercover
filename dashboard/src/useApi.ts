import { useEffect, useState } from "react";

interface Loaded<T> {
  data?: T;
  error?: string;
}

/** Loads something from the backend, by its id when it has one. */
export function useApi<T>(
  load: (id: string) => Promise<T>,
  id = "",
): Loaded<T> {
  const [loaded, setLoaded] = useState<Loaded<T>>({});

  useEffect(() => {
    let current = true;
    load(id).then(
      (data) => {
        if (current) setLoaded({ data });
      },
      (error: unknown) => {
        if (current) setLoaded({ error: (error as Error).message });
      },
    );
    return () => {
      current = false;
    };
  }, [load, id]);

  return loaded;
}
